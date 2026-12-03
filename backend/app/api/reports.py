import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.api.serializers import serialize_report
from app.models.models import ClinicalReport, Examination, User
from app.schemas import (
    ClinicalReportOut,
    ReportApprovalRequest,
    ReportGenerateRequest,
    ReportUpdateRequest,
)
from app.services.llm_service import generate_structured_clinical_report
from app.services.pdf_service import generate_report_pdf
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/reports", tags=["Clinical Reports"])


@router.get("", response_model=List[ClinicalReportOut])
def list_reports(
    patient_id: Optional[int] = Query(None, description="Filter by patient ID"),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ClinicalReport)
    if patient_id:
        q = q.filter(ClinicalReport.patient_id == patient_id)
    if status_filter:
        q = q.filter(ClinicalReport.status == status_filter)

    reports = q.order_by(ClinicalReport.report_date.desc()).offset(skip).limit(limit).all()
    return [ClinicalReportOut(**serialize_report(r)) for r in reports]


@router.post("/generate", response_model=ClinicalReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    req: ReportGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.query(Examination).filter(Examination.id == req.examination_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found.")
    if not exam.analysis_run:
        raise HTTPException(
            status_code=400,
            detail="Cannot generate report: Chest X-ray analysis has not been executed yet.",
        )

    patient = exam.patient
    predictions_data = [
        {
            "pathology_name": p.pathology_name,
            "confidence_score": p.confidence_score,
            "is_detected": p.is_detected,
            "severity_indicator": p.severity_indicator,
            "anatomical_region": p.anatomical_region,
            "clinical_significance": p.clinical_significance,
        }
        for p in exam.predictions
    ]

    draft = generate_structured_clinical_report(
        patient_info={
            "patient_uid": patient.patient_uid,
            "full_name": patient.full_name,
            "age": patient.age,
            "gender": patient.gender,
            "blood_group": patient.blood_group,
            "medical_history": patient.medical_history,
        },
        exam_info={
            "examination_uid": exam.examination_uid,
            "exam_date": str(exam.exam_date),
            "visit_type": exam.visit_type,
            "view_position": exam.view_position,
            "chief_complaint": exam.chief_complaint,
            "clinical_notes": exam.clinical_notes,
        },
        predictions=predictions_data,
        quality_metrics=exam.analysis_run.image_quality_metrics_json or {},
        clinician_notes=req.clinician_notes,
    )

    report_uid = f"MV-RPT-{uuid.uuid4().hex[:8].upper()}"
    report = ClinicalReport(
        report_uid=report_uid,
        examination_id=exam.id,
        patient_id=patient.id,
        author_id=current_user.id,
        llm_provider=draft["llm_provider"],
        status="draft",
        is_ai_draft=True,
        patient_info_section=draft["patient_info_section"],
        examination_details_section=draft["examination_details_section"],
        clinical_history_section=draft["clinical_history_section"],
        findings_section=draft["findings_section"],
        impression_section=draft["impression_section"],
        ai_prediction_summary=draft["ai_prediction_summary"],
        confidence_summary=draft["confidence_summary"],
        recommendations_section=draft["recommendations_section"],
        reporting_radiologist="Preliminary AI Draft — Pending Sign-off",
        report_date=datetime.now(timezone.utc),
        full_report_markdown=draft["full_report_markdown"],
        clinician_notes=req.clinician_notes,
        provenance_notes=draft["provenance_notes"],
        disclaimer=draft["disclaimer"],
    )
    db.add(report)
    exam.status = "reported"
    db.commit()
    db.refresh(report)

    # Pre-render PDF
    xray_path = exam.medical_image.file_path if exam.medical_image else None
    gradcam_path = exam.analysis_run.gradcam_path if exam.analysis_run else None
    pdf_path = generate_report_pdf(
        report_uid=report.report_uid,
        status_label=report.status,
        is_ai_draft=report.is_ai_draft,
        patient_info_section=report.patient_info_section,
        examination_details_section=report.examination_details_section,
        clinical_history_section=report.clinical_history_section,
        findings_section=report.findings_section,
        impression_section=report.impression_section,
        recommendations_section=report.recommendations_section,
        reporting_radiologist=report.reporting_radiologist,
        report_date_str=report.report_date.strftime("%Y-%m-%d %H:%M UTC"),
        confidence_summary=report.confidence_summary or {},
        provenance_notes=report.provenance_notes,
        disclaimer=report.disclaimer,
        xray_image_path=xray_path,
        gradcam_image_path=gradcam_path,
    )
    report.pdf_path = pdf_path
    db.commit()
    db.refresh(report)

    log_audit_event(
        db,
        action="report_draft_generated",
        user=current_user,
        resource_type="ClinicalReport",
        resource_id=str(report.id),
        details={"report_uid": report_uid, "examination_id": exam.id},
    )

    return ClinicalReportOut(**serialize_report(report))


@router.get("/{report_id}", response_model=ClinicalReportOut)
def get_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.query(ClinicalReport).filter(ClinicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    return ClinicalReportOut(**serialize_report(report))


@router.put("/{report_id}", response_model=ClinicalReportOut)
def update_report(
    report_id: int,
    req: ReportUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = db.query(ClinicalReport).filter(ClinicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")
    if report.status == "approved":
        raise HTTPException(
            status_code=400,
            detail="Approved clinical reports cannot be modified directly.",
        )

    if req.findings_section is not None:
        report.findings_section = req.findings_section.strip()
    if req.impression_section is not None:
        report.impression_section = req.impression_section.strip()
    if req.clinical_history_section is not None:
        report.clinical_history_section = req.clinical_history_section.strip()
    if req.recommendations_section is not None:
        report.recommendations_section = req.recommendations_section.strip()
    if req.clinician_notes is not None:
        report.clinician_notes = req.clinician_notes.strip()

    # Re-render updated PDF
    exam = report.examination
    xray_path = exam.medical_image.file_path if (exam and exam.medical_image) else None
    gradcam_path = exam.analysis_run.gradcam_path if (exam and exam.analysis_run) else None
    pdf_path = generate_report_pdf(
        report_uid=report.report_uid,
        status_label=report.status,
        is_ai_draft=report.is_ai_draft,
        patient_info_section=report.patient_info_section,
        examination_details_section=report.examination_details_section,
        clinical_history_section=report.clinical_history_section,
        findings_section=report.findings_section,
        impression_section=report.impression_section,
        recommendations_section=report.recommendations_section,
        reporting_radiologist=report.reporting_radiologist,
        report_date_str=report.report_date.strftime("%Y-%m-%d %H:%M UTC"),
        confidence_summary=report.confidence_summary or {},
        provenance_notes=report.provenance_notes,
        disclaimer=report.disclaimer,
        xray_image_path=xray_path,
        gradcam_image_path=gradcam_path,
    )
    report.pdf_path = pdf_path
    db.commit()
    db.refresh(report)

    log_audit_event(
        db,
        action="report_edited",
        user=current_user,
        resource_type="ClinicalReport",
        resource_id=str(report.id),
        details={"report_uid": report.report_uid},
    )

    return ClinicalReportOut(**serialize_report(report))


@router.post("/{report_id}/approve", response_model=ClinicalReportOut)
def approve_or_reject_report(
    report_id: int,
    req: ReportApprovalRequest,
    current_user: User = Depends(require_roles(["admin", "radiologist"])),
    db: Session = Depends(get_db),
):
    report = db.query(ClinicalReport).filter(ClinicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    if req.action == "approve":
        report.status = "approved"
        report.is_ai_draft = False
        report.reviewed_by_id = current_user.id
        report.reviewed_at = datetime.now(timezone.utc)
        report.reporting_radiologist = f"{current_user.full_name} ({current_user.license_number or 'MD'})"
        report.disclaimer = (
            f"VERIFIED CLINICAL REPORT: Formally reviewed and signed off by {report.reporting_radiologist}."
        )
    else:
        report.status = "rejected"
        report.rejection_reason = req.rejection_reason.strip() or "Rejected by reviewing radiologist."
        report.reviewed_by_id = current_user.id
        report.reviewed_at = datetime.now(timezone.utc)

    if req.clinician_notes:
        report.clinician_notes = req.clinician_notes.strip()

    # Re-render official finalized/rejected PDF
    exam = report.examination
    xray_path = exam.medical_image.file_path if (exam and exam.medical_image) else None
    gradcam_path = exam.analysis_run.gradcam_path if (exam and exam.analysis_run) else None
    pdf_path = generate_report_pdf(
        report_uid=report.report_uid,
        status_label=report.status,
        is_ai_draft=report.is_ai_draft,
        patient_info_section=report.patient_info_section,
        examination_details_section=report.examination_details_section,
        clinical_history_section=report.clinical_history_section,
        findings_section=report.findings_section,
        impression_section=report.impression_section,
        recommendations_section=report.recommendations_section,
        reporting_radiologist=report.reporting_radiologist,
        report_date_str=report.report_date.strftime("%Y-%m-%d %H:%M UTC"),
        confidence_summary=report.confidence_summary or {},
        provenance_notes=report.provenance_notes,
        disclaimer=report.disclaimer,
        xray_image_path=xray_path,
        gradcam_image_path=gradcam_path,
    )
    report.pdf_path = pdf_path
    db.commit()
    db.refresh(report)

    log_audit_event(
        db,
        action=f"report_{req.action}d",
        user=current_user,
        resource_type="ClinicalReport",
        resource_id=str(report.id),
        details={"report_uid": report.report_uid, "status": report.status},
    )

    return ClinicalReportOut(**serialize_report(report))


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = db.query(ClinicalReport).filter(ClinicalReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found.")

    pdf_fp = Path(report.pdf_path) if report.pdf_path else None
    if not pdf_fp or not pdf_fp.exists():
        # Re-generate on demand if missing
        exam = report.examination
        xray_path = exam.medical_image.file_path if (exam and exam.medical_image) else None
        gradcam_path = exam.analysis_run.gradcam_path if (exam and exam.analysis_run) else None
        pdf_path = generate_report_pdf(
            report_uid=report.report_uid,
            status_label=report.status,
            is_ai_draft=report.is_ai_draft,
            patient_info_section=report.patient_info_section,
            examination_details_section=report.examination_details_section,
            clinical_history_section=report.clinical_history_section,
            findings_section=report.findings_section,
            impression_section=report.impression_section,
            recommendations_section=report.recommendations_section,
            reporting_radiologist=report.reporting_radiologist,
            report_date_str=report.report_date.strftime("%Y-%m-%d %H:%M UTC"),
            confidence_summary=report.confidence_summary or {},
            provenance_notes=report.provenance_notes,
            disclaimer=report.disclaimer,
            xray_image_path=xray_path,
            gradcam_image_path=gradcam_path,
        )
        report.pdf_path = pdf_path
        db.commit()
        pdf_fp = Path(pdf_path)

    return FileResponse(
        path=str(pdf_fp),
        media_type="application/pdf",
        filename=f"{report.report_uid}.pdf",
    )
