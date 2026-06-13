# 📄 Intelligent Contract Analyzer & Risk Scorer

Upload a contract (PDF or pasted text) and get an AI-powered risk assessment:
risky clauses, missing standard clauses, an overall 0–100 risk score with a
color indicator, plain-English clause summaries, a grounded RAG chat, and a
downloadable PDF report.

## Tech Stack

| Layer        | Tool                                            |
|--------------|-------------------------------------------------|
| Backend      | Python + FastAPI                                |
| Vector DB    | ChromaDB (local, persistent)                    |
| LLM          | Google Gemini 1.5 Flash (`google-generativeai`) |
| Embeddings   | `models/embedding-001`                          |
| Frontend     | Streamlit                                       |
| PDF parsing  | PyMuPDF (`fitz`)                                |
| Deployment   | Streamlit Cloud (free)                          |

## Features

1. Upload a PDF or paste raw contract text.
2. Extract and chunk the contract into clause-aware sections (~500 tokens, 50 overlap).
3. Embed chunks with Gemini and store them in ChromaDB (`contract_chunks`).
4. Risk analysis: risky clauses (liability, termination, indemnity, penalty),
   missing standard clauses, an overall risk score, and per-clause plain-English summaries.
5. RAG chat grounded in the uploaded document.
6. Export the analysis as a downloadable PDF report.

## Project Structure

```
contract-analyzer/
├── backend/
│   ├── config.py      # API key loading, model/collection names, thresholds
│   ├── parser.py      # PDF text extraction + clause chunking
│   ├── embedder.py    # Gemini embeddings + ChromaDB
│   ├── analyzer.py    # Risk analysis (structured JSON) + clause summaries
│   ├── rag.py         # RAG chat logic
│   ├── report.py      # PDF report generation
│   └── main.py        # FastAPI app (optional REST API)
├── frontend/
│   └── app.py         # Streamlit UI
├── .env.example
├── requirements.txt
└── README.md
```

## Setup

```bash
# 1. Clone and enter the project
cd contract-analyzer

# 2. Create and activate a virtual environment
python -m venv venv
# Windows (PowerShell):
venv\Scripts\Activate.ps1
# Windows (Git Bash):  source venv/Scripts/activate
# macOS / Linux:       source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure your API key
cp .env.example .env          # then edit .env and paste your key
# Get a free key at https://aistudio.google.com/app/apikey
```

## Run

### Streamlit app (primary UI)

```bash
streamlit run frontend/app.py
```

The Streamlit app imports the backend directly, so no separate server is needed.

### FastAPI server (optional REST API)

```bash
uvicorn backend.main:app --reload
```

Then open http://127.0.0.1:8000/docs for interactive API docs.

| Method | Path       | Purpose                                      |
|--------|------------|----------------------------------------------|
| GET    | `/`        | Health check                                 |
| POST   | `/analyze` | Analyze an uploaded PDF or `text` form field |
| POST   | `/chat`    | Ask a question grounded in the contract      |
| POST   | `/report`  | Build a PDF report from an analysis payload  |

## Deploy to Streamlit Cloud

1. Push this repo to GitHub (the `.gitignore` keeps `.env` and `venv/` out).
2. On [share.streamlit.io](https://share.streamlit.io), create an app pointing
   at `frontend/app.py`.
3. In **App settings → Secrets**, add:
   ```toml
   GEMINI_API_KEY = "your_key_here"
   ```
   (The app reads `GEMINI_API_KEY` from the environment; Streamlit secrets are
   exposed as env vars.)

## Configuration Notes

- **Risk colors:** green `< 40`, yellow `40–70`, red `> 70`.
- **Chunking:** ~500 tokens with ~50-token overlap (estimated at ~4 chars/token
  to avoid a heavy tokenizer dependency).
- **ChromaDB** persists to a local `.chroma/` directory (git-ignored). Each new
  analysis resets the `contract_chunks` collection.

## Disclaimer

This tool provides automated, AI-generated analysis for informational purposes
only and is **not legal advice**. Consult a qualified attorney for any real
contract decisions.
