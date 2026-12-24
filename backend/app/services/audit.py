"""Audit logging utility for administrative and security-sensitive actions."""

from typing import Any, Optional

from fastapi import Request
from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit_log(
    db: Session,
    *,
    actor_user_id: Optional[int],
    action: str,
    target_table: str,
    target_id: Optional[Any] = None,
    details: Optional[dict] = None,
    request: Optional[Request] = None,
) -> AuditLog:
    ip_address = request.client.host if (request and request.client) else None
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        target_table=target_table,
        target_id=str(target_id) if target_id is not None else None,
        details_json=details,
        ip_address=ip_address,
    )
    db.add(entry)
    return entry
