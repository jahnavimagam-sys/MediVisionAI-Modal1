def test_triage_evaluation_and_review(client, radiologist_token):
    headers = {"Authorization": f"Bearer {radiologist_token}"}

    # List triage records
    triage_res = client.get("/api/triage", headers=headers)
    assert triage_res.status_code == 200
    records = triage_res.json()
    assert len(records) > 0

    record = records[0]
    record_id = record["id"]
    assert record["final_category"] in ("Routine", "Priority", "Urgent")
    assert len(record["reasons_json"]) > 0

    # Clinician Override
    override_res = client.post(
        f"/api/triage/{record_id}/review",
        json={
            "action": "override",
            "final_category": "Priority",
            "override_reason": "Clinical vitals warrant priority expedited radiologist review.",
        },
        headers=headers,
    )
    assert override_res.status_code == 200
    updated = override_res.json()
    assert updated["human_review_status"] == "overridden"
    assert updated["final_category"] == "Priority"
