from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from .models import Exercise

Intensity = Literal["low", "medium", "high"]
Goal = Literal["strength", "hypertrophy", "endurance"]


class PlanSettings(BaseModel):

    name: str = "Моя программа"
    days_per_week: int = Field(3, ge=1, le=7)

    weekdays: list[int] = Field(default_factory=list)
    intensity: Intensity = "medium"
    goal: Goal = "hypertrophy"

    equipment: list[str] = Field(default_factory=list)


class PlanItemIn(BaseModel):

    exercise_id: str
    weekday: int = 0
    sets: int = 3
    reps: str = "10"
    order: int = 0


class PlanCreate(BaseModel):

    name: str = "Моя программа"
    days_per_week: int = Field(3, ge=1, le=7)
    weekdays: list[int] = Field(default_factory=list)
    intensity: Intensity = "medium"
    goal: Goal = "hypertrophy"
    equipment: list[str] = Field(default_factory=list)
    items: list[PlanItemIn] = Field(default_factory=list)


class PlanItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    weekday: int
    sets: int
    reps: str
    order: int = 0
    exercise: Exercise


class PlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: Optional[int] = None
    name: str
    created_at: Optional[datetime] = None
    days_per_week: int
    weekdays: list[int] = Field(default_factory=list)
    intensity: str
    goal: str
    equipment: list[str] = Field(default_factory=list)
    items: list[PlanItemRead] = Field(default_factory=list)


class PlanSummary(BaseModel):

    id: int
    name: str
    created_at: Optional[datetime] = None
    days_per_week: int
    intensity: str
    goal: str


class MuscleLoad(BaseModel):
    group: str
    label: str
    sets: float
    frequency: int
    status: str
    target_min: float
    target_max: float


class AnalysisOut(BaseModel):
    loads: list[MuscleLoad]
    undertrained: list[str]
    overtrained: list[str]
    balance_score: float


class Recommendation(BaseModel):
    group: str
    label: str
    reason: str
    exercises: list[Exercise]


class RecommendationsOut(BaseModel):
    items: list[Recommendation]
