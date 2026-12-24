"""FastAPI application entrypoint."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import (
    admin,
    auth,
    chat,
    chatbot,
    doctor,
    notifications,
    patient,
    payments,
    prescriptions,
    xray,
)

settings = get_settings()

if settings.AUTO_CREATE_TABLES:
    Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Role-based AI Healthcare Platform with Chest X-Ray Screening & Groq Health Assistant",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(doctor.router)
app.include_router(patient.router)
app.include_router(xray.router)
app.include_router(chatbot.router)
app.include_router(chat.router)
app.include_router(payments.router)
app.include_router(prescriptions.router)
app.include_router(notifications.router)


@app.get("/api/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME, "timezone": settings.APP_TIMEZONE}
