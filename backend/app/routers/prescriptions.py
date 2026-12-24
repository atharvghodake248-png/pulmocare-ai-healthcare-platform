"""Prescription creation (authorized Doctor) and viewing/downloading (Patient & Doctor)."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Appointment,
    DoctorProfile,
    Notification,
    PatientProfile,
    Prescription,
    User,
)
from app.schemas import PrescriptionCreate
from app.security import get_current_user, require_roles
from app.services.pdf_docs import render_prescription_html
from app.services.storage import save_generated_document

router = APIRouter(prefix="/api/prescriptions", tags=["Prescriptions"])


@router.post("", status_code=status.HTTP_201_CREATED)
def issue_prescription(
    payload: PrescriptionCreate,
    current_user: User = Depends(require_roles("doctor")),
    db: Session = Depends(get_db),
):
    doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Doctor profile not found.")

    has_rel = (
        db.query(Appointment.id)
        .filter(
            Appointment.doctor_id == doc.id,
            Appointment.patient_id == payload.patient_id,
            Appointment.status.in_(["requested", "confirmed", "rescheduled", "completed"]),
        )
        .first()
    )
    if not has_rel:
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to issue a prescription for this patient.",
        )

    patient = db.get(PatientProfile, payload.patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found.")
    p_user = db.get(User, patient.user_id)

    meds_dicts = [m.model_dump() for m in payload.medications]
    rx = Prescription(
        doctor_id=doc.id,
        patient_id=patient.id,
        appointment_id=payload.appointment_id,
        diagnosis_summary=payload.diagnosis_summary,
        medications_json=meds_dicts,
        instructions=payload.instructions,
    )
    db.add(rx)
    db.flush()

    html_bytes = render_prescription_html(
        prescription_id=rx.id,
        doctor_name=current_user.full_name,
        doctor_qualifications=doc.qualifications,
        doctor_specialization=doc.specialization,
        patient_name=p_user.full_name if p_user else "Patient",
        issued_at=rx.issued_at,
        diagnosis_summary=rx.diagnosis_summary,
        medications=meds_dicts,
        instructions=rx.instructions,
    )
    doc_path = save_generated_document("prescriptions", f"prescription_{rx.id}.html", html_bytes)
    rx.document_path = str(doc_path)

    db.add(
        Notification(
            user_id=patient.user_id,
            title="New Prescription Issued",
            message=f"{current_user.full_name} issued prescription #{rx.id}.",
            category="prescription",
        )
    )
    db.commit()
    db.refresh(rx)
    return {"id": rx.id, "issued_at": rx.issued_at}


@router.get("/my")
def list_my_prescriptions(
    current_user: User = Depends(require_roles("patient", "doctor")),
    db: Session = Depends(get_db),
):
    if current_user.role == "patient":
        patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not patient:
            return {"items": []}
        rows = (
            db.query(Prescription)
            .filter(Prescription.patient_id == patient.id)
            .order_by(Prescription.issued_at.desc())
            .all()
        )
    else:
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        if not doc:
            return {"items": []}
        rows = (
            db.query(Prescription)
            .filter(Prescription.doctor_id == doc.id)
            .order_by(Prescription.issued_at.desc())
            .all()
        )

    items = []
    for rx in rows:
        doc = db.get(DoctorProfile, rx.doctor_id)
        d_user = db.get(User, doc.user_id) if doc else None
        pat = db.get(PatientProfile, rx.patient_id)
        p_user = db.get(User, pat.user_id) if pat else None
        items.append(
            {
                "id": rx.id,
                "doctor_id": rx.doctor_id,
                "doctor_name": d_user.full_name if d_user else "Doctor",
                "doctor_specialization": doc.specialization if doc else "",
                "patient_id": rx.patient_id,
                "patient_name": p_user.full_name if p_user else "Patient",
                "diagnosis_summary": rx.diagnosis_summary,
                "medications": rx.medications_json,
                "instructions": rx.instructions,
                "issued_at": rx.issued_at,
            }
        )
    return {"items": items}


@router.get("/{prescription_id}/download")
def download_prescription(
    prescription_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rx = db.get(Prescription, prescription_id)
    if not rx:
        raise HTTPException(status_code=404, detail="Prescription not found.")

    if current_user.role == "patient":
        pat = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
        if not pat or rx.patient_id != pat.id:
            raise HTTPException(status_code=403, detail="Access denied.")
    elif current_user.role == "doctor":
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == current_user.id).first()
        if not doc or rx.doctor_id != doc.id:
            raise HTTPException(status_code=403, detail="Access denied.")

    doc = db.get(DoctorProfile, rx.doctor_id)
    d_user = db.get(User, doc.user_id) if doc else None
    pat = db.get(PatientProfile, rx.patient_id)
    p_user = db.get(User, pat.user_id) if pat else None
    html_bytes = render_prescription_html(
        prescription_id=rx.id,
        doctor_name=d_user.full_name if d_user else "Doctor",
        doctor_qualifications=doc.qualifications if doc else "",
        doctor_specialization=doc.specialization if doc else "",
        patient_name=p_user.full_name if p_user else "Patient",
        issued_at=rx.issued_at,
        diagnosis_summary=rx.diagnosis_summary,
        medications=rx.medications_json,
        instructions=rx.instructions,
    )
    return HTMLResponse(
        content=html_bytes.decode("utf-8"),
        headers={"Content-Disposition": f'attachment; filename="prescription_{rx.id}.html"'},
    )
