"""RAG chat: answer questions grounded in the indexed contract."""
from __future__ import annotations

from typing import Dict, List

from backend.config import GENERATION_MODEL, configure_gemini
from backend.embedder import query_similar

_RAG_PROMPT = """You are a contract assistant. Answer the user's question using ONLY the
contract excerpts provided below. If the answer is not contained in the excerpts, say so
clearly and do not invent terms.

Be concise and practical. When relevant, quote the specific clause language.

CONTRACT EXCERPTS:
{context}

QUESTION: {question}

ANSWER:"""


def answer_question(question: str, n_results: int = 4) -> Dict[str, object]:
    """Retrieve relevant chunks and generate a grounded answer.

    Returns {"answer": str, "sources": List[str]}.
    """
    chunks: List[str] = query_similar(question, n_results=n_results)

    if not chunks:
        return {
            "answer": "No contract has been analyzed yet, or no relevant text was found. "
            "Please upload and analyze a contract first.",
            "sources": [],
        }

    context = "\n\n---\n\n".join(f"[Excerpt {i + 1}]\n{c}" for i, c in enumerate(chunks))
    prompt = _RAG_PROMPT.format(context=context, question=question)

    genai = configure_gemini()
    model = genai.GenerativeModel(GENERATION_MODEL)
    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.3},
    )

    return {"answer": response.text.strip(), "sources": chunks}
