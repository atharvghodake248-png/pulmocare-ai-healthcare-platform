"""Bulk seed 105 patients, 22 additional doctors across specializations, and activity records."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func

from app.database import SessionLocal
from app.models import (
    Appointment,
    DoctorAvailability,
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

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Ayaan", "Krishna", "Ishaan",
    "Ananya", "Diya", "Saanvi", "Aadhya", "Pari", "Myra", "Ira", "Riya", "Kavya", "Meera",
    "Rohan", "Kabir", "Nikhil", "Siddharth", "Karan", "Varun", "Pranav", "Harsh", "Dev", "Manav",
    "Neha", "Pooja", "Sneha", "Tanvi", "Shruti", "Nisha", "Aarohi", "Tara", "Sana", "Zara",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Mehta", "Nair", "Iyer", "Reddy", "Kulkarni", "Desai", "Joshi",
    "Kapoor", "Malhotra", "Bose", "Chatterjee", "Banerjee", "Sen", "Rao", "Menon", "Singh", "Khan",
]

CITIES = ["Bengaluru", "Mumbai", "Delhi", "Pune", "Hyderabad", "Chennai", "Kolkata", "Ahmedabad", "Jaipur", "Kochi", "Lucknow", "Chandigarh"]
BLOOD_GROUPS = ["O+", "A+", "B+", "AB+", "O-", "A-", "B-", "AB-"]
GENDERS = ["male", "female", "other"]
ALLERGIES = ["None reported", "Dust allergy", "Pollen allergy", "Penicillin", "Sulfa drugs", "Shellfish", "Lactose intolerance"]

EXTRA_DOCTORS = [
    ("dr.urology1@pulmocare.local", "Dr. Raghavendra Rao", "MBBS, MCh (Urology)", "AIIMS Delhi", 2012, 12, "Urology", "Kidney Stones, Urinary Tract Care, Prostate Health", "Hyderabad", 1000, 4.8),
    ("dr.gynec1@pulmocare.local", "Dr. Sunita Deshmukh", "MBBS, MD (OBG)", "KEM Mumbai", 2011, 13, "Gynecology", "Women's Health, Prenatal Care, PCOS", "Mumbai", 900, 4.9),
    ("dr.hema1@pulmocare.local", "Dr. Pranav Kulkarni", "MBBS, DM (Hematology)", "CMC Vellore", 2014, 10, "Hematology", "Anemia, Clotting Disorders, Blood Screening", "Pune", 1250, 4.7),
    ("dr.infect1@pulmocare.local", "Dr. Farah Siddiqui", "MBBS, MD (Infectious Disease)", "PGIMER Chandigarh", 2015, 9, "Infectious Disease", "Viral Fevers, Tuberculosis, Pneumonia, Dengue", "Delhi", 850, 4.8),
    ("dr.allergy1@pulmocare.local", "Dr. Karthik Subramanian", "MBBS, MD (Allergy & Immunology)", "JIPMER Puducherry", 2016, 8, "Allergy & Immunology", "Asthma, Allergic Rhinitis, Food Allergies", "Chennai", 750, 4.8),
    ("dr.critical1@pulmocare.local", "Dr. Devika Menon", "MBBS, DM (Critical Care)", "Amrita Institute", 2013, 11, "Critical Care", "Acute Respiratory Distress, Sepsis Recovery, ICU Follow-up", "Kochi", 1300, 4.9),
    ("dr.geriatrics1@pulmocare.local", "Dr. Ashok Chawla", "MBBS, MD (Geriatrics)", "AIIMS Delhi", 2009, 15, "Geriatrics", "Senior Respiratory Care, Mobility, Chronic Care", "Delhi", 700, 4.7),
    ("dr.sports1@pulmocare.local", "Dr. Nikhil Bansal", "MBBS, MS (Sports Medicine)", "MAMC Delhi", 2017, 7, "Sports Medicine", "Ligament Injury, Exercise-Induced Asthma, Rehab", "Bengaluru", 950, 4.6),
    ("dr.pulmo2@pulmocare.local", "Dr. Swati Gokhale", "MBBS, MD (Pulmonary Medicine)", "BJ Medical Pune", 2014, 10, "Pulmonology", "Bronchitis, Sleep Apnea, Chest X-Ray Review", "Pune", 850, 4.8),
    ("dr.cardio2@pulmocare.local", "Dr. Rajeev Krishnan", "MBBS, DM (Cardiology)", "Sri Jayadeva Bengaluru", 2010, 14, "Cardiology", "Chest Pain Evaluation, Heart Failure, ECG Review", "Bengaluru", 1400, 4.9),
    ("dr.neuro2@pulmocare.local", "Dr.Pallavi Sengupta", "MBBS, DM (Neurology)", "IPGMER Kolkata", 2013, 11, "Neurology", "Headache, Stroke Prevention, Epilepsy", "Kolkata", 1150, 4.8),
    ("dr.ortho2@pulmocare.local", "Dr. Manish Tiwari", "MBBS, MS (Orthopedics)", "KGMU Lucknow", 2015, 9, "Orthopedics", "Back Pain, Fracture Care, Joint Replacement", "Lucknow", 800, 4.7),
    ("dr.derm2@pulmocare.local", "Dr. Ritu Agarwal", "MBBS, MD (Dermatology)", "SMS Jaipur", 2016, 8, "Dermatology", "Psoriasis, Hair Loss, Pediatric Skin Care", "Jaipur", 650, 4.8),
    ("dr.ped2@pulmocare.local", "Dr. Sameer Joshi", "MBBS, MD (Pediatrics)", "Grant Medical Mumbai", 2014, 10, "Pediatrics", "Pediatric Cough, Growth Monitoring, Vaccinations", "Mumbai", 600, 4.9),
    ("dr.ent2@pulmocare.local", "Dr. Deepika Nambiar", "MBBS, MS (ENT)", "Madras Medical College", 2017, 7, "ENT", "Vertigo, Chronic Sinusitis, Hearing Evaluation", "Chennai", 700, 4.7),
    ("dr.gastro2@pulmocare.local", "Dr. Tarun Saxena", "MBBS, DM (Gastroenterology)", "SGPGI Lucknow", 2012, 12, "Gastroenterology", "IBS, Fatty Liver, Endoscopy Consultation", "Delhi", 1100, 4.8),
    ("dr.endo2@pulmocare.local", "Dr. Shalini Verma", "MBBS, DM (Endocrinology)", "AIIMS Delhi", 2014, 10, "Endocrinology", "PCOS, Gestational Diabetes, Osteoporosis", "Bengaluru", 1000, 4.9),
    ("dr.onco2@pulmocare.local", "Dr. Gautam Bhatia", "MBBS, DM (Oncology)", "Tata Memorial Mumbai", 2011, 13, "Oncology", "Thoracic Oncology, Lung Nodule Workup, Biopsy Review", "Mumbai", 1600, 4.9),
    ("dr.nephro2@pulmocare.local", "Dr. Rekha Hegde", "MBBS, DM (Nephrology)", "St. John's Bengaluru", 2013, 11, "Nephrology", "CKD Management, Dialysis Care, Electrolyte Balance", "Bengaluru", 1100, 4.7),
    ("dr.psych2@pulmocare.local", "Dr. Kabir Malhotra", "MBBS, MD (Psychiatry)", "NIMHANS Bengaluru", 2015, 9, "Psychiatry", "CBT, Insomnia, Panic Attacks, Wellness", "Delhi", 900, 4.8),
    ("dr.ophth2@pulmocare.local", "Dr. Nandini Iyer", "MBBS, MS (Ophthalmology)", "LV Prasad Hyderabad", 2016, 8, "Ophthalmology", "Retinal Screening, Cataract Evaluation, Dry Eye", "Hyderabad", 700, 4.8),
    ("dr.rheum2@pulmocare.local", "Dr. Vivek Deshpande", "MBBS, DM (Rheumatology)", "KEM Mumbai", 2014, 10, "Rheumatology", "Rheumatoid Arthritis, Interstitial Lung Disease, Gout", "Pune", 1150, 4.7),
]


def main() -> None:
    db = SessionLocal()
    try:
        # 1. Remove "(Fictional)" from existing users for clean display
        for u in db.query(User).filter(User.full_name.like("%(Fictional)%")).all():
            u.full_name = u.full_name.replace(" (Fictional)", "").replace("(Fictional)", "").strip()
        db.flush()

        pw = hash_password("DemoPass@123")
        admin = db.query(User).filter(User.role == "admin").first()
        verifier_id = admin.id if admin else None

        # 2. Seed 22 more doctors
        docs_added = 0
        for idx, (email, name, qual, univ, grad_yr, exp_yr, spec, conds, loc, fee, rating) in enumerate(EXTRA_DOCTORS):
            clean_name = name.replace("Dr.", "Dr. ").replace("Dr.  ", "Dr. ")
            if db.query(User).filter(User.email == email).first():
                continue
            u = User(
                email=email,
                password_hash=pw,
                role="doctor",
                full_name=clean_name,
                phone=f"+91-98100{idx:05d}",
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
                bio=f"Experienced {spec} specialist providing evidence-based online and clinic consultations.",
                verification_status="verified",
                verified_by=verifier_id,
                verified_at=datetime.now(timezone.utc),
                average_rating=Decimal(str(rating)),
                total_reviews=15 + idx,
            )
            db.add(doc)
            db.flush()
            for dow in range(5):
                db.add(DoctorAvailability(
                    doctor_id=doc.id,
                    day_of_week=dow,
                    start_time=datetime.strptime("09:00", "%H:%M").time(),
                    end_time=datetime.strptime("17:00", "%H:%M").time(),
                    slot_duration_minutes=30,
                    is_available=True,
                ))
            docs_added += 1

        # 3. Seed 105 patients
        patients_added = 0
        new_patients = []
        for i in range(1, 106):
            first = FIRST_NAMES[i % len(FIRST_NAMES)]
            last = LAST_NAMES[(i * 3) % len(LAST_NAMES)]
            email = f"{first.lower()}.{last.lower()}.{i}@pulmocare.local"
            if db.query(User).filter(User.email == email).first():
                continue
            u = User(
                email=email,
                password_hash=pw,
                role="patient",
                full_name=f"{first} {last}",
                phone=f"+91-97000{i:05d}",
                is_active=True,
            )
            db.add(u)
            db.flush()
            p = PatientProfile(
                user_id=u.id,
                gender=GENDERS[i % len(GENDERS)],
                blood_group=BLOOD_GROUPS[i % len(BLOOD_GROUPS)],
                city=CITIES[i % len(CITIES)],
                allergies=ALLERGIES[i % len(ALLERGIES)],
                medical_history_notes="Routine preventive health profile.",
            )
            db.add(p)
            db.flush()
            patients_added += 1
            new_patients.append((u, p))

        # 4. Add appointments, confirmed payments, receipts, prescriptions & reviews for first 30 new patients
        all_docs = (
            db.query(DoctorProfile, User)
            .join(User, DoctorProfile.user_id == User.id)
            .filter(DoctorProfile.verification_status == "verified", User.is_active == True)
            .all()
        )
        now = datetime.now(timezone.utc)
        apts_added = 0
        pays_added = 0
        rxs_added = 0
        revs_added = 0

        for idx, (p_user, p_prof) in enumerate(new_patients[:30]):
            doc_prof, doc_user = all_docs[idx % len(all_docs)]
            past = now - timedelta(days=(idx % 14) + 1, hours=idx % 5)
            apt = Appointment(
                patient_id=p_prof.id,
                doctor_id=doc_prof.id,
                scheduled_start=past,
                scheduled_end=past + timedelta(minutes=30),
                consultation_type="online" if idx % 2 == 0 else "offline",
                status="completed",
                fee_amount=doc_prof.consultation_fee,
                reason="Specialist consultation and respiratory evaluation",
            )
            db.add(apt)
            db.flush()
            apts_added += 1

            method = "online_gateway" if idx % 2 == 0 else "offline_cash"
            pay = Payment(
                appointment_id=apt.id,
                patient_id=p_prof.id,
                amount=doc_prof.consultation_fee,
                currency="INR",
                payment_method=method,
                gateway_name="sandbox_gateway" if method == "online_gateway" else "offline_desk",
                gateway_reference=f"bulk_{apt.id}_{uuid.uuid4().hex[:10]}",
                status="confirmed",
                paid_at=past,
            )
            db.add(pay)
            db.flush()
            pays_added += 1

            rcpt_num = f"RCPT-{pay.id:06d}-{uuid.uuid4().hex[:6].upper()}"
            rcpt_html = render_receipt_html(
                receipt_number=rcpt_num,
                patient_name=p_user.full_name,
                doctor_name=doc_user.full_name,
                appointment_id=apt.id,
                amount=f"{pay.amount:.2f}",
                currency=pay.currency,
                payment_method=pay.payment_method,
                gateway_reference=pay.gateway_reference,
                paid_at=past,
            )
            rcpt_path = save_generated_document("receipts", f"{rcpt_num}.html", rcpt_html)
            db.add(Receipt(payment_id=pay.id, receipt_number=rcpt_num, document_path=str(rcpt_path), issued_at=past))

            meds = [{"name": "Azithromycin", "dosage": "500 mg", "frequency": "Once daily", "duration": "3 days"}]
            rx = Prescription(
                doctor_id=doc_prof.id,
                patient_id=p_prof.id,
                appointment_id=apt.id,
                diagnosis_summary="Mild lower respiratory tract inflammation",
                medications_json=meds,
                instructions="Complete course and hydrate well.",
                issued_at=past + timedelta(minutes=30),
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
                diagnosis_summary=rx.diagnosis_summary,
                medications=meds,
                instructions=rx.instructions,
            )
            rx_path = save_generated_document("prescriptions", f"prescription_{rx.id}.html", rx_html)
            rx.document_path = str(rx_path)
            rxs_added += 1

            db.add(DoctorReview(
                patient_id=p_prof.id,
                doctor_id=doc_prof.id,
                appointment_id=apt.id,
                rating=5 if idx % 3 != 0 else 4,
                review_text="Clear explanation and smooth consultation experience.",
            ))
            revs_added += 1

        # Refresh doctor ratings
        for doc_prof, _ in all_docs:
            avg, cnt = (
                db.query(func.avg(DoctorReview.rating), func.count(DoctorReview.id))
                .filter(DoctorReview.doctor_id == doc_prof.id)
                .first()
            )
            if cnt and cnt > 0:
                doc_prof.average_rating = Decimal(str(round(float(avg), 2)))
                doc_prof.total_reviews = int(cnt)

        db.commit()
        total_patients = db.query(func.count(PatientProfile.id)).scalar()
        total_doctors = db.query(func.count(DoctorProfile.id)).scalar()
        print(
            f"Added {patients_added} patients (total={total_patients}), "
            f"{docs_added} doctors (total={total_doctors}), "
            f"{apts_added} appointments, {pays_added} confirmed payments, "
            f"{rxs_added} prescriptions, {revs_added} reviews."
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()
