import sys
from pathlib import Path
from typing import Any, Dict, List

# Ensure repository root (containing ml_models/) is importable
REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.core.config import settings
from ml_models.inference.chest_xray_model import get_chest_xray_engine


def run_xray_inference(image_path: str, gradcam_output_path: str) -> Dict[str, Any]:
    engine = get_chest_xray_engine(
        weights_name=settings.AI_MODEL_WEIGHTS,
        device=settings.DEVICE,
    )
    return engine.predict(
        image_path=image_path,
        gradcam_output_path=gradcam_output_path,
    )


def get_model_diagnostics() -> Dict[str, Any]:
    engine = get_chest_xray_engine(
        weights_name=settings.AI_MODEL_WEIGHTS,
        device=settings.DEVICE,
    )
    return engine.get_status()


def build_differential_diagnoses(
    predictions: List[Dict[str, Any]], clinical_notes: str = "", chief_complaint: str = ""
) -> List[Dict[str, Any]]:
    """
    Derive structured differential diagnosis considerations strictly from
    above-threshold model predictions and supplied clinical context.
    """
    detected = [p for p in predictions if p["is_detected"]]
    if not detected:
        return [
            {
                "condition": "No High-Confidence Thoracic Abnormality Detected by CNN",
                "supporting_findings": ["All monitored labels scored below 50% threshold"],
                "clinical_rationale": (
                    "Normal or subtle radiographic presentation cannot be excluded solely by CNN thresholding; "
                    "correlate with clinical symptoms and radiologist reading."
                ),
                "confidence_band": "Low Abnormality Signal",
            }
        ]

    differentials: List[Dict[str, Any]] = []
    notes_lower = f"{clinical_notes} {chief_complaint}".lower()
    for finding in detected[:4]:
        name = finding["pathology_name"]
        score = finding["confidence_score"]
        rationale = finding["clinical_significance"]
        if any(k in notes_lower for k in ["fever", "cough", "sputum"]) and name in (
            "Pneumonia",
            "Consolidation",
            "Lung Opacity",
        ):
            rationale += " Clinical history mentions infectious/respiratory symptoms aligning with airspace opacity."
        elif any(k in notes_lower for k in ["edema", "heart", "dyspnea", "swelling"]) and name in (
            "Cardiomegaly",
            "Edema",
            "Pleural Effusion",
        ):
            rationale += " Clinical context notes cardiopulmonary symptoms relevant to fluid/silhouette findings."

        differentials.append(
            {
                "condition": f"Suspected {name} (Preliminary AI Signal)",
                "supporting_findings": [
                    f"{name}: {score * 100:.1f}% model score ({finding['severity_indicator']})"
                ],
                "clinical_rationale": rationale,
                "confidence_band": finding["severity_indicator"],
            }
        )
    return differentials


def build_clinical_context_analysis(
    patient_age: int | None,
    patient_gender: str,
    medical_history: str,
    chief_complaint: str,
    vitals: Dict[str, Any],
    predictions: List[Dict[str, Any]],
) -> Dict[str, Any]:
    detected = [p for p in predictions if p["is_detected"]]
    high_risk_patterns = []
    if any(p["pathology_name"] == "Pneumothorax" and p["is_detected"] for p in predictions):
        high_risk_patterns.append("Possible pleural air pattern (Pneumothorax signal above threshold)")
    if any(p["pathology_name"] in ("Pneumonia", "Consolidation") and p["is_detected"] for p in predictions):
        high_risk_patterns.append("Airspace consolidation / infectious pattern")
    if any(p["pathology_name"] in ("Cardiomegaly", "Edema", "Pleural Effusion") and p["is_detected"] for p in predictions):
        high_risk_patterns.append("Cardiopulmonary congestion / pleural fluid pattern")

    return {
        "patient_demographics_summary": f"Age: {patient_age if patient_age is not None else 'Unknown'}, Sex: {patient_gender}",
        "recorded_history": medical_history or "No prior medical history recorded",
        "presenting_complaint": chief_complaint or "Not specified",
        "vitals_recorded": vitals or {},
        "detected_finding_count": len(detected),
        "diagnostic_patterns": high_risk_patterns or ["No dominant multi-label pathology cluster above threshold"],
        "governance_notice": "Context synthesis combines patient-supplied metadata with CNN predictions for clinician decision support only.",
    }
