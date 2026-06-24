from __future__ import annotations

from pathlib import Path

from fpdf import FPDF

from .schemas import AnalysisOut

FONT_PATH = Path(__file__).resolve().parent.parent / "assets" / "fonts" / "DejaVuSans.ttf"

WEEKDAY_NAMES = [
    "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье",
]
INTENSITY_RU = {"low": "низкая", "medium": "средняя", "high": "высокая"}
GOAL_RU = {"strength": "сила", "hypertrophy": "гипертрофия", "endurance": "выносливость"}
STATUS_RU = {"under": "недогружена", "ok": "норма", "over": "перегружена"}


def _font(pdf: FPDF) -> str:
    if FONT_PATH.exists():
        pdf.add_font("DejaVu", "", str(FONT_PATH))
        bold = FONT_PATH.with_name("DejaVuSans-Bold.ttf")

        pdf.add_font("DejaVu", "B", str(bold if bold.exists() else FONT_PATH))
        return "DejaVu"
    return "Helvetica"


def build_plan_pdf(*, name: str, intensity: str, goal: str, items, analysis: AnalysisOut) -> bytes:
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    font = _font(pdf)


    pdf.set_font(font, "", 20)
    pdf.cell(0, 12, name or "Программа тренировок", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font(font, "", 11)
    pdf.set_text_color(90, 90, 90)
    subtitle = (
        f"Интенсивность: {INTENSITY_RU.get(intensity, intensity)}   ·   "
        f"Цель: {GOAL_RU.get(goal, goal)}   ·   "
        f"Баланс: {analysis.balance_score:.0f}/100"
    )
    pdf.cell(0, 8, subtitle, new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(2)


    by_day: dict[int, list] = {}
    for it in items:
        by_day.setdefault(it.weekday, []).append(it)

    for weekday in sorted(by_day):
        day_items = sorted(by_day[weekday], key=lambda x: x.order)
        pdf.set_font(font, "", 14)
        pdf.set_fill_color(33, 102, 172)
        pdf.set_text_color(255, 255, 255)
        day_name = WEEKDAY_NAMES[weekday] if 0 <= weekday < 7 else f"День {weekday + 1}"
        pdf.cell(0, 9, f"  {day_name}", new_x="LMARGIN", new_y="NEXT", fill=True)
        pdf.set_text_color(0, 0, 0)
        pdf.ln(1)

        pdf.set_font(font, "", 10)
        with pdf.table(col_widths=(48, 18, 18, 22), text_align="LEFT") as table:
            header = table.row()
            for title in ("Упражнение", "Подходы", "Мышца", "Инвентарь"):
                header.cell(title)
            for it in day_items:
                ex = it.exercise
                row = table.row()
                row.cell(ex.name)
                row.cell(f"{it.sets}×{it.reps}")
                row.cell(ex.target or "—")
                row.cell(ex.equipment or "—")
        pdf.ln(3)


    pdf.set_font(font, "", 14)
    pdf.set_fill_color(230, 230, 230)
    pdf.cell(0, 9, "  Недельная нагрузка по группам мышц", new_x="LMARGIN", new_y="NEXT", fill=True)
    pdf.ln(1)

    pdf.set_font(font, "", 10)
    with pdf.table(col_widths=(40, 22, 18, 25), text_align="LEFT") as table:
        header = table.row()
        for title in ("Группа", "Подходы/нед", "Дней", "Статус"):
            header.cell(title)
        for load in analysis.loads:
            row = table.row()
            row.cell(load.label)
            row.cell(f"{load.sets:.0f} ({load.target_min:.0f}–{load.target_max:.0f})")
            row.cell(str(load.frequency))
            row.cell(STATUS_RU.get(load.status, load.status))

    out = pdf.output()
    return bytes(out)
