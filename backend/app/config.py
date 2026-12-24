"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "PulmoCare AI Healthcare Platform"
    APP_ENV: str = "development"
    APP_TIMEZONE: str = "Asia/Kolkata"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    RATE_LIMIT_PER_MINUTE: int = 120

    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "healthcare_user"
    MYSQL_PASSWORD: str = ""
    MYSQL_DATABASE: str = "healthcare_platform"
    DATABASE_URL: str = ""
    AUTO_CREATE_TABLES: bool = False

    STORAGE_ROOT: str = "./storage"

    # PyTorch ConvNeXtV2-Tiny X-Ray model settings
    XRAY_MODEL_PATH: str = ""
    XRAY_MODEL_URL: str = ""
    XRAY_MODEL_NAME: str = "convnextv2_tiny.fcmae_ft_in22k_in1k"
    XRAY_IMAGE_SIZE: int = 224
    XRAY_DEVICE: str = "auto"

    # PyTorch DenseNet121 X-Ray model settings (optional second model)
    DENSENET_MODEL_PATH: str = ""
    DENSENET_MODEL_URL: str = ""
    DENSENET_MODEL_NAME: str = "densenet121"

    # Groq Chatbot settings
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_TIMEOUT_SECONDS: int = 30

    # Payment Gateway settings
    PAYMENT_MODE: str = "sandbox"  # sandbox | stripe
    PAYMENT_CURRENCY: str = "INR"
    PAYMENT_WEBHOOK_SECRET: str = "dev-sandbox-webhook-secret"
    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        user = quote_plus(self.MYSQL_USER)
        password = quote_plus(self.MYSQL_PASSWORD)
        return (
            f"mysql+pymysql://{user}:{password}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
            "?charset=utf8mb4"
        )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.BACKEND_CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        return Path(self.STORAGE_ROOT).resolve()


@lru_cache()
def get_settings() -> Settings:
    return Settings()
