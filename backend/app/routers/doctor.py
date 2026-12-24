"""Doctor routes: dashboard, availability, appointments, AI schedule suggestions, authorized patient records, reviews."""

from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query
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
    User,
    XrayAnalysis,
)
from app.schemas import DoctorAppointmentAction, DoctorAvailabilitySlotIn, DoctorFeeUpdate
from app.security import require_roles

router = APIRouter(
    prefix="/api/doctor",
    tags=["Doctor"],
    dependencies=[Depends(require_roles("doctor"))],
)


def _get_doctor_profile(user: User, db: Session) -> DoctorProfile:
    doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")
    return doc


def _has_doctor_patient_relationship(db: Session, doctor_id: int, patient_id: int) -> bool:
    return (
        db.query(Appointment.id)
        .filter(
            Appointment.doctor_id == doctor_id,
            Appointment.patient_id == patient_id,
            Appointment.status.in_(["requested", "confirmed", "rescheduled", "completed"]),
        )
        .first()
        is not None
    )


def _check_overlap(
    db: Session,
    doctor_id: int,
    start: datetime,
    end: datetime,
    exclude_appointment_id: int | None = None,
) -> bool:
    q = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_(["confirmed", "rescheduled"]),
        Appointment.scheduled_start < end,
        Appointment.scheduled_end > start,
    )
    if exclude_appointment_id is not None:
        q = q.filter(Appointment.id != exclude_appointment_id)
    return q.first() is not None


