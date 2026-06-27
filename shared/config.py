from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[1]
_ENV_FILE = _REPO_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:8000"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    supabase_url: str = ""
    supabase_service_role_key: str = ""

    auth_jwt_secret: str = ""
    auth_jwt_ttl_seconds: int = 1800

    resend_api_key: str = ""
    auth_email_from: str = "onboarding@resend.dev"

    google_client_id: str = ""
    google_client_secret: str = ""
    auth_oauth_callback_url: str = "http://localhost:8000/api/auth/oauth/callback"
    auth_frontend_base_url: str = "http://localhost:5173"

    max_sessions_per_user: int = 5

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
