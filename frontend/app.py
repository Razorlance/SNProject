from __future__ import annotations

import pandas as pd
import streamlit as st

import api_client as api
from components import body_map, plan_view, settings_form

st.set_page_config(
    page_title="GymBalance — планировщик тренировок",
    layout="wide",
)

STATUS_RU = body_map.STATUS_RU
WD = plan_view.WEEKDAY_NAMES


@st.cache_data(ttl=600, show_spinner=False)
def get_meta(kind: str) -> list[str]:
    try:
        return api.meta(kind)
    except Exception:
        return []


def _plan_days(plan: dict) -> list[int]:
    return plan.get("weekdays") or sorted({it["weekday"] for it in plan["items"]}) or [0]


def add_exercise(ex: dict, weekday: int | None = None) -> None:
    plan = st.session_state.get("plan")
    if not plan:
        st.warning("Сначала сгенерируй программу.")
        return
    items = plan["items"]
    days = _plan_days(plan)
    if weekday is None:
        counts = {d: 0 for d in days}
        for it in items:
            counts[it["weekday"]] = counts.get(it["weekday"], 0) + 1
        weekday = min(days, key=lambda d: counts.get(d, 0))
    if any(it["exercise"]["id"] == ex["id"] and it["weekday"] == weekday for it in items):
        st.info("Это упражнение уже есть в выбранном дне.")
        return
    reps = items[0]["reps"] if items else "10"
    order = max((it["order"] for it in items if it["weekday"] == weekday), default=-1) + 1
    items.append({"weekday": weekday, "sets": 3, "reps": reps, "order": order, "exercise": ex})


def set_exercise_day(ex: dict, day: int) -> None:
    plan = st.session_state["plan"]
    items = plan["items"]
    items[:] = [it for it in items if it["exercise"]["id"] != ex["id"]]
    reps = items[0]["reps"] if items else "10"
    order = max((it["order"] for it in items if it["weekday"] == day), default=-1) + 1
    items.append({"weekday": day, "sets": 3, "reps": reps, "order": order, "exercise": ex})


def remove_exercise(ex: dict) -> None:
    plan = st.session_state["plan"]
    plan["items"][:] = [it for it in plan["items"] if it["exercise"]["id"] != ex["id"]]


def _labels(analysis: dict, groups: list[str]) -> list[str]:
    mapping = {load["group"]: load["label"] for load in analysis["loads"]}
    return [mapping.get(g, g) for g in groups]


@st.dialog("Упражнение в программе")
def exercise_dialog() -> None:
    ex = st.session_state.get("dialog_ex")
    plan = st.session_state.get("plan")
    if not ex or not plan:
        st.session_state.pop("dialog_ex", None)
        return

    img = api.exercise_image(ex)
    if img:
        st.image(img, width="stretch")
    st.markdown(f"**{ex['name']}**")
    st.caption(f"{ex.get('target', '—')}  ·  {ex.get('equipment', '—')}")

    days = _plan_days(plan)
    current = sorted({it["weekday"] for it in plan["items"] if it["exercise"]["id"] == ex["id"]})
    if current:
        st.info("Сейчас в днях: " + ", ".join(WD[d] for d in current))

    sel = st.selectbox(
        "День недели",
        days,
        index=(days.index(current[0]) if current else 0),
        format_func=lambda d: WD.get(d, d),
    )

    c1, c2 = st.columns(2)
    if c1.button("Сохранить", width="stretch", type="primary"):
        set_exercise_day(ex, sel)
        st.session_state.pop("dialog_ex", None)
        st.rerun()
    if current and c2.button("Убрать из плана", width="stretch"):
        remove_exercise(ex)
        st.session_state.pop("dialog_ex", None)
        st.rerun()
    if st.button("Отмена"):
        st.session_state.pop("dialog_ex", None)
        st.rerun()


