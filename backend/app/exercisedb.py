from __future__ import annotations

from typing import Any

import httpx

from .config import settings


class ExerciseDBClient:
    def __init__(
        self,
        api_key: str | None = None,
        host: str | None = None,
        base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else settings.rapidapi_key
        self.host = host or settings.rapidapi_host
        self.base_url = (base_url or settings.exercisedb_base_url).rstrip("/")
        self.timeout = timeout

    @property
    def headers(self) -> dict[str, str]:
        return {"X-RapidAPI-Key": self.api_key, "X-RapidAPI-Host": self.host}

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        url = f"{self.base_url}{path}"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(url, headers=self.headers, params=params)
            resp.raise_for_status()
            return resp.json()

    def fetch_page(self, offset: int = 0, limit: int = 10) -> list[dict]:
        data = self._get("/exercises", params={"offset": offset, "limit": limit})
        return [self.normalize(item) for item in data]

    def fetch_all(self, max_exercises: int = 0, page_size: int = 10) -> list[dict]:
        out: list[dict] = []
        offset = 0
        while True:
            page = self.fetch_page(offset=offset, limit=page_size)
            if not page:
                break
            out.extend(page)
            if max_exercises and len(out) >= max_exercises:
                return out[:max_exercises]
            if len(page) < page_size:
                break
            offset += page_size
        return out

    @staticmethod
    def normalize(rec: dict) -> dict:
        return {
            "id": str(rec.get("id", "")),
            "name": rec.get("name", ""),
            "bodyPart": rec.get("bodyPart", ""),
            "target": rec.get("target", ""),
            "secondaryMuscles": rec.get("secondaryMuscles") or [],
            "equipment": rec.get("equipment", ""),
            "category": rec.get("category", ""),
            "difficulty": rec.get("difficulty", ""),
            "instructions": rec.get("instructions") or [],
            "description": rec.get("description", ""),
            "gifUrl": rec.get("gifUrl", ""),
        }
