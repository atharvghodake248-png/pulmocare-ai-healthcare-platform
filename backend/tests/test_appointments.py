"""Tests for appointment booking, overlap prevention, and post-completion reviews."""

from datetime import datetime, timedelta, timezone
from tests.conftest import create_user_and_token


def test_overlapping_confirmed_appointments_blocked(client, db_session):
    pat1 = create_user_and_token(client, db_session, email="p1@example.com", role="patient")
    pat2 = create_user_and_token(client, db_session, email="p2@example.com", role="patient")
    doc = create_user_and_token(client, db_session, email="d1@example.com", role="doctor")

    slot = (datetime.now(timezone.utc) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0).isoformat()

    # Patient 1 requests appointment
    r1 = client.post(
        "/api/patient/appointments",
        headers=pat1["headers"],
        json={"doctor_id": doc["profile_id"], "scheduled_start": slot, "duration_minutes": 30, "consultation_type": "online"},
    )
    assert r1.status_code == 201
    apt1_id = r1.json()["id"]

    # Doctor confirms appointment 1
    rc = client.post(
        f"/api/doctor/appointments/{apt1_id}/action",
        headers=doc["headers"],
        json={"action": "confirm"},
    )
    assert rc.status_code == 200

    # Patient 2 tries to book overlapping slot -> 409 Conflict
    r2 = client.post(
        "/api/patient/appointments",
        headers=pat2["headers"],
        json={"doctor_id": doc["profile_id"], "scheduled_start": slot, "duration_minutes": 30, "consultation_type": "online"},
    )
    assert r2.status_code == 409


def test_review_only_allowed_after_completed_appointment(client, db_session):
    pat = create_user_and_token(client, db_session, email="pr@example.com", role="patient")
    doc = create_user_and_token(client, db_session, email="dr@example.com", role="doctor")
    slot = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()

    r_book = client.post(
        "/api/patient/appointments",
        headers=pat["headers"],
        json={"doctor_id": doc["profile_id"], "scheduled_start": slot, "duration_minutes": 30, "consultation_type": "online"},
    )
    apt_id = r_book.json()["id"]

    # Cannot review while requested
    r_fail = client.post(
        "/api/patient/reviews",
        headers=pat["headers"],
        json={"appointment_id": apt_id, "rating": 5, "review_text": "Too early"},
    )
    assert r_fail.status_code == 400

    # Complete appointment, then review succeeds
    client.post(f"/api/doctor/appointments/{apt_id}/action", headers=doc["headers"], json={"action": "complete"})
    r_ok = client.post(
        "/api/patient/reviews",
        headers=pat["headers"],
        json={"appointment_id": apt_id, "rating": 5, "review_text": "Great care"},
    )
    assert r_ok.status_code == 201
