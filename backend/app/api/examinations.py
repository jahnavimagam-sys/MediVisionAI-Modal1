import uuid
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.serializers import serialize_examination
from app.models.models import Examination, Patient, User
from app.schemas import ExaminationCreate, ExaminationOut
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/examinations", tags=["Examinations"])


@router.get("", response_model=List[ExaminationOut])
def list_examinations(
    patient_id: Optional[int] = Query(None, description="Filter by patient ID"),
    status_filter: Optional[str] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Examination)
    if patient_id:
        q = q.filter(Examination.patient_id == patient_id)
    if status_filter:
        q = q.filter(Examination.status == status_filter)

    exams = q.order_by(Examination.exam_date.desc()).offset(skip).limit(limit).all()
    return [ExaminationOut(**serialize_examination(e)) for e in exams]


@router.post("", response_model=ExaminationOut, status_code=status.HTTP_201_CREATED)
def create_examination(
    req: ExaminationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Referenced patient does not exist.")

    exam_uid = f"MV-EXM-{uuid.uuid4().hex[:8].upper()}"
    exam = Examination(
        examination_uid=exam_uid,
        patient_id=req.patient_id,
        attending_user_id=current_user.id,
        exam_date=req.exam_date or datetime.now(timezone.utc),
        visit_type=req.visit_type,
        view_position=req.view_position,
        chief_complaint=req.chief_complaint.strip(),
        clinical_notes=req.clinical_notes.strip(),
        vitals_json=req.vitals_json or {},
        status="pending_upload",
    )
    db.add(exam)
    db.commit()
    db.refresh(exam)

    log_audit_event(
        db,
        action="examination_created",
        user=current_user,
        resource_type="Examination",
        resource_id=str(exam.id),
        details={"examination_uid": exam_uid, "patient_id": patient.id},
    )

    return ExaminationOut(**serialize_examination(exam))


@router.get("/{examination_id}", response_model=ExaminationOut)
def get_examination(
    examination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found.")
    return ExaminationOut(**serialize_examination(exam))
