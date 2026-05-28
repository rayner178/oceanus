from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Marine Monitoring Platform"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"

    postgres_server: str = "db"
    postgres_port: int = 5432
    postgres_db: str = "marine_monitoring"
    postgres_user: str = "marine_user"
    postgres_password: str = "marine_password"

    database_url: str = (
        "postgresql+asyncpg://marine_user:marine_password@db:5432/marine_monitoring"
    )
    alembic_database_url: str = (
        "postgresql+psycopg://marine_user:marine_password@db:5432/marine_monitoring"
    )

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "RS256"
    jwt_private_key_path: str | None = None
    jwt_public_key_path: str | None = None
    access_token_expire_minutes: int = 30
    refresh_token_expire_minutes: int = 60 * 24 * 7
    
    session_inactivity_timeout: int = 1800  # 30 minutes
    session_absolute_timeout: int = 28800   # 8 hours
    max_active_sessions: int = 10
    
    frontend_origin: str = "http://localhost:3000"

    redis_url: str = "redis://redis:6379/0"
    shared_upload_dir: str = "/shared_uploads"

    # SMTP Configuration
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = False
    smtp_from_email: str = "noreply@fundemar-monitorea.org"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
settings = Settings()

# Fail fast in production if security parameters are weak or unconfigured
if settings.app_env == "production":
    if settings.postgres_password == "marine_password":
        raise ValueError("CRITICAL: Production database password cannot be default 'marine_password'.")
    if settings.jwt_secret_key == "change-me":
        raise ValueError("CRITICAL: Production JWT secret key cannot be default 'change-me'.")
    if not settings.jwt_private_key_path or not settings.jwt_public_key_path:
        raise ValueError("CRITICAL: Production RS256 JWT private and public key paths must be configured.")
