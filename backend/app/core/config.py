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
    cookie_secure: bool = False

    s3_bucket: str = ""
    s3_endpoint: str = ""
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_region: str = "us-east-1"


settings = Settings()
