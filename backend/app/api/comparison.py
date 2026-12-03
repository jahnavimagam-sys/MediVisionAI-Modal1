from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.serializers import serialize_examination
from app.models.models import Examination, Patient, User
from app.schemas import (
    ComparisonRequest,
    ComparisonResponse,
    ExaminationOut,
    FindingDeltaOut,
)
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/comparison", tags=["Longitudinal Scan Comparison"])


@router.get("/{patient_id}", response_model=List[ExaminationOut])
def get_patient_examinations_for_comparison(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    exams = (
        db.query(Examination)
        .filter(Examination.patient_id == patient.id, Examination.analysis_run != None)  # noqa: E711
        .order_by(Examination.exam_date.desc())
        .all()
    )
    return [ExaminationOut(**serialize_examination(e)) for e in exams]


@router.post("", response_model=ComparisonResponse)
def compare_examinations(
    req: ComparisonRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    prev_exam = (
        db.query(Examination)
        .filter(Examination.id == req.previous_examination_id, Examination.patient_id == patient.id)
        .first()
    )
    curr_exam = (
        db.query(Examination)
        .filter(Examination.id == req.current_examination_id, Examination.patient_id == patient.id)
        .first()
    )

    if not prev_exam or not curr_exam:
        raise HTTPException(status_code=404, detail="One or both examinations not found.")
    if not prev_exam.analysis_run or not curr_exam.analysis_run:
        raise HTTPException(
            status_code=400,
            detail="Both examinations must have completed AI analysis runs to be compared.",
        )

    prev_preds = {p.pathology_name: p for p in prev_exam.predictions}
    curr_preds = {p.pathology_name: p for p in curr_exam.predictions}

    all_pathologies = sorted(set(prev_preds.keys()) | set(curr_preds.keys()))
    finding_deltas: List[FindingDeltaOut] = []
    summary_lines = []

    for name in all_pathologies:
        p_obj = prev_preds.get(name)
        c_obj = curr_preds.get(name)

        p_conf = p_obj.confidence_score if p_obj else 0.0
        c_conf = c_obj.confidence_score if c_obj else 0.0
        p_det = p_obj.is_detected if p_obj else False
        c_det = c_obj.is_detected if c_obj else False

        delta = round(c_conf - p_conf, 4)

        if not p_det and c_det:
            trend_label = "Newly Detected (>=50%)"
            summary_lines.append(f"Newly surfaced model signal for {name} ({c_conf*100:.1f}% vs prior {p_conf*100:.1f}%).")
        elif p_det and not c_det:
            trend_label = "Resolved Below Threshold"
            summary_lines.append(f"{name} model signal decreased below threshold ({c_conf*100:.1f}% vs prior {p_conf*100:.1f}%).")
        elif delta >= 0.12:
            trend_label = f"Confidence Increased (+{delta*100:.1f}%)"
            summary_lines.append(f"{name} model confidence increased from {p_conf*100:.1f}% to {c_conf*100:.1f}%.")
        elif delta <= -0.12:
            trend_label = f"Confidence Decreased ({delta*100:.1f}%)"
            summary_lines.append(f"{name} model confidence decreased from {p_conf*100:.1f}% to {c_conf*100:.1f}%.")
        else:
            trend_label = "Stable Signal (Within ±12%)"

        finding_deltas.append(
            FindingDeltaOut(
                pathology_name=name,
                previous_confidence=round(p_conf, 4),
                current_confidence=round(c_conf, 4),
                delta=delta,
                previous_detected=p_det,
                current_detected=c_det,
                trend_label=trend_label,
            )
        )

    # Sort deltas by absolute magnitude of change
    finding_deltas.sort(key=lambda d: abs(d.delta), reverse=True)

    if not summary_lines:
        comparison_summary = (
            "Comparison of AI prediction scores across both examinations indicates overall stable "
            "radiographic pattern probabilities without significant category shifts."
        )
    else:
        comparison_summary = (
            f"Observed changes in model confidence scores: {' '.join(summary_lines)} "
            "These shifts represent algorithmic probability variations and do not independently establish "
            "clinical disease progression without professional visual radiologist correlation."
        )

    caution_notice = (
        "CLINICAL CAUTION: Longitudinal changes in model confidence scores must NEVER be equated with true biological "
        "disease progression or response to therapy. Variations may stem from differences in patient inspiration, "
        "positioning, exposure parameters, or non-rigid anatomical changes. Formal radiologist side-by-side reading is required."
    )

    log_audit_event(
        db,
        action="scan_comparison_performed",
        user=current_user,
        resource_type="Comparison",
        resource_id=f"{prev_exam.id}:{curr_exam.id}",
        details={"patient_id": patient.id, "finding_deltas_count": len(finding_deltas)},
    )

    return ComparisonResponse(
        patient_id=patient.id,
        patient_name=patient.full_name,
        patient_uid=patient.patient_uid,
        previous_examination=ExaminationOut(**serialize_examination(prev_exam)),
        current_examination=ExaminationOut(**serialize_examination(curr_exam)),
        finding_deltas=finding_deltas,
        comparison_summary=comparison_summary,
        clinical_caution_notice=caution_notice,
    )
