"""Tests for payment gateway verification and confirmed-only receipt generation."""

from datetime import datetime, timedelta, timezone
from tests.conftest import create_user_and_token


def test_payment_verification_and_receipt_rules(client, db_session):
    pat = create_user_and_token(client, db_session, email="pay_p@example.com", role="patient")
    doc = create_user_and_token(client, db_session, email="pay_d@example.com", role="doctor")
    slot = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()

    apt = client.post(
        "/api/patient/appointments",
        headers=pat["headers"],
        json={"doctor_id": doc["profile_id"], "scheduled_start": slot, "duration_minutes": 30, "consultation_type": "online"},
    ).json()

    init_res = client.post(
        "/api/payments/online/initiate",
        headers=pat["headers"],
        json={"appointment_id": apt["id"]},
    )
    assert init_res.status_code == 201
    pay = init_res.json()
    assert pay["status"] == "pending"

    # Receipt must be blocked while payment is pending
    assert client.get(f"/api/payments/{pay['payment_id']}/receipt", headers=pat["headers"]).status_code == 400

    # Invalid signature must be rejected
    bad_verify = client.post(
        "/api/payments/online/sandbox-verify",
        json={"gateway_reference": pay["gateway_reference"], "outcome": "succeeded", "signature": "invalid"},
    )
    assert bad_verify.status_code == 400

    # Valid signature confirms payment and unlocks receipt
    ok_verify = client.post(
        "/api/payments/online/sandbox-verify",
        json={
            "gateway_reference": pay["gateway_reference"],
            "outcome": "succeeded",
            "signature": pay["sandbox_verify_signature"],
        },
    )
    assert ok_verify.status_code == 200
    assert ok_verify.json()["status"] == "confirmed"

    rcpt = client.get(f"/api/payments/{pay['payment_id']}/receipt", headers=pat["headers"])
    assert rcpt.status_code == 200
    assert "STATUS: CONFIRMED" in rcpt.text
