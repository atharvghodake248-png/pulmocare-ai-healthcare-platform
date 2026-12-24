"""Payments and confirmed-only Receipt routes."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Appointment, DoctorProfile, PatientProfile, Payment, Receipt, User
from app.schemas import OfflinePaymentRecord, OnlinePaymentInit, SandboxPaymentVerify
from app.security import get_current_user, require_roles
from app.services.audit import record_audit_log
from app.services.payment_gateway import (
    create_online_payment_intent,
    verify_sandbox_signature,
)
from app.services.pdf_docs import render_receipt_html
from app.services.storage import save_generated_document

router = APIRouter(prefix="/api/payments", tags=["Payments"])


def _issue_receipt_for_confirmed_payment(db: Session, payment: Payment) -> Receipt:
    existing = db.query(Receipt).filter(Receipt.payment_id == payment.id).first()
    if existing:
        return existing

    apt = db.get(Appointment, payment.appointment_id)
    p_user = db.get(User, apt.patient.user_id) if apt else None
    d_user = db.get(User, apt.doctor.user_id) if apt else None
    receipt_num = f"RCPT-{payment.id:06d}-{uuid.uuid4().hex[:6].upper()}"
    paid_at = payment.paid_at or datetime.now(timezone.utc)

    html_bytes = render_receipt_html(
        receipt_number=receipt_num,
        patient_name=p_user.full_name if p_user else "Patient",
        doctor_name=d_user.full_name if d_user else "Doctor",
        appointment_id=payment.appointment_id,
        amount=f"{payment.amount:.2f}",
        currency=payment.currency,
        payment_method=payment.payment_method,
        gateway_reference=payment.gateway_reference,
        paid_at=paid_at,
    )
    doc_path = save_generated_document("receipts", f"{receipt_num}.html", html_bytes)
    receipt = Receipt(
        payment_id=payment.id,
        receipt_number=receipt_num,
        document_path=str(doc_path),
        issued_at=paid_at,
    )
    db.add(receipt)
    return receipt


@router.post("/online/initiate", status_code=status.HTTP_201_CREATED)
def initiate_online_payment(
    payload: OnlinePaymentInit,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    apt = db.get(Appointment, payload.appointment_id)
    if not apt or not patient or apt.patient_id != patient.id:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if apt.status in ("cancelled", "rejected"):
        raise HTTPException(status_code=400, detail="Cannot pay for a cancelled or rejected appointment.")

    already_paid = (
        db.query(Payment)
        .filter(Payment.appointment_id == apt.id, Payment.status == "confirmed")
        .first()
    )
    if already_paid:
        raise HTTPException(status_code=409, detail="This appointment already has a confirmed payment.")

    currency = get_settings().PAYMENT_CURRENCY
    intent = create_online_payment_intent(
        appointment_id=apt.id,
        amount=apt.fee_amount,
        currency=currency,
    )

    pay = Payment(
        appointment_id=apt.id,
        patient_id=patient.id,
        amount=apt.fee_amount,
        currency=currency,
        payment_method="online_gateway",
        gateway_name=intent.gateway_name,
        gateway_reference=intent.gateway_reference,
        status="pending",
    )
    db.add(pay)
    db.commit()
    db.refresh(pay)

    return {
        "payment_id": pay.id,
        "status": pay.status,
        "amount": float(pay.amount),
        "currency": pay.currency,
        "gateway_name": intent.gateway_name,
        "gateway_reference": intent.gateway_reference,
        "checkout_url": intent.checkout_url,
        "sandbox_verify_signature": intent.sandbox_verify_signature,
        "configured": intent.configured,
        "message": intent.message,
    }


@router.post("/online/sandbox-verify")
def verify_sandbox_payment(
    payload: SandboxPaymentVerify,
    request: Request,
    db: Session = Depends(get_db),
):
    """Verifies gateway signature before marking payment confirmed or failed."""
    if not verify_sandbox_signature(payload.gateway_reference, payload.outcome, payload.signature):
        raise HTTPException(status_code=400, detail="Invalid payment gateway signature.")

    pay = db.query(Payment).filter(Payment.gateway_reference == payload.gateway_reference).first()
    if not pay:
        raise HTTPException(status_code=404, detail="Payment record not found.")

    if payload.outcome == "succeeded":
        pay.status = "confirmed"
        pay.paid_at = datetime.now(timezone.utc)
        _issue_receipt_for_confirmed_payment(db, pay)
    else:
        pay.status = "failed"

    record_audit_log(
        db,
        actor_user_id=pay.patient_id,
        action=f"payment_gateway_{pay.status}",
        target_table="payments",
        target_id=pay.id,
        details={"gateway_reference": pay.gateway_reference},
        request=request,
    )
    db.commit()
    return {"payment_id": pay.id, "status": pay.status}


@router.post("/offline/record")
def record_offline_payment(
    payload: OfflinePaymentRecord,
    request: Request,
    current_user: User = Depends(require_roles("admin", "doctor")),
    db: Session = Depends(get_db),
):
    """Only an Admin or the assigned Doctor can record & confirm an offline payment."""
    apt = db.get(Appointment, payload.appointment_id)
    if not apt:
        raise HTTPException(status_code=404, detail="Appointment not found.")

    if current_user.role == "doctor":
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        if not doc or apt.doctor_id != doc.id:
            raise HTTPException(status_code=403, detail="Not authorized for this appointment.")

    already_paid = (
        db.query(Payment)
        .filter(Payment.appointment_id == apt.id, Payment.status == "confirmed")
        .first()
    )
    if already_paid:
        raise HTTPException(status_code=409, detail="Payment already confirmed for this appointment.")

    now = datetime.now(timezone.utc)
    pay = Payment(
        appointment_id=apt.id,
        patient_id=apt.patient_id,
        amount=apt.fee_amount,
        currency=get_settings().PAYMENT_CURRENCY,
        payment_method=payload.payment_method,
        gateway_name="offline_desk",
        gateway_reference=f"off_{apt.id}_{uuid.uuid4().hex[:10]}",
        status="confirmed",
        confirmed_by_user_id=current_user.id,
        paid_at=now,
    )
    db.add(pay)
    db.flush()
    receipt = _issue_receipt_for_confirmed_payment(db, pay)
    record_audit_log(
        db,
        actor_user_id=current_user.id,
        action="offline_payment_recorded",
        target_table="payments",
        target_id=pay.id,
        details={"appointment_id": apt.id, "method": payload.payment_method},
        request=request,
    )
    db.commit()
    return {"payment_id": pay.id, "status": pay.status, "receipt_number": receipt.receipt_number}


@router.get("/my-payments")
def list_my_payments(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not patient:
        return {"items": []}
    rows = (
        db.query(Payment)
        .filter(Payment.patient_id == patient.id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    items = []
    for p in rows:
        rec = db.query(Receipt).filter(Receipt.payment_id == p.id).first()
        items.append(
            {
                "id": p.id,
                "appointment_id": p.appointment_id,
                "amount": float(p.amount),
                "currency": p.currency,
                "payment_method": p.payment_method,
                "gateway_name": p.gateway_name,
                "gateway_reference": p.gateway_reference,
                "status": p.status,
                "paid_at": p.paid_at,
                "receipt_number": rec.receipt_number if rec else None,
            }
        )
    return {"items": items}


@router.get("/{payment_id}/receipt")
def download_receipt(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pay = db.get(Payment, payment_id)
    if not pay:
        raise HTTPException(status_code=404, detail="Payment not found.")
    if pay.status != "confirmed":
        raise HTTPException(status_code=400, detail="Receipts are only available for confirmed payments.")

    if current_user.role == "patient":
        patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not patient or pay.patient_id != patient.id:
            raise HTTPException(status_code=403, detail="Access denied.")
    elif current_user.role == "doctor":
        apt = db.get(Appointment, pay.appointment_id)
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        if not apt or not doc or apt.doctor_id != doc.id:
            raise HTTPException(status_code=403, detail="Access denied.")

    receipt = db.query(Receipt).filter(Receipt.payment_id == pay.id).first()
    if not receipt:
        receipt = _issue_receipt_for_confirmed_payment(db, pay)
        db.commit()

    apt = db.get(Appointment, pay.appointment_id)
    p_user = db.get(User, apt.patient.user_id) if apt else None
    d_user = db.get(User, apt.doctor.user_id) if apt else None
    html_bytes = render_receipt_html(
        receipt_number=receipt.receipt_number,
        patient_name=p_user.full_name if p_user else "Patient",
        doctor_name=d_user.full_name if d_user else "Doctor",
        appointment_id=pay.appointment_id,
        amount=f"{pay.amount:.2f}",
        currency=pay.currency,
        payment_method=pay.payment_method,
        gateway_reference=pay.gateway_reference,
        paid_at=pay.paid_at or receipt.issued_at,
    )
    return HTMLResponse(
        content=html_bytes.decode("utf-8"),
        headers={"Content-Disposition": f'attachment; filename="{receipt.receipt_number}.html"'},
    )
