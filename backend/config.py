"""Central configuration and Gemini client bootstrap.

All modules import from here so the API key is loaded exactly once and the
model/collection names live in a single place.
"""
import os

from dotenv import load_dotenv

# Load .env from the project root (one level up from this file) regardless of
# the current working directory.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

# Model identifiers. The spec named gemini-1.5-flash / models/embedding-001,
# but those were retired from the public API; these are the current free-tier
# equivalents. Override via env if you have access to others.
GENERATION_MODEL = os.getenv("GEMINI_GEN_MODEL", "gemini-2.0-flash").strip()
EMBEDDING_MODEL = os.getenv("GEMINI_EMBED_MODEL", "models/gemini-embedding-001").strip()

# ChromaDB.
CHROMA_COLLECTION = "contract_chunks"
CHROMA_DIR = os.path.join(_PROJECT_ROOT, ".chroma")

# Chunking.
CHUNK_SIZE_TOKENS = 500
CHUNK_OVERLAP_TOKENS = 50

# Risk thresholds for the color indicator.
RISK_GREEN_MAX = 40   # score < 40  -> green
RISK_YELLOW_MAX = 70  # 40-70       -> yellow / > 70 -> red


def require_api_key() -> str:
    """Return the API key or raise a clear error if it is missing."""
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Copy .env.example to .env and add your "
            "key from https://aistudio.google.com/app/apikey"
        )
    return GEMINI_API_KEY


_configured = False


def configure_gemini():
    """Configure the google-generativeai SDK once with the API key."""
    global _configured
    import google.generativeai as genai

    if not _configured:
        genai.configure(api_key=require_api_key())
        _configured = True
    return genai
