from __future__ import annotations

import streamlit as st

WEEKDAYS = [(0, "Пн"), (1, "Вт"), (2, "Ср"), (3, "Чт"), (4, "Пт"), (5, "Сб"), (6, "Вс")]
INTENSITY = [("low", "низкая"), ("medium", "средняя"), ("high", "высокая")]
GOAL = [("strength", "сила"), ("hypertrophy", "гипертрофия"), ("endurance", "выносливость")]

_WD = dict(WEEKDAYS)
_INT = dict(INTENSITY)
_GOAL = dict(GOAL)


def render(equipment_options: list[str]) -> tuple[dict, bool]:
    st.subheader("Настройки программы")

    name = st.text_input("Название программы", "Моя программа")

    days = st.multiselect(
        "Дни тренировок",
        options=[d for d, _ in WEEKDAYS],
        default=[0, 2, 4],
        format_func=lambda v: _WD[v],
        help="Выбери дни недели, в которые будешь ходить в зал",
    )
    if not days:
        st.warning("Выбери хотя бы один день недели")

    intensity = st.radio(
        "Интенсивность",
        options=[k for k, _ in INTENSITY],
        index=1,
        format_func=lambda k: _INT[k],
        horizontal=True,
        help="Влияет на число подходов и целевой объём за неделю",
    )

    goal = st.radio(
        "Цель",
        options=[k for k, _ in GOAL],
        index=1,
        format_func=lambda k: _GOAL[k],
        horizontal=True,
    )

    equipment = st.multiselect(
        "Доступный инвентарь",
        options=equipment_options,
        default=[],
        help="Пусто = подойдёт любой инвентарь",
    )

    generate = st.button(
        "Сгенерировать программу", width="stretch", type="primary", disabled=not days
    )

    settings = {
        "name": name or "Моя программа",
        "days_per_week": max(len(days), 1),
        "weekdays": sorted(days),
        "intensity": intensity,
        "goal": goal,
        "equipment": equipment,
    }
    return settings, generate
