from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Application configuration loaded from environment and root .env."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Hospital Workflow Automation System"
    API_V1_PREFIX: str = "/api/v1"
    DATABASE_URL: str = (
        "postgresql+psycopg://hospital_admin:hospital_secret@127.0.0.1:5436/hospital_ehr"
    )
    JWT_SECRET_KEY: str = "dev-hospital-workflow-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    N8N_WEBHOOK_URL: str = "http://localhost:5678/webhook/patient-intake"
    N8N_SCHEDULING_WEBHOOK_URL: str = "http://localhost:5678/webhook/appointment-scheduling"
    N8N_BILLING_WEBHOOK_URL: str = "http://localhost:5678/webhook/revenue-cycle"
    N8N_CLINICAL_WEBHOOK_URL: str = "http://localhost:5678/webhook/clinical-triage"
    N8N_OPERATIONS_WEBHOOK_URL: str = "http://localhost:5678/webhook/facility-operations"
    N8N_WEBHOOK_SECRET: str = "dev-n8n-webhook-secret"

    BACKEND_PORT: int = 8010
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    UPLOAD_DIR: str = str(ROOT_DIR / "backend" / "uploads")

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
