from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    secret_key: str = "dev-only-insecure-key-change-me"
    database_url: str = "sqlite:///./cyberquence.db"
    access_token_minutes: int = 60
    cors_origins: str = "http://localhost:5173"
    algorithm: str = "HS256"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
