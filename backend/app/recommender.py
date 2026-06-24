from __future__ import annotations

import numpy as np
from sqlmodel import Session, select

from . import balance
from .models import Exercise
from .muscles import GROUP_TO_TARGETS, MAJOR_GROUPS, group_label
from .schemas import Recommendation, RecommendationsOut

try:
    from sklearn.neighbors import NearestNeighbors

    _HAVE_SKLEARN = True
except Exception:
    _HAVE_SKLEARN = False


def recommend(
    session: Session,
    items,
    intensity: str,
    goal: str,
    equipment: list[str] | None = None,
    top_n: int = 3,
) -> RecommendationsOut:
    load = balance.weekly_load(items)
    lo, _hi = balance.target_band(intensity, goal)
    equip = set(equipment or [])
    used = {it.exercise.id for it in items}

    deficits = sorted(
        ((lo - load.get(g, 0.0), g) for g in MAJOR_GROUPS if load.get(g, 0.0) < lo),
        reverse=True,
    )

    recs: list[Recommendation] = []
    for _deficit, group in deficits:
        targets = GROUP_TO_TARGETS.get(group, [])
        if not targets:
            continue
        cands = list(session.exec(select(Exercise).where(Exercise.target.in_(targets))).all())
        if equip:
            filtered = [e for e in cands if e.equipment in equip]
            cands = filtered or cands
        cands = [e for e in cands if e.id not in used]
        cands.sort(key=lambda e: (e.category != "strength", e.name))
        picks = cands[:top_n]
        if not picks:
            continue
        cur = load.get(group, 0.0)
        recs.append(
            Recommendation(
                group=group,
                label=group_label(group),
                reason=f"Недогружена: {cur:.0f} из ≥{lo:.0f} подходов/нед.",
                exercises=picks,
            )
        )

    return RecommendationsOut(items=recs)


_MODEL: dict = {"n": 0, "nn": None, "matrix": None, "ids": [], "index": {}}


def _vectorize(exercises: list[Exercise]) -> np.ndarray:
    vocab: dict[str, int] = {}

    def idx(token: str) -> int:
        return vocab.setdefault(token, len(vocab))

    feats: list[set[int]] = []
    for ex in exercises:
        tokens: set[int] = set()
        if ex.target:
            tokens.add(idx("t:" + ex.target))
        for m in ex.secondary_muscles or []:
            tokens.add(idx("m:" + m))
        if ex.equipment:
            tokens.add(idx("e:" + ex.equipment))
        if ex.category:
            tokens.add(idx("c:" + ex.category))
        feats.append(tokens)

    matrix = np.zeros((len(feats), max(len(vocab), 1)), dtype=float)
    for i, tokens in enumerate(feats):
        for j in tokens:
            matrix[i, j] = 1.0
    return matrix


def _build_model(exercises: list[Exercise]) -> None:
    ids = [ex.id for ex in exercises]
    matrix = _vectorize(exercises)
    nn = None
    if _HAVE_SKLEARN and len(ids) > 1:
        nn = NearestNeighbors(n_neighbors=min(11, len(ids)), metric="cosine")
        nn.fit(matrix)
    _MODEL.update(
        n=len(ids),
        nn=nn,
        matrix=matrix,
        ids=ids,
        index={ex_id: i for i, ex_id in enumerate(ids)},
    )


def _ensure_model(session: Session) -> None:
    total = len(session.exec(select(Exercise.id)).all())
    if _MODEL["n"] != total or _MODEL["matrix"] is None:
        _build_model(list(session.exec(select(Exercise)).all()))


def similar_exercises(session: Session, exercise_id: str, k: int = 5) -> list[Exercise]:
    _ensure_model(session)
    index = _MODEL["index"]
    if exercise_id not in index:
        return []
    i = index[exercise_id]
    matrix = _MODEL["matrix"]

    if _MODEL["nn"] is not None:
        n_neighbors = min(k + 1, _MODEL["n"])
        _dist, ind = _MODEL["nn"].kneighbors(matrix[i : i + 1], n_neighbors=n_neighbors)
        order = [j for j in ind[0] if j != i][:k]
    else:
        vec = matrix[i]
        norms = np.linalg.norm(matrix, axis=1) * (np.linalg.norm(vec) + 1e-9) + 1e-9
        sims = matrix @ vec / norms
        order = [j for j in np.argsort(-sims) if j != i][:k]

    ids = _MODEL["ids"]
    result = [session.get(Exercise, ids[j]) for j in order]
    return [e for e in result if e is not None]
