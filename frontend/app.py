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
from backend.parser import chunk_text, extract_text_from_pdf  # noqa: E402
from backend.rag import answer_question  # noqa: E402
from backend.report import build_report_pdf  # noqa: E402

st.set_page_config(page_title="Contract Analyzer & Risk Scorer", page_icon="📄", layout="wide")

# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------
if "analysis" not in st.session_state:
    st.session_state.analysis = None
if "clause_summaries" not in st.session_state:
    st.session_state.clause_summaries = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {"role", "content"}
if "doc_name" not in st.session_state:
    st.session_state.doc_name = "Contract"


def _risk_badge(color: str, score: int) -> str:
    hexes = {"green": "#22a522", "yellow": "#d9a400", "red": "#cc1a1a"}
    return (
        f"<div style='display:inline-block;padding:10px 18px;border-radius:8px;"
        f"background:{hexes.get(color, '#666')};color:white;font-size:22px;"
        f"font-weight:700;'>Risk Score: {score}/100 — {color.upper()}</div>"
    )


# ---------------------------------------------------------------------------
# Sidebar: upload / input
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("📄 Upload Contract")

    if not GEMINI_API_KEY:
        st.error("GEMINI_API_KEY is not set. Add it to your .env file or Streamlit secrets.")

    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    pasted = st.text_area("...or paste contract text", height=200)

    analyze_clicked = st.button("🔍 Analyze Contract", type="primary", use_container_width=True)

    st.markdown("---")
    st.caption("Powered by Gemini 1.5 Flash + ChromaDB")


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
                    contract_text = extract_text_from_pdf(uploaded.read())
                    st.session_state.doc_name = uploaded.name
                else:
                    contract_text = pasted
                    st.session_state.doc_name = "Pasted contract"

                if not contract_text.strip():
                    st.error("No extractable text found in the input.")
                else:
                    chunks = chunk_text(contract_text)
                    index_chunks(chunks)
                    analysis = analyze_contract(contract_text)
                    analysis["title"] = st.session_state.doc_name
                    st.session_state.analysis = analysis
                    st.session_state.clause_summaries = summarize_clauses(chunks)
                    st.session_state.chat_history = []  # reset chat for new doc
                    st.success(f"Analyzed and indexed {len(chunks)} clause chunks.")
            except Exception as exc:  # surface API/errors in the UI
                st.error(f"Analysis failed: {exc}")


# ---------------------------------------------------------------------------
# Main area: results
# ---------------------------------------------------------------------------
st.title("Intelligent Contract Analyzer & Risk Scorer")

analysis = st.session_state.analysis

if analysis is None:
    st.info("Upload a PDF or paste contract text in the sidebar, then click **Analyze Contract**.")
else:
    st.markdown(_risk_badge(analysis["risk_color"], analysis["risk_score"]), unsafe_allow_html=True)
    st.markdown("### Summary")
    st.write(analysis["summary"])

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### ⚠️ Risky Clauses")
        if not analysis["risky_clauses"]:
            st.write("None identified.")
        for rc in analysis["risky_clauses"]:
            risk = (rc.get("risk") or "").lower()
            icon = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(risk, "⚪")
            with st.expander(f"{icon} {rc.get('clause', 'Clause')} — {rc.get('category', '')}"):
                st.write(rc.get("explanation", ""))

    with col2:
        st.markdown("### 📋 Missing Standard Clauses")
        if not analysis["missing_clauses"]:
            st.success("All standard clauses appear to be present.")
        for m in analysis["missing_clauses"]:
            st.write(f"- {m}")

    # Clause-by-clause plain-English summaries
    if st.session_state.clause_summaries:
        st.markdown("### 🧾 Clause-by-Clause Plain English")
        for cs in st.session_state.clause_summaries:
            with st.expander(f"Clause {cs['clause_number']}"):
                if cs.get("summary"):
                    st.markdown(f"**Plain English:** {cs['summary']}")
                st.caption(cs["text"][:1200] + ("..." if len(cs["text"]) > 1200 else ""))

    # Export PDF report
    st.markdown("### 📥 Export")
    pdf_bytes = build_report_pdf(analysis, contract_title=st.session_state.doc_name)
    st.download_button(
        "Download PDF Report",
        data=pdf_bytes,
        file_name="contract_report.pdf",
        mime="application/pdf",
    )

    # -----------------------------------------------------------------------
    # RAG chat
    # -----------------------------------------------------------------------
    st.markdown("---")
    st.markdown("### 💬 Ask about this contract")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    question = st.chat_input("e.g. What happens if I breach this contract?")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            with st.spinner("Searching the contract..."):
                try:
                    result = answer_question(question)
                    answer = result["answer"]
                except Exception as exc:
                    answer = f"Error: {exc}"
                st.write(answer)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
