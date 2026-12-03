from pathlib import Path
import pytest


def test_xray_upload_and_inference(client, radiologist_token):
    headers = {"Authorization": f"Bearer {radiologist_token}"}

    # Retrieve an existing synthetic patient from seed
    patients_res = client.get("/api/patients", headers=headers)
    assert patients_res.status_code == 200
    patients = patients_res.json()
    assert len(patients) > 0
    patient_id = patients[0]["id"]

    # Locate generated sample X-ray
    repo_root = Path(__file__).resolve().parent.parent.parent
    sample_img = repo_root / "samples" / "sample_chest_xray_normal.png"
    assert sample_img.exists(), "Sample chest X-ray image must exist"

    # Upload X-ray
    with open(sample_img, "rb") as f:
        upload_res = client.post(
            "/api/analysis/upload",
            data={
                "patient_id": patient_id,
                "view_position": "PA",
                "chief_complaint": "Persistent cough and dyspnea on exertion",
                "clinical_notes": "Radiograph screening for test verification",
            },
            files={"file": ("sample_normal.png", f, "image/png")},
            headers=headers,
        )

    assert upload_res.status_code == 201
    exam = upload_res.json()
    exam_id = exam["id"]
    assert exam["status"] == "image_uploaded"
    assert exam["medical_image"]["file_size_bytes"] > 0

    # Execute genuine DenseNet-121 prediction
    predict_res = client.post(
        f"/api/analysis/{exam_id}/predict",
        headers=headers,
    )
    assert predict_res.status_code == 200
    analyzed_exam = predict_res.json()
    assert analyzed_exam["status"] == "analyzed"
    assert analyzed_exam["analysis_run"] is not None

    run = analyzed_exam["analysis_run"]
    assert run["model_name"] == "densenet121-res224-all"
    assert len(run["predictions"]) == 8
    assert "Atelectasis" in [p["pathology_name"] for p in run["predictions"]]
    assert run["processing_time_ms"] >= 0

    # Verify Grad-CAM overlay exists
    assert run["gradcam_url"] is not None
    gradcam_res = client.get(run["gradcam_url"], headers=headers)
    assert gradcam_res.status_code == 200
    assert gradcam_res.headers["content-type"] == "image/png"


def test_model_diagnostics(client, radiologist_token):
    headers = {"Authorization": f"Bearer {radiologist_token}"}
    res = client.get("/api/analysis/diagnostics", headers=headers)
    assert res.status_code == 200
    diag = res.json()
    assert "densenet121" in diag["model_name"]
    assert "DenseNet-121" in diag["architecture"]
    assert len(diag["supported_labels"]) == 8