@router.get("/dashboard")
def doctor_dashboard(
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    pending_requests = (
        db.query(func.count(Appointment.id))
        .filter(Appointment.doctor_id == doc.id, Appointment.status == "requested")
        .scalar()
        or 0
    )
    confirmed_upcoming = (
        db.query(func.count(Appointment.id))
        .filter(
            Appointment.doctor_id == doc.id,
            Appointment.status.in_(["confirmed", "rescheduled"]),
            Appointment.scheduled_start >= datetime.now(timezone.utc),
        )
        .scalar()
        or 0
    )
    distinct_patients = (
        db.query(func.count(func.distinct(Appointment.patient_id)))
        .filter(Appointment.doctor_id == doc.id)
        .scalar()
        or 0
    )
    return {
        "doctor_id": doc.id,
        "full_name": current_user.full_name,
        "specialization": doc.specialization,
        "consultation_fee": float(doc.consultation_fee),
        "verification_status": doc.verification_status,
        "average_rating": float(doc.average_rating),
        "total_reviews": doc.total_reviews,
        "pending_requests": pending_requests,
        "confirmed_upcoming": confirmed_upcoming,
        "total_patients": distinct_patients,
    }


@router.get("/availability")
def get_availability(
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    slots = (
        db.query(DoctorAvailability)
        .filter(DoctorAvailability.doctor_id == doc.id)
        .order_by(DoctorAvailability.day_of_week, DoctorAvailability.start_time)
        .all()
    )
    return {
        "consultation_fee": float(doc.consultation_fee),
        "bio": doc.bio,
        "conditions_treated": doc.conditions_treated,
        "slots": [
            {
                "id": s.id,
                "day_of_week": s.day_of_week,
                "start_time": s.start_time.strftime("%H:%M"),
                "end_time": s.end_time.strftime("%H:%M"),
                "slot_duration_minutes": s.slot_duration_minutes,
                "is_available": s.is_available,
            }
            for s in slots
        ],
    }


@router.put("/availability")
def replace_availability(
    slots: List[DoctorAvailabilitySlotIn],
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    db.query(DoctorAvailability).filter(DoctorAvailability.doctor_id == doc.id).delete()
    for s in slots:
        db.add(
            DoctorAvailability(
                doctor_id=doc.id,
                day_of_week=s.day_of_week,
                start_time=s.start_time,
                end_time=s.end_time,
                slot_duration_minutes=s.slot_duration_minutes,
                is_available=s.is_available,
            )
        )
    db.commit()
    return {"message": "Availability schedule updated.", "count": len(slots)}


@router.put("/profile-settings")
def update_doctor_settings(
    payload: DoctorFeeUpdate,
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    doc.consultation_fee = payload.consultation_fee
    if payload.bio is not None:
        doc.bio = payload.bio
    if payload.conditions_treated is not None:
        doc.conditions_treated = payload.conditions_treated
    db.commit()
    return {"message": "Consultation settings updated.", "consultation_fee": float(doc.consultation_fee)}


@router.get("/appointments")
def list_doctor_appointments(
    status_filter: str | None = None,
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    q = db.query(Appointment).filter(Appointment.doctor_id == doc.id)
    if status_filter:
        q = q.filter(Appointment.status == status_filter)
    apts = q.order_by(Appointment.scheduled_start.asc()).all()
    items = []
    for a in apts:
        p_user = db.get(User, a.patient.user_id)
        items.append(
            {
                "id": a.id,
                "patient_id": a.patient_id,
                "patient_user_id": a.patient.user_id,
                "patient_name": p_user.full_name if p_user else "Patient",
                "scheduled_start": a.scheduled_start,
                "scheduled_end": a.scheduled_end,
                "consultation_type": a.consultation_type,
                "status": a.status,
                "fee_amount": float(a.fee_amount),
                "reason": a.reason,
                "patient_notes": a.patient_notes,
                "doctor_notes": a.doctor_notes,
            }
        )
    return {"items": items}


@router.post("/appointments/{appointment_id}/action")
def handle_appointment_action(
    appointment_id: int,
    payload: DoctorAppointmentAction,
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    apt = db.get(Appointment, appointment_id)
    if not apt or apt.doctor_id != doc.id:
        raise HTTPException(status_code=404, detail="Appointment not found.")

    if payload.action == "confirm":
        if _check_overlap(db, doc.id, apt.scheduled_start, apt.scheduled_end, exclude_appointment_id=apt.id):
            raise HTTPException(
                status_code=409,
                detail="Cannot confirm: this time overlaps another confirmed appointment.",
            )
        apt.status = "confirmed"
    elif payload.action == "reject":
        apt.status = "rejected"
    elif payload.action == "complete":
        apt.status = "completed"
    elif payload.action == "reschedule":
        if not payload.scheduled_start:
            raise HTTPException(status_code=400, detail="scheduled_start is required to reschedule.")
        dur = payload.duration_minutes or 30
        new_end = payload.scheduled_start + timedelta(minutes=dur)
        if _check_overlap(db, doc.id, payload.scheduled_start, new_end, exclude_appointment_id=apt.id):
            raise HTTPException(status_code=409, detail="Suggested slot overlaps another confirmed appointment.")
        apt.scheduled_start = payload.scheduled_start
        apt.scheduled_end = new_end
        apt.status = "rescheduled"

    if payload.doctor_notes is not None:
        apt.doctor_notes = payload.doctor_notes

    db.add(
        Notification(
            user_id=apt.patient.user_id,
            title=f"Appointment {apt.status.title()}",
            message=f"Your appointment #{apt.id} with {current_user.full_name} is now {apt.status}.",
            category="appointment",
        )
    )
    db.commit()
    return {"id": apt.id, "status": apt.status, "scheduled_start": apt.scheduled_start, "scheduled_end": apt.scheduled_end}


@router.get("/schedule-suggestions")
def ai_assisted_schedule_suggestions(
    duration_minutes: int = Query(30, ge=15, le=120),
    days_ahead: int = Query(5, ge=1, le=14),
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    """Generates AI-assisted open slot suggestions from doctor availability & existing bookings.
    Doctor must review and confirm before applying any schedule change."""
    doc = _get_doctor_profile(current_user, db)
    avails = (
        db.query(DoctorAvailability)
        .filter(DoctorAvailability.doctor_id == doc.id, DoctorAvailability.is_available == True)
        .all()
    )
    existing = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doc.id,
            Appointment.status.in_(["confirmed", "rescheduled"]),
        )
        .all()
    )

    suggestions = []
    today = datetime.now(timezone.utc).date()
    for offset in range(1, days_ahead + 1):
        day = today + timedelta(days=offset)
        dow = day.weekday()
        for av in avails:
            if av.day_of_week != dow:
                continue
            cursor = datetime.combine(day, av.start_time)
            window_end = datetime.combine(day, av.end_time)
            while cursor + timedelta(minutes=duration_minutes) <= window_end:
                cand_end = cursor + timedelta(minutes=duration_minutes)
                overlaps = any(a.scheduled_start < cand_end and a.scheduled_end > cursor for a in existing)
                if not overlaps:
                    suggestions.append(
                        {
                            "suggested_start": cursor.isoformat(),
                            "suggested_end": cand_end.isoformat(),
                            "duration_minutes": duration_minutes,
                            "requires_doctor_confirmation": True,
                        }
                    )
                    if len(suggestions) >= 10:
                        return {"suggestions": suggestions, "note": "Review and confirm before applying."}
                cursor += timedelta(minutes=av.slot_duration_minutes)

    return {"suggestions": suggestions, "note": "Review and confirm before applying."}


@router.get("/patients")
def list_assigned_patients(
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    patient_ids = [
        row[0]
        for row in db.query(Appointment.patient_id)
        .filter(Appointment.doctor_id == doc.id)
        .distinct()
        .all()
    ]
    patients = []
    for pid in patient_ids:
        p = db.get(PatientProfile, pid)
        if not p:
            continue
        u = db.get(User, p.user_id)
        patients.append(
            {
                "patient_id": p.id,
                "user_id": p.user_id,
                "full_name": u.full_name if u else "Patient",
                "email": u.email if u else "",
                "phone": u.phone if u else "",
                "gender": p.gender,
                "blood_group": p.blood_group,
                "medical_history_notes": p.medical_history_notes,
                "allergies": p.allergies,
            }
        )
    return {"items": patients}


@router.get("/patients/{patient_id}/xrays")
def get_authorized_patient_xrays(
    patient_id: int,
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    if not _has_doctor_patient_relationship(db, doc.id, patient_id):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to view X-ray records for this patient.",
        )
    analyses = (
        db.query(XrayAnalysis)
        .filter(XrayAnalysis.patient_id == patient_id)
        .order_by(XrayAnalysis.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": a.id,
                "original_filename": a.medical_file.original_filename if a.medical_file else f"xray_{a.id}",
                "model_name": a.model_name,
                "model_version": a.model_version,
                "analysis_status": a.analysis_status,
                "predictions": a.predictions_json,
                "top_finding": a.top_finding,
                "limitations_notice": a.limitations_notice,
                "analyzed_at": a.analyzed_at,
                "created_at": a.created_at,
            }
            for a in analyses
        ]
    }


@router.get("/reviews")
def get_my_reviews(
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = _get_doctor_profile(current_user, db)
    reviews = (
        db.query(DoctorReview)
        .filter(DoctorReview.doctor_id == doc.id)
        .order_by(DoctorReview.created_at.desc())
        .all()
    )
    return {
        "average_rating": float(doc.average_rating),
        "total_reviews": doc.total_reviews,
        "items": [
            {
                "id": r.id,
                "appointment_id": r.appointment_id,
                "rating": r.rating,
                "review_text": r.review_text,
                "created_at": r.created_at,
            }
            for r in reviews
        ],
    }
