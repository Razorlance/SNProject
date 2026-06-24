from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select

from .. import recommender
from ..database import get_session
from ..models import Exercise

router = APIRouter(tags=["exercises"])


@router.get("/exercises", response_model=list[Exercise])
def list_exercises(
    bodyPart: str | None = None,
    target: str | None = None,
    equipment: str | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    stmt = select(Exercise)
    if bodyPart:
        stmt = stmt.where(Exercise.body_part == bodyPart)
    if target:
        stmt = stmt.where(Exercise.target == target)
    if equipment:
        stmt = stmt.where(Exercise.equipment == equipment)
    if search:
        stmt = stmt.where(Exercise.name.ilike(f"%{search}%"))
    stmt = stmt.order_by(Exercise.name).offset(offset).limit(limit)
    return session.exec(stmt).all()


@router.get("/exercises/{exercise_id}", response_model=Exercise)
def get_exercise(exercise_id: str, session: Session = Depends(get_session)):
    exercise = session.get(Exercise, exercise_id)
    if not exercise:
        raise HTTPException(status_code=404, detail="Упражнение не найдено")
    return exercise


@router.get("/exercises/{exercise_id}/similar", response_model=list[Exercise])
def similar(
    exercise_id: str,
    k: int = Query(5, ge=1, le=20),
    session: Session = Depends(get_session),
):
    if not session.get(Exercise, exercise_id):
        raise HTTPException(status_code=404, detail="Упражнение не найдено")
    return recommender.similar_exercises(session, exercise_id, k=k)


def _distinct(session: Session, column) -> list[str]:
    rows = session.exec(select(column).distinct().order_by(column)).all()
    return [r for r in rows if r]


@router.get("/meta/bodyparts", response_model=list[str])
def list_bodyparts(session: Session = Depends(get_session)):
    return _distinct(session, Exercise.body_part)


@router.get("/meta/targets", response_model=list[str])
def list_targets(session: Session = Depends(get_session)):
    return _distinct(session, Exercise.target)


@router.get("/meta/equipment", response_model=list[str])
def list_equipment(session: Session = Depends(get_session)):
    return _distinct(session, Exercise.equipment)
