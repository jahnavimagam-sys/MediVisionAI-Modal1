import json
import logging
from typing import Any, Dict, List, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


def _get_genai_client():
    """
    Initialize Google GenAI SDK client for either Vertex AI (GCP) or Gemini Developer API.
    Returns (client, provider_label) or (None, 'structured_clinical_engine') if unconfigured.
    """
    try:
        from google import genai  # type: ignore

        if settings.USE_VERTEX_AI and settings.GCP_PROJECT_ID:
            client = genai.Client(
                vertexai=True,
                project=settings.GCP_PROJECT_ID,
                location=settings.GCP_LOCATION or "us-central1",
            )
            return client, "vertex_ai_gemini"
        if settings.GEMINI_API_KEY:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            return client, "gemini_api"
    except Exception as exc:
        logger.warning("Google GenAI client initialization failed: %s", exc)
    return None, "structured_clinical_engine"


def generate_structured_clinical_report(
    patient_info: Dict[str, Any],
    exam_info: Dict[str, Any],
    predictions: List[Dict[str, Any]],
    quality_metrics: Dict[str, Any],
    clinician_notes: str = "",
) -> Dict[str, Any]:
    """
    Generate a structured draft radiology report strictly grounded in supplied
    patient metadata and verified CNN model outputs. Never fabricates findings.
    """
    detected = [p for p in predictions if p["is_detected"]]
    below_threshold = [p for p in predictions if not p["is_detected"]]

    patient_info_section = (
        f"Patient ID: {patient_info.get('patient_uid')} | "
        f"Name: {patient_info.get('full_name')} | "
        f"Age/Sex: {patient_info.get('age', 'N/A')} / {patient_info.get('gender', 'Unspecified')} | "
        f"Blood Group: {patient_info.get('blood_group', 'Unknown')}"
    )
    examination_details_section = (
        f"Examination UID: {exam_info.get('examination_uid')} | "
        f"Exam Date: {exam_info.get('exam_date')} | "
        f"Visit Type: {exam_info.get('visit_type', 'Outpatient')} | "
        f"View: {exam_info.get('view_position', 'PA')} Chest Radiograph | "
        f"Image Quality: {quality_metrics.get('quality_status', 'Acceptable')} "
        f"({quality_metrics.get('original_width', '?')}x{quality_metrics.get('original_height', '?')} px)"
    )
    clinical_history_section = (
        f"Chief Complaint: {exam_info.get('chief_complaint') or 'Not specified'}. "
        f"Recorded History: {patient_info.get('medical_history') or 'No prior history recorded'}. "
        f"Clinical Notes: {exam_info.get('clinical_notes') or 'None provided'}."
    )

    confidence_summary = {
        p["pathology_name"]: {
            "confidence_percent": round(p["confidence_score"] * 100, 2),
            "detected": p["is_detected"],
            "severity_indicator": p["severity_indicator"],
        }
        for p in predictions
    }

    client, provider = _get_genai_client()
    findings_section = ""
    impression_section = ""
    recommendations_section = ""

    if client is not None:
        prompt = f"""
You are a medical radiology report drafting assistant.
STRICT GROUNDING RULES:
1. ONLY reference the patient metadata, clinical history, and CNN predictions provided below.
2. NEVER invent anatomical findings, measurements, lab values, or pathologies not present in the input.
3. Explicitly note that AI outputs are preliminary decision-support signals, NOT confirmed diagnoses.
4. Output valid JSON with exact keys: "findings_section", "impression_section", "recommendations_section".

PATIENT METADATA:
{json.dumps(patient_info, default=str)}

EXAMINATION METADATA:
{json.dumps(exam_info, default=str)}

IMAGE QUALITY:
{json.dumps(quality_metrics, default=str)}

CNN PREDICTIONS (TorchXRayVision DenseNet-121):
{json.dumps(predictions, default=str)}

CLINICIAN NOTES:
{clinician_notes or "None"}
"""
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            raw_text = (response.text or "").strip()
            if raw_text.startswith("```"):
                raw_text = raw_text.strip("`")
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:].strip()
            parsed = json.loads(raw_text)
            findings_section = str(parsed.get("findings_section", "")).strip()
            impression_section = str(parsed.get("impression_section", "")).strip()
            recommendations_section = str(parsed.get("recommendations_section", "")).strip()
        except Exception as exc:
            logger.warning("LLM report generation fallback triggered (%s): %s", provider, exc)
            provider = "structured_clinical_engine"

    if not findings_section or not impression_section:
        provider = "structured_clinical_engine"
        if detected:
            finding_lines = [
                f"- {p['pathology_name']} ({p['anatomical_region']}): Model confidence "
                f"{p['confidence_score'] * 100:.1f}% [{p['severity_indicator']}]. {p['clinical_significance']}"
                for p in detected
            ]
            findings_section = (
                "AI-Assisted Radiographic Pattern Analysis (DenseNet-121):\n"
                + "\n".join(finding_lines)
                + "\n\nSub-threshold Monitored Labels:\n"
                + ", ".join(
                    f"{p['pathology_name']} ({p['confidence_score'] * 100:.1f}%)"
                    for p in below_threshold
                )
            )
            top_names = ", ".join(
                f"{p['pathology_name']} ({p['confidence_score'] * 100:.1f}%)" for p in detected[:3]
            )
            impression_section = (
                f"PRELIMINARY AI DRAFT: Automated convolutional neural network screening flagged "
                f"above-threshold probability signals for {top_names}. "
                "These algorithmic signals do not establish a clinical diagnosis and require direct "
                "visual verification by a board-certified radiologist."
            )
            recommendations_section = (
                "1. Mandatory radiologist visual interpretation of the primary radiograph and Grad-CAM attention overlay.\n"
                "2. Correlate AI-flagged thoracic patterns with physical examination, vital signs, and laboratory data.\n"
                "3. Compare with prior chest radiographs if available before finalizing clinical management."
            )
        else:
            top_sub = predictions[0] if predictions else None
            top_note = (
                f"Highest sub-threshold score: {top_sub['pathology_name']} at {top_sub['confidence_score']*100:.1f}%."
                if top_sub
                else ""
            )
            findings_section = (
                "AI-Assisted Radiographic Pattern Analysis (DenseNet-121):\n"
                "No monitored thoracic pathologies exceeded the 50.0% classification threshold. "
                f"{top_note}\n\nMonitored Label Scores:\n"
                + ", ".join(
                    f"{p['pathology_name']} ({p['confidence_score'] * 100:.1f}%)"
                    for p in predictions
                )
            )
            impression_section = (
                "PRELIMINARY AI DRAFT: No monitored thoracic abnormality exceeded the CNN decision threshold. "
                "False negatives remain possible for subtle, early, or non-monitored findings; "
                "formal radiologist interpretation is required."
            )
            recommendations_section = (
                "1. Formal sign-off by a qualified radiologist or attending physician.\n"
                "2. Clinical correlation with patient symptoms; consider repeat or lateral/CT imaging if clinically indicated."
            )

    provenance_notes = (
        f"Provenance Breakdown — Patient Info: Supplied EHR record ({patient_info.get('patient_uid')}); "
        f"Imaging Scores: TorchXRayVision DenseNet-121 CNN; "
        f"Draft Text Engine: {provider}; "
        f"Human Sign-off: Pending Radiologist Approval."
    )
    disclaimer = (
        "AI-GENERATED DRAFT REQUIRING PROFESSIONAL VERIFICATION: This report is a preliminary clinical "
        "decision-support draft and must remain marked as DRAFT until reviewed and approved by a qualified "
        "radiologist or physician."
    )

    full_markdown = (
        f"# MedVision AI — Preliminary Radiology Report Draft\n\n"
        f"> **{disclaimer}**\n\n"
        f"## 1. Patient Information\n{patient_info_section}\n\n"
        f"## 2. Examination Details\n{examination_details_section}\n\n"
        f"## 3. Clinical History\n{clinical_history_section}\n\n"
        f"## 4. AI-Assisted Findings\n{findings_section}\n\n"
        f"## 5. Preliminary Impression\n{impression_section}\n\n"
        f"## 6. Recommendations for Professional Review\n{recommendations_section}\n\n"
        f"## 7. Provenance & Governance\n{provenance_notes}\n"
    )

    return {
        "llm_provider": provider,
        "patient_info_section": patient_info_section,
        "examination_details_section": examination_details_section,
        "clinical_history_section": clinical_history_section,
        "findings_section": findings_section,
        "impression_section": impression_section,
        "ai_prediction_summary": detected if detected else predictions[:3],
        "confidence_summary": confidence_summary,
        "recommendations_section": recommendations_section,
        "full_report_markdown": full_markdown,
        "provenance_notes": provenance_notes,
        "disclaimer": disclaimer,
    }


