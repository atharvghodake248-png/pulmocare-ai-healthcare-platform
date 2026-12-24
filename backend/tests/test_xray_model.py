"""Tests for X-ray upload validation and graceful handling when model file is missing."""

import io
from PIL import Image
from tests.conftest import create_user_and_token


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(120, 120, 120)).save(buf, format="PNG")
    return buf.getvalue()


def test_xray_upload_returns_model_unavailable_without_fabricating_scores(client, db_session):
    pat = create_user_and_token(client, db_session, email="xray_p@example.com", role="patient")
    png_bytes = _make_png_bytes()

    resp = client.post(
        "/api/xray/analyze",
        headers=pat["headers"],
        files={"file": ("chest.png", png_bytes, "image/png")},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["analysis_status"] == "model_unavailable"
    assert data["predictions"] is None
    assert "ai trained model prediction" in data["limitations_notice"].lower()


def test_xray_rejects_invalid_file_type(client, db_session):
    pat = create_user_and_token(client, db_session, email="xray_p2@example.com", role="patient")
    resp = client.post(
        "/api/xray/analyze",
        headers=pat["headers"],
        files={"file": ("malware.exe", b"not an image", "application/octet-stream")},
    )
    assert resp.status_code == 400
