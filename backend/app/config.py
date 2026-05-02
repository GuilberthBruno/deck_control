from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DECK_", env_file=".env", extra="ignore")

    secret_key: str = "change-me-in-production-use-long-random"
    database_url: str = "sqlite:///./data/deck.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    credentials_path: str = "../secrets/planilha-deck.json"
    spreadsheet_name: str = "Faturamento_Deck"
    spreadsheet_id: str = ""
    bootstrap_admin_email: str = "admin@deck.local"
    bootstrap_admin_password: str = "admin123"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    host: str = "0.0.0.0"
    port: int = 8000
    backup_retention_days: int = 30
    static_dir: str | None = None  # ex.: ../frontend/dist para produção
    drive_backup_folder_id: str = ""  # ID da pasta no Google Drive (opcional)

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlite_path(self) -> Path:
        if self.database_url.startswith("sqlite:///"):
            raw = self.database_url.replace("sqlite:///", "", 1)
            return Path(raw).resolve()
        return Path("deck.db")


@lru_cache
def get_settings() -> Settings:
    return Settings()
