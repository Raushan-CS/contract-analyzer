"""Risk analysis of a contract using Gemini."""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List

from backend.config import (
    GENERATION_MODEL,
    RISK_GREEN_MAX,
    RISK_YELLOW_MAX,
    configure_gemini,
)

# Standard clauses we expect a well-formed contract to contain. Used both in
# the prompt and as a hint for the "missing clauses" check.
STANDARD_CLAUSES = [
    "Termination",
    "Liability / Limitation of Liability",
    "Indemnification",
    "Confidentiality",
    "Governing Law",
    "Dispute Resolution / Arbitration",
    "Payment Terms",
    "Force Majeure",
    "Intellectual Property",
    "Warranties",
]

_ANALYSIS_PROMPT = """You are an expert contract attorney. Analyze the contract below and assess its risk.

Focus on risky clauses related to: liability, termination, indemnity, and penalties.
Also identify which of these STANDARD clauses are MISSING from the contract:
{standard_clauses}

Return ONLY a valid JSON object (no markdown, no code fences) with EXACTLY this shape:
{{
  "risk_score": <integer 0-100, where higher means riskier>,
  "risky_clauses": [
    {{
      "clause": "<short clause name or quoted snippet>",
      "category": "<liability|termination|indemnity|penalty|other>",
      "risk": "<low|medium|high>",
      "explanation": "<plain-English why this is risky>"
    }}
  ],
  "missing_clauses": ["<name of a standard clause that is absent>"],
  "summary": "<2-4 sentence plain-English overview of the contract and its overall risk>"
}}

CONTRACT:
\"\"\"
{contract}
\"\"\"
"""

_CLAUSE_SUMMARY_PROMPT = """You are a contract attorney explaining clauses to a non-lawyer.
For each numbered clause below, give a one-sentence plain-English summary.

Return ONLY a valid JSON array (no markdown) of objects with this shape:
[{{"clause_number": <int>, "summary": "<plain English>"}}]

CLAUSES:
{clauses}
"""


def _extract_json(raw: str) -> Any:
    """Parse JSON from a model response, tolerating code fences / prose."""
    text = raw.strip()
    # Strip ```json ... ``` fences if present.
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Fall back to grabbing the first {...} or [...] block.
        match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise


def risk_color(score: int) -> str:
    """Map a 0-100 risk score to a color label."""
    if score < RISK_GREEN_MAX:
        return "green"
    if score <= RISK_YELLOW_MAX:
        return "yellow"
    return "red"


def analyze_contract(contract_text: str) -> Dict[str, Any]:
    """Run the structured risk analysis and return a normalized dict."""
    genai = configure_gemini()
    model = genai.GenerativeModel(GENERATION_MODEL)

    prompt = _ANALYSIS_PROMPT.format(
        standard_clauses=", ".join(STANDARD_CLAUSES),
        # Cap input to keep within free-tier token limits.
        contract=contract_text[:30000],
    )

    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.2, "response_mime_type": "application/json"},
    )
    data = _extract_json(response.text)

    # Normalize / validate fields so the frontend can rely on them.
    score = int(data.get("risk_score", 0))
    score = max(0, min(100, score))

    return {
        "risk_score": score,
        "risk_color": risk_color(score),
        "risky_clauses": data.get("risky_clauses", []) or [],
        "missing_clauses": data.get("missing_clauses", []) or [],
        "summary": data.get("summary", "") or "",
    }


def summarize_clauses(chunks: List[str]) -> List[Dict[str, Any]]:
    """Produce plain-English summaries for each clause/chunk."""
    if not chunks:
        return []

    genai = configure_gemini()
    model = genai.GenerativeModel(GENERATION_MODEL)

    numbered = "\n\n".join(f"[Clause {i}]\n{c}" for i, c in enumerate(chunks))
    prompt = _CLAUSE_SUMMARY_PROMPT.format(clauses=numbered[:30000])

    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.2, "response_mime_type": "application/json"},
    )
    try:
        summaries = _extract_json(response.text)
    except (json.JSONDecodeError, ValueError):
        summaries = []

    by_index = {int(s["clause_number"]): s.get("summary", "") for s in summaries if "clause_number" in s}
    return [
        {"clause_number": i, "text": chunk, "summary": by_index.get(i, "")}
        for i, chunk in enumerate(chunks)
    ]
