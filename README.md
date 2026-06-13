# 📄 Intelligent Contract Analyzer & Risk Scorer

### 🔗 **[Live Demo → raushan-cs-contract-analyzer.streamlit.app](https://raushan-cs-contract-analyzer.streamlit.app/)**

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://raushan-cs-contract-analyzer.streamlit.app/)

> The app is hosted on Streamlit Community Cloud's free tier, so it may take a
> few seconds to wake from sleep on the first visit.

> Upload a contract → get an AI risk score, flagged dangerous clauses, missing
> standard protections, plain-English explanations, a grounded Q&A chat, and a
> shareable PDF report — in seconds.

An end-to-end web app that reads a contract (PDF or pasted text) and produces a
professional risk assessment: an overall **0–100 risk score** with a color
indicator, **risky clauses** (liability, termination, indemnity, penalty),
**missing standard clauses**, **plain-English summaries** of each section, a
**RAG chat** that answers questions grounded in *your* document, and an
exportable **PDF report**.

---

## 🧩 The Problem

Contracts are everywhere — freelance agreements, NDAs, vendor SOWs, employment
offers, SaaS terms — and almost nobody reads them carefully. Why?

- **They're long and dense.** A 12-page service agreement can hide a single
  ruinous clause (e.g. *"unlimited liability"* or *"non-compete worldwide for 5
  years"*) in the middle of boilerplate.
- **Legal review is slow and expensive.** Paying a lawyer to review every minor
  agreement is impractical for individuals, freelancers, and small businesses.
- **The danger is asymmetry, not just words.** The risk isn't only what a clause
  *says* — it's what's *one-sided* or *missing*. A contract with no limitation of
  liability or no termination-for-convenience clause can be just as dangerous as
  one with a bad clause.
- **Generic LLM chat isn't enough.** Pasting a contract into a chatbot gives you
  ungrounded, un-cited answers that drift, hallucinate terms, and don't produce
  anything you can save or share.

**The result:** people sign agreements they don't understand and discover the
risky terms only when it's too late.

## 💡 The Solution

This app acts as a **first-pass paralegal**. In one click it:

1. **Reads** the contract (PDF extraction or pasted text).
2. **Scores** the overall risk 0–100 and color-codes it (🟢 / 🟡 / 🔴).
3. **Flags** the specific risky clauses, categorized (liability / termination /
   indemnity / penalty) with a severity and a plain-English *why it's risky*.
4. **Detects what's missing** — standard protections a balanced contract should
   contain but this one doesn't.
5. **Explains** each section in plain English for non-lawyers.
6. **Answers questions** grounded strictly in the uploaded document (RAG), so
   answers cite the actual clause language instead of hallucinating.
7. **Exports** a formatted PDF report to share, archive, or take to a lawyer.

It doesn't replace a lawyer — it tells you *whether you need one, and where to
look first.*

## ✨ Why This Project Is Unique

- **Risk *scoring*, not just summarizing.** Most "AI contract" demos stop at a
  summary. This one produces a structured, quantified risk score and a
  severity-ranked list of findings — a decision aid, not just a TL;DR.
- **Finds the *absence* of clauses.** Detecting *missing* standard protections
  (no liability cap, no dispute-resolution clause, etc.) is something a naive
  summarizer can't do — it requires reasoning about what a balanced contract
  *should* contain. This is where real contract risk hides.
- **Grounded RAG, not a generic chatbot.** Questions are answered only from
  retrieved chunks of *your* contract via ChromaDB vector search, so the model
  quotes real clause language and says "not specified" instead of inventing
  terms.
- **Fully free to run.** Google Gemini's free tier + local ChromaDB + Streamlit
  Cloud means the entire stack costs **$0** to deploy and operate — no paid
  vector DB, no OpenAI bill, no server to manage.
- **Dual interface, one codebase.** Ships as both a polished **Streamlit app**
  *and* a **FastAPI REST API** from the same backend modules — use the UI, or
  integrate the endpoints into your own product.
- **Production-shaped, not a notebook.** Clean separation of concerns
  (parsing / embedding / analysis / RAG / reporting), a dedicated UI-presentation
  layer, HTML-escaping on rendered model output, structured-JSON prompting with
  tolerant parsing, and graceful handling of API quota errors.

---

## 🛠️ Tech Stack

| Layer        | Tool                                                     |
|--------------|----------------------------------------------------------|
| Backend      | Python + FastAPI                                         |
| Frontend     | Streamlit (custom CSS theme + components)               |
| LLM          | Google Gemini (`gemini-2.5-flash`) via `google-generativeai` |
| Embeddings   | Gemini `models/gemini-embedding-001`                    |
| Vector DB    | ChromaDB (local, persistent)                            |
| PDF parsing  | PyMuPDF (`fitz`)                                        |
| PDF report   | PyMuPDF (generated server-side)                         |
| Deployment   | Streamlit Cloud (free tier)                             |

> **Note on models:** the project was originally specced for `gemini-1.5-flash`
> and `models/embedding-001`, but those were retired from Google's public API.
> It now defaults to `gemini-2.5-flash` + `models/gemini-embedding-001`, both
> available on the free tier. You can override either via environment variables
> (see [Configuration](#-configuration)).

## 🚀 Features

1. **Flexible input** — upload a PDF or paste raw contract text.
2. **Clause-aware chunking** — splits the contract into ~500-token sections with
   ~50-token overlap, preferring natural clause/paragraph boundaries.
3. **Vector indexing** — embeds chunks with Gemini and stores them in ChromaDB
   (collection: `contract_chunks`) for semantic retrieval.
4. **Structured risk analysis** — returns JSON with `risk_score`,
   `risky_clauses[]`, `missing_clauses[]`, and a `summary`.
5. **Color-coded scoring** — 🟢 green `< 40`, 🟡 yellow `40–70`, 🔴 red `> 70`,
   shown on an SVG gauge.
6. **Plain-English clause summaries** — one-sentence explanation per section.
7. **Grounded RAG chat** — ask "What happens if I breach this?" and get answers
   citing the actual clause text.
8. **PDF report export** — download a formatted analysis report.
9. **Polished UI** — branded header, risk gauge, stat tiles, severity-tagged
   finding cards, and a tabbed layout.

## 🔬 How It Works (Pipeline)

```
            ┌─────────────┐
 PDF / Text │   parser    │  extract + clean text, split into clause chunks
            └──────┬──────┘
                   ▼
            ┌─────────────┐
            │  embedder   │  Gemini embeddings → ChromaDB (contract_chunks)
            └──────┬──────┘
                   ▼
        ┌──────────┴───────────┐
        ▼                      ▼
 ┌─────────────┐        ┌─────────────┐
 │  analyzer   │        │     rag      │  retrieve top-k chunks for a question,
 │ risk score, │        │  grounded    │  answer only from that context
 │ risky/missing│       │  Q&A         │
 │ clauses,    │        └─────────────┘
 │ summaries   │
 └──────┬──────┘
        ▼
 ┌─────────────┐
 │   report    │  render analysis → downloadable PDF
 └─────────────┘
```

The **Streamlit frontend imports the backend package directly**, so the whole
app runs as a single process (ideal for Streamlit Cloud). The **FastAPI app is
optional** and exposes the same logic as a REST API.

## 📁 Project Structure

```
contract-analyzer/
├── backend/
│   ├── config.py      # API key loading, model/collection names, thresholds
│   ├── parser.py      # PDF text extraction + clause-aware chunking
│   ├── embedder.py    # Gemini embeddings + ChromaDB persistence
│   ├── analyzer.py    # Risk analysis (structured JSON) + clause summaries
│   ├── rag.py         # Retrieval-augmented Q&A
│   ├── report.py      # PDF report generation (PyMuPDF)
│   └── main.py        # FastAPI app (optional REST API)
├── frontend/
│   ├── app.py         # Streamlit UI (page logic)
│   └── ui.py          # Theme CSS + HTML/SVG presentation components
├── .streamlit/
│   └── config.toml    # Streamlit theme (colors, fonts, upload limit)
├── .env.example       # Sample environment file
├── .gitignore         # Keeps .env, venv/, .chroma/ out of git
├── requirements.txt
└── README.md
```

## ⚙️ Setup

```bash
# 1. Enter the project
cd contract-analyzer

# 2. Create and activate a virtual environment
python -m venv venv
# Windows (PowerShell):  venv\Scripts\Activate.ps1
# Windows (Git Bash):    source venv/Scripts/activate
# macOS / Linux:         source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env          # then edit .env and paste your key
# Get a free key at https://aistudio.google.com/app/apikey
```

## ▶️ Run

### Streamlit app (primary UI)

```bash
streamlit run frontend/app.py
```

Opens at http://localhost:8501. The Streamlit app imports the backend directly,
so no separate server is needed.

### FastAPI server (optional REST API)

```bash
uvicorn backend.main:app --reload
```

Interactive docs at http://127.0.0.1:8000/docs.

| Method | Path       | Purpose                                      |
|--------|------------|----------------------------------------------|
| GET    | `/`        | Health check                                 |
| POST   | `/analyze` | Analyze an uploaded PDF or `text` form field |
| POST   | `/chat`    | Ask a question grounded in the contract      |
| POST   | `/report`  | Build a PDF report from an analysis payload  |

## 🔐 Environment Variables

| Variable             | Required | Default                          | Purpose                                  |
|----------------------|----------|----------------------------------|------------------------------------------|
| `GEMINI_API_KEY`     | ✅ Yes   | —                                | Your Google Gemini API key               |
| `GEMINI_GEN_MODEL`   | No       | `gemini-2.5-flash`               | Override the text/analysis model         |
| `GEMINI_EMBED_MODEL` | No       | `models/gemini-embedding-001`    | Override the embedding model             |

`.env.example`:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

## ☁️ Deploy to Streamlit Cloud

1. Push this repo to GitHub (`.gitignore` keeps `.env`, `venv/`, and `.chroma/`
   out).
2. On [share.streamlit.io](https://share.streamlit.io), create an app pointing
   at `frontend/app.py`.
3. In **App settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
   (The app reads `GEMINI_API_KEY` from the environment; Streamlit secrets are
   exposed as env vars.)

## 🧭 Configuration

- **Risk colors:** green `< 40`, yellow `40–70`, red `> 70`
  (see `RISK_GREEN_MAX` / `RISK_YELLOW_MAX` in `backend/config.py`).
- **Chunking:** ~500 tokens with ~50-token overlap, estimated at ~4 chars/token
  to avoid a heavy tokenizer dependency (`CHUNK_SIZE_TOKENS` /
  `CHUNK_OVERLAP_TOKENS`).
- **ChromaDB** persists to a local `.chroma/` directory (git-ignored). Each new
  analysis **resets** the `contract_chunks` collection so retrieval always
  reflects the current document.

## 🩺 Troubleshooting

- **`429 ... quota ... limit: 0`** — that specific model has no free-tier quota
  on your key/project. Switch models via `GEMINI_GEN_MODEL` (e.g.
  `gemini-2.5-flash` or `gemini-2.5-flash-lite`).
- **`429 ... RequestsPerMinute`** — you hit the free per-minute rate limit; wait
  ~60 seconds and retry. Each analysis makes a few calls (analysis + per-clause
  summaries + embeddings).
- **Theme changes not showing** — `.streamlit/config.toml` is read only on a
  fresh start; restart `streamlit run` rather than just refreshing the browser.
- **No text extracted from a PDF** — scanned/image-only PDFs have no embedded
  text; this app does not OCR. Paste the text instead.

## ⚠️ Disclaimer

This tool provides automated, AI-generated analysis for **informational purposes
only** and is **not legal advice**. AI can miss or misinterpret terms. Always
consult a qualified attorney before signing or acting on any contract.
