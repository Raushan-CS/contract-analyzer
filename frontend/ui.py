"""Presentation helpers for the Streamlit UI: theme CSS and HTML components.

Kept separate from app.py so the page logic stays readable. All functions
return HTML strings (rendered with st.markdown(..., unsafe_allow_html=True))
or inject global CSS.
"""
from __future__ import annotations

import html
from typing import Dict

import streamlit as st

# Risk palette — single source of truth for color across the app.
RISK_COLORS: Dict[str, Dict[str, str]] = {
    "green": {"main": "#16a34a", "soft": "#dcfce7", "text": "#166534", "label": "Low Risk"},
    "yellow": {"main": "#d97706", "soft": "#fef3c7", "text": "#92400e", "label": "Moderate Risk"},
    "red": {"main": "#dc2626", "soft": "#fee2e2", "text": "#991b1b", "label": "High Risk"},
}

SEVERITY = {
    "high": {"main": "#dc2626", "soft": "#fee2e2", "text": "#991b1b"},
    "medium": {"main": "#d97706", "soft": "#fef3c7", "text": "#92400e"},
    "low": {"main": "#16a34a", "soft": "#dcfce7", "text": "#166534"},
}


def inject_css() -> None:
    """Inject the global stylesheet that gives the app its product feel."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"], .stMarkdown, .stButton, .stTextArea, p, span, div {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        /* Leave room at the top for Streamlit's status/spinner banner so it
           doesn't clip the header, and widen the content rhythm */
        .block-container { padding-top: 3.5rem; padding-bottom: 4rem; max-width: 1180px; }

        /* Hide the hamburger menu and footer, but keep the header bar visible
           so the "Running..." status banner has space and doesn't overlap. */
        #MainMenu, footer { visibility: hidden; }
        header[data-testid="stHeader"] { background: transparent; }

        /* ---- App header / brand bar ---- */
        .app-header {
            display: flex; align-items: center; gap: 14px;
            padding: 18px 24px; margin-bottom: 22px;
            background: linear-gradient(135deg, #4f46e5 0%, #6d28d9 100%);
            border-radius: 16px; color: #fff;
            box-shadow: 0 10px 30px -12px rgba(79,70,229,0.55);
        }
        .app-header .logo {
            width: 46px; height: 46px; border-radius: 12px;
            background: rgba(255,255,255,0.16);
            display: flex; align-items: center; justify-content: center;
            font-size: 24px; flex-shrink: 0;
        }
        .app-header h1 { font-size: 22px; font-weight: 800; margin: 0; line-height: 1.2; letter-spacing: -0.02em; }
        .app-header p { margin: 2px 0 0; font-size: 13px; opacity: 0.85; font-weight: 400; }

        /* ---- Generic card ---- */
        .card {
            background: #fff; border: 1px solid #eceef3; border-radius: 16px;
            padding: 22px 24px; box-shadow: 0 1px 2px rgba(16,24,40,0.04);
            height: 100%;
        }
        .card h3 {
            font-size: 13px; font-weight: 700; text-transform: uppercase;
            letter-spacing: 0.06em; color: #6b7280; margin: 0 0 14px;
        }

        /* ---- Score hero ---- */
        .score-hero {
            display: flex; align-items: center; gap: 28px;
            background: #fff; border: 1px solid #eceef3; border-radius: 18px;
            padding: 26px 30px; box-shadow: 0 1px 2px rgba(16,24,40,0.04);
            margin-bottom: 20px;
        }
        .score-hero .meta { flex: 1; }
        .pill {
            display: inline-block; padding: 5px 12px; border-radius: 999px;
            font-size: 12px; font-weight: 700; letter-spacing: 0.03em;
        }
        .score-hero h2 { font-size: 20px; font-weight: 700; margin: 12px 0 6px; color: #111827; letter-spacing: -0.01em; }
        .score-hero p.summary { font-size: 14.5px; line-height: 1.6; color: #4b5563; margin: 0; }

        /* ---- Stat tiles ---- */
        .stat-row { display: flex; gap: 14px; margin-bottom: 22px; }
        .stat {
            flex: 1; background: #fff; border: 1px solid #eceef3; border-radius: 14px;
            padding: 16px 18px;
        }
        .stat .num { font-size: 28px; font-weight: 800; line-height: 1; letter-spacing: -0.02em; }
        .stat .lbl { font-size: 12.5px; color: #6b7280; margin-top: 6px; font-weight: 500; }

        /* ---- Clause / finding rows ---- */
        .finding {
            border: 1px solid #eceef3; border-left-width: 4px; border-radius: 10px;
            padding: 14px 16px; margin-bottom: 10px; background: #fff;
        }
        .finding .top { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
        .finding .name { font-weight: 650; font-size: 14.5px; color: #111827; }
        .finding .tag {
            font-size: 11px; font-weight: 700; padding: 2px 9px; border-radius: 6px;
            text-transform: uppercase; letter-spacing: 0.03em;
        }
        .finding .desc { font-size: 13.5px; color: #4b5563; line-height: 1.55; margin: 0; }

        .missing-item {
            display: flex; align-items: center; gap: 10px; padding: 10px 14px;
            background: #fff7ed; border: 1px solid #fed7aa; border-radius: 10px; margin-bottom: 8px;
            font-size: 14px; color: #9a3412; font-weight: 500;
        }
        .all-present {
            display: flex; align-items: center; gap: 10px; padding: 14px 16px;
            background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 10px;
            color: #166534; font-weight: 600; font-size: 14px;
        }

        /* ---- Empty state ---- */
        .empty {
            text-align: center; padding: 60px 20px; color: #6b7280;
            border: 2px dashed #e5e7eb; border-radius: 18px; background: #fafbfc;
        }
        .empty .ico { font-size: 46px; margin-bottom: 12px; }
        .empty h3 { color: #374151; font-weight: 700; margin: 0 0 6px; font-size: 18px; }
        .empty p { margin: 0; font-size: 14px; }

        /* ---- Buttons ---- */
        .stButton > button, .stDownloadButton > button {
            border-radius: 10px; font-weight: 600; font-size: 14px;
            border: 1px solid transparent; transition: all 0.15s ease;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #4f46e5, #6d28d9); border: none;
            box-shadow: 0 6px 16px -6px rgba(79,70,229,0.6);
        }
        .stButton > button[kind="primary"]:hover { filter: brightness(1.06); transform: translateY(-1px); }

        /* ---- Sidebar ---- */
        section[data-testid="stSidebar"] {
            background: #fbfbfd; border-right: 1px solid #eef0f4;
            min-width: 360px; width: 360px;
        }
        section[data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
        section[data-testid="stSidebar"] textarea { font-size: 13px; line-height: 1.5; }

        /* ---- Tabs ---- */
        .stTabs [data-baseweb="tab-list"] { gap: 4px; }
        .stTabs [data-baseweb="tab"] {
            border-radius: 9px 9px 0 0; font-weight: 600; font-size: 14px; padding: 8px 16px;
        }

        .section-label {
            font-size: 13px; font-weight: 700; text-transform: uppercase;
            letter-spacing: 0.06em; color: #6b7280; margin: 6px 0 12px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def header() -> None:
    st.markdown(
        """
        <div class="app-header">
            <div class="logo">📄</div>
            <div>
                <h1>Contract Analyzer & Risk Scorer</h1>
                <p>AI-powered clause review, risk scoring, and document Q&amp;A</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_gauge_svg(score: int, color_key: str) -> str:
    """Return an SVG semicircular gauge for the risk score."""
    c = RISK_COLORS.get(color_key, RISK_COLORS["green"])
    # Semicircle arc from 180deg to 0deg; radius 80, center (100,100).
    import math

    frac = max(0, min(100, score)) / 100
    angle = math.pi * (1 - frac)  # pi -> 0
    end_x = 100 + 80 * math.cos(angle)
    end_y = 100 - 80 * math.sin(angle)
    large = 0  # always <= 180deg
    return f"""
    <svg width="190" height="118" viewBox="0 0 200 118">
      <path d="M 20 100 A 80 80 0 0 1 180 100" fill="none"
            stroke="#eef0f4" stroke-width="16" stroke-linecap="round"/>
      <path d="M 20 100 A 80 80 0 {large} 1 {end_x:.2f} {end_y:.2f}" fill="none"
            stroke="{c['main']}" stroke-width="16" stroke-linecap="round"/>
      <text x="100" y="92" text-anchor="middle" font-size="42" font-weight="800"
            fill="{c['main']}" font-family="Inter, sans-serif">{score}</text>
      <text x="100" y="110" text-anchor="middle" font-size="12" font-weight="600"
            fill="#9ca3af" font-family="Inter, sans-serif">out of 100</text>
    </svg>
    """


def score_hero(score: int, color_key: str, doc_name: str, summary: str) -> str:
    c = RISK_COLORS.get(color_key, RISK_COLORS["green"])
    gauge = risk_gauge_svg(score, color_key)
    return f"""
    <div class="score-hero">
        <div>{gauge}</div>
        <div class="meta">
            <span class="pill" style="background:{c['soft']};color:{c['text']};">{c['label']}</span>
            <h2>{html.escape(doc_name)}</h2>
            <p class="summary">{html.escape(summary) if summary else 'No summary available.'}</p>
        </div>
    </div>
    """


def stat_tiles(risky_count: int, missing_count: int, chunks: int) -> str:
    return f"""
    <div class="stat-row">
        <div class="stat"><div class="num" style="color:#dc2626;">{risky_count}</div>
            <div class="lbl">Risky clauses flagged</div></div>
        <div class="stat"><div class="num" style="color:#d97706;">{missing_count}</div>
            <div class="lbl">Standard clauses missing</div></div>
        <div class="stat"><div class="num" style="color:#4f46e5;">{chunks}</div>
            <div class="lbl">Sections indexed</div></div>
    </div>
    """


def finding_card(clause: str, category: str, severity: str, explanation: str) -> str:
    sev = SEVERITY.get((severity or "").lower(), {"main": "#6b7280", "soft": "#f3f4f6", "text": "#374151"})
    return f"""
    <div class="finding" style="border-left-color:{sev['main']};">
        <div class="top">
            <span class="name">{html.escape(clause or 'Clause')}</span>
            <span class="tag" style="background:{sev['soft']};color:{sev['text']};">{html.escape((severity or 'n/a').upper())}</span>
            <span class="tag" style="background:#eef2ff;color:#4338ca;">{html.escape(category or 'general')}</span>
        </div>
        <p class="desc">{html.escape(explanation or '')}</p>
    </div>
    """


def missing_item(name: str) -> str:
    return f"<div class='missing-item'>⚠️ {html.escape(name)}</div>"


def all_present() -> str:
    return "<div class='all-present'>✓ All standard clauses appear to be present.</div>"


def empty_state() -> str:
    return """
    <div class="empty">
        <div class="ico">📑</div>
        <h3>No contract analyzed yet</h3>
        <p>Upload a PDF or paste contract text in the sidebar, then click <b>Analyze Contract</b>.</p>
    </div>
    """
