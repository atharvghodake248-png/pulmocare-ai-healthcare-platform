"""Programmatic seeder (safe fallback if SQL seed hash differs; sets DemoPass@123 with live bcrypt)."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.database import SessionLocal
from app.models import (
    Appointment,
    DoctorAvailability,
    DoctorProfile,
    DoctorReview,
    PatientProfile,
    User,
)
from app.security import hash_password


def main() -> None:
    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == "admin@pulmocare.local").first():
            print("Seed data already present.")
            return

        pw = hash_password("DemoPass@123")
        admin = User(email="admin@pulmocare.local", password_hash=pw, role="admin", full_name="System Administrator (Demo)", phone="+91-9000000001", is_active=True)
        doc1_u = User(email="dr.mehta@pulmocare.local", password_hash=pw, role="doctor", full_name="Dr. Aarav Mehta (Fictional)", phone="+91-9000000101", is_active=True)
        doc2_u = User(email="dr.sharma@pulmocare.local", password_hash=pw, role="doctor", full_name="Dr. Priya Sharma (Fictional)", phone="+91-9000000102", is_active=True)
        pat1_u = User(email="patient.alex@pulmocare.local", password_hash=pw, role="patient", full_name="Alex Rivera (Fictional)", phone="+91-9000000201", is_active=True)
        db.add_all([admin, doc1_u, doc2_u, pat1_u])
        db.flush()

        doc1 = DoctorProfile(
            user_id=doc1_u.id, qualifications="MBBS, MD (Pulmonary Medicine)", university="AIIMS (Demo)",
            graduation_year=2013, experience_years=11, specialization="Pulmonology",
            conditions_treated="Asthma, Pneumonia, COPD, Chest X-ray Evaluation", location="Bengaluru",
            consultation_fee=Decimal("800.00"), verification_status="verified", verified_by=admin.id,
            verified_at=datetime.now(timezone.utc), average_rating=Decimal("5.00"), total_reviews=1,
        )
        doc2 = DoctorProfile(
            user_id=doc2_u.id, qualifications="MBBS, DNB (Internal Medicine)", university="CMC (Demo)",
            graduation_year=2016, experience_years=8, specialization="Internal Medicine",
            conditions_treated="Fever, Respiratory Infections, Preventive Care", location="Mumbai",
            consultation_fee=Decimal("600.00"), verification_status="verified", verified_by=admin.id,
            verified_at=datetime.now(timezone.utc),
        )
        pat1 = PatientProfile(user_id=pat1_u.id, gender="male", blood_group="O+", city="Bengaluru")
        db.add_all([doc1, doc2, pat1])
        db.flush()

        for dow in range(5):
            db.add(DoctorAvailability(doctor_id=doc1.id, day_of_week=dow, start_time=datetime.strptime("09:00", "%H:%M").time(), end_time=datetime.strptime("13:00", "%H:%M").time(), slot_duration_minutes=30, is_available=True))

        past = datetime.now(timezone.utc) - timedelta(days=2)
        apt = Appointment(patient_id=pat1.id, doctor_id=doc1.id, scheduled_start=past, scheduled_end=past + timedelta(minutes=30), consultation_type="online", status="completed", fee_amount=doc1.consultation_fee, reason="Follow-up consultation (fictional)")
        db.add(apt)
        db.flush()
        db.add(DoctorReview(patient_id=pat1.id, doctor_id=doc1.id, appointment_id=apt.id, rating=5, review_text="Clear and helpful consultation (fictional)."))
        db.commit()
        print("Fictional seed data inserted. Demo password: DemoPass@123")
    finally:
        db.close()


if __name__ == "__main__":
    main()
