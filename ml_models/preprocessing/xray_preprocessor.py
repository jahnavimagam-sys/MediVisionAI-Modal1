from pathlib import Path
from typing import Dict, Tuple
import numpy as np
from PIL import Image, ImageOps


def compute_image_quality_metrics(image_path: str | Path) -> Dict[str, float | int | str | bool]:
    """Compute basic radiographic image quality and preprocessing diagnostics."""
    with Image.open(image_path) as img:
        orig_w, orig_h = img.size
        gray = ImageOps.grayscale(img)
        arr = np.asarray(gray, dtype=np.float32)

    mean_intensity = float(np.mean(arr))
    std_intensity = float(np.std(arr))
    min_val = float(np.min(arr))
    max_val = float(np.max(arr))
    dynamic_range = max_val - min_val

    # Simple edge/sharpness proxy via finite differences
    dx = np.diff(arr, axis=1)
    dy = np.diff(arr, axis=0)
    sharpness = float(np.mean(np.abs(dx)) + np.mean(np.abs(dy)))

    adequate_resolution = orig_w >= 224 and orig_h >= 224
    adequate_contrast = std_intensity >= 18.0 and dynamic_range >= 80.0

    quality_status = "Acceptable"
    notes = []
    if not adequate_resolution:
        quality_status = "Suboptimal Resolution"
        notes.append(f"Image dimensions ({orig_w}x{orig_h}) are below recommended 224x224 minimum.")
    if not adequate_contrast:
        quality_status = "Low Contrast"
        notes.append("Low tonal dynamic range detected; interpret predictions cautiously.")
    if not notes:
        notes.append("Resolution and tonal distribution are suitable for 224x224 CNN normalization.")

    return {
        "original_width": orig_w,
        "original_height": orig_h,
        "mean_intensity": round(mean_intensity, 2),
        "std_intensity": round(std_intensity, 2),
        "dynamic_range": round(dynamic_range, 2),
        "sharpness_index": round(sharpness, 2),
        "adequate_resolution": adequate_resolution,
        "adequate_contrast": adequate_contrast,
        "quality_status": quality_status,
        "quality_notes": " ".join(notes),
    }


def preprocess_chest_xray(
    image_path: str | Path, target_size: Tuple[int, int] = (224, 224)
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Preprocess a chest X-ray image into TorchXRayVision's expected normalization range [-1024, 1024].

    Returns:
        tensor_array: float32 array of shape (1, 1, H, W)
        display_rgb: uint8 RGB array of shape (H, W, 3) for visualization/Grad-CAM blending
    """
    with Image.open(image_path) as img:
        rgb_img = img.convert("RGB")
        display_rgb = np.asarray(rgb_img, dtype=np.uint8)
        gray = ImageOps.grayscale(rgb_img)

    # Center-crop square and resize to target_size (standard CheXpert/TorchXRayVision protocol)
    w, h = gray.size
    min_dim = min(w, h)
    left = (w - min_dim) // 2
    top = (h - min_dim) // 2
    cropped = gray.crop((left, top, left + min_dim, top + min_dim))
    resized = cropped.resize(target_size, Image.Resampling.BILINEAR)

    img_np = np.asarray(resized, dtype=np.float32)
    # TorchXRayVision normalization: map [0, 255] -> [-1024, 1024]
    normalized = (2.0 * (img_np / 255.0) - 1.0) * 1024.0
    tensor_array = normalized[np.newaxis, np.newaxis, :, :].astype(np.float32)
    return tensor_array, display_rgb
