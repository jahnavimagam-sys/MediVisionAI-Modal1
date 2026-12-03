import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.serializers import serialize_examination
from app.core.config import settings
from app.ml.inference_service import (
    build_clinical_context_analysis,
    build_differential_diagnoses,
    get_model_diagnostics,
    run_xray_inference,
)
from app.models.models import (
    AIPrediction,
    AnalysisRun,
    Examination,
    MedicalImage,
    Patient,
    User,
)
from app.schemas import AnalysisRunOut, ExaminationOut
from app.services.storage_service import validate_and_save_xray
from app.services.triage_service import evaluate_triage_for_examination
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/analysis", tags=["AI Image Analysis"])


@router.get("/diagnostics")
def model_diagnostics(current_user: User = Depends(get_current_user)):
    return get_model_diagnostics()


@router.post("/upload", response_model=ExaminationOut, status_code=status.HTTP_201_CREATED)
def upload_xray(
    patient_id: int = Form(...),
    examination_id: Optional[int] = Form(None),
    view_position: str = Form("PA"),
    chief_complaint: str = Form(""),
    clinical_notes: str = Form(""),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    exam: Optional[Examination] = None
    if examination_id:
        exam = (
            db.query(Examination)
            .filter(Examination.id == examination_id, Examination.patient_id == patient_id)
            .first()
        )
        if not exam:
            raise HTTPException(status_code=404, detail="Referenced examination not found.")
    else:
        exam = Examination(
            examination_uid=f"MV-EXM-{uuid.uuid4().hex[:8].upper()}",
            patient_id=patient.id,
            attending_user_id=current_user.id,
            exam_date=datetime.now(timezone.utc),
            visit_type="Radiology Outpatient",
            view_position=view_position,
            chief_complaint=chief_complaint.strip(),
            clinical_notes=clinical_notes.strip(),
            status="pending_upload",
        )
        db.add(exam)
        db.commit()
        db.refresh(exam)

    (
        filename,
        filepath,
        filesize,
        width,
        height,
        sha256_hash,
        storage_backend,
        gcs_uri,
    ) = validate_and_save_xray(file, patient.patient_uid)

    if exam.medical_image:
        db.delete(exam.medical_image)
        db.flush()

    med_img = MedicalImage(
        examination_id=exam.id,
        patient_id=patient.id,
        uploaded_by_id=current_user.id,
        file_name=filename,
        file_path=filepath,
        storage_backend=storage_backend,
        gcs_uri=gcs_uri,
        content_type=file.content_type or "image/png",
        file_size_bytes=filesize,
        image_width=width,
        image_height=height,
        sha256_hash=sha256_hash,
    )
    db.add(med_img)
    exam.status = "image_uploaded"
    db.commit()
    db.refresh(exam)

    log_audit_event(
        db,
        action="xray_uploaded",
        user=current_user,
        resource_type="MedicalImage",
        resource_id=str(med_img.id),
        details={"examination_id": exam.id, "filename": filename, "size_bytes": filesize},
    )

    return ExaminationOut(**serialize_examination(exam))


@router.post("/{examination_id}/predict", response_model=ExaminationOut)
def run_prediction(
    examination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found.")
    if not exam.medical_image:
        raise HTTPException(
            status_code=400,
            detail="Cannot run analysis: no chest X-ray image is associated with this examination.",
        )

    patient = exam.patient
    gradcam_output_path = settings.GRADCAM_DIR / f"gradcam_exm_{exam.id}_{uuid.uuid4().hex[:6]}.png"

    try:
        raw_result = run_xray_inference(
            image_path=exam.medical_image.file_path,
            gradcam_output_path=str(gradcam_output_path),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Inference failure on pretrained model: {exc}",
        )

    differentials = build_differential_diagnoses(
        predictions=raw_result["predictions"],
        clinical_notes=exam.clinical_notes,
        chief_complaint=exam.chief_complaint,
    )
    clinical_context = build_clinical_context_analysis(
        patient_age=patient.age,
        patient_gender=patient.gender,
        medical_history=patient.medical_history,
        chief_complaint=exam.chief_complaint,
        vitals=exam.vitals_json or {},
        predictions=raw_result["predictions"],
    )

    # Clean existing analysis run if re-running
    if exam.analysis_run:
        db.delete(exam.analysis_run)
        db.flush()

    analysis_run = AnalysisRun(
        examination_id=exam.id,
        patient_id=patient.id,
        analyzed_by_id=current_user.id,
        model_name=raw_result["model_name"],
        model_architecture=raw_result["model_architecture"],
        training_dataset=raw_result["training_dataset"],
        model_version=raw_result["model_version"],
        inference_mode=raw_result["inference_mode"],
        disclaimer_text=raw_result["disclaimer_text"],
        gradcam_path=raw_result.get("gradcam_path"),
        gradcam_target_pathology=raw_result.get("gradcam_target_pathology"),
        gradcam_note=raw_result.get("gradcam_note", ""),
        overall_summary=raw_result["overall_summary"],
        max_abnormality_score=raw_result["max_abnormality_score"],
        processing_time_ms=raw_result["processing_time_ms"],
        image_quality_metrics_json=raw_result.get("image_quality_metrics", {}),
        differential_diagnoses_json=differentials,
        clinical_context_analysis_json=clinical_context,
    )
    db.add(analysis_run)
    db.flush()

    created_preds = []
    for p in raw_result["predictions"]:
        pred_obj = AIPrediction(
            examination_id=exam.id,
            analysis_run_id=analysis_run.id,
            pathology_name=p["pathology_name"],
            confidence_score=p["confidence_score"],
            is_detected=p["is_detected"],
            severity_indicator=p["severity_indicator"],
            anatomical_region=p["anatomical_region"],
            clinical_significance=p["clinical_significance"],
            threshold_used=p["threshold_used"],
        )
        db.add(pred_obj)
        created_preds.append(pred_obj)
    db.flush()

    # Trigger automatic decision-support triage suggestion
    evaluate_triage_for_examination(
        db=db,
        examination_id=exam.id,
        patient_id=patient.id,
        predictions=created_preds,
    )

    exam.status = "analyzed"
    db.commit()
    db.refresh(exam)

    log_audit_event(
        db,
        action="ai_inference_executed",
        user=current_user,
        resource_type="AnalysisRun",
        resource_id=str(analysis_run.id),
        details={
            "examination_id": exam.id,
            "max_abnormality_score": raw_result["max_abnormality_score"],
            "model": raw_result["model_name"],
        },
    )

    return ExaminationOut(**serialize_examination(exam))


@router.get("/{examination_id}/results", response_model=AnalysisRunOut)
def get_analysis_results(
    examination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam or not exam.analysis_run:
        raise HTTPException(
            status_code=404,
            detail="Analysis results not found for this examination.",
        )
    return ExaminationOut(**serialize_examination(exam)).analysis_run


@router.get("/{examination_id}/image")
def get_xray_image(
    examination_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam or not exam.medical_image:
        raise HTTPException(status_code=404, detail="Medical image not found.")
    fp = Path(exam.medical_image.file_path)
    if not fp.exists():
        raise HTTPException(status_code=404, detail="Image file missing from storage.")
    return FileResponse(
        path=str(fp),
        media_type=exam.medical_image.content_type,
        filename=exam.medical_image.file_name,
    )


@router.get("/{examination_id}/gradcam")
def get_gradcam_image(
    examination_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam or not exam.analysis_run or not exam.analysis_run.gradcam_path:
        raise HTTPException(status_code=404, detail="Grad-CAM overlay not found.")
    fp = Path(exam.analysis_run.gradcam_path)
    if not fp.exists():
        raise HTTPException(status_code=404, detail="Grad-CAM file missing from storage.")
    return FileResponse(path=str(fp), media_type="image/png", filename="gradcam_overlay.png")
