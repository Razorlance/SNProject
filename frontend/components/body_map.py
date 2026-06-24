from __future__ import annotations

import streamlit as st

from .body_paths import BODY_BACK, BODY_FRONT

STATUS_COLORS = {"over": "#d1495b", "ok": "#57a773", "under": "#edae49"}
GREY = "#e3e7ec"
NEUTRAL = "#f3f4f6"
STROKE = "#3a3f47"

STATUS_RU = {"under": "недогружена", "ok": "норма", "over": "перегружена"}


REGION_TO_GROUP = {
    "chest": "chest",
    "abs": "abs",
    "obliques": "abs",
    "biceps": "biceps",
    "triceps": "triceps",
    "forearm": "forearms",
    "deltoids": "shoulders",
    "trapezius": "traps",
    "quadriceps": "quads",
    "adductors": "adductors",
    "calves": "calves",
    "neck": "neck",
    "gluteal": "glutes",
    "hamstring": "hamstrings",
    "lower-back": "lower_back",
    "upper-back": "lats",
}


def colors_from_analysis(analysis: dict) -> dict[str, str]:
    colors: dict[str, str] = {}
    for load in analysis.get("loads", []):
        colors[load["group"]] = STATUS_COLORS.get(load["status"], GREY)
    return colors


def _fill(slug: str, colors: dict[str, str]) -> str:
    group = REGION_TO_GROUP.get(slug)
    if group is None:
        return NEUTRAL
    return colors.get(group, GREY)


def build_body_svg(colors: dict[str, str]) -> str:
    parts: list[str] = []
    for source in (BODY_FRONT, BODY_BACK):
        for slug, paths in source.items():
            fill = _fill(slug, colors)
            for d in paths:
                parts.append(
                    f'<path d="{d}" fill="{fill}" stroke="{STROKE}" '
                    f'stroke-width="1.6" stroke-linejoin="round"/>'
                )
    labels = (
        '<text x="350" y="1488" text-anchor="middle" fill="#5a6068" '
        'font-size="30" font-weight="600">Вид спереди</text>'
        '<text x="1086" y="1488" text-anchor="middle" fill="#5a6068" '
        'font-size="30" font-weight="600">Вид сзади</text>'
    )
    return (
        '<svg viewBox="0 0 1448 1505" width="100%" style="max-width:700px" '
        'xmlns="http://www.w3.org/2000/svg">'
        + "".join(parts)
        + labels
        + "</svg>"
    )


def _legend() -> str:
    def chip(color: str, text: str) -> str:
        return (
            f"<span style='display:inline-flex;align-items:center;margin-right:14px'>"
            f"<span style='width:14px;height:14px;border-radius:3px;background:{color};"
            f"display:inline-block;margin-right:6px;border:1px solid {STROKE}'></span>{text}</span>"
        )

    return (
        "<div style='margin-top:8px;font-size:13px'>"
        + chip(STATUS_COLORS["under"], "недогружена")
        + chip(STATUS_COLORS["ok"], "норма")
        + chip(STATUS_COLORS["over"], "перегружена")
        + chip(GREY, "не задействована")
        + "</div>"
    )


def render(analysis: dict) -> None:
    colors = colors_from_analysis(analysis)
    svg = build_body_svg(colors)
    st.markdown(f"<div style='text-align:center'>{svg}</div>", unsafe_allow_html=True)
    st.markdown(_legend(), unsafe_allow_html=True)
