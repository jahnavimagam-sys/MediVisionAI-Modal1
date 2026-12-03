import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
from PIL import Image

from ml_models.preprocessing.xray_preprocessor import (
    compute_image_quality_metrics,
    preprocess_chest_xray,
)

logger = logging.getLogger(__name__)

# Metadata for thoracic pathologies genuinely predicted by TorchXRayVision densenet121-res224-all
SUPPORTED_PATHOLOGY_METADATA: Dict[str, Dict[str, Any]] = {
    "Atelectasis": {
        "txrv_label": "Atelectasis",
        "threshold": 0.50,
        "anatomical_region": "Pulmonary Parenchyma / Lung Bases",
        "significance": "Partial collapse or incomplete expansion of lung alveoli; correlate with volume loss or bronchial obstruction.",
    },
    "Cardiomegaly": {
        "txrv_label": "Cardiomegaly",
        "threshold": 0.50,
        "anatomical_region": "Cardiac Silhouette / Mediastinum",
        "significance": "Enlarged cardiothoracic ratio (>0.50 on PA view); evaluate for ventricular hypertrophy, chamber dilation, or pericardial effusion.",
    },
    "Consolidation": {
        "txrv_label": "Consolidation",
        "threshold": 0.50,
        "anatomical_region": "Alveolar Airspaces",
        "significance": "Replacement of alveolar air by fluid, pus, or cells; commonly associated with pneumonia, edema, or hemorrhage.",
    },
    "Edema": {
        "txrv_label": "Edema",
        "threshold": 0.50,
        "anatomical_region": "Perihilar & Interstitial Lung Fields",
        "significance": "Pulmonary vascular congestion or interstitial/alveolar fluid accumulation; correlate with cardiac function and volume status.",
    },
    "Pleural Effusion": {
        "txrv_label": "Effusion",
        "threshold": 0.50,
        "anatomical_region": "Costophrenic Angles & Pleural Space",
        "significance": "Fluid collection in the pleural cavity blunting costophrenic angles; correlate with clinical status and upright/decubitus views.",
    },
    "Pneumonia": {
        "txrv_label": "Pneumonia",
        "threshold": 0.50,
        "anatomical_region": "Lobar / Segmental Lung Fields",
        "significance": "Infectious inflammatory airspace pattern; requires correlation with fever, WBC count, sputum, and clinical exam.",
    },
    "Pneumothorax": {
        "txrv_label": "Pneumothorax",
        "threshold": 0.50,
        "anatomical_region": "Apical / Lateral Pleural Margin",
        "significance": "Air within the pleural space with potential lung collapse; urgent correlation with respiratory status and tracheal shift is advised.",
    },
    "Lung Opacity": {
        "txrv_label": "Lung Opacity",
        "threshold": 0.50,
        "anatomical_region": "Bilateral Lung Fields",
        "significance": "Non-specific increased attenuation in lung parenchyma; differential includes infection, edema, atelectasis, or mass.",
    },
}


def _severity_from_confidence(score: float, is_detected: bool) -> str:
    if not is_detected:
        return "Low / Below Threshold"
    if score >= 0.80:
        return "High Confidence Indicator"
    if score >= 0.65:
        return "Moderate Confidence Indicator"
    return "Borderline / Mild Indicator"


