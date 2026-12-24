"""Secure private file storage outside publicly served web directories."""

import hashlib
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from app.config import get_settings

ALLOWED_XRAY_EXTENSIONS = {".jpg", ".jpeg", ".png"}
ALLOWED_XRAY_MIME_TYPES = {"image/jpeg", "image/png", "image/jpg"}
MAX_XRAY_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


def ensure_storage_subdirs() -> Path:
    root = get_settings().storage_path
    for sub in ("xrays", "xray_reports", "prescriptions", "receipts"):
        (root / sub).mkdir(parents=True, exist_ok=True)
    return root


def validate_and_save_xray_image(upload: UploadFile, owner_user_id: int) -> Tuple[Path, str, int, str]:
    """Validates image extension, MIME, size, and readability via PIL, then saves privately."""
    ensure_storage_subdirs()
    original_name = Path(upload.filename or "xray.png").name
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_XRAY_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a JPG, JPEG, or PNG chest X-ray image.",
        )

    content_type = (upload.content_type or "").lower()
    if content_type and content_type not in ALLOWED_XRAY_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image MIME type. Only JPEG and PNG images are allowed.",
        )

    raw_bytes = upload.file.read(MAX_XRAY_SIZE_BYTES + 1)
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(raw_bytes) > MAX_XRAY_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds maximum allowed size of 15 MB.",
        )

    # Save to a private UUID path and verify image readability with PIL
    root = get_settings().storage_path
    user_dir = root / "xrays" / f"user_{owner_user_id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_path = user_dir / f"{uuid.uuid4().hex}{ext}"
    stored_path.write_bytes(raw_bytes)

    try:
        with Image.open(stored_path) as img:
            img.verify()
    except (UnidentifiedImageError, Exception):
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid or readable image.",
        )

    sha256_hash = hashlib.sha256(raw_bytes).hexdigest()
    mime = "image/png" if ext == ".png" else "image/jpeg"
    return stored_path, mime, len(raw_bytes), sha256_hash


def save_generated_document(subdir: str, filename: str, content: bytes) -> Path:
    ensure_storage_subdirs()
    root = get_settings().storage_path
    target_dir = root / subdir
    target_dir.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    target = target_dir / f"{uuid.uuid4().hex}_{safe_name}"
    target.write_bytes(content)
    return target
