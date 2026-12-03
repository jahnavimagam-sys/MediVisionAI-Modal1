import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def generate_synthetic_chest_xray(
    output_path: str | Path,
    width: int = 512,
    height: int = 512,
    has_cardiomegaly: bool = False,
    has_effusion: bool = False,
    has_consolidation: bool = False,
) -> Path:
    """
    Generate an anatomically representative synthetic chest radiograph
    for safe demonstration, unit testing, and pipeline verification.
    """
    # Background soft tissue / body contour
    base = np.full((height, width), 25, dtype=np.float32)

    y, x = np.ogrid[:height, :width]
    cx, cy = width / 2.0, height / 2.0

    # Thorax boundary
    thorax_mask = ((x - cx) ** 2) / ((width * 0.44) ** 2) + (
        (y - cy * 1.05) ** 2
    ) / ((height * 0.46) ** 2) <= 1.0
    base[thorax_mask] = 60.0

    # Lung fields (air is radiolucent -> darker on X-ray)
    # Left hemithorax (anatomical right side of image)
    left_lung_cx, left_lung_cy = width * 0.31, height * 0.48
    left_lung = (
        ((x - left_lung_cx) ** 2) / ((width * 0.16) ** 2)
        + ((y - left_lung_cy) ** 2) / ((height * 0.32) ** 2)
    ) <= 1.0

    # Right hemithorax (anatomical left side of image)
    right_lung_cx, right_lung_cy = width * 0.69, height * 0.48
    right_lung = (
        ((x - right_lung_cx) ** 2) / ((width * 0.16) ** 2)
        + ((y - right_lung_cy) ** 2) / ((height * 0.32) ** 2)
    ) <= 1.0

    base[left_lung] = 20.0
    base[right_lung] = 20.0

    # Mediastinum and Spine (radiopaque -> brighter)
    spine = (np.abs(x - cx) <= (width * 0.045)) & (y > height * 0.1) & (y < height * 0.95)
    base[spine] += 90.0

    # Cardiac silhouette (heart shadow extends toward anatomical left / viewer's right)
    heart_scale = 1.35 if has_cardiomegaly else 1.0
    heart_cx = width * (0.50 + 0.08 * heart_scale)
    heart_cy = height * 0.58
    heart_rx = width * 0.13 * heart_scale
    heart_ry = height * 0.16 * heart_scale
    heart_mask = ((x - heart_cx) ** 2) / (heart_rx**2) + ((y - heart_cy) ** 2) / (heart_ry**2) <= 1.0
    base[heart_mask] += 110.0

    # Diaphragm domes
    diaphragm_left = (
        ((x - left_lung_cx) ** 2) / ((width * 0.18) ** 2)
        + ((y - height * 0.76) ** 2) / ((height * 0.10) ** 2)
    ) <= 1.0
    diaphragm_right = (
        ((x - right_lung_cx) ** 2) / ((width * 0.18) ** 2)
        + ((y - height * 0.76) ** 2) / ((height * 0.10) ** 2)
    ) <= 1.0
    base[diaphragm_left & (y > height * 0.74)] += 90.0
    base[diaphragm_right & (y > height * 0.74)] += 90.0

    # Optional Pleural Effusion (blunting of right costophrenic angle)
    if has_effusion:
        effusion_mask = (x > width * 0.68) & (y > height * 0.68) & right_lung
        base[effusion_mask] += 95.0

    # Optional Consolidation (patchy airspace opacity in right mid-zone)
    if has_consolidation:
        consol_mask = (
            ((x - width * 0.70) ** 2) / ((width * 0.09) ** 2)
            + ((y - height * 0.45) ** 2) / ((height * 0.08) ** 2)
        ) <= 1.0
        base[consol_mask] += 80.0

    # Add gentle anatomical noise
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 4.0, (height, width))
    combined = np.clip(base + noise, 0, 255).astype(np.uint8)

    img = Image.fromarray(combined)
    # Subtle blur to simulate soft radiographic scatter
    img = img.filter(ImageFilter.GaussianBlur(radius=1.8))

    draw = ImageDraw.Draw(img)
    # Rib contours (bilateral subtle radiopaque arcs)
    for r_y in range(int(height * 0.28), int(height * 0.72), int(height * 0.07)):
        draw.arc(
            [width * 0.12, r_y, width * 0.48, r_y + int(height * 0.12)],
            start=200,
            end=340,
            fill=115,
            width=3,
        )
        draw.arc(
            [width * 0.52, r_y, width * 0.88, r_y + int(height * 0.12)],
            start=200,
            end=340,
            fill=115,
            width=3,
        )

    # Clavicles
    draw.line(
        [(width * 0.18, height * 0.22), (width * 0.48, height * 0.25)],
        fill=140,
        width=5,
    )
    draw.line(
        [(width * 0.52, height * 0.25), (width * 0.82, height * 0.22)],
        fill=140,
        width=5,
    )

    out_file = Path(output_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_file, format="PNG")
    return out_file


if __name__ == "__main__":
    s_dir = Path(__file__).resolve().parent.parent.parent / "samples"
    generate_synthetic_chest_xray(s_dir / "sample_chest_xray_normal.png")
    generate_synthetic_chest_xray(
        s_dir / "sample_chest_xray_cardiomegaly.png", has_cardiomegaly=True
    )
    generate_synthetic_chest_xray(
        s_dir / "sample_chest_xray_consolidation.png",
        has_consolidation=True,
        has_effusion=True,
    )
    print("Generated synthetic chest X-rays in samples/ directory.")
