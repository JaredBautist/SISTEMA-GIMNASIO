"""Configuración central del backend mediante variables de entorno."""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Sistema Gestión Gimnasio API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://gym_user:gym_dev_password@localhost:5439/gym_db"

    jwt_secret_key: str = Field(
        default="dev_only_replace_with_32_byte_hex_secret_key_0123456789abcdef",
        min_length=32,
    )
    jwt_algorithm: str = "HS256"
    jwt_access_expire_min: int = 30
    jwt_refresh_expire_hours: int = 8

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    default_timezone: str = "America/Bogota"

    # Rate limit login (intentos fallidos en ventana de segundos)
    login_max_attempts: int = 5
    login_window_seconds: int = 300

    # Usuario administrador semilla inicial
    initial_admin_username: str = "admin"
    initial_admin_email: str = "admin@gimnasio.local"
    initial_admin_password: str = "Admin1234!"
    initial_admin_full_name: str = "Administrador Principal"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
