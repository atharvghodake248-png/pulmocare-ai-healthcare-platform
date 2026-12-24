"""Groq API AI Healthcare Chatbot Service.

Provides safe, multi-turn general health & wellness assistance:
- Keeps GROQ_API_KEY strictly on the backend.
- Detects potentially urgent/emergency symptoms and advises immediate emergency care.
- Never claims to diagnose, prescribe, or have reviewed X-rays/reports unless verified data is passed.
- Gracefully handles missing API keys, rate limits, and service unavailability.
"""

import re
from dataclasses import dataclass
from typing import Dict, List

import httpx

from app.config import get_settings

HEALTH_SYSTEM_PROMPT = """You are PulmoCare AI, a helpful general health and wellness assistant.
Follow these strict safety rules in every response:
1. Answer general health and wellness questions directly in clear, well-structured, concise language without repeating boilerplate disclaimers like "I am an AI assistant, not a doctor" in every reply (the app UI already displays that notice).
2. NEVER present uncertain information as a confirmed medical diagnosis.
3. NEVER prescribe medications, specify dosages, or instruct a patient to start/stop/change treatment.
4. If the user describes potentially urgent or emergency symptoms (e.g., severe chest pain, difficulty breathing, coughing up blood, sudden weakness/numbness, fainting, severe allergic reaction, suicidal thoughts), immediately advise them to seek emergency medical care (call local emergency services or go to the nearest emergency room) rather than continuing a routine chat.
5. NEVER claim to have reviewed an X-ray, lab report, or medical record unless verified structured data was explicitly provided in the prompt context.
6. Format responses cleanly with short headings and bullet points; avoid wide markdown tables."""

URGENT_PATTERNS = [
    r"\bchest pain\b",
    r"\bpain(ing)?\b.{0,25}\bchest\b",
    r"\bchest\b.{0,25}\bpain(ing)?\b",
    r"\bcrushing pain\b",
    r"\bcan'?t breathe\b",
    r"\bcannot breathe\b",
    r"\bsevere shortness of breath\b",
    r"\bdifficulty breathing\b",
    r"\bcoughing up blood\b",
    r"\bhemoptysis\b",
    r"\bfainting\b",
    r"\bpassed out\b",
    r"\bunconscious\b",
    r"\bsuicid(e|al)\b",
    r"\bself[- ]harm\b",
    r"\bsevere allergic\b",
    r"\bstroke\b",
    r"\bsudden numbness\b",
]

URGENT_CARE_RESPONSE = (
    "⚠️ **Urgent Medical Notice:** Based on what you described, these symptoms may require "
    "immediate medical attention. Please **call your local emergency number (e.g., 112 / 911)** "
    "or go to the nearest emergency department right away. Do not wait for a routine online "
    "consultation or rely on an AI assistant for urgent symptoms."
)


@dataclass
class ChatbotReply:
    content: str
    is_urgent_flagged: bool
    provider_status: str  # "ok" | "unconfigured" | "rate_limited" | "error" | "urgent_override"


def detect_urgent_symptoms(text: str) -> bool:
    lowered = text.lower()
    return any(re.search(pattern, lowered) for pattern in URGENT_PATTERNS)


def generate_chatbot_reply(history: List[Dict[str, str]], user_message: str) -> ChatbotReply:
    if detect_urgent_symptoms(user_message):
        return ChatbotReply(
            content=URGENT_CARE_RESPONSE,
            is_urgent_flagged=True,
            provider_status="urgent_override",
        )

    settings = get_settings()
    api_key = settings.GROQ_API_KEY.strip()
    if not api_key or api_key.startswith("CHANGE_ME"):
        return ChatbotReply(
            content=(
                "The AI Health Assistant is not configured yet because `GROQ_API_KEY` is missing "
                "on the server. Please add a valid Groq API key to `.env` to enable live AI responses. "
                "For personal medical questions, please consult a qualified healthcare professional."
            ),
            is_urgent_flagged=False,
            provider_status="unconfigured",
        )

    messages = [{"role": "system", "content": HEALTH_SYSTEM_PROMPT}]
    for item in history[-12:]:
        role = item.get("role")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": item["content"]})
    messages.append({"role": "user", "content": user_message})

    try:
        with httpx.Client(timeout=settings.GROQ_TIMEOUT_SECONDS) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.4,
                    "max_tokens": 700,
                },
            )
    except httpx.TimeoutException:
        return ChatbotReply(
            content=(
                "The AI assistant timed out while contacting the service. Please try again in a moment, "
                "or book a consultation with a verified doctor if you need timely medical advice."
            ),
            is_urgent_flagged=False,
            provider_status="error",
        )
    except Exception:
        return ChatbotReply(
            content=(
                "The AI assistant is temporarily unavailable. Please try again later or consult a "
                "qualified healthcare professional."
            ),
            is_urgent_flagged=False,
            provider_status="error",
        )

    if resp.status_code == 429:
        return ChatbotReply(
            content=(
                "The AI assistant is currently experiencing high demand (rate limit reached). "
                "Please wait a short moment and try again."
            ),
            is_urgent_flagged=False,
            provider_status="rate_limited",
        )

    if resp.status_code >= 400:
        return ChatbotReply(
            content=(
                "The AI assistant encountered an upstream service error and could not respond. "
                "Please try again later or consult a doctor."
            ),
            is_urgent_flagged=False,
            provider_status="error",
        )

    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        return ChatbotReply(
            content="No response was returned by the AI service. Please try again.",
            is_urgent_flagged=False,
            provider_status="error",
        )

    text = choices[0].get("message", {}).get("content", "").strip()
    if not text:
        text = "I could not generate a response. Please rephrase your question or consult a doctor."

    return ChatbotReply(content=text, is_urgent_flagged=False, provider_status="ok")
