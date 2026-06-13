# 🏗️ Architecture & Engineering Notes

A developer-focused companion to the [README](./README.md). The README explains
*what* the app does and *why* it matters; this document explains *how it's built*
and the engineering decisions behind it — the kind of detail you'd want before a
demo, a code review, or an interview.

---

## 1. One-Sentence Pitch

> A web app that reads a contract and produces a **risk score (0–100)**, flags
> **dangerous clauses**, detects **missing standard protections**, explains
> everything in **plain English**, and lets you **chat with the document** — on a
> 100% free stack (Gemini free tier + local ChromaDB + Streamlit).

---

## 2. The Big Architectural Decision

The backend is **five plain Python modules**, and the Streamlit frontend
**imports them directly** — it does *not* call the API over HTTP. The whole app
runs as **one process**.

**Why:**
- Streamlit Cloud runs a single process for free. A separate FastAPI server would
  mean two services to host and coordinate.
- Direct imports = simpler, free, fewer moving parts, no network hop.

**But** `backend/main.py` (FastAPI) still exposes the *same* backend functions as
REST endpoints. So the logic is reusable if it ever needs to plug into another
product. This is the "**dual interface, one codebase**" property: the UI and the
API share identical analysis logic.

---

## 3. Data Flow

```
PDF / Text
    │
    ▼
 parser ──► embedder ──► ChromaDB (vector store)
    │           │              │
    │           ▼              ▼
    │       analyzer          rag  (grounded Q&A chat)
    │     (score, risky/
    │      missing, summary)
    ▼
 results rendered in UI ──► report ──► downloadable PDF
```

- **parser** extracts and chunks the contract.
- **embedder** turns chunks into vectors and stores them in ChromaDB.
- **analyzer** produces the structured risk assessment.
- **rag** answers questions using only retrieved chunks.
- **report** renders the analysis to PDF.

---

## 4. Module Responsibilities

### Backend (`backend/`)

