"""Authentication and profile routes (public registration is Patient-only)."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import PatientProfile, User
from app.schemas import (
    AuthResponse,
    LoginRequest,
    PatientProfileOut,
    PatientProfileUpdate,
    RegisterPatientRequest,
    UserOut,
)
from app.security import (
    bearer_scheme,
    check_rate_limit,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    require_roles,
    revoke_token_jti,
    verify_password,
)
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_patient(
    payload: RegisterPatientRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Public registration always creates a Patient account. Admin and Doctor cannot be self-registered."""
    check_rate_limit(request)
    existing = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        role="patient",
        full_name=payload.full_name.strip(),
        phone=payload.phone,
        is_active=True,
    )
    db.add(user)
    db.flush()

    profile = PatientProfile(
        user_id=user.id,
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        city=payload.city,
    )
    db.add(profile)
    record_audit_log(
        db,
        actor_user_id=user.id,
        action="patient_registered",
        target_table="users",
        target_id=user.id,
        request=request,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(user, jti=uuid.uuid4().hex)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    check_rate_limit(request)
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated or awaiting admin verification.",
        )

    token = create_access_token(user, jti=uuid.uuid4().hex)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
):
    if credentials:
        payload = decode_access_token(credentials.credentials)
        revoke_token_jti(payload.get("jti"))
    return {"message": "Signed out successfully."}


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.get("/patient-profile", response_model=PatientProfileOut)
def get_my_patient_profile(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not profile:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return PatientProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        blood_group=profile.blood_group,
        address=profile.address,
        city=profile.city,
        emergency_contact_name=profile.emergency_contact_name,
        emergency_contact_phone=profile.emergency_contact_phone,
        medical_history_notes=profile.medical_history_notes,
        allergies=profile.allergies,
    )


@router.put("/patient-profile", response_model=PatientProfileOut)
def update_my_patient_profile(
    payload: PatientProfileUpdate,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    profile = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not profile:
        profile = PatientProfile(user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.phone is not None:
        current_user.phone = payload.phone

    for field in (
        "date_of_birth",
        "gender",
        "blood_group",
        "address",
        "city",
        "emergency_contact_name",
        "emergency_contact_phone",
        "medical_history_notes",
        "allergies",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val)

    db.commit()
    db.refresh(profile)
    return PatientProfileOut(
        id=profile.id,
        user_id=profile.user_id,
        full_name=current_user.full_name,
        email=current_user.email,
        phone=current_user.phone,
        date_of_birth=profile.date_of_birth,
        gender=profile.gender,
        blood_group=profile.blood_group,
        address=profile.address,
        city=profile.city,
        emergency_contact_name=profile.emergency_contact_name,
        emergency_contact_phone=profile.emergency_contact_phone,
        medical_history_notes=profile.medical_history_notes,
        allergies=profile.allergies,
    )
