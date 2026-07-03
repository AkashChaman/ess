from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str

    jwt_secret: str
    jwt_refresh_secret: str
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    failed_login_lockout_threshold: int = 5
    failed_login_lockout_minutes: int = 15
    password_reset_token_expire_minutes: int = 30

    frontend_url: str = "http://localhost:3000"
    # False only for local dev; render.yaml sets this to true in production.
    cookie_secure: bool = False

    s3_bucket: str = ""
    s3_endpoint: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "us-east-1"

    @field_validator("jwt_secret", "jwt_refresh_secret")
    @classmethod
    def _no_placeholder_secrets(cls, v: str, info: object) -> str:
        if v in ("change-me-in-production", "change-me-too-in-production", ""):
            field = getattr(info, "field_name", "jwt_secret")
            raise ValueError(
                f"{field} is set to a placeholder value. "
                "Generate a real secret with: python -c \"import secrets; print(secrets.token_hex(64))\""
            )
        return v

    @model_validator(mode="after")
    def _warn_insecure_cookie(self) -> "Settings":
        if not self.cookie_secure and self.frontend_url.startswith("https://"):
            import warnings
            warnings.warn(
                "COOKIE_SECURE=false but FRONTEND_URL is https://. "
                "Set COOKIE_SECURE=true in production.",
                stacklevel=2,
            )
        return self


settings = Settings()
