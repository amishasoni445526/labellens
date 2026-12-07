from fastapi.testclient import TestClient


def test_register_login_me_logout_flow(client: TestClient) -> None:
    # Unauthenticated /me fails
    assert client.get("/api/auth/me").status_code == 401

    # Register sets httpOnly cookie
    reg = client.post(
        "/api/auth/register",
        json={"email": "Student@Example.com", "password": "strongpassword123"},
    )
    assert reg.status_code == 201
    assert reg.json()["email"] == "student@example.com"
    assert "access_token" in client.cookies

    # /me returns authenticated user
    me = client.get("/api/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "student@example.com"

    # Duplicate email returns 409
    dup = client.post(
        "/api/auth/register",
        json={"email": "student@example.com", "password": "strongpassword123"},
    )
    assert dup.status_code == 409

    # Logout clears cookie
    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Bad password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "student@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # Valid login restores session
    good_login = client.post(
        "/api/auth/login",
        json={"email": "student@example.com", "password": "strongpassword123"},
    )
    assert good_login.status_code == 200
    assert client.get("/api/auth/me").status_code == 200
