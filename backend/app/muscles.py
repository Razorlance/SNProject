from __future__ import annotations


PRIMARY_WEIGHT = 1.0
SECONDARY_WEIGHT = 0.5


GROUP_LABELS: dict[str, str] = {
    "chest": "Грудь",
    "shoulders": "Плечи (дельты)",
    "biceps": "Бицепс",
    "triceps": "Трицепс",
    "forearms": "Предплечья",
    "abs": "Пресс",
    "lats": "Широчайшие",
    "upper_back": "Верх спины",
    "traps": "Трапеции",
    "lower_back": "Поясница",
    "glutes": "Ягодицы",
    "quads": "Квадрицепс",
    "hamstrings": "Бицепс бедра",
    "adductors": "Приводящие",
    "abductors": "Отводящие",
    "calves": "Икры",
    "neck": "Шея",
    "cardio": "Кардио",
}

GROUP_ORDER: list[str] = list(GROUP_LABELS.keys())


MAJOR_GROUPS: list[str] = [
    "chest", "shoulders", "biceps", "triceps", "abs",
    "lats", "upper_back", "traps", "lower_back",
    "glutes", "quads", "hamstrings", "calves",
]


TARGET_TO_GROUP: dict[str, str] = {
    "pectorals": "chest",
    "delts": "shoulders",
    "biceps": "biceps",
    "triceps": "triceps",
    "forearms": "forearms",
    "abs": "abs",
    "serratus anterior": "abs",
    "lats": "lats",
    "upper back": "upper_back",
    "traps": "traps",
    "levator scapulae": "neck",
    "spine": "lower_back",
    "glutes": "glutes",
    "quads": "quads",
    "hamstrings": "hamstrings",
    "adductors": "adductors",
    "abductors": "abductors",
    "calves": "calves",
    "cardiovascular system": "cardio",
}


BODYPART_TO_GROUP: dict[str, str] = {
    "chest": "chest",
    "shoulders": "shoulders",
    "upper arms": "biceps",
    "lower arms": "forearms",
    "waist": "abs",
    "back": "upper_back",
    "neck": "neck",
    "upper legs": "quads",
    "lower legs": "calves",
    "cardio": "cardio",
}


GROUP_TO_TARGETS: dict[str, list[str]] = {}
for _t, _g in TARGET_TO_GROUP.items():
    GROUP_TO_TARGETS.setdefault(_g, []).append(_t)


def _norm(value: str | None) -> str:
    return (value or "").strip().lower()


def target_to_group(target: str | None, body_part: str | None = None) -> str | None:
    g = TARGET_TO_GROUP.get(_norm(target))
    if g:
        return g
    return BODYPART_TO_GROUP.get(_norm(body_part))


def exercise_group_weights(
    target: str | None,
    secondary_muscles: list[str] | None = None,
    body_part: str | None = None,
) -> dict[str, float]:
    weights: dict[str, float] = {}

    primary = target_to_group(target, body_part)
    if primary:
        weights[primary] = PRIMARY_WEIGHT

    for muscle in secondary_muscles or []:
        g = target_to_group(muscle)
        if not g or g in weights:
            continue
        weights[g] = SECONDARY_WEIGHT

    return weights


def group_label(group: str) -> str:
    return GROUP_LABELS.get(group, group)
