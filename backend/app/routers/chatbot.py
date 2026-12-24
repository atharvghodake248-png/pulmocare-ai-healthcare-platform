"""Private AI Health Chatbot routes powered by Groq API."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ChatConversation, ChatMessage, User
from app.schemas import ChatbotMessageIn
from app.security import require_roles
from app.services.groq_chat import generate_chatbot_reply

router = APIRouter(
    prefix="/api/chatbot",
    tags=["AI Health Chatbot"],
    dependencies=[Depends(require_roles("patient"))],
)


@router.get("/conversations")
def list_conversations(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    convs = (
        db.query(ChatConversation)
        .filter(
            ChatConversation.conversation_type == "ai_chatbot",
            ChatConversation.patient_user_id == current_user.id,
        )
        .order_by(ChatConversation.updated_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
            }
            for c in convs
        ]
    }


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: int,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    conv = db.get(ChatConversation, conversation_id)
    if (
        not conv
        or conv.conversation_type != "ai_chatbot"
        or conv.patient_user_id != current_user.id
    ):
        raise HTTPException(status_code=404, detail="Conversation not found.")
    msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return {
        "conversation_id": conv.id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "sender_role": m.sender_role,
                "content": m.content,
                "is_urgent_flagged": m.is_urgent_flagged,
                "created_at": m.created_at,
            }
            for m in msgs
        ],
    }


@router.post("/message")
def send_chatbot_message(
    payload: ChatbotMessageIn,
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    if payload.conversation_id:
        conv = db.get(ChatConversation, payload.conversation_id)
        if (
            not conv
            or conv.conversation_type != "ai_chatbot"
            or conv.patient_user_id != current_user.id
        ):
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        title = (payload.title or payload.message[:50]).strip() or "Health Question"
        conv = ChatConversation(
            conversation_type="ai_chatbot",
            patient_user_id=current_user.id,
            title=title,
        )
        db.add(conv)
        db.flush()

    prev_msgs = (
        db.query(ChatMessage)
        .filter(ChatMessage.conversation_id == conv.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    history = [
        {"role": "user" if m.sender_role == "patient" else "assistant", "content": m.content}
        for m in prev_msgs
    ]

    user_msg = ChatMessage(
        conversation_id=conv.id,
        sender_role="patient",
        sender_user_id=current_user.id,
        content=payload.message.strip(),
        is_read=True,
    )
    db.add(user_msg)

    reply = generate_chatbot_reply(history, payload.message.strip())

    bot_msg = ChatMessage(
        conversation_id=conv.id,
        sender_role="assistant",
        content=reply.content,
        is_urgent_flagged=reply.is_urgent_flagged,
        is_read=True,
    )
    db.add(bot_msg)
    db.commit()

    return {
        "conversation_id": conv.id,
        "provider_status": reply.provider_status,
        "is_urgent_flagged": reply.is_urgent_flagged,
        "reply": reply.content,
    }
