"""Pytest fixtures using an isolated SQLite database for fast, reproducible tests."""

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment before importing app
_TMP_DIR = tempfile.mkdtemp(prefix="pulmocare_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR) / 'test.db'}"
os.environ["STORAGE_ROOT"] = str(Path(_TMP_DIR) / "storage")
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-at-least-32-bytes"
os.environ["PAYMENT_WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ["XRAY_MODEL_PATH"] = ""
os.environ["GROQ_API_KEY"] = ""

from app.config import get_settings  # noqa: E402
get_settings.cache_clear()

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import DoctorProfile, PatientProfile, User  # noqa: E402
from app.security import hash_password  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    return TestClient(app)


def create_user_and_token(client: TestClient, db_session, *, email: str, role: str, verified_doc: bool = True) -> dict:
    user = User(
        email=email,
        password_hash=hash_password("TestPass@123"),
        role=role,
        full_name=f"{role.title()} User",
        is_active=True,
    )
    db_session.add(user)
    db_session.flush()

    profile_id = None
    if role == "patient":
        p = PatientProfile(user_id=user.id)
        db_session.add(p)
        db_session.flush()
        profile_id = p.id
    elif role == "doctor":
        d = DoctorProfile(
            user_id=user.id,
            qualifications="MBBS, MD",
            university="Test Medical University",
            graduation_year=2015,
            experience_years=8,
            specialization="Pulmonology",
            consultation_fee=500,
            verification_status="verified" if verified_doc else "pending",
        )
        db_session.add(d)
        db_session.flush()
        profile_id = d.id

    db_session.commit()

    resp = client.post("/api/auth/login", json={"email": email, "password": "TestPass@123"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"user_id": user.id, "profile_id": profile_id, "token": token, "headers": {"Authorization": f"Bearer {token}"}}
