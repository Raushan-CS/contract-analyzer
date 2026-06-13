"""Generate a downloadable PDF report of the analysis using PyMuPDF."""
from __future__ import annotations

from typing import Any, Dict, List

import fitz  # PyMuPDF

# Reusable font objects for measuring text (so line wrapping matches what
# insert_textbox will actually render).
_FONT_REG = fitz.Font("helv")
_FONT_BOLD = fitz.Font("hebo")

_PAGE_MARGIN = 50
_LINE_FACTOR = 1.35  # line height relative to font size


def _color_rgb(color: str):
    return {
        "green": (0.13, 0.55, 0.13),
        "yellow": (0.85, 0.65, 0.0),
        "red": (0.80, 0.10, 0.10),
    }.get(color, (0.2, 0.2, 0.2))


def _wrap(text: str, font: fitz.Font, size: float, max_width: float) -> List[str]:
    """Word-wrap text to max_width, honoring explicit newlines."""
    lines: List[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if font.text_length(candidate, size) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines or [""]


def build_report_pdf(analysis: Dict[str, Any], contract_title: str = "Contract") -> bytes:
    """Render the analysis into a PDF and return its bytes."""
    doc = fitz.open()
    page = doc.new_page()  # default A4
    width = page.rect.width - 2 * _PAGE_MARGIN
    bottom = page.rect.height - _PAGE_MARGIN
    state = {"page": page, "y": _PAGE_MARGIN}

    def write(text: str, size: int = 11, color=(0, 0, 0), gap: int = 6, bold: bool = False) -> None:
        text = (text or "").strip() or "—"
        font = _FONT_BOLD if bold else _FONT_REG
        fontname = "hebo" if bold else "helv"
        line_h = size * _LINE_FACTOR

        # Draw line by line at explicit baselines. insert_text places text at a
        # point (the baseline), so it never depends on box sizing and won't
        # silently drop content the way insert_textbox can.
        for line in _wrap(text, font, size, width):
            if state["y"] + line_h > bottom:
                state["page"] = doc.new_page()
                state["y"] = _PAGE_MARGIN
            baseline = state["y"] + size  # baseline sits one font-size below top
            state["page"].insert_text(
                (_PAGE_MARGIN, baseline), line, fontname=fontname, fontsize=size, color=color
            )
            state["y"] += line_h
        state["y"] += gap

    # Header
    write("Contract Analysis & Risk Report", size=20, bold=True, gap=4)
    write(contract_title, size=12, color=(0.4, 0.4, 0.4), gap=12)

    # Risk score
    score = analysis.get("risk_score", 0)
    color = analysis.get("risk_color", "green")
    write(
        f"Overall Risk Score: {score}/100  ({str(color).upper()})",
        size=15, bold=True, color=_color_rgb(color), gap=14,
    )

    # Summary
    write("Summary", size=14, bold=True, gap=4)
    write(analysis.get("summary") or "N/A", gap=14)

    # Risky clauses
    write("Risky Clauses", size=14, bold=True, gap=6)
    risky = analysis.get("risky_clauses") or []
    if not risky:
        write("None identified.", gap=10)
    for rc in risky:
        clause = rc.get("clause", "Clause")
        category = rc.get("category", "")
        risk = rc.get("risk", "")
        explanation = rc.get("explanation", "")
        write(f"- {clause}  [{category} / {risk}]", size=11, bold=True, gap=2)
        write(explanation, size=10, color=(0.25, 0.25, 0.25), gap=8)

    # Missing clauses
    write("Missing Standard Clauses", size=14, bold=True, gap=6)
    missing = analysis.get("missing_clauses") or []
    if not missing:
        write("None - all standard clauses appear present.", gap=10)
    else:
        for m in missing:
            write(f"- {m}", gap=4)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
