from datetime import datetime, timezone
from typing import Any, Dict
from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.models import (
    AIPrediction,
    AnalysisRun,
    ClinicalReport,
    Examination,
    Patient,
    TriageRecord,
    User,
)

router = APIRouter(prefix="/analytics", tags=["Analytics & Reporting"])


@router.get("/dashboard")
def get_dashboard_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    total_patients = db.query(Patient).count()
    total_examinations = db.query(Examination).count()
    total_analyzed = db.query(AnalysisRun).count()
    pending_reports = (
        db.query(ClinicalReport)
        .filter(ClinicalReport.status.in_(["draft", "preliminary_ai_draft"]))
        .count()
    )
    approved_reports = db.query(ClinicalReport).filter(ClinicalReport.status == "approved").count()

    triage_counts = {
        "Routine": db.query(TriageRecord).filter(TriageRecord.final_category == "Routine").count(),
        "Priority": db.query(TriageRecord).filter(TriageRecord.final_category == "Priority").count(),
        "Urgent": db.query(TriageRecord).filter(TriageRecord.final_category == "Urgent").count(),
    }

    # Top detected pathologies count
    pathology_distribution = (
        db.query(AIPrediction.pathology_name, func.count(AIPrediction.id))
        .filter(AIPrediction.is_detected == True)  # noqa: E712
        .group_by(AIPrediction.pathology_name)
        .order_by(func.count(AIPrediction.id).desc())
        .all()
    )

    # Average confidence scores across all runs
    avg_scores = (
        db.query(AIPrediction.pathology_name, func.avg(AIPrediction.confidence_score))
        .group_by(AIPrediction.pathology_name)
        .all()
    )

    # Recent analysis executions
    recent_runs = (
        db.query(AnalysisRun)
        .order_by(AnalysisRun.created_at.desc())
        .limit(6)
        .all()
    )
    recent_activity = [
        {
            "id": r.id,
            "examination_id": r.examination_id,
            "patient_name": r.examination.patient.full_name if (r.examination and r.examination.patient) else "Unknown",
            "patient_uid": r.examination.patient.patient_uid if (r.examination and r.examination.patient) else "Unknown",
            "model_name": r.model_name,
            "max_score": round(r.max_abnormality_score * 100, 1),
            "processing_time_ms": r.processing_time_ms,
            "created_at": r.created_at,
        }
        for r in recent_runs
    ]

    return {
        "summary_cards": {
            "total_patients": total_patients,
            "total_examinations": total_examinations,
            "total_analyzed": total_analyzed,
            "pending_reports": pending_reports,
            "approved_reports": approved_reports,
            "triage_urgent": triage_counts["Urgent"],
            "triage_priority": triage_counts["Priority"],
            "triage_routine": triage_counts["Routine"],
        },
        "triage_distribution": [
            {"name": "Routine", "count": triage_counts["Routine"], "color": "#10B981"},
            {"name": "Priority", "count": triage_counts["Priority"], "color": "#F59E0B"},
            {"name": "Urgent", "count": triage_counts["Urgent"], "color": "#EF4444"},
        ],
        "pathology_detections": [
            {"pathology": p[0], "detections": p[1]} for p in pathology_distribution
        ],
        "average_confidence_scores": [
            {"pathology": a[0], "avg_confidence": round(float(a[1]) * 100, 1)} for a in avg_scores
        ],
        "recent_activity": recent_activity,
        "system_status": {
            "ai_engine": "TorchXRayVision DenseNet-121 (Active)",
            "llm_engine": "Gemini 2.5 Flash / Structured Engine",
            "device": "CPU / Direct CNN Tensor Compute",
            "database": "Operational",
            "timestamp": datetime.now(timezone.utc),
        },
    }
