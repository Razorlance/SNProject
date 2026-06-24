from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from .. import planner
from ..database import get_session
from ..models import Plan, PlanItem
from ..schemas import PlanCreate, PlanItemRead, PlanRead, PlanSettings, PlanSummary

router = APIRouter(tags=["plans"])


def _to_plan_read(plan: Plan) -> PlanRead:
    items = sorted(plan.items, key=lambda it: (it.weekday, it.order))
    return PlanRead(
        id=plan.id,
        name=plan.name,
        created_at=plan.created_at,
        days_per_week=plan.days_per_week,
        weekdays=plan.weekdays,
        intensity=plan.intensity,
        goal=plan.goal,
        equipment=plan.equipment,
        items=[PlanItemRead.model_validate(it) for it in items],
    )


def _write_items(session: Session, plan: Plan, payload: PlanCreate) -> None:
    for it in payload.items:
        session.add(
            PlanItem(
                plan_id=plan.id,
                exercise_id=it.exercise_id,
                weekday=it.weekday,
                sets=it.sets,
                reps=it.reps,
                order=it.order,
            )
        )


@router.post("/plans/generate", response_model=PlanRead)
def generate_plan(settings: PlanSettings, session: Session = Depends(get_session)):
    return planner.generate(session, settings)


@router.post("/plans", response_model=PlanRead, status_code=201)
def create_plan(payload: PlanCreate, session: Session = Depends(get_session)):
    plan = Plan(
        name=payload.name,
        days_per_week=payload.days_per_week,
        weekdays=payload.weekdays,
        intensity=payload.intensity,
        goal=payload.goal,
        equipment=payload.equipment,
    )
    session.add(plan)
    session.flush()
    _write_items(session, plan, payload)
    session.commit()
    session.refresh(plan)
    return _to_plan_read(plan)


@router.get("/plans", response_model=list[PlanSummary])
def list_plans(session: Session = Depends(get_session)):
    plans = session.exec(select(Plan).order_by(Plan.created_at.desc())).all()
    return [
        PlanSummary(
            id=p.id,
            name=p.name,
            created_at=p.created_at,
            days_per_week=p.days_per_week,
            intensity=p.intensity,
            goal=p.goal,
        )
        for p in plans
    ]


@router.get("/plans/{plan_id}", response_model=PlanRead)
def get_plan(plan_id: int, session: Session = Depends(get_session)):
    plan = session.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")
    return _to_plan_read(plan)


@router.put("/plans/{plan_id}", response_model=PlanRead)
def update_plan(plan_id: int, payload: PlanCreate, session: Session = Depends(get_session)):
    plan = session.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")
    plan.name = payload.name
    plan.days_per_week = payload.days_per_week
    plan.weekdays = payload.weekdays
    plan.intensity = payload.intensity
    plan.goal = payload.goal
    plan.equipment = payload.equipment
    for it in list(plan.items):
        session.delete(it)
    session.flush()
    _write_items(session, plan, payload)
    session.add(plan)
    session.commit()
    session.refresh(plan)
    return _to_plan_read(plan)


@router.delete("/plans/{plan_id}", status_code=204)
def delete_plan(plan_id: int, session: Session = Depends(get_session)):
    plan = session.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")
    session.delete(plan)
    session.commit()
