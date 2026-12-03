from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models.models import AIPrediction, TriageRecord, TriageRuleConfig

TRIAGE_RANK = {"Routine": 1, "Priority": 2, "Urgent": 3}

TRIAGE_DISCLAIMER = (
    "DECISION SUPPORT ONLY: Automated triage suggestions are generated from CNN prediction scores "
    "and clinician-configured rules. They are NOT clinically validated triage decisions or emergency-response "
    "guarantees and require professional verification."
)


def evaluate_triage_for_examination(
    db: Session,
    examination_id: int,
    patient_id: int,
    predictions: List[AIPrediction],
) -> TriageRecord:
    """Evaluate active triage rules against examination predictions and persist TriageRecord."""
    rules = (
        db.query(TriageRuleConfig)
        .filter(TriageRuleConfig.is_active == True)  # noqa: E712
        .all()
    )

    pred_by_name = {p.pathology_name: p for p in predictions}
    suggested_category = "Routine"
    max_priority_score = 15
    reasons: List[str] = []
    supporting_findings: List[Dict[str, Any]] = []

    for rule in rules:
        pred = pred_by_name.get(rule.pathology_name)
        if not pred:
            continue
        if pred.confidence_score >= rule.min_confidence:
            reasons.append(
                f"Rule '{rule.name}': {pred.pathology_name} score "
                f"({pred.confidence_score * 100:.1f}%) >= threshold ({rule.min_confidence * 100:.0f}%)."
            )
            supporting_findings.append(
                {
                    "pathology_name": pred.pathology_name,
                    "confidence_score": pred.confidence_score,
                    "rule_name": rule.name,
                    "rule_category": rule.triage_category,
                }
            )
            if TRIAGE_RANK.get(rule.triage_category, 1) > TRIAGE_RANK.get(suggested_category, 1):
                suggested_category = rule.triage_category
            max_priority_score = max(
                max_priority_score,
                min(100, int(rule.priority_weight * pred.confidence_score + 20)),
            )

    if not reasons:
        top_pred = max(predictions, key=lambda p: p.confidence_score, default=None)
        if top_pred:
            reasons.append(
                f"No active Priority or Urgent thresholds triggered. Highest CNN signal: "
                f"{top_pred.pathology_name} ({top_pred.confidence_score * 100:.1f}%)."
            )
            max_priority_score = max(10, int(top_pred.confidence_score * 40))
        else:
            reasons.append("No prediction outputs available; assigned Routine Review.")

    top_score = max((p.confidence_score for p in predictions), default=0.0)
    if 0.45 <= top_score <= 0.65:
        uncertainty_note = (
            "Borderline model confidence band (45%–65%); higher prediction uncertainty warrants careful human reading."
        )
    else:
        uncertainty_note = (
            "CNN confidence scores are uncalibrated outputs from DenseNet-121 and must be correlated clinically."
        )

    existing = (
        db.query(TriageRecord)
        .filter(TriageRecord.examination_id == examination_id)
        .first()
    )
    if existing:
        existing.suggested_category = suggested_category
        if existing.human_review_status == "pending":
            existing.final_category = suggested_category
        existing.priority_score = max_priority_score
        existing.reasons_json = reasons
        existing.supporting_findings_json = supporting_findings
        existing.uncertainty_note = uncertainty_note
        existing.disclaimer = TRIAGE_DISCLAIMER
        db.commit()
        db.refresh(existing)
        return existing

    record = TriageRecord(
        examination_id=examination_id,
        patient_id=patient_id,
        suggested_category=suggested_category,
        final_category=suggested_category,
        priority_score=max_priority_score,
        reasons_json=reasons,
        supporting_findings_json=supporting_findings,
        uncertainty_note=uncertainty_note,
        human_review_status="pending",
        disclaimer=TRIAGE_DISCLAIMER,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
