from __future__ import annotations

import json

import streamlit as st

import api_client as api

WEEKDAY_NAMES = {
    0: "Понедельник", 1: "Вторник", 2: "Среда", 3: "Четверг",
    4: "Пятница", 5: "Суббота", 6: "Воскресенье",
}


@st.cache_data(show_spinner=False)
def _pdf_for(payload_json: str) -> bytes:
    return api.export_pdf(json.loads(payload_json))


def render() -> None:
    plan = st.session_state.get("plan")
    if not plan or not plan.get("items"):
        st.info("Слева задай настройки и нажми «Сгенерировать программу».")
        return

    items = plan["items"]
    by_day: dict[int, list] = {}
    for it in items:
        by_day.setdefault(it["weekday"], []).append(it)

    for weekday in sorted(by_day):
        day_items = sorted(by_day[weekday], key=lambda x: x.get("order", 0))
        title = WEEKDAY_NAMES.get(weekday, f"День {weekday + 1}")
        with st.expander(f"{title}  ·  упражнений: {len(day_items)}", expanded=True):
            for it in day_items:
                ex = it["exercise"]
                key = f"{it['weekday']}_{it.get('order', 0)}_{ex['id']}"
                cimg, c1, c2, c3, c4 = st.columns([1.4, 5, 2, 2, 1])
                img = api.exercise_image(ex)
                if img:
                    cimg.image(img, width="stretch")
                with c1:
                    st.markdown(f"**{ex['name']}**")
                    st.caption(f"{ex.get('target', '—')}  ·  {ex.get('equipment', '—')}")
                new_sets = c2.number_input(
                    "подходы", min_value=1, max_value=10, value=int(it["sets"]),
                    key=f"sets_{key}", label_visibility="collapsed",
                )
                if int(new_sets) != it["sets"]:
                    it["sets"] = int(new_sets)
                c3.markdown(
                    f"<div style='padding-top:6px'>× {it['reps']} повт.</div>",
                    unsafe_allow_html=True,
                )
                if c4.button("Удалить", key=f"del_{key}", help="Убрать упражнение"):
                    items.remove(it)
                    st.rerun()

    st.divider()
    _render_actions(plan)


def _render_actions(plan: dict) -> None:
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Сохранить программу", width="stretch"):
            try:
                saved = api.save_plan(api.payload_from_plan(plan))
                plan["id"] = saved.get("id")
                st.success(f"Сохранено (ID {saved.get('id')})")
            except Exception as exc:
                st.error(f"Не удалось сохранить: {exc}")

    with col2:
        try:
            payload = api.payload_from_plan(plan)
            data = _pdf_for(json.dumps(payload, sort_keys=True, ensure_ascii=False))
            st.download_button(
                "Скачать PDF",
                data=data,
                file_name=f"{plan.get('name', 'plan')}.pdf",
                mime="application/pdf",
                width="stretch",
                type="primary",
            )
        except Exception as exc:
            st.error(f"Не удалось сформировать PDF: {exc}")
