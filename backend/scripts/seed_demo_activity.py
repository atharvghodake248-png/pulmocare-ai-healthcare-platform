"""Idempotent script to seed fictional patients, appointments, confirmed payments, receipts, prescriptions, and reviews."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func

from app.database import SessionLocal
from app.models import (
    Appointment,
    DoctorProfile,
    DoctorReview,
    PatientProfile,
    Payment,
    Prescription,
    Receipt,
    User,
)
from app.security import hash_password
from app.services.pdf_docs import render_prescription_html, render_receipt_html
from app.services.storage import save_generated_document

FICTIONAL_PATIENTS = [
    ("patient.aarohi@pulmocare.local", "Aarohi Kulkarni (Fictional)", "female", "B+", "Pune", "Dust allergy"),
    ("patient.kabir@pulmocare.local", "Kabir Sen (Fictional)", "male", "AB+", "Kolkata", "None reported"),
    ("patient.nisha@pulmocare.local", "Nisha Nair (Fictional)", "female", "O-", "Kochi", "Sulfa drugs"),
    ("patient.dev@pulmocare.local", "Dev Malhotra (Fictional)", "male", "A-", "Delhi", "Pollen allergy"),
    ("patient.sana@pulmocare.local", "Sana Khan (Fictional)", "female", "B-", "Lucknow", "None reported"),
    ("patient.rohit@pulmocare.local", "Rohit Joshi (Fictional)", "male", "O+", "Pune", "Aspirin sensitivity"),
    ("patient.diya@pulmocare.local", "Diya Menon (Fictional)", "female", "A+", "Chennai", "Peanuts"),
    ("patient.ishaan@pulmocare.local", "Ishaan Verma (Fictional)", "male", "AB-", "Bengaluru", "None reported"),
    ("patient.tara@pulmocare.local", "Tara Chatterjee (Fictional)", "female", "O+", "Mumbai", "Lactose intolerance"),
    ("patient.ayaan@pulmocare.local", "Ayaan Reddy (Fictional)", "male", "B+", "Hyderabad", "None reported"),
]

SAMPLE_PRESCRIPTIONS = [
    ("Acute bronchitis (fictional)", [{"name": "Amoxicillin-Clavulanate", "dosage": "625 mg", "frequency": "Twice daily", "duration": "5 days"}, {"name": "Ambroxol Syrup", "dosage": "10 ml", "frequency": "Three times daily", "duration": "5 days"}], "Stay hydrated and rest."),
    ("Mild persistent asthma (fictional)", [{"name": "Budesonide-Formoterol Inhaler", "dosage": "200 mcg", "frequency": "Twice daily", "duration": "30 days"}, {"name": "Montelukast", "dosage": "10 mg", "frequency": "Once nightly", "duration": "14 days"}], "Rinse mouth after inhaler use."),
    ("Essential hypertension follow-up (fictional)", [{"name": "Amlodipine", "dosage": "5 mg", "frequency": "Once daily", "duration": "30 days"}], "Monitor blood pressure twice weekly."),
    ("Upper respiratory tract infection (fictional)", [{"name": "Paracetamol", "dosage": "500 mg", "frequency": "As needed (max 3/day)", "duration": "3 days"}, {"name": "Cetirizine", "dosage": "10 mg", "frequency": "Once nightly", "duration": "5 days"}], "Warm saline gargles twice daily."),
    ("Allergic rhinitis & sinusitis (fictional)", [{"name": "Fluticasone Nasal Spray", "dosage": "2 sprays/nostril", "frequency": "Once daily", "duration": "14 days"}], "Avoid dust exposure."),
]

SAMPLE_REVIEWS = [
    (5, "Very attentive and explained the X-ray findings clearly (fictional review)."),
    (5, "Punctual consultation and helpful follow-up plan (fictional review)."),
    (4, "Clear guidance and minimal wait time (fictional review)."),
    (5, "Took time to answer all my questions patiently (fictional review)."),
    (4, "Professional and thorough checkup (fictional review)."),
]


def main() -> None:
    db = SessionLocal()
    try:
        pw = hash_password("DemoPass@123")
        created_patients = []

        for idx, (email, name, gender, blood, city, allergies) in enumerate(FICTIONAL_PATIENTS):
            u = db.query(User).filter(User.email == email).first()
            if not u:
                u = User(
                    email=email,
                    password_hash=pw,
                    role="patient",
                    full_name=name,
                    phone=f"+91-9000002{idx:03d}",
                    is_active=True,
                )
                db.add(u)
                db.flush()
                p = PatientProfile(
                    user_id=u.id,
                    gender=gender,
                    blood_group=blood,
                    city=city,
                    allergies=allergies,
                    medical_history_notes="Fictional patient record for development testing.",
                )
                db.add(p)
                db.flush()
            else:
                p = db.query(PatientProfile).filter(PatientProfile.user_id == u.id).first()
            created_patients.append((u, p))

        doctors = (
            db.query(DoctorProfile, User)
            .join(User, DoctorProfile.user_id == User.id)
            .filter(DoctorProfile.verification_status == "verified", User.is_active == True)
            .all()
        )
        if not doctors:
            print("No verified doctors found.")
            return

        now = datetime.now(timezone.utc)
        existing_demo_tag = "Fictional seeded consultation"
        if db.query(Appointment).filter(Appointment.reason.like(f"{existing_demo_tag}%")).count() > 0:
            print("Demo activity already seeded.")
            db.commit()
            return

        apt_count = 0
        pay_count = 0
        rx_count = 0
        rev_count = 0

        for idx, (p_user, p_prof) in enumerate(created_patients):
            doc_prof, doc_user = doctors[idx % len(doctors)]
            doc_prof2, doc_user2 = doctors[(idx + 3) % len(doctors)]

            # 1. Completed past appointment + confirmed payment + receipt + prescription + review
            past_start = now - timedelta(days=idx + 1, hours=2)
            apt1 = Appointment(
                patient_id=p_prof.id,
                doctor_id=doc_prof.id,
                scheduled_start=past_start,
                scheduled_end=past_start + timedelta(minutes=30),
                consultation_type="online" if idx % 2 == 0 else "offline",
                status="completed",
                fee_amount=doc_prof.consultation_fee,
                reason=f"{existing_demo_tag} #{idx + 1}",
            )
            db.add(apt1)
            db.flush()
            apt_count += 1

            method = "online_gateway" if idx % 2 == 0 else "offline_cash"
            pay1 = Payment(
                appointment_id=apt1.id,
                patient_id=p_prof.id,
                amount=doc_prof.consultation_fee,
                currency="INR",
                payment_method=method,
                gateway_name="sandbox_gateway" if method == "online_gateway" else "offline_desk",
                gateway_reference=f"demo_{apt1.id}_{uuid.uuid4().hex[:10]}",
                status="confirmed",
                paid_at=past_start,
            )
            db.add(pay1)
            db.flush()
            pay_count += 1

            rcpt_num = f"RCPT-{pay1.id:06d}-{uuid.uuid4().hex[:6].upper()}"
            rcpt_html = render_receipt_html(
                receipt_number=rcpt_num,
                patient_name=p_user.full_name,
                doctor_name=doc_user.full_name,
                appointment_id=apt1.id,
                amount=f"{pay1.amount:.2f}",
                currency=pay1.currency,
                payment_method=pay1.payment_method,
                gateway_reference=pay1.gateway_reference,
                paid_at=past_start,
            )
            rcpt_path = save_generated_document("receipts", f"{rcpt_num}.html", rcpt_html)
            db.add(Receipt(payment_id=pay1.id, receipt_number=rcpt_num, document_path=str(rcpt_path), issued_at=past_start))

            diag, meds, instr = SAMPLE_PRESCRIPTIONS[idx % len(SAMPLE_PRESCRIPTIONS)]
            rx = Prescription(
                doctor_id=doc_prof.id,
                patient_id=p_prof.id,
                appointment_id=apt1.id,
                diagnosis_summary=diag,
                medications_json=meds,
                instructions=instr,
                issued_at=past_start + timedelta(minutes=30),
            )
            db.add(rx)
            db.flush()
            rx_html = render_prescription_html(
                prescription_id=rx.id,
                doctor_name=doc_user.full_name,
                doctor_qualifications=doc_prof.qualifications,
                doctor_specialization=doc_prof.specialization,
                patient_name=p_user.full_name,
                issued_at=rx.issued_at,
                diagnosis_summary=diag,
                medications=meds,
                instructions=instr,
            )
            rx_path = save_generated_document("prescriptions", f"prescription_{rx.id}.html", rx_html)
            rx.document_path = str(rx_path)
            rx_count += 1

            rating_val, rev_text = SAMPLE_REVIEWS[idx % len(SAMPLE_REVIEWS)]
            db.add(
                DoctorReview(
                    patient_id=p_prof.id,
                    doctor_id=doc_prof.id,
                    appointment_id=apt1.id,
                    rating=rating_val,
                    review_text=rev_text,
                )
            )
            rev_count += 1

            # 2. Today's / upcoming appointment + confirmed or pending payment
            today_start = now.replace(hour=10 + (idx % 6), minute=0, second=0, microsecond=0)
            apt2 = Appointment(
                patient_id=p_prof.id,
                doctor_id=doc_prof2.id,
                scheduled_start=today_start,
                scheduled_end=today_start + timedelta(minutes=30),
                consultation_type="online" if idx % 3 != 0 else "offline",
                status="confirmed" if idx < 7 else "requested",
                fee_amount=doc_prof2.consultation_fee,
                reason=f"{existing_demo_tag} (today) #{idx + 1}",
            )
            db.add(apt2)
            db.flush()
            apt_count += 1

            if idx < 8:
                pay2 = Payment(
                    appointment_id=apt2.id,
                    patient_id=p_prof.id,
                    amount=doc_prof2.consultation_fee,
                    currency="INR",
                    payment_method="online_gateway" if idx % 2 == 1 else "offline_card_terminal",
                    gateway_name="sandbox_gateway" if idx % 2 == 1 else "offline_desk",
                    gateway_reference=f"demo_{apt2.id}_{uuid.uuid4().hex[:10]}",
                    status="confirmed" if idx < 6 else "pending",
                    paid_at=now if idx < 6 else None,
                )
                db.add(pay2)
                db.flush()
                pay_count += 1

        # Recalculate doctor average ratings
        for doc_prof, _ in doctors:
            avg, cnt = (
                db.query(func.avg(DoctorReview.rating), func.count(DoctorReview.id))
                .filter(DoctorReview.doctor_id == doc_prof.id)
                .first()
            )
            if cnt and cnt > 0:
                doc_prof.average_rating = Decimal(str(round(float(avg), 2)))
                doc_prof.total_reviews = int(cnt)

        db.commit()
        print(
            f"Seeded {len(created_patients)} patients, {apt_count} appointments, "
            f"{pay_count} payments, {rx_count} prescriptions, and {rev_count} reviews."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
