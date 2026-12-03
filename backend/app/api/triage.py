from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db, require_roles
from app.api.serializers import serialize_triage
from app.models.models import Examination, TriageRecord, TriageRuleConfig, User
from app.schemas import (
    TriageRecordOut,
    TriageReviewRequest,
    TriageRuleOut,
    TriageRuleUpdate,
    TriageSuggestRequest,
)
from app.services.triage_service import evaluate_triage_for_examination
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/triage", tags=["Automated Triage"])


@router.get("", response_model=List[TriageRecordOut])
def list_triage_records(
    category: Optional[str] = Query(None, description="Filter by category: Routine, Priority, Urgent"),
    review_status: Optional[str] = Query(None, description="Filter by status: pending, confirmed, overridden"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(TriageRecord)
    if category:
        q = q.filter(TriageRecord.final_category == category)
    if review_status:
        q = q.filter(TriageRecord.human_review_status == review_status)

    records = q.order_by(TriageRecord.priority_score.desc(), TriageRecord.created_at.desc()).offset(skip).limit(limit).all()
    return [TriageRecordOut(**serialize_triage(r)) for r in records]


@router.post("/suggest", response_model=TriageRecordOut)
def suggest_triage(
    req: TriageSuggestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exam = db.query(Examination).filter(Examination.id == req.examination_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found.")
    if not exam.predictions:
        raise HTTPException(
            status_code=400,
            detail="Cannot compute triage suggestions: no AI predictions available for this examination.",
        )

    record = evaluate_triage_for_examination(
        db=db,
        examination_id=exam.id,
        patient_id=exam.patient_id,
        predictions=exam.predictions,
    )
    return TriageRecordOut(**serialize_triage(record))


@router.post("/{triage_id}/review", response_model=TriageRecordOut)
def review_triage(
    triage_id: int,
    req: TriageReviewRequest,
    current_user: User = Depends(require_roles(["admin", "radiologist"])),
    db: Session = Depends(get_db),
):
    record = db.query(TriageRecord).filter(TriageRecord.id == triage_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Triage record not found.")

    if req.action == "confirm":
        record.human_review_status = "confirmed"
        record.final_category = record.suggested_category
    elif req.action == "override":
        if not req.final_category:
            raise HTTPException(
                status_code=400,
                detail="final_category (Routine, Priority, or Urgent) is required when overriding.",
            )
        record.human_review_status = "overridden"
        record.final_category = req.final_category
        record.override_reason = req.override_reason.strip() or "Overridden by clinician clinical judgement."

    record.reviewed_by_id = current_user.id
    record.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(record)

    log_audit_event(
        db,
        action="triage_reviewed",
        user=current_user,
        resource_type="TriageRecord",
        resource_id=str(record.id),
        details={"action": req.action, "final_category": record.final_category},
    )

    return TriageRecordOut(**serialize_triage(record))


@router.get("/rules", response_model=List[TriageRuleOut])
def list_triage_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rules = db.query(TriageRuleConfig).order_by(TriageRuleConfig.priority_weight.desc()).all()
    return [TriageRuleOut.model_validate(r) for r in rules]


@router.put("/rules/{rule_id}", response_model=TriageRuleOut)
def update_triage_rule(
    rule_id: int,
    req: TriageRuleUpdate,
    current_user: User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db),
):
    rule = db.query(TriageRuleConfig).filter(TriageRuleConfig.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Triage rule not found.")

    if req.min_confidence is not None:
        rule.min_confidence = req.min_confidence
    if req.triage_category is not None:
        rule.triage_category = req.triage_category
    if req.priority_weight is not None:
        rule.priority_weight = req.priority_weight
    if req.is_active is not None:
        rule.is_active = req.is_active
    if req.description is not None:
        rule.description = req.description.strip()

    rule.updated_by_id = current_user.id
    db.commit()
    db.refresh(rule)

    log_audit_event(
        db,
        action="triage_rule_updated",
        user=current_user,
        resource_type="TriageRuleConfig",
        resource_id=str(rule.id),
        details={"rule_name": rule.name},
    )

    return TriageRuleOut.model_validate(rule)
