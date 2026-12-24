"""Patient routes: dashboard, doctor search/filter, appointment booking/rescheduling/cancellation, reviews."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Appointment,
    DoctorAvailability,
    DoctorProfile,
    DoctorReview,
    Notification,
    PatientProfile,
    Payment,
    Prescription,
    User,
    XrayAnalysis,
)
from app.schemas import AppointmentCreate, AppointmentReschedule, ReviewCreate
from app.security import require_roles

router = APIRouter(
    prefix="/api/patient",
    tags=["Patient"],
    dependencies=[Depends(require_roles("patient"))],
)


def _get_patient_profile(user: User, db: Session) -> PatientProfile:
    p = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
    if not p:
        p = PatientProfile(user_id=user.id)
        db.add(p)
        db.commit()
        db.refresh(p)
    return p


def _has_confirmed_overlap(
    db: Session,
    doctor_id: int,
    start: datetime,
    end: datetime,
    exclude_id: Optional[int] = None,
) -> bool:
    q = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_(["confirmed", "rescheduled"]),
        Appointment.scheduled_start < end,
        Appointment.scheduled_end > start,
    )
    if exclude_id is not None:
        q = q.filter(Appointment.id != exclude_id)
    return q.first() is not None


@router.get("/dashboard")
def patient_dashboard(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    p = _get_patient_profile(current_user, db)
    upcoming_apts = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.patient_id == p.id,
            Appointment.status.in_(["requested", "confirmed", "rescheduled"]),
        )
        .scalar()
        or 0
    )
    xray_count = db.query(func.count(XrayAnalysis.id)).filter(XrayAnalysis.patient_id == p.id).scalar() or 0
    rx_count = db.query(func.count(Prescription.id)).filter(Prescription.patient_id == p.id).scalar() or 0
    return {
        "patient_id": p.id,
        "full_name": current_user.full_name,
        "upcoming_appointments": upcoming_apts,
        "xray_analyses_count": xray_count,
        "prescriptions_count": rx_count,
    }


@router.get("/doctors")
def search_doctors(
    search: Optional[str] = None,
    specialization: Optional[str] = None,
    condition: Optional[str] = None,
    location: Optional[str] = None,
    max_fee: Optional[float] = None,
    min_rating: Optional[float] = None,
    available_day: Optional[int] = Query(None, ge=0, le=6),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    q = (
        db.query(DoctorProfile, User)
        .join(User, DoctorProfile.user_id == User.id)
        .filter(DoctorProfile.verification_status == "verified", User.is_active == True)
    )
    if search:
        like = f"%{search.strip()}%"
        q = q.filter(
            (User.full_name.ilike(like))
            | (DoctorProfile.specialization.ilike(like))
            | (DoctorProfile.conditions_treated.ilike(like))
        )
    if specialization:
        q = q.filter(DoctorProfile.specialization.ilike(f"%{specialization.strip()}%"))
    if condition:
        q = q.filter(DoctorProfile.conditions_treated.ilike(f"%{condition.strip()}%"))
    if location:
        q = q.filter(DoctorProfile.location.ilike(f"%{location.strip()}%"))
    if max_fee is not None:
        q = q.filter(DoctorProfile.consultation_fee <= Decimal(str(max_fee)))
    if min_rating is not None:
        q = q.filter(DoctorProfile.average_rating >= Decimal(str(min_rating)))
    if available_day is not None:
        q = q.filter(
            DoctorProfile.id.in_(
                db.query(DoctorAvailability.doctor_id).filter(
                    DoctorAvailability.day_of_week == available_day,
                    DoctorAvailability.is_available == True,
                )
            )
        )

    total = q.count()
    rows = q.order_by(DoctorProfile.average_rating.desc()).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for doc, u in rows:
        slots = (
            db.query(DoctorAvailability)
            .filter(DoctorAvailability.doctor_id == doc.id, DoctorAvailability.is_available == True)
            .all()
        )
        items.append(
            {
                "doctor_id": doc.id,
                "user_id": u.id,
                "full_name": u.full_name,
                "qualifications": doc.qualifications,
                "university": doc.university,
                "graduation_year": doc.graduation_year,
                "experience_years": doc.experience_years,
                "specialization": doc.specialization,
                "conditions_treated": doc.conditions_treated,
                "location": doc.location,
                "consultation_fee": float(doc.consultation_fee),
                "bio": doc.bio,
                "average_rating": float(doc.average_rating),
                "total_reviews": doc.total_reviews,
                "availability": [
                    {
                        "day_of_week": s.day_of_week,
                        "start_time": s.start_time.strftime("%H:%M"),
                        "end_time": s.end_time.strftime("%H:%M"),
                    }
                    for s in slots
                ],
            }
        )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/appointments", status_code=status.HTTP_201_CREATED)
def book_appointment(
    payload: AppointmentCreate,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    p = _get_patient_profile(current_user, db)
    doc = db.get(DoctorProfile, payload.doctor_id)
    if not doc or doc.verification_status != "verified":
        raise HTTPException(status_code=404, detail="Verified doctor not found.")
    doc_user = db.get(User, doc.user_id)
    if not doc_user or not doc_user.is_active:
        raise HTTPException(status_code=400, detail="Selected doctor is currently unavailable.")

    end_dt = payload.scheduled_start + timedelta(minutes=payload.duration_minutes)
    if _has_confirmed_overlap(db, doc.id, payload.scheduled_start, end_dt):
        raise HTTPException(
            status_code=409,
            detail="This time slot overlaps an already confirmed appointment for this doctor.",
        )

    apt = Appointment(
        patient_id=p.id,
        doctor_id=doc.id,
        scheduled_start=payload.scheduled_start,
        scheduled_end=end_dt,
        consultation_type=payload.consultation_type,
        status="requested",
        fee_amount=doc.consultation_fee,
        reason=payload.reason,
        patient_notes=payload.patient_notes,
    )
    db.add(apt)
    db.flush()

    db.add(
        Notification(
            user_id=doc.user_id,
            title="New Appointment Request",
            message=f"{current_user.full_name} requested a {payload.consultation_type} appointment.",
            category="appointment",
        )
    )
    db.commit()
    db.refresh(apt)
    return {"id": apt.id, "status": apt.status, "fee_amount": float(apt.fee_amount)}


@router.get("/appointments")
def my_appointments(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    p = _get_patient_profile(current_user, db)
    apts = (
        db.query(Appointment)
        .filter(Appointment.patient_id == p.id)
        .order_by(Appointment.scheduled_start.desc())
        .all()
    )
    items = []
    for a in apts:
        d_user = db.get(User, a.doctor.user_id)
        pay = (
            db.query(Payment)
            .filter(Payment.appointment_id == a.id)
            .order_by(Payment.created_at.desc())
            .first()
        )
        rev = db.query(DoctorReview).filter(DoctorReview.appointment_id == a.id).first()
        items.append(
            {
                "id": a.id,
                "doctor_id": a.doctor_id,
                "doctor_user_id": a.doctor.user_id,
                "doctor_name": d_user.full_name if d_user else "Doctor",
                "specialization": a.doctor.specialization,
                "scheduled_start": a.scheduled_start,
                "scheduled_end": a.scheduled_end,
                "consultation_type": a.consultation_type,
                "status": a.status,
                "fee_amount": float(a.fee_amount),
                "reason": a.reason,
                "payment_status": pay.status if pay else "unpaid",
                "payment_id": pay.id if pay else None,
                "has_review": rev is not None,
            }
        )
    return {"items": items}


@router.post("/appointments/{appointment_id}/cancel")
def cancel_appointment(
    appointment_id: int,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    p = _get_patient_profile(current_user, db)
    apt = db.get(Appointment, appointment_id)
    if not apt or apt.patient_id != p.id:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if apt.status in ("completed", "cancelled", "rejected"):
        raise HTTPException(status_code=400, detail=f"Cannot cancel an appointment in '{apt.status}' state.")
    apt.status = "cancelled"
    db.commit()
    return {"id": apt.id, "status": apt.status}


@router.post("/appointments/{appointment_id}/reschedule")
def reschedule_appointment(
    appointment_id: int,
    payload: AppointmentReschedule,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    p = _get_patient_profile(current_user, db)
    apt = db.get(Appointment, appointment_id)
    if not apt or apt.patient_id != p.id:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if apt.status in ("completed", "cancelled", "rejected"):
        raise HTTPException(status_code=400, detail=f"Cannot reschedule an appointment in '{apt.status}' state.")
    end_dt = payload.scheduled_start + timedelta(minutes=payload.duration_minutes)
    if _has_confirmed_overlap(db, apt.doctor_id, payload.scheduled_start, end_dt, exclude_id=apt.id):
        raise HTTPException(status_code=409, detail="Requested slot overlaps another confirmed appointment.")
    apt.scheduled_start = payload.scheduled_start
    apt.scheduled_end = end_dt
    apt.status = "rescheduled"
    if payload.reason:
        apt.reason = payload.reason
    db.commit()
    return {"id": apt.id, "status": apt.status, "scheduled_start": apt.scheduled_start}


@router.post("/reviews", status_code=status.HTTP_201_CREATED)
def submit_doctor_review(
    payload: ReviewCreate,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    """Patients can rate and review a doctor ONLY after a completed appointment."""
    p = _get_patient_profile(current_user, db)
    apt = db.get(Appointment, payload.appointment_id)
    if not apt or apt.patient_id != p.id:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    if apt.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="You can only rate and review a doctor after the appointment is completed.",
        )
    if db.query(DoctorReview).filter(DoctorReview.appointment_id == apt.id).first():
        raise HTTPException(status_code=409, detail="You have already reviewed this appointment.")

    rev = DoctorReview(
        patient_id=p.id,
        doctor_id=apt.doctor_id,
        appointment_id=apt.id,
        rating=payload.rating,
        review_text=payload.review_text,
    )
    db.add(rev)
    db.flush()

    avg, count = (
        db.query(func.avg(DoctorReview.rating), func.count(DoctorReview.id))
        .filter(DoctorReview.doctor_id == apt.doctor_id)
        .first()
    )
    doc = db.get(DoctorProfile, apt.doctor_id)
    doc.average_rating = Decimal(str(round(float(avg or 0), 2)))
    doc.total_reviews = int(count or 0)
    db.commit()
    return {"message": "Thank you for your review.", "average_rating": float(doc.average_rating)}
