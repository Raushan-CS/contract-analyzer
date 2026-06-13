"""Document text extraction (PDF / DOCX / TXT) and clause chunking."""
from __future__ import annotations

import io
import os
import re
from typing import List

import fitz  # PyMuPDF

from backend.config import CHUNK_SIZE_TOKENS, CHUNK_OVERLAP_TOKENS

# File extensions we can extract text from.
SUPPORTED_EXTENSIONS = ("pdf", "docx", "txt")


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF."""
    text_parts: List[str] = []
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text_parts.append(page.get_text("text"))
    return clean_text("\n".join(text_parts))


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from a .docx (Word) file, including tables.

    Note: this handles modern Office Open XML .docx only. The legacy binary
    .doc format is not supported by python-docx and must be converted first.
    """
    import docx  # python-docx (imported lazily to keep startup fast)

    document = docx.Document(io.BytesIO(file_bytes))

    parts: List[str] = [p.text for p in document.paragraphs]

    # Pull text out of tables too — contracts often use them for terms/fees.
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    return clean_text("\n".join(parts))


def extract_text(file_bytes: bytes, filename: str) -> str:
    """Dispatch to the right extractor based on the file extension.

    Raises ValueError for unsupported formats (with a helpful message for the
    legacy .doc format).
    """
    ext = os.path.splitext(filename)[1].lower().lstrip(".")

    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    if ext == "docx":
        return extract_text_from_docx(file_bytes)
    if ext == "txt":
        return clean_text(file_bytes.decode("utf-8", errors="replace"))
    if ext == "doc":
        raise ValueError(
            "Legacy .doc files are not supported. Please save the document as "
            ".docx or .pdf and upload again."
        )
    raise ValueError(
        f"Unsupported file type '.{ext}'. Supported formats: "
        f"{', '.join('.' + e for e in SUPPORTED_EXTENSIONS)}."
    )


def clean_text(text: str) -> str:
    """Normalize whitespace while preserving paragraph breaks."""
    # Collapse 3+ newlines to 2, and runs of spaces/tabs to a single space.
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _approx_tokens(text: str) -> int:
    """Rough token estimate (~0.75 words per token / ~4 chars per token).

    We avoid a heavy tokenizer dependency; ~4 chars per token is the standard
    approximation and is good enough for chunk sizing.
    """
    return max(1, len(text) // 4)


def chunk_text(
    text: str,
    chunk_size_tokens: int = CHUNK_SIZE_TOKENS,
    overlap_tokens: int = CHUNK_OVERLAP_TOKENS,
) -> List[str]:
    """Split contract text into overlapping, clause-aware chunks.

    Strategy: split on paragraph/clause boundaries first, then pack paragraphs
    into chunks of ~chunk_size_tokens with ~overlap_tokens carried over between
    consecutive chunks so context is preserved for retrieval.
    """
    if not text.strip():
        return []

    chars_per_chunk = chunk_size_tokens * 4
    overlap_chars = overlap_tokens * 4

    # Split into paragraph-ish units; numbered clauses (e.g. "1.", "12.3") are
    # common in contracts, so we keep them as natural boundaries.
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    chunks: List[str] = []
    current = ""

    for para in paragraphs:
        # If a single paragraph is larger than a chunk, hard-split it.
        if len(para) > chars_per_chunk:
            if current:
                chunks.append(current.strip())
                current = ""
            for piece in _hard_split(para, chars_per_chunk, overlap_chars):
                chunks.append(piece.strip())
            continue

        if len(current) + len(para) + 1 <= chars_per_chunk:
            current = f"{current}\n\n{para}" if current else para
        else:
            chunks.append(current.strip())
            # Carry overlap from the tail of the previous chunk.
            tail = current[-overlap_chars:] if overlap_chars else ""
            current = f"{tail}\n\n{para}".strip() if tail else para

    if current.strip():
        chunks.append(current.strip())

    return [c for c in chunks if c]


def _hard_split(text: str, size: int, overlap: int) -> List[str]:
    """Split an oversized block into fixed windows with overlap."""
    pieces: List[str] = []
    start = 0
    step = max(1, size - overlap)
    while start < len(text):
        pieces.append(text[start : start + size])
        start += step
    return pieces
