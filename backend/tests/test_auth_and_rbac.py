"""Tests for authentication, patient-only registration, and strict RBAC."""

from tests.conftest import create_user_and_token


def test_public_registration_creates_patient_only(client):
    resp = client.post(
        "/api/auth/register",
        json={
            "email": "newpatient@example.com",
            "password": "StrongPassword123",
            "full_name": "Jane Doe",
            "role": "admin",  # extra field should be ignored; role must remain patient
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "patient"
    assert "access_token" in data


def test_rbac_blocks_cross_role_access(client, db_session):
    patient = create_user_and_token(client, db_session, email="pat@example.com", role="patient")
    doctor = create_user_and_token(client, db_session, email="doc@example.com", role="doctor")

    # Patient cannot access Admin or Doctor endpoints
    assert client.get("/api/admin/dashboard", headers=patient["headers"]).status_code == 403
    assert client.get("/api/doctor/dashboard", headers=patient["headers"]).status_code == 403

    # Doctor cannot access Admin or Patient-only endpoints
    assert client.get("/api/admin/dashboard", headers=doctor["headers"]).status_code == 403
    assert client.get("/api/patient/dashboard", headers=doctor["headers"]).status_code == 403


def test_logout_revokes_token(client, db_session):
    patient = create_user_and_token(client, db_session, email="pat2@example.com", role="patient")
    assert client.get("/api/auth/me", headers=patient["headers"]).status_code == 200
    assert client.post("/api/auth/logout", headers=patient["headers"]).status_code == 200
    assert client.get("/api/auth/me", headers=patient["headers"]).status_code == 401
