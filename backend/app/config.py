"""Application configuration.

Every value is required and comes from the environment / ``.env`` file.
There are deliberately no hard-coded fallbacks in code: the ``.env.example``
file documents the expected variables.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated application settings loaded from ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str
    debug: bool
    secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    database_url: str
    db_echo: bool
    password_hash_iterations: int
    cors_origins: str
    admin_email: str
    admin_full_name: str
    admin_password: str

    @property
    def cors_origin_list(self) -> list[str]:
        """Comma separated CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()  # type: ignore[call-arg]  # supplied by the environment
