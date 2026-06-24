from __future__ import annotations

from .muscles import (
    GROUP_ORDER,
    MAJOR_GROUPS,
    exercise_group_weights,
    group_label,
)
from .schemas import AnalysisOut, MuscleLoad


BASE_BANDS: dict[str, tuple[float, float]] = {
    "low": (6, 12),
    "medium": (10, 18),
    "high": (14, 24),
}
GOAL_FACTOR: dict[str, float] = {
    "strength": 0.85,
    "hypertrophy": 1.0,
    "endurance": 1.1,
}


INFO_GROUPS = ["forearms", "neck", "adductors", "abductors", "cardio"]


def target_band(intensity: str, goal: str) -> tuple[float, float]:
    lo, hi = BASE_BANDS.get(intensity, BASE_BANDS["medium"])
    factor = GOAL_FACTOR.get(goal, 1.0)
    return lo * factor, hi * factor


def weekly_load(items) -> dict[str, float]:
    load: dict[str, float] = {}
    for it in items:
        ex = it.exercise
        weights = exercise_group_weights(ex.target, ex.secondary_muscles, ex.body_part)
        for group, weight in weights.items():
            load[group] = load.get(group, 0.0) + weight * it.sets
    return load


def weekly_frequency(items) -> dict[str, int]:
    days: dict[str, set[int]] = {}
    for it in items:
        ex = it.exercise
        weights = exercise_group_weights(ex.target, ex.secondary_muscles, ex.body_part)
        for group in weights:
            days.setdefault(group, set()).add(it.weekday)
    return {group: len(ds) for group, ds in days.items()}


def analyze(items, intensity: str, goal: str) -> AnalysisOut:
    load = weekly_load(items)
    freq = weekly_frequency(items)
    lo, hi = target_band(intensity, goal)

    loads: list[MuscleLoad] = []
    undertrained: list[str] = []
    overtrained: list[str] = []
    scores: list[float] = []

    for group in GROUP_ORDER:
        cur = round(load.get(group, 0.0), 1)
        is_major = group in MAJOR_GROUPS


        if not is_major and cur <= 0:
            continue

        if is_major:
            tmin, tmax = lo, hi
            if cur < lo:
                status = "under"
                undertrained.append(group)
                scores.append(cur / lo if lo else 1.0)
            elif cur > hi:
                status = "over"
                overtrained.append(group)
                scores.append(max(0.0, 1.0 - (cur - hi) / hi))
            else:
                status = "ok"
                scores.append(1.0)
        else:
            tmin, tmax, status = 0.0, hi, "ok"

        loads.append(
            MuscleLoad(
                group=group,
                label=group_label(group),
                sets=cur,
                frequency=freq.get(group, 0),
                status=status,
                target_min=round(tmin, 1),
                target_max=round(tmax, 1),
            )
        )

    balance_score = round(100 * (sum(scores) / len(scores)), 1) if scores else 0.0
    return AnalysisOut(
        loads=loads,
        undertrained=undertrained,
        overtrained=overtrained,
        balance_score=balance_score,
    )
