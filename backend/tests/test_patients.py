def test_patient_crud(client, radiologist_token):
    headers = {"Authorization": f"Bearer {radiologist_token}"}

    # 1. Create Patient
    patient_payload = {
        "full_name": "Test Cohort Patient",
        "age": 58,
        "gender": "Female",
        "date_of_birth": "1968-08-14",
        "blood_group": "A+",
        "contact_phone": "+1-555-9988",
        "contact_email": "cohort.test@example.invalid",
        "medical_history": "Asthma, mild dyspnea",
        "allergies": "Aspirin",
    }
    create_res = client.post("/api/patients", json=patient_payload, headers=headers)
    assert create_res.status_code == 201
    patient = create_res.json()
    assert patient["full_name"] == "Test Cohort Patient"
    assert patient["patient_uid"].startswith("MV-PAT-")
    patient_id = patient["id"]

    # 2. Get Patient Details
    get_res = client.get(f"/api/patients/{patient_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["age"] == 58

    # 3. Update Patient
    update_res = client.put(
        f"/api/patients/{patient_id}",
        json={"medical_history": "Asthma, mild dyspnea, previous pneumonia"},
        headers=headers,
    )
    assert update_res.status_code == 200
    assert "previous pneumonia" in update_res.json()["medical_history"]

    # 4. Search Patients
    search_res = client.get("/api/patients?search=Cohort", headers=headers)
    assert search_res.status_code == 200
    assert any(p["id"] == patient_id for p in search_res.json())
