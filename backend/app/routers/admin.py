"""Admin-only management routes: dashboards, doctor onboarding/verification, records, audit logs."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Appointment,
    AuditLog,
    DoctorProfile,
    DoctorReview,
    Notification,
    PatientProfile,
    Payment,
    Prescription,
    User,
)
from app.schemas import AdminDoctorCreate, AdminDoctorUpdate
from app.security import hash_password, require_roles
from app.services.audit import record_audit_log

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
    dependencies=[Depends(require_roles("admin"))],
)


@router.get("/dashboard")
def get_admin_dashboard(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = now.replace(hour=23, minute=59, second=59, microsecond=999999)

    total_patients = db.query(func.count(PatientProfile.id)).scalar() or 0
    total_doctors = db.query(func.count(DoctorProfile.id)).scalar() or 0
    pending_doctors = (
        db.query(func.count(DoctorProfile.id))
        .filter(DoctorProfile.verification_status == "pending")
        .scalar()
        or 0
    )

    todays_appointments = (
        db.query(func.count(Appointment.id))
        .filter(Appointment.scheduled_start >= today_start, Appointment.scheduled_start <= today_end)
        .scalar()
        or 0
    )

    status_rows = (
        db.query(Appointment.status, func.count(Appointment.id))
        .group_by(Appointment.status)
        .all()
    )
    appointment_status_summary = {st: cnt for st, cnt in status_rows}

    online_total = (
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(Payment.payment_method == "online_gateway", Payment.status == "confirmed")
        .scalar()
    )
    offline_total = (
        db.query(func.coalesce(func.sum(Payment.amount), 0))
        .filter(Payment.payment_method != "online_gateway", Payment.status == "confirmed")
        .scalar()
    )
    pending_payments = (
        db.query(func.count(Payment.id)).filter(Payment.status == "pending").scalar() or 0
    )

    return {
        "total_patients": total_patients,
        "total_doctors": total_doctors,
        "pending_doctor_verifications": pending_doctors,
        "todays_appointments": todays_appointments,
        "appointment_status_summary": appointment_status_summary,
        "payments_summary": {
            "online_confirmed_total": float(online_total or 0),
            "offline_confirmed_total": float(offline_total or 0),
            "pending_count": pending_payments,
        },
    }


@router.get("/doctors")
def list_doctors(
    search: Optional[str] = None,
    verification_status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(DoctorProfile, User).join(User, DoctorProfile.user_id == User.id)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (User.full_name.ilike(like))
            | (User.email.ilike(like))
            | (DoctorProfile.specialization.ilike(like))
        )
    if verification_status:
        q = q.filter(DoctorProfile.verification_status == verification_status)

    total = q.count()
    rows = q.order_by(DoctorProfile.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = [
        {
            "doctor_id": doc.id,
            "user_id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "phone": user.phone,
            "is_active": user.is_active,
            "qualifications": doc.qualifications,
            "university": doc.university,
            "graduation_year": doc.graduation_year,
            "experience_years": doc.experience_years,
            "specialization": doc.specialization,
            "conditions_treated": doc.conditions_treated,
            "location": doc.location,
            "consultation_fee": float(doc.consultation_fee),
            "verification_status": doc.verification_status,
            "average_rating": float(doc.average_rating),
            "total_reviews": doc.total_reviews,
        }
        for doc, user in rows
    ]
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/doctors", status_code=status.HTTP_201_CREATED)
def create_doctor(
    payload: AdminDoctorCreate,
    request: Request,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered.")

    verified = payload.verify_immediately
    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="doctor",
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        is_active=verified,
    )
    db.add(user)
    db.flush()

    doc = DoctorProfile(
        user_id=user.id,
        qualifications=payload.qualifications,
        university=payload.university,
        graduation_year=payload.graduation_year,
        experience_years=payload.experience_years,
        specialization=payload.specialization,
        conditions_treated=payload.conditions_treated,
        location=payload.location,
        consultation_fee=payload.consultation_fee,
        bio=payload.bio,
        verification_status="verified" if verified else "pending",
        verified_by=admin_user.id if verified else None,
        verified_at=datetime.now(timezone.utc) if verified else None,
    )
    db.add(doc)
    db.flush()

    record_audit_log(
        db,
        actor_user_id=admin_user.id,
        action="admin_created_doctor",
        target_table="doctor_profiles",
        target_id=doc.id,
        details={"email": user.email, "verified": verified},
        request=request,
    )
    db.commit()
    return {"doctor_id": doc.id, "user_id": user.id, "verification_status": doc.verification_status}


@router.put("/doctors/{doctor_id}")
def update_doctor(
    doctor_id: int,
    payload: AdminDoctorUpdate,
    request: Request,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    doc = db.get(DoctorProfile, doctor_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")
    user = db.get(User, doc.user_id)

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        user.phone = payload.phone
    if payload.is_active is not None:
        if payload.is_active and doc.verification_status != "verified":
            raise HTTPException(
                status_code=400,
                detail="Doctor credentials must be verified before activating the account.",
            )
        user.is_active = payload.is_active

    for field in (
        "qualifications",
        "university",
        "graduation_year",
        "experience_years",
        "specialization",
        "conditions_treated",
        "location",
        "consultation_fee",
        "bio",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(doc, field, val)

    if payload.verification_status is not None:
        doc.verification_status = payload.verification_status
        if payload.verification_status == "verified":
            doc.verified_by = admin_user.id
            doc.verified_at = datetime.now(timezone.utc)
            user.is_active = True
            db.add(
                Notification(
                    user_id=user.id,
                    title="Account Verified",
                    message="Your doctor credentials have been verified and your account is now active.",
                    category="account",
                )
            )
        elif payload.verification_status == "rejected":
            user.is_active = False

    record_audit_log(
        db,
        actor_user_id=admin_user.id,
        action="admin_updated_doctor",
        target_table="doctor_profiles",
        target_id=doc.id,
        details=payload.model_dump(exclude_none=True, mode="json"),
        request=request,
    )
    db.commit()
    return {"message": "Doctor profile updated.", "verification_status": doc.verification_status, "is_active": user.is_active}


@router.get("/patients")
def list_patients(
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(PatientProfile, User).join(User, PatientProfile.user_id == User.id)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((User.full_name.ilike(like)) | (User.email.ilike(like)))
    total = q.count()
    rows = q.order_by(PatientProfile.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "patient_id": p.id,
                "user_id": u.id,
                "full_name": u.full_name,
                "email": u.email,
                "phone": u.phone,
                "city": p.city,
                "gender": p.gender,
                "is_active": u.is_active,
                "created_at": u.created_at,
            }
            for p, u in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.patch("/users/{user_id}/status")
def toggle_user_status(
    user_id: int,
    is_active: bool,
    request: Request,
    admin_user: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin_user.id and not is_active:
        raise HTTPException(status_code=400, detail="Admin cannot deactivate their own account.")
    user.is_active = is_active
    record_audit_log(
        db,
        actor_user_id=admin_user.id,
        action="admin_toggled_user_status",
        target_table="users",
        target_id=user.id,
        details={"is_active": is_active},
        request=request,
    )
    db.commit()
    return {"user_id": user.id, "is_active": user.is_active}


@router.get("/appointments")
def list_all_appointments(
    status_filter: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Appointment)
    if status_filter:
        q = q.filter(Appointment.status == status_filter)
    total = q.count()
    apts = q.order_by(Appointment.scheduled_start.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for a in apts:
        p_user = db.get(User, a.patient.user_id)
        d_user = db.get(User, a.doctor.user_id)
        items.append(
            {
                "id": a.id,
                "patient_name": p_user.full_name if p_user else "Unknown",
                "doctor_name": d_user.full_name if d_user else "Unknown",
                "scheduled_start": a.scheduled_start,
                "scheduled_end": a.scheduled_end,
                "consultation_type": a.consultation_type,
                "status": a.status,
                "fee_amount": float(a.fee_amount),
            }
        )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/payments")
def list_all_payments(
    status_filter: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(15, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Payment)
    if status_filter:
        q = q.filter(Payment.status == status_filter)
    total = q.count()
    rows = q.order_by(Payment.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": p.id,
                "appointment_id": p.appointment_id,
                "patient_id": p.patient_id,
                "amount": float(p.amount),
                "currency": p.currency,
                "payment_method": p.payment_method,
                "gateway_name": p.gateway_name,
                "gateway_reference": p.gateway_reference,
                "status": p.status,
                "paid_at": p.paid_at,
                "created_at": p.created_at,
            }
            for p in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/prescriptions")
def list_all_prescriptions(page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=100), db: Session = Depends(get_db)):
    q = db.query(Prescription)
    total = q.count()
    rows = q.order_by(Prescription.issued_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for r in rows:
        doc = db.get(DoctorProfile, r.doctor_id)
        d_user = db.get(User, doc.user_id) if doc else None
        pat = db.get(PatientProfile, r.patient_id)
        p_user = db.get(User, pat.user_id) if pat else None
        meds = r.medications_json or []
        med_names = ", ".join(m.get("name", "") for m in meds if m.get("name"))
        items.append(
            {
                "id": r.id,
                "doctor_id": r.doctor_id,
                "doctor_name": d_user.full_name if d_user else f"Doctor #{r.doctor_id}",
                "patient_id": r.patient_id,
                "patient_name": p_user.full_name if p_user else f"Patient #{r.patient_id}",
                "diagnosis_summary": r.diagnosis_summary,
                "medications_summary": med_names,
                "medications_count": len(meds),
                "issued_at": r.issued_at,
            }
        )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/reviews")
def list_all_reviews(page: int = Query(1, ge=1), page_size: int = Query(15, ge=1, le=100), db: Session = Depends(get_db)):
    q = db.query(DoctorReview)
    total = q.count()
    rows = q.order_by(DoctorReview.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": r.id,
                "patient_id": r.patient_id,
                "doctor_id": r.doctor_id,
                "appointment_id": r.appointment_id,
                "rating": r.rating,
                "review_text": r.review_text,
                "created_at": r.created_at,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/audit-logs")
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    total = q.count()
    rows = q.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {
        "items": [
            {
                "id": l.id,
                "actor_user_id": l.actor_user_id,
                "action": l.action,
                "target_table": l.target_table,
                "target_id": l.target_id,
                "details": l.details_json,
                "ip_address": l.ip_address,
                "created_at": l.created_at,
            }
            for l in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