class ChestXRayModelEngine:
    """
    Production chest X-ray inference engine using TorchXRayVision DenseNet121
    with real Grad-CAM gradient-based visual attention mapping.
    """

    def __init__(self, weights_name: str = "densenet121-res224-all", device: str = "cpu"):
        self.weights_name = weights_name
        self.device_name = device
        self.model = None
        self.torch = None
        self.cv2 = None
        self.model_loaded = False
        self.load_error: Optional[str] = None
        self.pathologies: List[str] = []

    def load_model(self) -> bool:
        if self.model_loaded and self.model is not None:
            return True
        try:
            import torch
            import torchxrayvision as xrv
            import cv2

            self.torch = torch
            self.cv2 = cv2
            device = torch.device(
                self.device_name
                if (self.device_name == "cuda" and torch.cuda.is_available())
                else "cpu"
            )
            self.device_name = str(device)
            model = xrv.models.DenseNet(weights=self.weights_name)
            model = model.to(device)
            model.eval()
            self.model = model
            self.pathologies = list(model.pathologies)
            self.model_loaded = True
            self.load_error = None
            logger.info("Loaded TorchXRayVision model %s on %s", self.weights_name, self.device_name)
            return True
        except Exception as exc:
            self.model_loaded = False
            self.load_error = str(exc)
            logger.warning("Failed to load TorchXRayVision model: %s", exc)
            return False

    def get_status(self) -> Dict[str, Any]:
        return {
            "model_name": self.weights_name,
            "architecture": "DenseNet-121 (TorchXRayVision)",
            "training_dataset": "Multi-center NIH ChestX-ray14, CheXpert, MIMIC-CXR, PadChest",
            "model_loaded": self.model_loaded,
            "device": self.device_name,
            "supported_labels": list(SUPPORTED_PATHOLOGY_METADATA.keys()),
            "load_error": self.load_error,
        }

    def _generate_gradcam(
        self,
        input_tensor: Any,
        target_index: int,
        original_image_path: str | Path,
        output_path: str | Path,
    ) -> Optional[str]:
        """Compute genuine Grad-CAM heatmap from the final convolutional block of DenseNet121."""
        if not self.model_loaded or self.model is None or self.torch is None:
            return None

        activations = []
        gradients = []

        def forward_hook(_module, _inp, output):
            activations.append(output)
            output.register_hook(lambda grad: gradients.append(grad))

        target_layer = getattr(self.model.features, "denseblock4", self.model.features)
        fh = target_layer.register_forward_hook(forward_hook)

        try:
            self.model.zero_grad()
            tensor_req = input_tensor.clone().detach().requires_grad_(True)
            outputs = self.model(tensor_req)
            target_score = outputs[0, target_index]
            target_score.backward()

            if not activations or not gradients:
                return None

            act = activations[0].detach()[0]  # (C, H, W)
            grad = gradients[0].detach()[0]  # (C, H, W)
            weights = self.torch.mean(grad, dim=(1, 2))  # (C,)

            cam = self.torch.zeros(act.shape[1:], dtype=act.dtype, device=act.device)
            for idx, w in enumerate(weights):
                cam += w * act[idx]

            cam = self.torch.relu(cam).cpu().numpy()
            cam_max = float(np.max(cam))
            if cam_max > 1e-8:
                cam = cam / cam_max
            else:
                cam = np.zeros_like(cam)

            with Image.open(original_image_path) as orig:
                orig_rgb = np.asarray(orig.convert("RGB"), dtype=np.uint8)
                h, w = orig_rgb.shape[:2]

            cam_resized = self.cv2.resize(cam, (w, h))
            heatmap_uint8 = np.uint8(255 * cam_resized)
            heatmap_bgr = self.cv2.applyColorMap(heatmap_uint8, self.cv2.COLORMAP_JET)
            heatmap_rgb = self.cv2.cvtColor(heatmap_bgr, self.cv2.COLOR_BGR2RGB)

            overlay = np.uint8(0.62 * orig_rgb + 0.38 * heatmap_rgb)
            out_path = Path(output_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            Image.fromarray(overlay).save(out_path, format="PNG")
            return str(out_path)
        except Exception as exc:
            logger.warning("Grad-CAM generation failed: %s", exc)
            return None
        finally:
            fh.remove()

    def predict(
        self,
        image_path: str | Path,
        gradcam_output_path: Optional[str | Path] = None,
    ) -> Dict[str, Any]:
        """Run genuine CNN inference and Grad-CAM explainability on a chest X-ray."""
        start_ms = time.perf_counter()
        quality_metrics = compute_image_quality_metrics(image_path)

        if not self.load_model():
            raise RuntimeError(
                f"Pretrained chest X-ray model '{self.weights_name}' is unavailable: {self.load_error}. "
                "Please verify PyTorch and TorchXRayVision weights installation."
            )

        tensor_np, _ = preprocess_chest_xray(image_path, target_size=(224, 224))
        input_tensor = self.torch.from_numpy(tensor_np).to(self.device_name)

        with self.torch.no_grad():
            raw_preds = self.model(input_tensor)[0].detach().cpu().numpy()

        label_to_idx = {name: i for i, name in enumerate(self.pathologies)}
        predictions: List[Dict[str, Any]] = []
        top_pathology = None
        top_score = -1.0
        top_txrv_idx = 0

        for display_name, meta in SUPPORTED_PATHOLOGY_METADATA.items():
            txrv_label = meta["txrv_label"]
            if txrv_label not in label_to_idx:
                continue
            idx = label_to_idx[txrv_label]
            score = float(np.clip(raw_preds[idx], 0.0, 1.0))
            threshold = float(meta["threshold"])
            is_detected = score >= threshold

            predictions.append(
                {
                    "pathology_name": display_name,
                    "confidence_score": round(score, 4),
                    "is_detected": is_detected,
                    "severity_indicator": _severity_from_confidence(score, is_detected),
                    "anatomical_region": meta["anatomical_region"],
                    "clinical_significance": meta["significance"],
                    "threshold_used": threshold,
                }
            )
            if score > top_score:
                top_score = score
                top_pathology = display_name
                top_txrv_idx = idx

        predictions.sort(key=lambda item: item["confidence_score"], reverse=True)

        gradcam_saved_path = None
        if gradcam_output_path and predictions:
            gradcam_saved_path = self._generate_gradcam(
                input_tensor=input_tensor,
                target_index=top_txrv_idx,
                original_image_path=image_path,
                output_path=gradcam_output_path,
            )

        elapsed_ms = int((time.perf_counter() - start_ms) * 1000)
        detected = [p for p in predictions if p["is_detected"]]
        if detected:
            detected_names = ", ".join(
                f"{p['pathology_name']} ({p['confidence_score']*100:.1f}%)" for p in detected[:4]
            )
            overall_summary = (
                f"Model identified {len(detected)} thoracic finding(s) above threshold: {detected_names}. "
                "All findings are preliminary decision-support outputs requiring radiologist review."
            )
        else:
            overall_summary = (
                f"No monitored thoracic pathologies exceeded the 50% classification threshold "
                f"(highest score: {top_pathology} at {max(top_score, 0.0)*100:.1f}%). "
                "Clinical correlation and radiologist verification remain mandatory."
            )

        return {
            "model_name": self.weights_name,
            "model_architecture": "DenseNet-121",
            "training_dataset": "TorchXRayVision Multi-Dataset (NIH, CheXpert, MIMIC-CXR, PadChest)",
            "model_version": "1.5.7",
            "inference_mode": "pretrained_cnn",
            "processing_time_ms": elapsed_ms,
            "max_abnormality_score": round(max(top_score, 0.0), 4),
            "overall_summary": overall_summary,
            "image_quality_metrics": quality_metrics,
            "predictions": predictions,
            "gradcam_path": gradcam_saved_path,
            "gradcam_target_pathology": top_pathology,
            "gradcam_note": (
                "Grad-CAM visualizes relative gradient sensitivity for the highest-scoring CNN output "
                f"({top_pathology}). It is an AI explainability aid and NOT a clinically validated lesion localization."
            ),
            "disclaimer_text": (
                "PRELIMINARY AI DECISION SUPPORT ONLY: Generated by TorchXRayVision DenseNet-121. "
                "Predictions are NOT confirmed medical diagnoses and must be verified by a qualified radiologist or physician."
            ),
        }


_engine_instance: Optional[ChestXRayModelEngine] = None


def get_chest_xray_engine(
    weights_name: str = "densenet121-res224-all", device: str = "cpu"
) -> ChestXRayModelEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = ChestXRayModelEngine(weights_name=weights_name, device=device)
    return _engine_instance
