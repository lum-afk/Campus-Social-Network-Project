"""Application settings, read from environment variables or the backend/.env file."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """All settings Sila needs. See .env.example for a description of each one."""

    model_config = SettingsConfigDict(env_file=".env")

    # Database: a SQLite file in the backend folder.
    database_url: str = "sqlite:///./sila.db"

    # Login tokens (used by the auth feature).
    secret_key: str = "change-me-in-your-env-file"
    access_token_minutes: int = 60

    # Accounts: only these university email domains may register.
    allowed_email_domains: str = "university.example"

    # AI feature. Optional on purpose: the rest of Sila must start and work
    # when no model is configured or reachable.
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: float = 20.0

    @property
    def ai_enabled(self) -> bool:
        """True when a model is configured. The AI feature checks this before calling it."""
        return bool(self.llm_base_url and self.llm_model)


settings = Settings()
