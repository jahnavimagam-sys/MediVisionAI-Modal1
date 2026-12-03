from pathlib import Path


def test_clinical_report_lifecycle_and_pdf(client, radiologist_token):
    headers = {"Authorization": f"Bearer {radiologist_token}"}

    # 1. Retrieve analyzed examinations
    exams_res = client.get("/api/examinations?status=analyzed", headers=headers)
    assert exams_res.status_code == 200
    analyzed = exams_res.json()
    assert len(analyzed) > 0
    exam_id = analyzed[0]["id"]

    # 2. Generate structured clinical report draft
    gen_res = client.post(
        "/api/reports/generate",
        json={
            "examination_id": exam_id,
            "clinician_notes": "Automated draft generated for unit test.",
        },
        headers=headers,
    )
    assert gen_res.status_code == 201
    report = gen_res.json()
    report_id = report["id"]
    assert report["is_ai_draft"] is True
    assert report["status"] == "draft"
    assert "findings_section" in report
    assert "impression_section" in report

    # 3. Edit Draft Report
    update_res = client.put(
        f"/api/reports/{report_id}",
        json={
            "impression_section": "Verified by radiologist: Mild basilar changes, no acute consolidation.",
            "clinician_notes": "Updated during peer review.",
        },
        headers=headers,
    )
    assert update_res.status_code == 200
    assert "Verified by radiologist" in update_res.json()["impression_section"]

    # 4. Approve and Sign Off Report
    approve_res = client.post(
        f"/api/reports/{report_id}/approve",
        json={"action": "approve", "clinician_notes": "Official sign-off complete."},
        headers=headers,
    )
    assert approve_res.status_code == 200
    approved = approve_res.json()
    assert approved["status"] == "approved"
    assert approved["is_ai_draft"] is False
    assert "Dr. Marcus Sterling" in approved["reporting_radiologist"]

    # 5. Download and verify PDF binary
    pdf_res = client.get(f"/api/reports/{report_id}/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert len(pdf_res.content) > 1000
    assert pdf_res.content[:4] == b"%PDF"
