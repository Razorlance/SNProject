from __future__ import annotations

import argparse
import json
from pathlib import Path

from sqlalchemy import delete as sa_delete
from sqlalchemy import func
from sqlmodel import Session, select

from .config import settings
from .database import engine, init_db
from .exercisedb import ExerciseDBClient
from .models import Exercise


def _snapshot_path() -> Path:
    path = Path(settings.seed_snapshot_path)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent.parent / settings.seed_snapshot_path
    return path


def load_snapshot() -> list[dict]:
    path = _snapshot_path()
    if not path.exists():
        raise FileNotFoundError(
            f"Снапшот не найден: {path}. Собери его: py backend/scripts/build_snapshot.py"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def load_records(source: str = "auto") -> tuple[list[dict], str]:
    if source in ("api", "auto") and settings.has_api_key:
        try:
            client = ExerciseDBClient()
            records = client.fetch_all(max_exercises=settings.seed_max_exercises)
            if records:
                return records, "api"
        except Exception as exc:
            print(f"[seed] Не удалось получить данные из API ({exc}); беру снапшот.")
            if source == "api":
                raise

    records = load_snapshot()
    if settings.seed_max_exercises:
        records = records[: settings.seed_max_exercises]
    return records, "snapshot"


def record_to_exercise(rec: dict) -> Exercise:
    return Exercise(
        id=str(rec["id"]),
        name=rec.get("name", ""),
        body_part=rec.get("bodyPart", ""),
        target=rec.get("target", ""),
        secondary_muscles=rec.get("secondaryMuscles") or [],
        equipment=rec.get("equipment", ""),
        category=rec.get("category", ""),
        difficulty=rec.get("difficulty", ""),
        instructions=rec.get("instructions") or [],
        description=rec.get("description", ""),
        gif_url=rec.get("gifUrl", ""),
    )


def count_exercises(session: Session) -> int:
    return session.exec(select(func.count()).select_from(Exercise)).one()


def seed_database(force: bool = False, source: str = "auto") -> dict:
    init_db()
    with Session(engine) as session:
        existing = count_exercises(session)
        if existing and not force:
            return {"status": "skipped", "count": existing}

        records, origin = load_records(source)
        if force:
            session.execute(sa_delete(Exercise))
        for rec in records:
            session.merge(record_to_exercise(rec))
        session.commit()
        total = count_exercises(session)

    return {"status": "seeded", "origin": origin, "count": total}


def localize_images_in_db() -> int:
    img_dir = Path(__file__).resolve().parent.parent / "data" / "exercise_images"
    if not img_dir.exists():
        return 0
    available = {p.stem for p in img_dir.glob("*.jpg")}
    if not available:
        return 0

    updated = 0
    with Session(engine) as session:
        for eid in available:
            exercise = session.get(Exercise, eid)
            if exercise is None:
                continue
            local = f"/static/exercise_images/{eid}.jpg"
            if exercise.gif_url != local:
                exercise.gif_url = local
                session.add(exercise)
                updated += 1
        if updated:
            session.commit()
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description="Наполнить БД упражнениями")
    parser.add_argument("--force", action="store_true", help="перезалить, даже если данные есть")
    parser.add_argument("--source", default="auto", choices=["auto", "api", "snapshot"])
    args = parser.parse_args()
    result = seed_database(force=args.force, source=args.source)
    print(result)


if __name__ == "__main__":
    main()
