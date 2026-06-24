from __future__ import annotations

from sqlmodel import Session, select

from . import balance
from .models import Exercise
from .muscles import GROUP_TO_TARGETS, MAJOR_GROUPS, target_to_group
from .schemas import PlanItemRead, PlanRead, PlanSettings


DAY_TEMPLATES: dict[str, list[str]] = {
    "full_body": ["chest", "lats", "quads", "hamstrings", "shoulders", "abs"],
    "upper": ["chest", "lats", "shoulders", "upper_back", "biceps", "triceps"],
    "lower": ["quads", "hamstrings", "glutes", "calves", "abs"],
    "push": ["chest", "shoulders", "triceps", "abs"],
    "pull": ["lats", "upper_back", "biceps", "traps"],
    "legs": ["quads", "hamstrings", "glutes", "calves"],
}


SPLITS: dict[int, list[str]] = {
    1: ["full_body"],
    2: ["upper", "lower"],
    3: ["push", "pull", "legs"],
    4: ["upper", "lower", "upper", "lower"],
    5: ["push", "pull", "legs", "upper", "lower"],
    6: ["push", "pull", "legs", "push", "pull", "legs"],
    7: ["push", "pull", "legs", "upper", "lower", "push", "pull"],
}


DEFAULT_WEEKDAYS: dict[int, list[int]] = {
    1: [0],
    2: [0, 3],
    3: [0, 2, 4],
    4: [0, 1, 3, 4],
    5: [0, 1, 2, 3, 4],
    6: [0, 1, 2, 3, 4, 5],
    7: [0, 1, 2, 3, 4, 5, 6],
}

GOAL_REPS: dict[str, str] = {
    "strength": "5",
    "hypertrophy": "10",
    "endurance": "15",
}

INTENSITY_CONFIG: dict[str, dict[str, int]] = {
    "low": {"ex_per_group": 1, "sets": 3},
    "medium": {"ex_per_group": 1, "sets": 4},
    "high": {"ex_per_group": 2, "sets": 4},
}


def _pool_by_group(exercises: list[Exercise]) -> dict[str, list[Exercise]]:
    pool: dict[str, list[Exercise]] = {}
    for ex in exercises:
        group = target_to_group(ex.target, ex.body_part)
        if group:
            pool.setdefault(group, []).append(ex)

    for group in pool:
        pool[group].sort(key=lambda e: (e.category != "strength", e.name))
    return pool


def _pick(pool, group, count, used, equip) -> list[Exercise]:
    cands = pool.get(group, [])
    if equip:
        filtered = [e for e in cands if e.equipment in equip]
        cands = filtered or cands

    chosen: list[Exercise] = []
    chosen_ids: set[str] = set()
    for e in cands:
        if e.id in used or e.id in chosen_ids:
            continue
        chosen.append(e)
        chosen_ids.add(e.id)
        used.add(e.id)
        if len(chosen) >= count:
            break

    if len(chosen) < count:
        for e in cands:
            if e.id in chosen_ids:
                continue
            chosen.append(e)
            chosen_ids.add(e.id)
            if len(chosen) >= count:
                break
    return chosen


def _balance_pass(items, pool, settings, used, day_groups, conf, reps) -> None:
    lo, _hi = balance.target_band(settings.intensity, settings.goal)
    equip = set(settings.equipment or [])
    unfixable: set[str] = set()

    for _ in range(40):
        load = balance.weekly_load(items)
        deficits = [
            (lo - load.get(g, 0.0), g)
            for g in MAJOR_GROUPS
            if g not in unfixable and load.get(g, 0.0) < lo
        ]
        if not deficits:
            break
        deficits.sort(reverse=True)
        _, group = deficits[0]

        picks = _pick(pool, group, 1, used, equip)
        if not picks:
            unfixable.add(group)
            continue
        ex = picks[0]


        candidate_days = [d for d, groups in day_groups.items() if group in groups]
        if not candidate_days:
            candidate_days = list(day_groups.keys())
        counts = {d: 0 for d in day_groups}
        for it in items:
            counts[it.weekday] = counts.get(it.weekday, 0) + 1
        target_day = min(candidate_days, key=lambda d: counts.get(d, 0))

        order = max(
            (it.order for it in items if it.weekday == target_day), default=-1
        ) + 1
        items.append(
            PlanItemRead(
                weekday=target_day, sets=conf["sets"], reps=reps, order=order, exercise=ex
            )
        )


def resolve_items(session: Session, items_in) -> list[PlanItemRead]:
    out: list[PlanItemRead] = []
    for it in items_in:
        ex = session.get(Exercise, it.exercise_id)
        if ex:
            out.append(
                PlanItemRead(
                    weekday=it.weekday, sets=it.sets, reps=it.reps, order=it.order, exercise=ex
                )
            )
    return out


def generate(session: Session, settings: PlanSettings) -> PlanRead:
    exercises = list(session.exec(select(Exercise)).all())
    pool = _pool_by_group(exercises)


    if settings.weekdays:
        days = sorted({d for d in settings.weekdays if 0 <= d <= 6})
        if not days:
            days = DEFAULT_WEEKDAYS.get(settings.days_per_week, DEFAULT_WEEKDAYS[3])
    else:
        days = DEFAULT_WEEKDAYS.get(settings.days_per_week, DEFAULT_WEEKDAYS[3])

    n = len(days)
    template_names = SPLITS.get(n, SPLITS[3])
    conf = INTENSITY_CONFIG.get(settings.intensity, INTENSITY_CONFIG["medium"])
    reps = GOAL_REPS.get(settings.goal, "10")
    equip = set(settings.equipment or [])

    used: set[str] = set()
    items: list[PlanItemRead] = []
    day_groups: dict[int, set[str]] = {}

    for weekday, tname in zip(days, template_names):
        groups = DAY_TEMPLATES[tname]
        day_groups[weekday] = set(groups)
        order = 0
        for group in groups:
            for ex in _pick(pool, group, conf["ex_per_group"], used, equip):
                items.append(
                    PlanItemRead(
                        weekday=weekday, sets=conf["sets"], reps=reps, order=order, exercise=ex
                    )
                )
                order += 1

    _balance_pass(items, pool, settings, used, day_groups, conf, reps)

    return PlanRead(
        name=settings.name,
        days_per_week=n,
        weekdays=days,
        intensity=settings.intensity,
        goal=settings.goal,
        equipment=settings.equipment,
        items=items,
    )
