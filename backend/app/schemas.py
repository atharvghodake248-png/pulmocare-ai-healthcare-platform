"""Pydantic v2 request and response schemas."""

from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated, Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

EmailField = Annotated[str, Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)]


# --- Auth & Users ---
class RegisterPatientRequest(BaseModel):
    email: EmailField
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|other|prefer_not_to_say)$")
    city: Optional[str] = Field(None, max_length=100)


class LoginRequest(BaseModel):
    email: EmailField
    password: str = Field(..., min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailField
    role: str
    full_name: str
    phone: Optional[str] = None
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class PatientProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(None, pattern="^(male|female|other|prefer_not_to_say)$")
    blood_group: Optional[str] = Field(None, max_length=10)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=100)
    emergency_contact_name: Optional[str] = Field(None, max_length=150)
    emergency_contact_phone: Optional[str] = Field(None, max_length=30)
    medical_history_notes: Optional[str] = Field(None, max_length=2000)
    allergies: Optional[str] = Field(None, max_length=1000)


class PatientProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = None
    blood_group: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    medical_history_notes: Optional[str] = None
    allergies: Optional[str] = None


# --- Admin Doctor Management ---
class AdminDoctorCreate(BaseModel):
    email: EmailField
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    qualifications: str = Field(..., min_length=2, max_length=255)
    university: str = Field(..., min_length=2, max_length=255)
    graduation_year: int = Field(..., ge=1950, le=2030)
    experience_years: int = Field(0, ge=0, le=70)
    specialization: str = Field(..., min_length=2, max_length=150)
    conditions_treated: Optional[str] = Field(None, max_length=1000)
    location: Optional[str] = Field(None, max_length=150)
    consultation_fee: Decimal = Field(..., ge=0, le=100000)
    bio: Optional[str] = Field(None, max_length=2000)
    verify_immediately: bool = False


class AdminDoctorUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=150)
    phone: Optional[str] = Field(None, max_length=30)
    qualifications: Optional[str] = Field(None, max_length=255)
    university: Optional[str] = Field(None, max_length=255)
    graduation_year: Optional[int] = Field(None, ge=1950, le=2030)
    experience_years: Optional[int] = Field(None, ge=0, le=70)
    specialization: Optional[str] = Field(None, max_length=150)
    conditions_treated: Optional[str] = Field(None, max_length=1000)
    location: Optional[str] = Field(None, max_length=150)
    consultation_fee: Optional[Decimal] = Field(None, ge=0, le=100000)
    bio: Optional[str] = Field(None, max_length=2000)
    is_active: Optional[bool] = None
    verification_status: Optional[str] = Field(None, pattern="^(pending|verified|rejected)$")


class DoctorAvailabilitySlotIn(BaseModel):
    day_of_week: int = Field(..., ge=0, le=6)
    start_time: time
    end_time: time
    slot_duration_minutes: int = Field(30, ge=10, le=120)
    is_available: bool = True

    @field_validator("end_time")
    @classmethod
    def validate_times(cls, v: time, info):
        start = info.data.get("start_time")
        if start and v <= start:
            raise ValueError("end_time must be after start_time")
        return v


class DoctorFeeUpdate(BaseModel):
    consultation_fee: Decimal = Field(..., ge=0, le=100000)
    bio: Optional[str] = Field(None, max_length=2000)
    conditions_treated: Optional[str] = Field(None, max_length=1000)


# --- Appointments ---
class AppointmentCreate(BaseModel):
    doctor_id: int
    scheduled_start: datetime
    duration_minutes: int = Field(30, ge=15, le=120)
    consultation_type: str = Field("online", pattern="^(online|offline)$")
    reason: Optional[str] = Field(None, max_length=1000)
    patient_notes: Optional[str] = Field(None, max_length=2000)


class AppointmentReschedule(BaseModel):
    scheduled_start: datetime
    duration_minutes: int = Field(30, ge=15, le=120)
    reason: Optional[str] = Field(None, max_length=1000)


class DoctorAppointmentAction(BaseModel):
    action: str = Field(..., pattern="^(confirm|reject|complete|reschedule)$")
    scheduled_start: Optional[datetime] = None
    duration_minutes: Optional[int] = Field(30, ge=15, le=120)
    doctor_notes: Optional[str] = Field(None, max_length=2000)


# --- Prescriptions ---
class MedicationItem(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    duration: str = Field(..., min_length=1, max_length=100)
    notes: Optional[str] = Field(None, max_length=300)


class PrescriptionCreate(BaseModel):
    patient_id: int
    appointment_id: Optional[int] = None
    diagnosis_summary: str = Field(..., min_length=2, max_length=2000)
    medications: List[MedicationItem] = Field(..., min_length=1)
    instructions: Optional[str] = Field(None, max_length=2000)


# --- Payments ---
class OnlinePaymentInit(BaseModel):
    appointment_id: int


class SandboxPaymentVerify(BaseModel):
    gateway_reference: str
    outcome: str = Field("succeeded", pattern="^(succeeded|failed)$")
    signature: str


class OfflinePaymentRecord(BaseModel):
    appointment_id: int
    payment_method: str = Field("offline_cash", pattern="^(offline_cash|offline_card_terminal)$")


# --- Reviews ---
class ReviewCreate(BaseModel):
    appointment_id: int
    rating: int = Field(..., ge=1, le=5)
    review_text: Optional[str] = Field(None, max_length=1500)


# --- Chatbot & Direct Chat ---
class ChatbotMessageIn(BaseModel):
    conversation_id: Optional[int] = None
    message: str = Field(..., min_length=1, max_length=4000)
    title: Optional[str] = Field(None, max_length=200)


class DirectChatMessageIn(BaseModel):
    recipient_user_id: int
    content: str = Field(..., min_length=1, max_length=4000)
