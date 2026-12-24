"""Authorized direct Doctor-Patient chat routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Appointment,
    ChatConversation,
    ChatMessage,
    DoctorProfile,
    Notification,
    PatientProfile,
    User,
)
from app.schemas import DirectChatMessageIn
from app.security import require_roles

router = APIRouter(
    prefix="/api/chat",
    tags=["Direct Chat"],
    dependencies=[Depends(require_roles("patient", "doctor"))],
)


def _verify_relationship(db: Session, patient_user_id: int, doctor_user_id: int) -> bool:
    p = db.query(PatientProfile).filter(PatientProfile.user_id == patient_user_id).first()
    d = db.query(DoctorProfile).filter(DoctorProfile.user_id == doctor_user_id).first()
    if not p or not d:
        return False
    return (
        db.query(Appointment.id)
        .filter(
            Appointment.patient_id == p.id,
            Appointment.doctor_id == d.id,
            Appointment.status.in_(["requested", "confirmed", "rescheduled", "completed"]),
        )
        .first()
        is not None
    )


@router.get("/conversations")
def list_direct_conversations(
    current_user: User = Depends(require_roles("patient", "doctor")),
    db: Session = Depends(get_db),
):
    q = db.query(ChatConversation).filter(ChatConversation.conversation_type == "doctor_patient")
    if current_user.role == "patient":
        q = q.filter(ChatConversation.patient_user_id == current_user.id)
    else:
        q = q.filter(ChatConversation.doctor_user_id == current_user.id)

    convs = q.order_by(ChatConversation.updated_at.desc()).all()
    items = []
    for c in convs:
        peer_id = c.doctor_user_id if current_user.role == "patient" else c.patient_user_id
        peer = db.get(User, peer_id) if peer_id else None
        items.append(
            {
                "id": c.id,
                "peer_user_id": peer_id,
                "peer_name": peer.full_name if peer else "User",
                "title": c.title,
                "updated_at": c.updated_at,
            }
        )
    return {"items": items}


@router.get("/messages/{peer_user_id}")
def get_direct_messages(
    peer_user_id: int,
    current_user: User = Depends(require_roles("patient", "doctor")),
    db: Session = Depends(get_db),
):
    if current_user.role == "patient":
        patient_uid, doctor_uid = current_user.id, peer_user_id
    else:
        patient_uid, doctor_uid = peer_user_id, current_user.id

    if not _verify_relationship(db, patient_uid, doctor_uid):
        raise HTTPException(
            status_code=403,
            detail="Direct chat is only allowed between a patient and doctor with an active or completed appointment.",
        )

    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.conversation_type == "doctor_patient",
            ChatConversation.patient_user_id == patient_uid,
            ChatConversation.doctor_user_id == doctor_uid,
        )
        .first()
    )
    if not conv:
        return {"conversation_id": None, "messages": []}

    # Mark incoming messages as read
    db.query(ChatMessage).filter(
        ChatMessage.conversation_id == conv.id,
        ChatMessage.recipient_user_id == current_user.id,
        ChatMessage.is_read == False,
    ).update({"is_read": True})
    db.commit()

    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return {
        "conversation_id": conv.id,
        "messages": [
            {
                "id": m.id,
                "sender_role": m.sender_role,
                "sender_user_id": m.sender_user_id,
                "content": m.content,
                "is_read": m.is_read,
                "created_at": m.created_at,
            }
            for m in msgs
        ],
    }


@router.post("/send")
def send_direct_message(
    payload: DirectChatMessageIn,
    current_user: User = Depends(require_roles("patient", "doctor")),
    db: Session = Depends(get_db),
):
    if current_user.role == "patient":
        patient_uid, doctor_uid = current_user.id, payload.recipient_user_id
    else:
        patient_uid, doctor_uid = payload.recipient_user_id, current_user.id

    if not _verify_relationship(db, patient_uid, doctor_uid):
        raise HTTPException(
            status_code=403,
            detail="You are not authorized to message this user.",
        )

    conv = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.conversation_type == "doctor_patient",
            ChatConversation.patient_user_id == patient_uid,
            ChatConversation.doctor_user_id == doctor_uid,
        )
        .first()
    )
    if not conv:
        conv = ChatConversation(
            conversation_type="doctor_patient",
            patient_user_id=patient_uid,
            doctor_user_id=doctor_uid,
            title="Doctor-Patient Consultation",
        )
        db.add(conv)
        db.flush()

    msg = ChatMessage(
        conversation_id=conv.id,
        sender_role=current_user.role,
        sender_user_id=current_user.id,
        recipient_user_id=payload.recipient_user_id,
        content=payload.content.strip(),
        is_read=False,
    )
    db.add(msg)
    db.add(
        Notification(
            user_id=payload.recipient_user_id,
            title="New Message",
            message=f"New message from {current_user.full_name}",
            category="chat",
        )
    )
    db.commit()
    db.refresh(msg)
    return {"id": msg.id, "conversation_id": conv.id, "created_at": msg.created_at}
