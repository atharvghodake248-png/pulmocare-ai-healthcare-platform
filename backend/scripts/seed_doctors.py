"""Idempotent script to seed 15 fictional doctors across diverse specializations."""

from datetime import datetime, timezone
from decimal import Decimal

from app.database import SessionLocal
from app.models import DoctorAvailability, DoctorProfile, User
from app.security import hash_password

FICTIONAL_DOCTORS = [
    ("dr.kapoor@pulmocare.local", "Dr. Vikram Kapoor (Fictional)", "MBBS, MD (Pulmonology)", "AIIMS Delhi", 2012, 12, "Pulmonology", "Asthma, COPD, Pneumonia, Pleural Effusion", "Delhi", 900, 4.9),
    ("dr.nair@pulmocare.local", "Dr. Ananya Nair (Fictional)", "MBBS, DM (Cardiology)", "CMC Vellore", 2011, 13, "Cardiology", "Hypertension, Cardiomegaly, Arrhythmia, Chest Pain", "Kochi", 1200, 4.8),
    ("dr.desai@pulmocare.local", "Dr. Kabir Desai (Fictional)", "MBBS, MD (General Medicine)", "KEM Mumbai", 2015, 9, "Internal Medicine", "Fever, Respiratory Infections, Diabetes, Thyroid", "Mumbai", 650, 4.7),
    ("dr.iyer@pulmocare.local", "Dr. Meera Iyer (Fictional)", "MBBS, DM (Neurology)", "NIMHANS Bengaluru", 2013, 11, "Neurology", "Migraine, Back-of-Headache, Vertigo, Neuropathy", "Bengaluru", 1100, 4.9),
    ("dr.singh@pulmocare.local", "Dr. Arjun Singh (Fictional)", "MBBS, MS (Orthopedics)", "PGIMER Chandigarh", 2014, 10, "Orthopedics", "Joint Pain, Rib Trauma, Spine Care, Arthritis", "Chandigarh", 850, 4.6),
    ("dr.reddy@pulmocare.local", "Dr. Kavya Reddy (Fictional)", "MBBS, MD (Dermatology)", "Osmania Medical College", 2017, 7, "Dermatology", "Eczema, Skin Allergies, Acne, Fungal Infections", "Hyderabad", 600, 4.8),
    ("dr.bose@pulmocare.local", "Dr. Siddharth Bose (Fictional)", "MBBS, MD (Pediatrics)", "IPGMER Kolkata", 2014, 10, "Pediatrics", "Childhood Asthma, Cough, Fever, Immunization", "Kolkata", 550, 4.9),
    ("dr.joshi@pulmocare.local", "Dr. Neha Joshi (Fictional)", "MBBS, MS (ENT)", "BJ Medical College Pune", 2016, 8, "ENT", "Sinusitis, Sore Throat, Tonsillitis, Ear Pain", "Pune", 700, 4.7),
    ("dr.malhotra@pulmocare.local", "Dr. Rhea Malhotra (Fictional)", "MBBS, DM (Gastroenterology)", "Maulana Azad Medical College", 2012, 12, "Gastroenterology", "Acid Reflux, Hiatal Hernia, Gastritis, Liver Care", "Delhi", 1000, 4.8),
    ("dr.kulkarni@pulmocare.local", "Dr. Omkar Kulkarni (Fictional)", "MBBS, DM (Endocrinology)", "Grant Medical College", 2015, 9, "Endocrinology", "Diabetes, Thyroid Disorders, Metabolic Syndrome", "Pune", 950, 4.7),
    ("dr.chatterjee@pulmocare.local", "Dr. Tanvi Chatterjee (Fictional)", "MBBS, DM (Medical Oncology)", "Tata Memorial Centre", 2011, 13, "Oncology", "Lung Nodules, Thoracic Masses, Preventive Screening", "Mumbai", 1500, 4.9),
    ("dr.rao@pulmocare.local", "Dr. Harish Rao (Fictional)", "MBBS, DM (Nephrology)", "Kasturba Medical College", 2013, 11, "Nephrology", "Kidney Health, Edema Management, Hypertension", "Bengaluru", 1050, 4.6),
    ("dr.khan@pulmocare.local", "Dr. Zara Khan (Fictional)", "MBBS, MD (Psychiatry)", "King George Medical University", 2016, 8, "Psychiatry", "Stress, Sleep Disorders, Anxiety, Burnout", "Lucknow", 800, 4.8),
    ("dr.menon@pulmocare.local", "Dr. Vivek Menon (Fictional)", "MBBS, MS (Ophthalmology)", "Sankara Nethralaya", 2015, 9, "Ophthalmology", "Eye Strain, Vision Check, Dry Eyes, Glaucoma", "Chennai", 650, 4.7),
    ("dr.banerjee@pulmocare.local", "Dr. Ishaan Banerjee (Fictional)", "MBBS, DM (Rheumatology)", "JIPMER Puducherry", 2014, 10, "Rheumatology", "Fibrosis-Related Autoimmune Care, Lupus, Arthritis", "Chennai", 1100, 4.8),
]


def main() -> None:
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.role == "admin").first()
        verifier_id = admin.id if admin else None
        pw_hash = hash_password("DemoPass@123")
        added = 0

        for idx, (email, name, qual, univ, grad_yr, exp_yr, spec, conds, loc, fee, rating) in enumerate(FICTIONAL_DOCTORS):
            if db.query(User).filter(User.email == email).first():
                continue

            u = User(
                email=email,
                password_hash=pw_hash,
                role="doctor",
                full_name=name,
                phone=f"+91-9000001{idx:03d}",
                is_active=True,
            )
            db.add(u)
            db.flush()

            doc = DoctorProfile(
                user_id=u.id,
                qualifications=qual,
                university=univ,
                graduation_year=grad_yr,
                experience_years=exp_yr,
                specialization=spec,
                conditions_treated=conds,
                location=loc,
                consultation_fee=Decimal(str(fee)),
                bio=f"Fictional {spec} specialist available for online and in-clinic consultations.",
                verification_status="verified",
                verified_by=verifier_id,
                verified_at=datetime.now(timezone.utc),
                average_rating=Decimal(str(rating)),
                total_reviews=12 + idx,
            )
            db.add(doc)
            db.flush()

            for dow in (0, 1, 2, 3, 4):
                db.add(
                    DoctorAvailability(
                        doctor_id=doc.id,
                        day_of_week=dow,
                        start_time=datetime.strptime("09:00", "%H:%M").time(),
                        end_time=datetime.strptime("17:00", "%H:%M").time(),
                        slot_duration_minutes=30,
                        is_available=True,
                    )
                )
            added += 1

        db.commit()
        print(f"Seeded {added} new fictional doctors across specializations.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
