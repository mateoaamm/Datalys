"""Configuracion de la aplicacion leida desde el entorno."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Datalys"

    # Limites del MVP (procesamiento sincrono). Suben cuando se agregue la cola.
    max_rows: int = 50_000
    max_file_mb: int = 10

    # IA: si no hay clave, la narracion usa un fallback determinista por plantilla.
    anthropic_api_key: str | None = None
    narration_model: str = "claude-sonnet-4-6"

    # Marca/branding del reporte
    brand_name: str = "Datalys"
    brand_primary: str = "#1E3A5F"  # azul oscuro corporativo


@lru_cache
def get_settings() -> Settings:
    return Settings()
