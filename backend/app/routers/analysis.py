from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session

from .. import balance, pdf, planner, recommender
from ..database import get_session
from ..models import Plan
from ..schemas import AnalysisOut, PlanCreate, RecommendationsOut

router = APIRouter(tags=["analysis"])


def _get_plan(plan_id: int, session: Session) -> Plan:
    plan = session.get(Plan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="План не найден")
    return plan


@router.get("/plans/{plan_id}/analysis", response_model=AnalysisOut)
def plan_analysis(plan_id: int, session: Session = Depends(get_session)):
    plan = _get_plan(plan_id, session)
    return balance.analyze(plan.items, plan.intensity, plan.goal)


@router.get("/plans/{plan_id}/recommendations", response_model=RecommendationsOut)
def plan_recommendations(plan_id: int, session: Session = Depends(get_session)):
    plan = _get_plan(plan_id, session)
    return recommender.recommend(session, plan.items, plan.intensity, plan.goal, plan.equipment)


@router.get("/plans/{plan_id}/export/pdf")
def plan_pdf(plan_id: int, session: Session = Depends(get_session)):
    plan = _get_plan(plan_id, session)
    analysis = balance.analyze(plan.items, plan.intensity, plan.goal)
    data = pdf.build_plan_pdf(
        name=plan.name, intensity=plan.intensity, goal=plan.goal, items=plan.items, analysis=analysis
    )
    headers = {"Content-Disposition": f'attachment; filename="plan_{plan_id}.pdf"'}
    return Response(content=data, media_type="application/pdf", headers=headers)


@router.post("/analysis", response_model=AnalysisOut)
def analyze_items(payload: PlanCreate, session: Session = Depends(get_session)):
    items = planner.resolve_items(session, payload.items)
    return balance.analyze(items, payload.intensity, payload.goal)


@router.post("/recommendations", response_model=RecommendationsOut)
def recommend_items(payload: PlanCreate, session: Session = Depends(get_session)):
    items = planner.resolve_items(session, payload.items)
    return recommender.recommend(session, items, payload.intensity, payload.goal, payload.equipment)


@router.post("/export/pdf")
def export_items_pdf(payload: PlanCreate, session: Session = Depends(get_session)):
    items = planner.resolve_items(session, payload.items)
    analysis = balance.analyze(items, payload.intensity, payload.goal)
    data = pdf.build_plan_pdf(
        name=payload.name, intensity=payload.intensity, goal=payload.goal, items=items, analysis=analysis
    )
    headers = {"Content-Disposition": 'attachment; filename="plan.pdf"'}
    return Response(content=data, media_type="application/pdf", headers=headers)
