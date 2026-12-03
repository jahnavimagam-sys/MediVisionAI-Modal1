def test_health_check(client):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "MedVision" in data["service"]


def test_user_login_success(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "radiologist@medvision.ai", "password": "Radio@12345"},
    )
    assert res.status_code == 200
    body = res.json()
    assert "access_token" in body
    assert body["user"]["email"] == "radiologist@medvision.ai"
    assert body["user"]["role_name"] == "radiologist"


def test_user_login_invalid_password(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "radiologist@medvision.ai", "password": "WrongPassword"},
    )
    assert res.status_code == 401


def test_user_register_and_me(client):
    register_payload = {
        "email": "test_fellow@hospital.org",
        "full_name": "Dr. Clara Oswald",
        "password": "SecurePassword123!",
        "role_name": "healthcare_professional",
        "department": "Pulmonology",
        "license_number": "PULM-7712",
    }
    res = client.post("/api/auth/register", json=register_payload)
    assert res.status_code == 201
    token = res.json()["access_token"]

    me_res = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "test_fellow@hospital.org"
    assert me_res.json()["department"] == "Pulmonology"