| File | Responsibility | Key detail |
|------|----------------|------------|
| `config.py` | Loads API key from `.env`, holds model names / collection name / thresholds, configures Gemini **once** | Single source of truth. Models are env-overridable (`GEMINI_GEN_MODEL`, `GEMINI_EMBED_MODEL`). `configure_gemini()` is idempotent. |
| `parser.py` | PDF → text (PyMuPDF), then **chunking** | ~500-token chunks with ~50-token overlap, split on paragraph/clause boundaries. Estimates tokens as ~4 chars to avoid a heavy tokenizer dependency. Oversized paragraphs are hard-split. |
| `embedder.py` | Gemini embeddings + **ChromaDB** persistence | Each analysis **resets** the `contract_chunks` collection so retrieval always reflects the current document. Uses cosine distance. Persistent client at `.chroma/`. |
| `analyzer.py` | The risk analysis | Prompts Gemini for **structured JSON** (`risk_score`, `risky_clauses[]`, `missing_clauses[]`, `summary`). Tolerant JSON parsing (strips ` ```json ` fences, regex-extracts the first object/array). Clamps score to 0–100, maps score → color. |
| `rag.py` | The chat | Embeds the question → retrieves top-k similar chunks → asks Gemini to answer **only from those chunks**. Returns answer + source chunks. |
| `report.py` | Builds the downloadable PDF (PyMuPDF) | Pure rendering, **no AI**. Color-codes the score, paginates content. |
| `main.py` | Optional FastAPI wrapper | `GET /`, `POST /analyze`, `POST /chat`, `POST /report`. Same logic as the UI. |

### Frontend (`frontend/`)

| File | Responsibility |
|------|----------------|
| `app.py` | Page logic and state. `st.session_state` holds the analysis, clause summaries, and chat history across reruns. Sidebar (input) + main area (tabbed results). |
| `ui.py` | All presentation: theme CSS, HTML/SVG components (risk gauge, stat tiles, finding cards, empty state). **Separated on purpose** so page logic stays readable and styling lives in one place. |

### Config / ops

| File | Purpose |
|------|---------|
| `.streamlit/config.toml` | Streamlit theme (colors, fonts, upload limit). Read only on a fresh start. |
| `.env` / `.env.example` | Secrets. `.env` is git-ignored. |
| `.gitignore` | Keeps `.env`, `venv/`, `.chroma/`, caches out of git. |

---

## 5. The Two Concepts That Make This "AI Engineering"

### a) RAG (Retrieval-Augmented Generation)

The chat does **not** dump the whole contract into the prompt. Instead:

1. The user's question is embedded into a vector.
2. ChromaDB finds the most semantically relevant clauses (vector similarity).
3. **Only those chunks** are fed to Gemini, with an instruction to answer solely
   from that context.

**Why it matters:** this is what stops hallucination. The model quotes real
clause text and says "not specified" instead of inventing terms. It also keeps
prompts small (cheaper, faster, within token limits) even for long contracts.

### b) Structured Output

The analyzer forces Gemini to return **JSON with a fixed schema** rather than
prose. The code then validates and normalizes it (clamps the score, defaults
missing fields, tolerates code-fenced or prose-wrapped JSON).

**Why it matters:** the UI can rely on a predictable shape. Free-text responses
would be brittle to parse and render.

---

## 6. What Makes It Unique (Engineering Lens)

1. **Risk *scoring*, not just summarizing** — a quantified score + severity-ranked
   findings, i.e. a decision aid, not a TL;DR.
2. **Detecting *missing* clauses** — reasoning about what a balanced contract
   *should* contain but doesn't. A summarizer literally cannot do this; it
   requires domain reasoning. *(The cleverest feature.)*
3. **Grounded RAG** vs. a generic chatbot — answers are tied to the document.
4. **$0 stack** — Gemini free tier + local ChromaDB + Streamlit Cloud.
5. **Dual interface** — Streamlit UI *and* FastAPI REST from one backend.

---

## 7. Notable Engineering Decisions

- **Model substitution.** The original spec named `gemini-1.5-flash` /
  `models/embedding-001`, but both were retired from Google's public API
  (surfaced as a `404`, then `429 ... limit: 0`). Diagnosed it, probed the
  available models, switched to `gemini-2.5-flash` + `models/gemini-embedding-001`,
  and made both **env-overridable** so a future retirement is a config change, not
  a code change.
- **XSS safety.** The UI renders some model output as HTML (for styling via
  `unsafe_allow_html`), so all model/user-supplied strings are **HTML-escaped**
  before rendering. Verified that `<script>` becomes `&lt;script&gt;`.
- **Graceful failures.** API/quota errors are caught and surfaced in the UI
  instead of crashing the app.
- **Idempotent setup.** `configure_gemini()` runs once; ChromaDB uses a singleton
  persistent client.
- **Secrets hygiene.** `.gitignore` keeps `.env`, `venv/`, and `.chroma/` out of
  version control.
- **Separation of concerns.** Parsing / embedding / analysis / RAG / reporting are
  independent modules; UI presentation is split from page logic.

---

## 8. Key Parameters (and Why)

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| Chunk size | ~500 tokens | Large enough to keep a clause coherent, small enough for precise retrieval. |
| Chunk overlap | ~50 tokens | Prevents losing meaning at chunk boundaries. |
| Token estimate | ~4 chars/token | Avoids bundling a heavy tokenizer dependency. |
| Risk colors | green `<40`, yellow `40–70`, red `>70` | Simple, legible triage thresholds. |
| Retrieval `k` | top 4 chunks | Enough context for grounded answers without bloating the prompt. |
| Embedding distance | cosine | Standard for semantic text similarity. |

All live in `backend/config.py` (or the relevant module) for easy tuning.

---

## 9. Limitations (Known & Intentional)

- **No OCR** — scanned/image-only PDFs have no embedded text and won't extract.
  Paste the text instead.
- **Free-tier rate limits** — each analysis makes several calls (analysis +
  per-clause summaries + embeddings); heavy use hits `429`s.
- **AI fallibility** — the model can miss or misread clauses. The output is
  triage, not authoritative legal review — hence the "not legal advice"
  disclaimer.
- **Single-document scope** — the vector store holds one contract at a time; a new
  analysis resets it.

---

## 10. Possible Extensions

- OCR fallback (e.g. Tesseract) for scanned PDFs.
- Multi-document comparison ("how does this NDA differ from our standard?").
- Per-clause risk highlighting overlaid on the original PDF.
- Caching embeddings to cut repeat API calls.
- Auth + saved analysis history (requires a real DB).
- Configurable "standard clause" checklists per contract type.
