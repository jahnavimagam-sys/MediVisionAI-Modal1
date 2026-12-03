import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.models.models import Examination, Patient, User
from app.schemas import PatientCreate, PatientOut, PatientUpdate
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.get("", response_model=List[PatientOut])
def list_patients(
    search: Optional[str] = Query(None, description="Search by name, UID, or email"),
    gender: Optional[str] = Query(None, description="Filter by gender"),
    blood_group: Optional[str] = Query(None, description="Filter by blood group"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Patient)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Patient.full_name.ilike(term),
                Patient.patient_uid.ilike(term),
                Patient.contact_email.ilike(term),
            )
        )
    if gender:
        q = q.filter(Patient.gender == gender)
    if blood_group:
        q = q.filter(Patient.blood_group == blood_group)

    patients = q.order_by(Patient.created_at.desc()).offset(skip).limit(limit).all()
    out = []
    for p in patients:
        exam_count = db.query(Examination).filter(Examination.patient_id == p.id).count()
        item = PatientOut.model_validate(p)
        item.examination_count = exam_count
        out.append(item)
    return out


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
def create_patient(
    req: PatientCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient_uid = f"MV-PAT-{uuid.uuid4().hex[:8].upper()}"
    patient = Patient(
        patient_uid=patient_uid,
        full_name=req.full_name.strip(),
        date_of_birth=req.date_of_birth,
        age=req.age,
        gender=req.gender,
        contact_phone=req.contact_phone.strip(),
        contact_email=req.contact_email.strip(),
        blood_group=req.blood_group,
        medical_history=req.medical_history.strip(),
        allergies=req.allergies.strip() or "None reported",
        is_synthetic=req.is_synthetic,
        created_by_id=current_user.id,
    )
    db.add(patient)
    db.commit()
    db.refresh(patient)

    log_audit_event(
        db,
        action="patient_created",
        user=current_user,
        resource_type="Patient",
        resource_id=str(patient.id),
        details={"patient_uid": patient_uid, "full_name": patient.full_name},
    )

    out = PatientOut.model_validate(patient)
    out.examination_count = 0
    return out


@router.get("/{patient_id}", response_model=PatientOut)
def get_patient(
    patient_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    exam_count = db.query(Examination).filter(Examination.patient_id == patient.id).count()
    out = PatientOut.model_validate(patient)
    out.examination_count = exam_count
    return out


@router.put("/{patient_id}", response_model=PatientOut)
def update_patient(
    patient_id: int,
    req: PatientUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    if req.full_name is not None:
        patient.full_name = req.full_name.strip()
    if req.date_of_birth is not None:
        patient.date_of_birth = req.date_of_birth
    if req.age is not None:
        patient.age = req.age
    if req.gender is not None:
        patient.gender = req.gender
    if req.contact_phone is not None:
        patient.contact_phone = req.contact_phone.strip()
    if req.contact_email is not None:
        patient.contact_email = req.contact_email.strip()
    if req.blood_group is not None:
        patient.blood_group = req.blood_group
    if req.medical_history is not None:
        patient.medical_history = req.medical_history.strip()
    if req.allergies is not None:
        patient.allergies = req.allergies.strip()

    db.commit()
    db.refresh(patient)

    log_audit_event(
        db,
        action="patient_updated",
        user=current_user,
        resource_type="Patient",
        resource_id=str(patient.id),
        details={"patient_uid": patient.patient_uid},
    )

    exam_count = db.query(Examination).filter(Examination.patient_id == patient.id).count()
    out = PatientOut.model_validate(patient)
    out.examination_count = exam_count
    return out


@router.delete("/{patient_id}", status_code=status.HTTP_200_OK)
def delete_patient(
    patient_id: int,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")

    p_uid = patient.patient_uid
    db.delete(patient)
    db.commit()

    log_audit_event(
        db,
        action="patient_deleted",
        user=current_user,
        resource_type="Patient",
        resource_id=str(patient_id),
        details={"patient_uid": p_uid},
    )
    return {"message": f"Patient {p_uid} and associated records successfully deleted."}