def render_map_tab() -> None:
    plan = st.session_state.get("plan")
    if not plan or not plan.get("items"):
        st.info("Сгенерируй программу, чтобы увидеть карту мышц и баланс.")
        return

    payload = api.payload_from_plan(plan)
    try:
        analysis = api.analyze(payload)
        recs = api.recommend(payload)
    except Exception as exc:
        st.error(f"Ошибка анализа: {exc}")
        return

    left, right = st.columns([3, 2])
    with left:
        st.subheader("Задействованные мышцы за неделю")
        body_map.render(analysis)
    with right:
        st.metric("Баланс программы", f"{analysis['balance_score']:.0f} / 100")
        under = analysis.get("undertrained") or []
        over = analysis.get("overtrained") or []
        if under:
            st.warning("Недогружены: " + ", ".join(_labels(analysis, under)))
        if over:
            st.error("Перегружены: " + ", ".join(_labels(analysis, over)))
        if not under and not over:
            st.success("Нагрузка по основным группам сбалансирована")

        rows = [
            {
                "Группа": load["label"],
                "Подходы/нед": load["sets"],
                "Норма": f"{load['target_min']:.0f}–{load['target_max']:.0f}",
                "Дней": load["frequency"],
                "Статус": STATUS_RU.get(load["status"], load["status"]),
            }
            for load in analysis["loads"]
        ]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    st.divider()
    st.subheader("Что добавить для баланса")
    if not recs.get("items"):
        st.success("Основные группы проработаны достаточно — добавлять нечего.")
        return

    for rec in recs["items"]:
        st.markdown(f"**{rec['label']}** — {rec['reason']}")
        exercises = rec["exercises"]
        cols = st.columns(len(exercises) or 1)
        for col, ex in zip(cols, exercises):
            with col:
                img = api.exercise_image(ex)
                if img:
                    st.image(img, width="stretch")
                st.caption(ex["name"])
                if st.button("Добавить", key=f"add_{rec['group']}_{ex['id']}"):
                    add_exercise(ex)
                    st.rerun()


def render_exercises_tab() -> None:
    st.subheader("Поиск упражнений")
    c1, c2, c3 = st.columns(3)
    search = c1.text_input("Название", "")
    target = c2.selectbox("Мышца (target)", [""] + get_meta("targets"))
    equip = c3.selectbox("Инвентарь", [""] + get_meta("equipment"))

    params: dict = {"limit": 48}
    if search:
        params["search"] = search
    if target:
        params["target"] = target
    if equip:
        params["equipment"] = equip

    try:
        results = api.search_exercises(**params)
    except Exception as exc:
        st.error(f"Ошибка поиска: {exc}")
        return

    plan = st.session_state.get("plan")
    has_plan = bool(plan and plan.get("items") is not None)
    if not has_plan:
        st.info("Сгенерируй программу (слева), чтобы добавлять упражнения в дни.")

    in_plan_ids = {it["exercise"]["id"] for it in plan["items"]} if plan else set()

    st.caption(f"Найдено: {len(results)}")
    grid = st.columns(3)
    for i, ex in enumerate(results):
        with grid[i % 3]:
            with st.container(border=True):
                img = api.exercise_image(ex)
                if img:
                    st.image(img, width="stretch")
                st.markdown(f"**{ex['name']}**")
                st.caption(f"{ex.get('target', '—')} · {ex.get('equipment', '—')}")
                in_plan = ex["id"] in in_plan_ids
                label = "Изменить" if in_plan else "Добавить"
                if st.button(label, key=f"exbtn_{ex['id']}", disabled=not has_plan, width="stretch"):
                    st.session_state["dialog_ex"] = ex
                    st.rerun()


def render_saved_plans() -> None:
    st.subheader("Сохранённые программы")
    try:
        plans = api.list_plans()
    except Exception:
        plans = []
    if not plans:
        st.caption("Пока нет сохранённых программ.")
        return
    for p in plans:
        c1, c2, c3 = st.columns([5, 1, 1])
        c1.write(f"#{p['id']} · {p['name']}")
        if c2.button("Открыть", key=f"load_{p['id']}", help="Загрузить"):
            st.session_state["plan"] = api.get_plan(p["id"])
            st.rerun()
        if c3.button("Удалить", key=f"pdel_{p['id']}", help="Удалить"):
            api.delete_plan(p["id"])
            st.rerun()


st.title("GymBalance — планировщик тренировок")
st.caption("Сбалансированная программа на неделю с картой задействованных мышц и экспортом в PDF.")

if not api.health():
    st.error(
        f"Бэкенд недоступен по адресу **{api.BASE_URL}**. "
        "Запусти сервер FastAPI (uvicorn) и обнови страницу."
    )
    st.stop()

with st.sidebar:
    settings, generate = settings_form.render(get_meta("equipment"))
    if generate:
        with st.spinner("Генерирую программу…"):
            st.session_state["plan"] = api.generate(settings)
        st.success("Готово! Смотри вкладки справа.")
    st.divider()
    render_saved_plans()


if "dialog_ex" in st.session_state:
    exercise_dialog()

tab_plan, tab_map, tab_ex = st.tabs(["План", "Карта мышц и баланс", "Упражнения"])
with tab_plan:
    plan_view.render()
with tab_map:
    render_map_tab()
with tab_ex:
    render_exercises_tab()
