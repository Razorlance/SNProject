from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


    rapidapi_key: str = ""
    rapidapi_host: str = "exercisedb.p.rapidapi.com"
    exercisedb_base_url: str = "https://exercisedb.p.rapidapi.com"


    database_url: str = "sqlite:///./data/app.db"


    seed_snapshot_path: str = "data/exercises_seed.json"

    seed_max_exercises: int = 0


    cors_origins: str = "*"

    @property
    def has_api_key(self) -> bool:
        return bool(self.rapidapi_key.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if raw == "*" or not raw:
            return ["*"]
        return [o.strip() for o in raw.split(",") if o.strip()]


settings = Settings()
