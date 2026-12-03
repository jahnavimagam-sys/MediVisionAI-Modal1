import asyncio
import os
import sys
from pathlib import Path
import httpx

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import app.models.models
from app.core.database import Base, SessionLocal, engine
from app.database.seed import seed_database
from app.main import app


async def run_all_tests():
    print("=" * 70)
    print("   MEDVISION AI — AUTOMATED END-TO-END VERIFICATION TEST SUITE   ")
    print("=" * 70)

    # 1. Initialize & Seed Database
    print("\n[TEST 1] Initializing relational database and seeding demonstration data...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_database(db)
    db.close()
    print("  --> Database schema created and demo cohort seeded successfully.")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 2. Health Check
        print("\n[TEST 2] Testing System Health Endpoint (/health)...")
        res = await client.get("/health")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        data = res.json()
        assert data["status"] == "healthy"
        print(f"  --> Status: {data['status']}, Service: {data['service']}, Model: {data['model']}")

        # 3. Authentication & JWT Validation
        print("\n[TEST 3] Testing Authentication & RBAC (/api/auth)...")
        # 3a. Successful Login
        login_res = await client.post(
            "/api/auth/login",
            json={"email": "radiologist@medvision.ai", "password": "Radio@12345"},
        )
        assert login_res.status_code == 200, f"Login failed: {login_res.text}"
        login_data = login_res.json()
        token = login_data["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print(f"  --> Logged in as: {login_data['user']['full_name']} ({login_data['user']['role_name']})")

        # 3b. Invalid Password Rejection
        bad_login = await client.post(
            "/api/auth/login",
            json={"email": "radiologist@medvision.ai", "password": "WrongPassword!"},
        )
        assert bad_login.status_code == 401, "Expected 401 for incorrect password"
        print("  --> Invalid credentials properly rejected with HTTP 401.")

        # 3c. User Registration
        import uuid
        unique_email = f"dr.hayes.{uuid.uuid4().hex[:6]}@hospital.org"
        reg_payload = {
            "email": unique_email,
            "full_name": "Dr. Jordan Hayes, MD",
            "password": "SecurePassword123!",
            "role_name": "radiologist",
            "department": "Thoracic Imaging",
            "license_number": "RAD-10928",
        }
        reg_res = await client.post("/api/auth/register", json=reg_payload)
        assert reg_res.status_code == 201, f"Registration failed: {reg_res.text}"
        reg_token = reg_res.json()["access_token"]
        me_res = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {reg_token}"})
        assert me_res.status_code == 200
        print(f"  --> Successfully registered & authenticated new clinician: {me_res.json()['email']}")

        # 4. Patient CRUD Operations
        print("\n[TEST 4] Testing Patient Management CRUD (/api/patients)...")
        new_patient = {
            "full_name": "E2E Test Patient Gamma",
            "age": 64,
            "gender": "Male",
            "date_of_birth": "1962-03-21",
            "blood_group": "O+",
            "contact_phone": "+1-555-0199",
            "contact_email": "gamma.test@hospital.org",
            "medical_history": "Hypertension, chronic cough, 20 pack-year smoking history",
            "allergies": "Penicillin",
        }
        create_p_res = await client.post("/api/patients", json=new_patient, headers=headers)
        assert create_p_res.status_code == 201
        patient_data = create_p_res.json()
        patient_id = patient_data["id"]
        print(f"  --> Registered patient: {patient_data['full_name']} (UID: {patient_data['patient_uid']})")

        # Patient Details & Update
        update_res = await client.put(
            f"/api/patients/{patient_id}",
            json={"medical_history": "Hypertension, chronic cough, verified baseline"},
            headers=headers,
        )
        assert update_res.status_code == 200
        assert "verified baseline" in update_res.json()["medical_history"]
        print("  --> Patient record retrieved and updated successfully.")

        # 5. Image Preprocessing & Model Diagnostics
        print("\n[TEST 5] Testing Pretrained Model Diagnostics (/api/analysis/diagnostics)...")
        diag_res = await client.get("/api/analysis/diagnostics", headers=headers)
        assert diag_res.status_code == 200
        diag = diag_res.json()
        print(f"  --> Model: {diag['model_name']} | Architecture: {diag['architecture']}")
        print(f"  --> Monitored Labels: {', '.join(diag['supported_labels'])}")

        # 6. Real Chest X-Ray Upload & DenseNet-121 Inference
        print("\n[TEST 6] Testing Chest X-Ray Upload & DenseNet-121 Model Inference...")
        sample_path = REPO_ROOT / "samples" / "sample_chest_xray_cardiomegaly.png"
        assert sample_path.exists(), f"Sample radiograph missing at {sample_path}"

        with open(sample_path, "rb") as f:
            file_bytes = f.read()

        upload_res = await client.post(
            "/api/analysis/upload",
            data={
                "patient_id": str(patient_id),
                "view_position": "PA",
                "chief_complaint": "Progressive exertional dyspnea and orthopnea",
                "clinical_notes": "Evaluate cardiothoracic ratio and pulmonary vasculature",
            },
            files={"file": ("sample_cardiomegaly.png", file_bytes, "image/png")},
            headers=headers,
        )
        assert upload_res.status_code == 201, f"Upload failed: {upload_res.text}"
        exam_id = upload_res.json()["id"]
        print(f"  --> Radiograph ingested successfully. Examination ID: {exam_id}")

        # Run Inference
        print("  --> Running DenseNet-121 forward pass & Grad-CAM backpropagation...")
        pred_res = await client.post(f"/api/analysis/{exam_id}/predict", headers=headers)
        assert pred_res.status_code == 200, f"Inference failed: {pred_res.text}"
        exam_result = pred_res.json()
        analysis = exam_result["analysis_run"]
        assert analysis is not None
        preds = analysis["predictions"]
        assert len(preds) == 8
        print(f"  --> Inference completed in {analysis['processing_time_ms']} ms.")
        print(f"  --> Top Predicted Findings:")
        for p in preds[:4]:
            print(f"      - {p['pathology_name']}: {p['confidence_score']*100:.1f}% [{p['severity_indicator']}]")

        # Verify Grad-CAM overlay streaming
        gradcam_res = await client.get(analysis["gradcam_url"], headers=headers)
        assert gradcam_res.status_code == 200
        assert gradcam_res.headers["content-type"] == "image/png"
        print(f"  --> Grad-CAM explainability overlay verified ({len(gradcam_res.content)} bytes).")

        # 7. Automated Clinical Triage Evaluation & Override
        print("\n[TEST 7] Testing Automated Triage & Clinician Review (/api/triage)...")
        triage_record = exam_result["triage_record"]
        assert triage_record is not None
        print(f"  --> Algorithmic Triage Suggestion: {triage_record['suggested_category']} Review")
        print(f"  --> Rationale: {'; '.join(triage_record['reasons_json'])}")

        # Clinician Confirm/Override
        review_res = await client.post(
            f"/api/triage/{triage_record['id']}/review",
            json={
                "action": "override",
                "final_category": "Urgent",
                "override_reason": "Clinician elevated priority due to acute clinical presentation.",
            },
            headers=headers,
        )
        assert review_res.status_code == 200
        assert review_res.json()["final_category"] == "Urgent"
        print("  --> Clinician override to 'Urgent' verified and persisted.")

        # 8. Clinical Report Drafting, Review, and PDF Generation
        print("\n[TEST 8] Testing LLM Clinical Report Generation & PDF Export (/api/reports)...")
        draft_res = await client.post(
            "/api/reports/generate",
            json={
                "examination_id": exam_id,
                "clinician_notes": "Radiology fellow preliminary intake notes.",
            },
            headers=headers,
        )
        assert draft_res.status_code == 201, f"Report generation failed: {draft_res.text}"
        report = draft_res.json()
        report_id = report["id"]
        assert report["is_ai_draft"] is True
        print(f"  --> Report draft generated (UID: {report['report_uid']}). Provider: {report['llm_provider']}")

        # Radiologist Edit & Formal Sign-off
        approve_res = await client.post(
            f"/api/reports/{report_id}/approve",
            json={
                "action": "approve",
                "clinician_notes": "Formally reviewed and corroborated with patient presentation.",
            },
            headers=headers,
        )
        assert approve_res.status_code == 200
        approved_report = approve_res.json()
        assert approved_report["status"] == "approved"
        assert approved_report["is_ai_draft"] is False
        print(f"  --> Report approved by: {approved_report['reporting_radiologist']}")

        # Download and verify PDF binary
        pdf_res = await client.get(f"/api/reports/{report_id}/pdf", headers=headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content[:4] == b"%PDF"
        print(f"  --> Generated publication-quality PDF report ({len(pdf_res.content)} bytes).")

        # 9. Longitudinal Scan Comparison
        print("\n[TEST 9] Testing Longitudinal Scan Comparison (/api/comparison)...")
        # Ingest a second scan for the same patient
        sample_path_2 = REPO_ROOT / "samples" / "sample_chest_xray_consolidation.png"
        with open(sample_path_2, "rb") as f:
            file_bytes_2 = f.read()

        upload_res_2 = await client.post(
            "/api/analysis/upload",
            data={
                "patient_id": str(patient_id),
                "view_position": "PA",
                "chief_complaint": "Follow-up visit 2 weeks post treatment",
                "clinical_notes": "Compare against baseline radiograph",
            },
            files={"file": ("sample_followup.png", file_bytes_2, "image/png")},
            headers=headers,
        )
        exam_id_2 = upload_res_2.json()["id"]
        await client.post(f"/api/analysis/{exam_id_2}/predict", headers=headers)

        # Run comparison between baseline and follow-up
        comp_res = await client.post(
            "/api/comparison",
            json={
                "patient_id": patient_id,
                "previous_examination_id": exam_id,
                "current_examination_id": exam_id_2,
            },
            headers=headers,
        )
        assert comp_res.status_code == 200, f"Comparison failed: {comp_res.text}"
        comp_data = comp_res.json()
        print(f"  --> Comparison Deltas Computed ({len(comp_data['finding_deltas'])} pathologies tracked):")
        for delta in comp_data["finding_deltas"][:3]:
            print(f"      - {delta['pathology_name']}: {delta['previous_confidence']*100:.1f}% -> {delta['current_confidence']*100:.1f}% (Δ: {delta['delta']*100:+.1f}%) [{delta['trend_label']}]")

        # 10. Clinical Chatbot Assistant
        print("\n[TEST 10] Testing Context-Aware Clinical AI Chatbot (/api/chat)...")
        chat_res = await client.post(
            "/api/chat/message",
            json={
                "message": "Explain the significance of the highest predicted abnormality in this examination.",
                "examination_id": exam_id,
            },
            headers=headers,
        )
        assert chat_res.status_code == 200
        chat_reply = chat_res.json()
        assert len(chat_reply["content"]) > 20
        print(f"  --> Assistant Reply ({chat_reply['llm_provider']}):\n{chat_reply['content'][:150]}...")

        # 11. Dashboard Analytics & Audit Logs
        print("\n[TEST 11] Testing Dashboard Analytics & Audit Logging (/api/analytics, /api/admin)...")
        analytics_res = await client.get("/api/analytics/dashboard", headers=headers)
        assert analytics_res.status_code == 200
        cards = analytics_res.json()["summary_cards"]
        assert cards["total_analyzed"] >= 2
        print(f"  --> Dashboard Stats: Patients: {cards['total_patients']}, Analyzed: {cards['total_analyzed']}, Approved Reports: {cards['approved_reports']}")

        # Login as Administrator to query protected Admin Audit Logs
        admin_login = await client.post(
            "/api/auth/login",
            json={"email": "admin@medvision.ai", "password": "Admin@12345"},
        )
        assert admin_login.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

        audit_res = await client.get("/api/admin/audit-logs", headers=admin_headers)
        assert audit_res.status_code == 200
        logs = audit_res.json()
        assert len(logs) >= 5
        print(f"  --> Clinical audit log contains {len(logs)} securely recorded events.")

    print("\n" + "=" * 70)
    print("   ALL 11 END-TO-END VERIFICATION TESTS PASSED SUCCESSFULLY!    ")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
