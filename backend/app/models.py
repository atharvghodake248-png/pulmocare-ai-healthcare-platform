"""SQLAlchemy ORM models matching database/schema.sql."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


# Use Integer for SQLite compatibility in tests while mapping cleanly to BIGINT in MySQL
IDType = BigInteger().with_variant(Integer, "sqlite")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(
        Enum("admin", "doctor", "patient", name="user_role_enum"),
        nullable=False,
        default="patient",
    )
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    patient_profile: Mapped[Optional["PatientProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    doctor_profile: Mapped[Optional["DoctorProfile"]] = relationship(
        back_populates="user",
        uselist=False,
        foreign_keys="DoctorProfile.user_id",
        cascade="all, delete-orphan",
    )


class PatientProfile(Base):
    __tablename__ = "patient_profiles"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(
        Enum("male", "female", "other", "prefer_not_to_say", name="gender_enum"), nullable=True
    )
    blood_group: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    emergency_contact_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    emergency_contact_phone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    medical_history_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    allergies: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="patient_profile")


class DoctorProfile(Base):
    __tablename__ = "doctor_profiles"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    qualifications: Mapped[str] = mapped_column(String(255), nullable=False)
    university: Mapped[str] = mapped_column(String(255), nullable=False)
    graduation_year: Mapped[int] = mapped_column(Integer, nullable=False)
    experience_years: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    specialization: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    conditions_treated: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, index=True)
    consultation_fee: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        Enum("pending", "verified", "rejected", name="verification_status_enum"),
        nullable=False,
        default="pending",
    )
    verified_by: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    average_rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), nullable=False, default=Decimal("0.00"))
    total_reviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="doctor_profile", foreign_keys=[user_id])
    availability_slots: Mapped[list["DoctorAvailability"]] = relationship(
        back_populates="doctor", cascade="all, delete-orphan"
    )


class DoctorAvailability(Base):
    __tablename__ = "doctor_availability"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(IDType, ForeignKey("doctor_profiles.id", ondelete="CASCADE"), nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    slot_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    is_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    doctor: Mapped["DoctorProfile"] = relationship(back_populates="availability_slots")


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(IDType, ForeignKey("patient_profiles.id", ondelete="RESTRICT"), nullable=False)
    doctor_id: Mapped[int] = mapped_column(IDType, ForeignKey("doctor_profiles.id", ondelete="RESTRICT"), nullable=False)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    consultation_type: Mapped[str] = mapped_column(
        Enum("online", "offline", name="consultation_type_enum"), nullable=False, default="online"
    )
    status: Mapped[str] = mapped_column(
        Enum("requested", "confirmed", "rejected", "cancelled", "completed", "rescheduled", name="appointment_status_enum"),
        nullable=False,
        default="requested",
    )
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    patient_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    doctor_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    patient: Mapped["PatientProfile"] = relationship()
    doctor: Mapped["DoctorProfile"] = relationship()


class MedicalFile(Base):
    __tablename__ = "medical_files"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    owner_user_id: Mapped[int] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    file_category: Mapped[str] = mapped_column(
        Enum("xray_image", "xray_report", "prescription_doc", "receipt_doc", "other", name="file_category_enum"),
        nullable=False,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    sha256_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class XrayAnalysis(Base):
    __tablename__ = "xray_analyses"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(IDType, ForeignKey("patient_profiles.id", ondelete="CASCADE"), nullable=False)
    medical_file_id: Mapped[int] = mapped_column(IDType, ForeignKey("medical_files.id", ondelete="CASCADE"), nullable=False)
    model_name: Mapped[str] = mapped_column(String(150), nullable=False)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False)
    analysis_status: Mapped[str] = mapped_column(
        Enum("pending", "completed", "model_unavailable", "failed", name="xray_status_enum"),
        nullable=False,
        default="pending",
    )
    predictions_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    top_finding: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    limitations_notice: Mapped[str] = mapped_column(Text, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    report_file_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("medical_files.id", ondelete="SET NULL"), nullable=True)
    analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())

    patient: Mapped["PatientProfile"] = relationship()
    medical_file: Mapped["MedicalFile"] = relationship(foreign_keys=[medical_file_id])


class ChatConversation(Base):
    __tablename__ = "chat_conversations"
    __table_args__ = (
        UniqueConstraint("conversation_type", "patient_user_id", "doctor_user_id", name="uq_direct_chat"),
    )

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    conversation_type: Mapped[str] = mapped_column(
        Enum("ai_chatbot", "doctor_patient", name="conv_type_enum"), nullable=False
    )
    patient_user_id: Mapped[int] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    doctor_user_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, default="Health Consultation")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(
        IDType, ForeignKey("chat_conversations.id", ondelete="CASCADE"), nullable=False
    )
    sender_role: Mapped[str] = mapped_column(
        Enum("patient", "doctor", "assistant", "system", name="sender_role_enum"), nullable=False
    )
    sender_user_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    recipient_user_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_urgent_flagged: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class Prescription(Base):
    __tablename__ = "prescriptions"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    doctor_id: Mapped[int] = mapped_column(IDType, ForeignKey("doctor_profiles.id", ondelete="RESTRICT"), nullable=False)
    patient_id: Mapped[int] = mapped_column(IDType, ForeignKey("patient_profiles.id", ondelete="RESTRICT"), nullable=False)
    appointment_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("appointments.id", ondelete="SET NULL"), nullable=True)
    diagnosis_summary: Mapped[str] = mapped_column(Text, nullable=False)
    medications_json: Mapped[list] = mapped_column(JSON, nullable=False)
    instructions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    document_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    appointment_id: Mapped[int] = mapped_column(IDType, ForeignKey("appointments.id", ondelete="RESTRICT"), nullable=False)
    patient_id: Mapped[int] = mapped_column(IDType, ForeignKey("patient_profiles.id", ondelete="RESTRICT"), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    payment_method: Mapped[str] = mapped_column(
        Enum("online_gateway", "offline_cash", "offline_card_terminal", name="payment_method_enum"), nullable=False
    )
    gateway_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    gateway_reference: Mapped[Optional[str]] = mapped_column(String(150), unique=True, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("pending", "confirmed", "failed", "refunded", name="payment_status_enum"),
        nullable=False,
        default="pending",
    )
    confirmed_by_user_id: Mapped[Optional[int]] = mapped_column(
        IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Receipt(Base):
    __tablename__ = "receipts"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    payment_id: Mapped[int] = mapped_column(IDType, ForeignKey("payments.id", ondelete="CASCADE"), unique=True, nullable=False)
    receipt_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    document_path: Mapped[str] = mapped_column(String(500), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class DoctorReview(Base):
    __tablename__ = "doctor_reviews"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(IDType, ForeignKey("patient_profiles.id", ondelete="CASCADE"), nullable=False)
    doctor_id: Mapped[int] = mapped_column(IDType, ForeignKey("doctor_profiles.id", ondelete="CASCADE"), nullable=False)
    appointment_id: Mapped[int] = mapped_column(IDType, ForeignKey("appointments.id", ondelete="CASCADE"), unique=True, nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    review_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(IDType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False, default="general")
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(IDType, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(IDType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_table: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    details_json: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, server_default=func.now())
