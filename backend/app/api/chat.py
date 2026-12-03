import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.serializers import serialize_report
from app.models.models import (
    ChatConversation,
    ChatMessage,
    ClinicalReport,
    Examination,
    Patient,
    User,
)
from app.schemas import (
    ChatConversationOut,
    ChatMessageOut,
    ChatMessageRequest,
)
from app.services.llm_service import generate_clinical_chat_reply
from app.utils.audit import log_audit_event

router = APIRouter(prefix="/chat", tags=["Clinical AI Chat"])


@router.get("/history", response_model=List[ChatConversationOut])
def get_chat_history(
    patient_id: Optional[int] = Query(None),
    examination_id: Optional[int] = Query(None),
    limit: int = Query(20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ChatConversation).filter(ChatConversation.user_id == current_user.id)
    if patient_id:
        q = q.filter(ChatConversation.patient_id == patient_id)
    if examination_id:
        q = q.filter(ChatConversation.examination_id == examination_id)

    convs = q.order_by(ChatConversation.updated_at.desc()).limit(limit).all()
    results = []
    for c in convs:
        msgs = (
            db.query(ChatMessage)
            .filter(ChatMessage.conversation_id == c.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        results.append(
            ChatConversationOut(
                id=c.id,
                conversation_uid=c.conversation_uid,
                patient_id=c.patient_id,
                examination_id=c.examination_id,
                title=c.title,
                created_at=c.created_at,
                updated_at=c.updated_at,
                messages=[
                    ChatMessageOut(
                        id=m.id,
                        role=m.role,
                        content=m.content,
                        llm_provider=m.llm_provider,
                        context_snapshot_json=m.context_snapshot_json or {},
                        created_at=m.created_at,
                    )
                    for m in msgs
                ],
            )
        )
    return results


@router.post("/message", response_model=ChatMessageOut)
def send_message(
    req: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Retrieve or create conversation
    conv = None
    if req.conversation_uid:
        conv = (
            db.query(ChatConversation)
            .filter(
                ChatConversation.conversation_uid == req.conversation_uid,
                ChatConversation.user_id == current_user.id,
            )
            .first()
        )

    if not conv:
        conv_uid = f"MV-CHAT-{uuid.uuid4().hex[:8].upper()}"
        conv = ChatConversation(
            conversation_uid=conv_uid,
            user_id=current_user.id,
            patient_id=req.patient_id,
            examination_id=req.examination_id,
            title=(req.message[:45] + "...") if len(req.message) > 45 else req.message,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)

    # Build context snapshot strictly from database
    context_snapshot = {}
    patient = None
    if req.patient_id:
        patient = db.query(Patient).filter(Patient.id == req.patient_id).first()
    elif req.examination_id:
        ex = db.query(Examination).filter(Examination.id == req.examination_id).first()
        if ex:
            patient = ex.patient

    if patient:
        context_snapshot["patient"] = {
            "patient_uid": patient.patient_uid,
            "full_name": patient.full_name,
            "age": patient.age,
            "gender": patient.gender,
            "medical_history": patient.medical_history,
        }

    examination = None
    if req.examination_id:
        examination = db.query(Examination).filter(Examination.id == req.examination_id).first()

    if examination:
        context_snapshot["examination"] = {
            "examination_uid": examination.examination_uid,
            "exam_date": str(examination.exam_date),
            "view_position": examination.view_position,
            "chief_complaint": examination.chief_complaint,
            "clinical_notes": examination.clinical_notes,
        }
        if examination.predictions:
            context_snapshot["predictions"] = [
                {
                    "pathology_name": p.pathology_name,
                    "confidence_score": p.confidence_score,
                    "is_detected": p.is_detected,
                    "severity_indicator": p.severity_indicator,
                    "clinical_significance": p.clinical_significance,
                }
                for p in examination.predictions
            ]
        if examination.reports:
            latest_r = sorted(examination.reports, key=lambda r: r.created_at, reverse=True)[0]
            context_snapshot["latest_report"] = {
                "report_uid": latest_r.report_uid,
                "status": latest_r.status,
                "impression_section": latest_r.impression_section,
                "findings_section": latest_r.findings_section,
            }
        if examination.triage_record:
            context_snapshot["triage"] = {
                "suggested_category": examination.triage_record.suggested_category,
                "final_category": examination.triage_record.final_category,
                "human_review_status": examination.triage_record.human_review_status,
                "reasons": examination.triage_record.reasons_json or [],
            }

    import json
    clean_context = json.loads(json.dumps(context_snapshot, default=str))

    # Save User message
    user_msg = ChatMessage(
        conversation_id=conv.id,
        role="user",
        content=req.message.strip(),
        context_snapshot_json=clean_context,
        llm_provider="user_input",
    )
    db.add(user_msg)
    db.commit()

    # Retrieve recent message history
    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(10)
        .all()
    )
    history_tuples = [{"role": h.role, "content": h.content} for h in history]

    # Generate assistant reply
    reply_dict = generate_clinical_chat_reply(
        user_message=req.message.strip(),
        context_snapshot=context_snapshot,
        history_messages=history_tuples,
    )

    asst_msg = ChatMessage(
        conversation_id=conv.id,
        role="assistant",
        content=reply_dict["content"],
        context_snapshot_json=clean_context,
        llm_provider=reply_dict["llm_provider"],
    )
    db.add(asst_msg)
    db.commit()
    db.refresh(asst_msg)

    log_audit_event(
        db,
        action="chat_consultation",
        user=current_user,
        resource_type="ChatMessage",
        resource_id=str(asst_msg.id),
        details={"conversation_id": conv.id, "provider": reply_dict["llm_provider"]},
    )

    return ChatMessageOut(
        id=asst_msg.id,
        role=asst_msg.role,
        content=asst_msg.content,
        llm_provider=asst_msg.llm_provider,
        context_snapshot_json=asst_msg.context_snapshot_json or {},
        created_at=asst_msg.created_at,
    )
