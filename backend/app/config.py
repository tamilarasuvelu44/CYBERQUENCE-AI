from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_KEY = "dev-only-insecure-key-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"  # development | production
    secret_key: str = DEV_KEY
    database_url: str = "sqlite:///./cyberquence.db"
    direct_url: str = ""
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:5173"
    algorithm: str = "HS256"
    allowed_hosts: str = "localhost,127.0.0.1,testserver"
    cookie_secure: bool | None = None  # None = secure in production, not in development
    auto_create_tables: bool | None = (
        None  # None = on in development, off in production (use Alembic)
    )
    max_failed_logins: int = 5
    lockout_minutes: int = 15
    max_body_mb: int = 30
    purge_interval_hours: int = 6
    audit_retention_days: int = 365
    frontend_dist: str = ""  # folder with the built React app (set in Docker)
    log_level: str = "INFO"
    upstash_redis_rest_url: str = ""
    upstash_redis_rest_token: str = ""
    redis_url: str = ""
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    cloudflare_ai_model: str = "@cf/meta/llama-3.1-8b-instruct"

    @field_validator("database_url", "direct_url")
    @classmethod
    def normalise_db_url(cls, v: str) -> str:
        # Render/Heroku style URLs -> SQLAlchemy + psycopg 3
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix) :]
        return v

    @property
    def migration_database_url(self) -> str:
        return self.direct_url or self.database_url

    @property
    def is_prod(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def secure_cookies(self) -> bool:
        return self.is_prod if self.cookie_secure is None else self.cookie_secure

    @property
    def create_tables(self) -> bool:
        return (
            (not self.is_prod)
            if self.auto_create_tables is None
            else self.auto_create_tables
        )

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def host_list(self) -> list[str]:
        return [h.strip() for h in self.allowed_hosts.split(",") if h.strip()]

    def check_production_ready(self) -> None:
        """Refuse to start in production with unsafe defaults."""
        if self.is_prod:
            if self.secret_key == DEV_KEY or len(self.secret_key) < 32:
                raise RuntimeError(
                    "SECRET_KEY must be set to a random value of at least 32 characters in production."
                )
            if self.database_url.startswith("sqlite"):
                raise RuntimeError(
                    "Use PostgreSQL (DATABASE_URL) in production; SQLite is for local development only."
                )


settings = Settings()
