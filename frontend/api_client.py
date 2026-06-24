from __future__ import annotations

import os

import requests

BASE_URL = os.environ.get("BACKEND_URL", "http://localhost:8000").rstrip("/")


PUBLIC_API_URL = os.environ.get("PUBLIC_API_URL", "http://localhost:8000").rstrip("/")
TIMEOUT = 30


def _url(path: str) -> str:
    return f"{BASE_URL}{path}"


def image_url(gif_url: str | None) -> str:
    if not gif_url:
        return ""
    if gif_url.startswith("http"):
        return gif_url
    if gif_url.startswith("/"):
        return f"{PUBLIC_API_URL}{gif_url}"
    return gif_url


def exercise_image(ex: dict) -> str:
    return image_url(ex.get("gif_url") or ex.get("gifUrl") or "")


def health() -> bool:
    try:
        r = requests.get(_url("/health"), timeout=5)
        return r.status_code == 200
    except requests.RequestException:
        return False


def meta(kind: str) -> list[str]:
    r = requests.get(_url(f"/meta/{kind}"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def search_exercises(**params) -> list[dict]:
    r = requests.get(_url("/exercises"), params=params, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def generate(settings: dict) -> dict:
    r = requests.post(_url("/plans/generate"), json=settings, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def analyze(payload: dict) -> dict:
    r = requests.post(_url("/analysis"), json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def recommend(payload: dict) -> dict:
    r = requests.post(_url("/recommendations"), json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def export_pdf(payload: dict) -> bytes:
    r = requests.post(_url("/export/pdf"), json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.content


def list_plans() -> list[dict]:
    r = requests.get(_url("/plans"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def get_plan(plan_id: int) -> dict:
    r = requests.get(_url(f"/plans/{plan_id}"), timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def save_plan(payload: dict) -> dict:
    r = requests.post(_url("/plans"), json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def delete_plan(plan_id: int) -> None:
    r = requests.delete(_url(f"/plans/{plan_id}"), timeout=TIMEOUT)
    r.raise_for_status()


def similar(exercise_id: str, k: int = 5) -> list[dict]:
    r = requests.get(_url(f"/exercises/{exercise_id}/similar"), params={"k": k}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()


def payload_from_plan(plan: dict) -> dict:
    return {
        "name": plan.get("name", "Моя программа"),
        "days_per_week": plan.get("days_per_week", 3),
        "weekdays": plan.get("weekdays", []),
        "intensity": plan.get("intensity", "medium"),
        "goal": plan.get("goal", "hypertrophy"),
        "equipment": plan.get("equipment", []),
        "items": [
            {
                "exercise_id": it["exercise"]["id"],
                "weekday": it["weekday"],
                "sets": it["sets"],
                "reps": it["reps"],
                "order": it.get("order", 0),
            }
            for it in plan.get("items", [])
        ],
    }
