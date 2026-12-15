"""Central settings for NexScholar AI."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "NexScholar AI"
APP_TAGLINE = "An Intelligent Research Paper Analysis, Literature Review and Knowledge Discovery Platform"
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
MAX_PDF_MB = 20
CHUNK_SIZE = 150     # words
CHUNK_OVERLAP = 30   # words
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CHROMA_DIR = BASE_DIR / "data" / "chroma_db"
TOP_K = 5   # results per search
DB_PATH = BASE_DIR / "data" / "nexscholar.db"
