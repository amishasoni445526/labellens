from fastapi.testclient import TestClient


def test_register_login_me_logout_flow(client: TestClient) -> None:
    # Unauthenticated /me fails
    assert client.get("/api/auth/me").status_code == 401

    # Register with username + health profile sets httpOnly cookie
    reg = client.post(
        "/api/auth/register",
        json={
            "email": "Student@Example.com",
            "username": "Ananya_Fit",
            "password": "strongpassword123",
            "gender": "female",
            "weight_kg": 62.0,
            "height_cm": 165.0,
            "fitness_goal": "muscle_gain_gym",
            "medical_conditions": ["PCOD / PCOS"],
        },
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["email"] == "student@example.com"
    assert data["username"] == "ananya_fit"
    assert data["bmi"] == 22.8
    assert data["medical_conditions"] == ["PCOD / PCOS"]
    assert "access_token" in client.cookies

    # /me returns authenticated user + health profile
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["username"] == "ananya_fit"

    # Update profile
    prof = client.patch(
        "/api/auth/profile",
        json={"fitness_goal": "fat_loss", "weight_kg": 60.0},
    )
    assert prof.status_code == 200
    assert prof.json()["fitness_goal"] == "fat_loss"
    assert prof.json()["weight_kg"] == 60.0

    # Logout clears cookie
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Bad password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"identifier": "ananya_fit", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # Login by username works
    user_login = client.post(
        "/api/auth/login",
        json={"identifier": "ananya_fit", "password": "strongpassword123"},
    )
    assert user_login.status_code == 200
    assert client.get("/api/auth/me").status_code == 200

    # Login by email also works
    client.post("/api/auth/logout")
    email_login = client.post(
        "/api/auth/login",
        json={"identifier": "student@example.com", "password": "strongpassword123"},
    )
    assert email_login.status_code == 200