def generate_clinical_chat_reply(
    user_message: str,
    context_snapshot: Dict[str, Any],
    history_messages: List[Dict[str, str]],
) -> Dict[str, str]:
    """
    Generate a grounded clinical assistant reply using authorized examination/report context.
    Never independently diagnoses or prescribes treatment.
    """
    client, provider = _get_genai_client()

    if client is not None:
        system_instruction = (
            "You are MedVision AI Clinical Chat Assistant supporting authorized healthcare professionals. "
            "RULES: (1) Only reference the provided patient, examination, AI prediction, and report context. "
            "(2) Do NOT independently diagnose patients, prescribe medications, or give autonomous treatment orders. "
            "(3) Clearly explain model confidence scores, uncertainty, and medical terminology when asked. "
            "(4) Remind clinicians that all AI insights require qualified professional verification."
        )
        history_text = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in history_messages[-6:]
        )
        prompt = (
            f"{system_instruction}\n\n"
            f"AUTHORIZED CLINICAL CONTEXT:\n{json.dumps(context_snapshot, default=str)}\n\n"
            f"RECENT CONVERSATION:\n{history_text}\n\n"
            f"CLINICIAN QUESTION:\n{user_message}"
        )
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
            )
            reply = (response.text or "").strip()
            if reply:
                return {"content": reply, "llm_provider": provider}
        except Exception as exc:
            logger.warning("Chat LLM fallback triggered: %s", exc)

    # Deterministic grounded fallback when external Gemini/Vertex AI credentials are absent
    q = user_message.lower()
    preds = context_snapshot.get("predictions", [])
    detected = [p for p in preds if p.get("is_detected")]
    patient = context_snapshot.get("patient", {})
    exam = context_snapshot.get("examination", {})
    report = context_snapshot.get("latest_report", {})
    triage = context_snapshot.get("triage", {})

    lines = []
    if patient:
        lines.append(
            f"**Context Scope**: Patient `{patient.get('patient_uid', 'N/A')}` "
            f"({patient.get('full_name', 'Unknown')}), Exam `{exam.get('examination_uid', 'N/A')}`."
        )

    if any(word in q for word in ["summary", "summarize", "report", "impression"]):
        if report:
            lines.append(
                f"**Report Summary ({report.get('status', 'draft').upper()})**:\n"
                f"{report.get('impression_section', 'No impression recorded.')}"
            )
        elif detected:
            top = ", ".join(
                f"{p['pathology_name']} ({p['confidence_score']*100:.1f}%)" for p in detected
            )
            lines.append(f"**AI Signal Summary**: Above-threshold findings include {top}.")
        else:
            lines.append(
                "No clinical report has been generated for this examination yet, or no findings exceeded the 50% threshold."
            )
    elif any(word in q for word in ["triage", "urgent", "priority", "routine"]):
        if triage:
            lines.append(
                f"**Automated Triage Suggestion**: `{triage.get('suggested_category')}` "
                f"(Current status: `{triage.get('human_review_status')}`, final: `{triage.get('final_category')}`).\n"
                f"Reasons: {'; '.join(triage.get('reasons', [])) or 'Standard baseline review'}."
            )
        else:
            lines.append("No triage record is attached to this context yet.")
    elif any(word in q for word in ["explain", "confidence", "prediction", "finding", "what", "why", "mean"]):
        if preds:
            top_items = preds[:5]
            bullet_lines = [
                f"- **{p['pathology_name']}**: {p['confidence_score']*100:.1f}% "
                f"({'Detected >=50%' if p['is_detected'] else 'Below 50% threshold'}) — {p.get('clinical_significance', '')}"
                for p in top_items
            ]
            lines.append("**Model Prediction Breakdown (TorchXRayVision DenseNet-121)**:\n" + "\n".join(bullet_lines))
        else:
            lines.append(
                "In chest radiography AI, confidence scores represent uncalibrated model output probabilities (0–100%) "
                "from DenseNet-121 across multi-center thoracic labels. Scores >=50% are flagged as preliminary signals."
            )
    else:
        if preds:
            top_names = ", ".join(
                f"{p['pathology_name']} ({p['confidence_score']*100:.1f}%)" for p in preds[:3]
            )
            lines.append(
                f"Based on the available examination data, the top CNN predictions are: {top_names}. "
                f"Detected above-threshold count: {len(detected)}."
            )
        else:
            lines.append(
                "I can explain chest X-ray AI predictions, summarize examination reports, review triage rationale, "
                "or clarify thoracic radiology terminology. Select an examination for case-specific context."
            )

    lines.append(
        "\n*Clinical Governance Notice: MedVision AI Chat is a decision-support aid using supplied records only. "
        "It does not diagnose patients or prescribe treatment; verify all decisions with a qualified physician.*"
    )
    return {"content": "\n\n".join(lines), "llm_provider": "structured_clinical_engine"}
