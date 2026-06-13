"""Generate a downloadable PDF report of the analysis using PyMuPDF."""
from __future__ import annotations

from typing import Any, Dict

import fitz  # PyMuPDF


def _color_rgb(color: str):
    return {
        "green": (0.13, 0.55, 0.13),
        "yellow": (0.85, 0.65, 0.0),
        "red": (0.80, 0.10, 0.10),
    }.get(color, (0.2, 0.2, 0.2))


def build_report_pdf(analysis: Dict[str, Any], contract_title: str = "Contract") -> bytes:
    """Render the analysis into a PDF and return its bytes."""
    doc = fitz.open()
    page = doc.new_page()  # default A4

    margin = 50
    width = page.rect.width - 2 * margin
    y = margin

    def write(text: str, size: int = 11, color=(0, 0, 0), gap: int = 6, bold: bool = False):
        nonlocal y, page
        font = "helv" if not bold else "hebo"
        # Paginate when near the bottom.
        if y > page.rect.height - margin:
            page = doc.new_page()
            y = margin
        rect = fitz.Rect(margin, y, margin + width, page.rect.height - margin)
        used = page.insert_textbox(
            rect, text, fontname=font, fontsize=size, color=color, align=0
        )
        # insert_textbox returns remaining vertical space; recompute height.
        lines = max(1, (len(text) // 95) + text.count("\n") + 1)
        y += lines * (size + 3) + gap

    # Header
    write("Contract Analysis & Risk Report", size=20, bold=True, gap=4)
    write(contract_title, size=12, color=(0.4, 0.4, 0.4), gap=12)

    # Risk score
    score = analysis.get("risk_score", 0)
    color = analysis.get("risk_color", "green")
    write(
        f"Overall Risk Score: {score}/100  ({color.upper()})",
        size=15,
        bold=True,
        color=_color_rgb(color),
        gap=12,
    )

    # Summary
    write("Summary", size=14, bold=True, gap=4)
    write(analysis.get("summary", "N/A"), gap=14)

    # Risky clauses
    write("Risky Clauses", size=14, bold=True, gap=4)
    risky = analysis.get("risky_clauses", [])
    if not risky:
        write("None identified.", gap=10)
    for rc in risky:
        clause = rc.get("clause", "Clause")
        category = rc.get("category", "")
        risk = rc.get("risk", "")
        explanation = rc.get("explanation", "")
        write(f"- {clause}  [{category} / {risk}]", size=11, bold=True, gap=2)
        write(f"  {explanation}", size=10, color=(0.25, 0.25, 0.25), gap=8)

    # Missing clauses
    write("Missing Standard Clauses", size=14, bold=True, gap=4)
    missing = analysis.get("missing_clauses", [])
    if not missing:
        write("None - all standard clauses appear present.", gap=10)
    else:
        write("\n".join(f"- {m}" for m in missing), gap=10)

    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes
