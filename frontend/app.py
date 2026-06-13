"""Streamlit UI for the Contract Analyzer & Risk Scorer.

Run from the project root:
    streamlit run frontend/app.py

This app imports the backend package directly (no separate FastAPI server
required), which keeps deployment on Streamlit Cloud to a single process.
"""
import os
import sys

import streamlit as st

# Make the project root importable so `backend` resolves when Streamlit runs
# this file directly.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

from backend.analyzer import analyze_contract, summarize_clauses  # noqa: E402
from backend.config import GEMINI_API_KEY  # noqa: E402
from backend.embedder import index_chunks  # noqa: E402
from backend.parser import chunk_text, extract_text  # noqa: E402
from backend.rag import answer_question  # noqa: E402
from backend.report import build_report_pdf  # noqa: E402
from frontend import ui  # noqa: E402

st.set_page_config(
    page_title="Contract Analyzer & Risk Scorer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)
ui.inject_css()

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
_DEFAULTS = {
    "analysis": None,
    "clause_summaries": [],
    "chat_history": [],          # list of {"role", "content"}
    "doc_name": "Contract",
    "chunks_indexed": 0,
}
for _key, _val in _DEFAULTS.items():
    st.session_state.setdefault(_key, _val)


# ---------------------------------------------------------------------------
# Sidebar: upload / input
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("#### 📄 Document")
    st.caption("Upload a contract or paste its text to begin.")

    if not GEMINI_API_KEY:
        st.error("GEMINI_API_KEY not set. Add it to `.env` or Streamlit secrets.")

    input_mode = st.radio(
        "Input method", ["Upload file", "Paste text"], horizontal=True, label_visibility="collapsed"
    )

    uploaded = None
    pasted = ""
    if input_mode == "Upload file":
        uploaded = st.file_uploader(
            "Drop a PDF, DOCX, or TXT file here",
            type=["pdf", "docx", "txt"],
            label_visibility="collapsed",
        )
    else:
        pasted = st.text_area(
            "Contract text", height=420, placeholder="Paste the full contract text here...",
            label_visibility="collapsed",
        )

    analyze_clicked = st.button("🔍  Analyze Contract", type="primary", use_container_width=True)

    if st.session_state.analysis is not None:
        if st.button("↺  Clear & start over", use_container_width=True):
            for _key, _val in _DEFAULTS.items():
                st.session_state[_key] = _val
            st.rerun()

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    st.divider()
    st.caption("Powered by Google Gemini + ChromaDB")
    st.caption("⚖️ Informational only — not legal advice.")


# ---------------------------------------------------------------------------
# Run analysis
# ---------------------------------------------------------------------------
if analyze_clicked:
    if not GEMINI_API_KEY:
        st.sidebar.error("Cannot analyze without GEMINI_API_KEY.")
    elif uploaded is None and not pasted.strip():
        st.sidebar.warning("Please upload a PDF or paste some text first.")
    else:
        with st.spinner("Extracting, embedding, and analyzing the contract..."):
            try:
                if uploaded is not None:
                    contract_text = extract_text(uploaded.read(), uploaded.name)
                    st.session_state.doc_name = uploaded.name
                else:
                    contract_text = pasted
                    st.session_state.doc_name = "Pasted contract"

                if not contract_text.strip():
                    st.error("No extractable text found in the input.")
                else:
                    chunks = chunk_text(contract_text)
                    st.session_state.chunks_indexed = index_chunks(chunks)
                    analysis = analyze_contract(contract_text)
                    analysis["title"] = st.session_state.doc_name
                    st.session_state.analysis = analysis
                    st.session_state.clause_summaries = summarize_clauses(chunks)
                    st.session_state.chat_history = []  # reset chat for new doc
            except Exception as exc:  # surface API/errors in the UI
                st.error(f"Analysis failed: {exc}")


# ---------------------------------------------------------------------------
# Main area
# ---------------------------------------------------------------------------
ui.header()

analysis = st.session_state.analysis

if analysis is None:
    st.markdown(ui.empty_state(), unsafe_allow_html=True)
else:
    risky = analysis["risky_clauses"]
    missing = analysis["missing_clauses"]

    # Hero: gauge + summary
    st.markdown(
        ui.score_hero(
            analysis["risk_score"], analysis["risk_color"],
            st.session_state.doc_name, analysis["summary"],
        ),
        unsafe_allow_html=True,
    )

    # Stat tiles
    st.markdown(
        ui.stat_tiles(len(risky), len(missing), st.session_state.chunks_indexed),
        unsafe_allow_html=True,
    )

    # Tabbed detail
    tab_risk, tab_missing, tab_clauses, tab_chat = st.tabs(
        ["⚠️ Risky Clauses", "📋 Missing Clauses", "🧾 Clause Summaries", "💬 Ask AI"]
    )

    with tab_risk:
        if not risky:
            st.markdown("<p style='color:#6b7280'>No risky clauses identified.</p>", unsafe_allow_html=True)
        for rc in risky:
            st.markdown(
                ui.finding_card(
                    rc.get("clause", "Clause"), rc.get("category", ""),
                    rc.get("risk", ""), rc.get("explanation", ""),
                ),
                unsafe_allow_html=True,
            )

    with tab_missing:
        if not missing:
            st.markdown(ui.all_present(), unsafe_allow_html=True)
        for m in missing:
            st.markdown(ui.missing_item(m), unsafe_allow_html=True)

    with tab_clauses:
        if not st.session_state.clause_summaries:
            st.markdown("<p style='color:#6b7280'>No clause summaries available.</p>", unsafe_allow_html=True)
        for cs in st.session_state.clause_summaries:
            with st.expander(f"Section {cs['clause_number'] + 1}"):
                if cs.get("summary"):
                    st.markdown(f"**Plain English.** {cs['summary']}")
                st.caption(cs["text"][:1200] + ("..." if len(cs["text"]) > 1200 else ""))

    with tab_chat:
        st.markdown(
            "<p class='section-label'>Ask anything about this contract</p>", unsafe_allow_html=True
        )
        # Render history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"], avatar="🧑‍💼" if msg["role"] == "user" else "🤖"):
                st.write(msg["content"])

        if not st.session_state.chat_history:
            st.markdown(
                "<p style='color:#9ca3af;font-size:13.5px'>Try: "
                "<i>“What happens if I breach this contract?”</i> or "
                "<i>“Can the client terminate without notice?”</i></p>",
                unsafe_allow_html=True,
            )

        question = st.chat_input("Ask about this contract…")
        if question:
            st.session_state.chat_history.append({"role": "user", "content": question})
            with st.chat_message("user", avatar="🧑‍💼"):
                st.write(question)
            with st.chat_message("assistant", avatar="🤖"):
                with st.spinner("Searching the contract…"):
                    try:
                        answer = answer_question(question)["answer"]
                    except Exception as exc:
                        answer = f"Error: {exc}"
                    st.write(answer)
            st.session_state.chat_history.append({"role": "assistant", "content": answer})

    # Export — anchored below the tabs
    st.divider()
    col_a, col_b = st.columns([3, 1])
    with col_a:
        st.markdown(
            "<p style='color:#6b7280;font-size:13.5px;margin-top:8px'>"
            "Download a formatted PDF report of this analysis to share or archive.</p>",
            unsafe_allow_html=True,
        )
    with col_b:
        pdf_bytes = build_report_pdf(analysis, contract_title=st.session_state.doc_name)
        st.download_button(
            "📥  Download Report",
            data=pdf_bytes,
            file_name="contract_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
