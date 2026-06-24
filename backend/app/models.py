from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Column
from sqlmodel import Field, Relationship, SQLModel


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Exercise(SQLModel, table=True):

    id: str = Field(primary_key=True)
    name: str = Field(index=True)
    body_part: str = Field(default="", index=True)
    target: str = Field(default="", index=True)
    secondary_muscles: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    equipment: str = Field(default="", index=True)
    category: str = Field(default="")
    difficulty: str = Field(default="")
    instructions: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    description: str = Field(default="")
    gif_url: str = Field(default="")


class Plan(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = "Моя программа"
    created_at: datetime = Field(default_factory=_utcnow)
    days_per_week: int = 3

    weekdays: list[int] = Field(default_factory=list, sa_column=Column(JSON))
    intensity: str = "medium"
    goal: str = "hypertrophy"
    equipment: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    items: list["PlanItem"] = Relationship(
        back_populates="plan",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"},
    )


class PlanItem(SQLModel, table=True):

    id: Optional[int] = Field(default=None, primary_key=True)
    plan_id: Optional[int] = Field(default=None, foreign_key="plan.id", index=True)
    weekday: int = 0
    exercise_id: str = Field(foreign_key="exercise.id")
    sets: int = 3
    reps: str = "10"
    order: int = 0

    plan: Optional[Plan] = Relationship(back_populates="items")
    exercise: Optional[Exercise] = Relationship(
        sa_relationship_kwargs={"lazy": "joined"}
    )
