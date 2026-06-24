from __future__ import annotations

import json
import urllib.request
from pathlib import Path

RAW_URL = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/dist/exercises.json"
IMG_BASE = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"


MUSCLE_MAP = {
    "abdominals": "abs",
    "abductors": "abductors",
    "adductors": "adductors",
    "biceps": "biceps",
    "calves": "calves",
    "chest": "pectorals",
    "forearms": "forearms",
    "glutes": "glutes",
    "hamstrings": "hamstrings",
    "lats": "lats",
    "lower back": "spine",
    "middle back": "upper back",
    "neck": "levator scapulae",
    "quadriceps": "quads",
    "shoulders": "delts",
    "traps": "traps",
    "triceps": "triceps",
}


TARGET_TO_BODYPART = {
    "pectorals": "chest",
    "delts": "shoulders",
    "biceps": "upper arms",
    "triceps": "upper arms",
    "forearms": "lower arms",
    "abs": "waist",
    "spine": "waist",
    "lats": "back",
    "upper back": "back",
    "traps": "back",
    "levator scapulae": "neck",
    "quads": "upper legs",
    "hamstrings": "upper legs",
    "glutes": "upper legs",
    "abductors": "upper legs",
    "adductors": "upper legs",
    "calves": "lower legs",
}

EQUIPMENT_MAP = {
    "barbell": "barbell",
    "dumbbell": "dumbbell",
    "cable": "cable",
    "machine": "leverage machine",
    "body only": "body weight",
    "kettlebells": "kettlebell",
    "bands": "resistance band",
    "medicine ball": "medicine ball",
    "exercise ball": "stability ball",
    "e-z curl bar": "ez barbell",
    "foam roll": "roller",
    "other": "body weight",
    None: "body weight",
}

CATEGORY_MAP = {
    "powerlifting": "strength",
    "olympic weightlifting": "strength",
    "strongman": "strength",
    "strength": "strength",
    "cardio": "cardio",
    "stretching": "stretching",
    "plyometrics": "plyometrics",
}

LEVEL_MAP = {"beginner": "beginner", "intermediate": "intermediate", "expert": "advanced"}


def normalize(rec: dict) -> dict:
    primary = rec.get("primaryMuscles") or []
    secondary = rec.get("secondaryMuscles") or []
    target = MUSCLE_MAP.get(primary[0], primary[0]) if primary else ""

    sec: list[str] = []
    for m in list(primary[1:]) + list(secondary):
        mapped = MUSCLE_MAP.get(m, m)
        if mapped and mapped != target and mapped not in sec:
            sec.append(mapped)

    images = rec.get("images") or []
    return {
        "id": rec["id"],
        "name": rec["name"],
        "bodyPart": TARGET_TO_BODYPART.get(target, ""),
        "target": target,
        "secondaryMuscles": sec,
        "equipment": EQUIPMENT_MAP.get(rec.get("equipment"), "body weight"),
        "category": CATEGORY_MAP.get(rec.get("category"), rec.get("category") or ""),
        "difficulty": LEVEL_MAP.get(rec.get("level"), rec.get("level") or ""),
        "instructions": rec.get("instructions") or [],
        "description": "",
        "gifUrl": (IMG_BASE + images[0]) if images else "",
    }


def main() -> None:
    backend_dir = Path(__file__).resolve().parent.parent
    local = backend_dir.parent / ".tmp_dataset.json"
    if local.exists():
        raw = json.loads(local.read_text(encoding="utf-8"))
    else:
        print("Скачиваю датасет ...")
        with urllib.request.urlopen(RAW_URL) as r:
            raw = json.loads(r.read().decode("utf-8"))

    out = [normalize(r) for r in raw]
    out_path = backend_dir / "data" / "exercises_seed.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Записано {len(out)} упражнений -> {out_path}")


if __name__ == "__main__":
    main()
