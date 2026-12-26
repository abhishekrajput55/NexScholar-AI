"""Central settings for NexScholar AI."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _setting(name, default=""):
    """Read a setting: environment / .env first, then Streamlit secrets (used when deployed)."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st
        return str(st.secrets.get(name, default))
    except Exception:  # no secrets file, or not running inside Streamlit
        return default


APP_NAME = "NexScholar AI"
APP_TAGLINE = "An Intelligent Research Paper Analysis, Literature Review and Knowledge Discovery Platform"
GEMINI_API_KEY = _setting("GEMINI_API_KEY")
GEMINI_MODEL = _setting("GEMINI_MODEL", "gemini-3.8-flash")
MAX_PDF_MB = 20
CHUNK_SIZE = 150     # words
CHUNK_OVERLAP = 30   # words
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
TOP_K = 5   # results per search
DB_PATH = BASE_DIR / "data" / "nexscholar.db"
APP_PASSWORD = _setting("APP_PASSWORD")   # empty = no password (local use)