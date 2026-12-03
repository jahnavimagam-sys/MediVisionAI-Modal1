from typing import Any, Dict, Optional
from app.models.models import (
    ClinicalReport,
    Examination,
    TriageRecord,
    User,
)


def serialize_user(user: User) -> Dict[str, Any]:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role_name": user.role.name if user.role else "healthcare_professional",
        "role_display_name": user.role.display_name if user.role else "Healthcare Professional",
        "department": user.department,
        "license_number": user.license_number,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "last_login": user.last_login,
    }


def serialize_triage(record: TriageRecord) -> Dict[str, Any]:
    return {
        "id": record.id,
        "examination_id": record.examination_id,
        "patient_id": record.patient_id,
        "patient_name": record.patient.full_name if record.patient else None,
        "patient_uid": record.patient.patient_uid if record.patient else None,
        "examination_uid": record.examination.examination_uid if record.examination else None,
        "suggested_category": record.suggested_category,
        "final_category": record.final_category,
        "priority_score": record.priority_score,
        "reasons_json": record.reasons_json or [],
        "supporting_findings_json": record.supporting_findings_json or [],
        "uncertainty_note": record.uncertainty_note,
        "human_review_status": record.human_review_status,
        "override_reason": record.override_reason,
        "reviewed_by_name": record.reviewed_by.full_name if record.reviewed_by else None,
        "reviewed_at": record.reviewed_at,
        "disclaimer": record.disclaimer,
        "created_at": record.created_at,
    }


def serialize_examination(exam: Examination) -> Dict[str, Any]:
    image_out: Optional[Dict[str, Any]] = None
    if exam.medical_image:
        img = exam.medical_image
        image_out = {
            "id": img.id,
            "examination_id": img.examination_id,
            "patient_id": img.patient_id,
            "file_name": img.file_name,
            "storage_backend": img.storage_backend,
            "gcs_uri": img.gcs_uri,
            "content_type": img.content_type,
            "file_size_bytes": img.file_size_bytes,
            "image_width": img.image_width,
            "image_height": img.image_height,
            "image_url": f"/api/analysis/{exam.id}/image",
            "created_at": img.created_at,
        }

    analysis_out: Optional[Dict[str, Any]] = None
    if exam.analysis_run:
        ar = exam.analysis_run
        sorted_preds = sorted(
            exam.predictions, key=lambda p: p.confidence_score, reverse=True
        )
        analysis_out = {
            "id": ar.id,
            "examination_id": ar.examination_id,
            "patient_id": ar.patient_id,
            "model_name": ar.model_name,
            "model_architecture": ar.model_architecture,
            "training_dataset": ar.training_dataset,
            "model_version": ar.model_version,
            "inference_mode": ar.inference_mode,
            "disclaimer_text": ar.disclaimer_text,
            "gradcam_url": f"/api/analysis/{exam.id}/gradcam" if ar.gradcam_path else None,
            "gradcam_target_pathology": ar.gradcam_target_pathology,
            "gradcam_note": ar.gradcam_note,
            "overall_summary": ar.overall_summary,
            "max_abnormality_score": ar.max_abnormality_score,
            "processing_time_ms": ar.processing_time_ms,
            "image_quality_metrics_json": ar.image_quality_metrics_json or {},
            "differential_diagnoses_json": ar.differential_diagnoses_json or [],
            "clinical_context_analysis_json": ar.clinical_context_analysis_json or {},
            "predictions": sorted_preds,
            "created_at": ar.created_at,
        }

    latest_report = (
        sorted(exam.reports, key=lambda r: r.created_at, reverse=True)[0]
        if exam.reports
        else None
    )

    return {
        "id": exam.id,
        "examination_uid": exam.examination_uid,
        "patient_id": exam.patient_id,
        "patient_name": exam.patient.full_name if exam.patient else None,
        "patient_uid": exam.patient.patient_uid if exam.patient else None,
        "exam_date": exam.exam_date,
        "visit_type": exam.visit_type,
        "view_position": exam.view_position,
        "chief_complaint": exam.chief_complaint,
        "clinical_notes": exam.clinical_notes,
        "vitals_json": exam.vitals_json or {},
        "status": exam.status,
        "created_at": exam.created_at,
        "medical_image": image_out,
        "analysis_run": analysis_out,
        "triage_record": serialize_triage(exam.triage_record) if exam.triage_record else None,
        "latest_report_id": latest_report.id if latest_report else None,
        "latest_report_status": latest_report.status if latest_report else None,
    }


def serialize_report(report: ClinicalReport) -> Dict[str, Any]:
    return {
        "id": report.id,
        "report_uid": report.report_uid,
        "examination_id": report.examination_id,
        "patient_id": report.patient_id,
        "patient_name": report.patient.full_name if report.patient else None,
        "patient_uid": report.patient.patient_uid if report.patient else None,
        "examination_uid": report.examination.examination_uid if report.examination else None,
        "llm_provider": report.llm_provider,
        "status": report.status,
        "is_ai_draft": report.is_ai_draft,
        "patient_info_section": report.patient_info_section,
        "examination_details_section": report.examination_details_section,
        "clinical_history_section": report.clinical_history_section,
        "findings_section": report.findings_section,
        "impression_section": report.impression_section,
        "ai_prediction_summary": report.ai_prediction_summary or [],
        "confidence_summary": report.confidence_summary or {},
        "recommendations_section": report.recommendations_section,
        "reporting_radiologist": report.reporting_radiologist,
        "report_date": report.report_date,
        "full_report_markdown": report.full_report_markdown,
        "clinician_notes": report.clinician_notes,
        "rejection_reason": report.rejection_reason,
        "provenance_notes": report.provenance_notes,
        "disclaimer": report.disclaimer,
        "reviewed_by_name": report.reviewed_by.full_name if report.reviewed_by else None,
        "reviewed_at": report.reviewed_at,
        "pdf_url": f"/api/reports/{report.id}/pdf",
        "created_at": report.created_at,
        "updated_at": report.updated_at,
    }
