"""FastAPI application exposing the contract-analysis pipeline.

Endpoints
---------
GET  /                 health check
POST /analyze          upload a PDF or post raw text -> full analysis
POST /chat             ask a question grounded in the last analyzed contract
POST /report           build a downloadable PDF report from an analysis payload

The Streamlit frontend can either call these endpoints or import the backend
modules directly; both paths share the same logic.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel

from backend.analyzer import analyze_contract, summarize_clauses
from backend.embedder import index_chunks
from backend.parser import chunk_text, extract_text
from backend.rag import answer_question
from backend.report import build_report_pdf

app = FastAPI(title="Contract Analyzer & Risk Scorer", version="1.0.0")


class AnalyzeResponse(BaseModel):
    risk_score: int
    risk_color: str
    risky_clauses: List[Dict[str, Any]]
    missing_clauses: List[str]
    summary: str
    chunks_indexed: int
    clause_summaries: List[Dict[str, Any]]


class ChatRequest(BaseModel):
    question: str
    n_results: int = 4


class ChatResponse(BaseModel):
    answer: str
    sources: List[str]


@app.get("/")
def health() -> Dict[str, str]:
    return {"status": "ok", "service": "contract-analyzer"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    file: Optional[UploadFile] = File(default=None),
    text: Optional[str] = Form(default=None),
) -> AnalyzeResponse:
    """Analyze an uploaded PDF/DOCX/TXT file or pasted contract text."""
    if file is not None:
        raw = await file.read()
        try:
            contract_text = extract_text(raw, file.filename or "")
        except ValueError as exc:
            raise HTTPException(status_code=415, detail=str(exc))
    elif text:
        contract_text = text
    else:
        raise HTTPException(status_code=400, detail="Provide a file or contract text.")

    if not contract_text.strip():
        raise HTTPException(status_code=422, detail="No extractable text found in the input.")

    chunks = chunk_text(contract_text)
    chunks_indexed = index_chunks(chunks)
    analysis = analyze_contract(contract_text)
    clause_summaries = summarize_clauses(chunks)

    return AnalyzeResponse(
        **analysis,
        chunks_indexed=chunks_indexed,
        clause_summaries=clause_summaries,
    )


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    """Answer a question grounded in the indexed contract."""
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question must not be empty.")
    result = answer_question(req.question, n_results=req.n_results)
    return ChatResponse(answer=result["answer"], sources=result["sources"])


@app.post("/report")
def report(analysis: Dict[str, Any]) -> Response:
    """Build a PDF report from an analysis payload and return it for download."""
    pdf_bytes = build_report_pdf(analysis, contract_title=analysis.get("title", "Contract"))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=contract_report.pdf"},
    )
