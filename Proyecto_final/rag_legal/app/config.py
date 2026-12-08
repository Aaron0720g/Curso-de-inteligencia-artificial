from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")


def env_int(name: str, default: int) -> int:
    return int(os.getenv(name, str(default)))


def env_float(name: str, default: float) -> float:
    return float(os.getenv(name, str(default)))


GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "").strip()

EMBEDDING_MODEL = os.getenv("GOOGLE_EMBEDDING_MODEL", "").strip() or "gemini-embedding-001"

GENERATION_MODEL = os.getenv("GOOGLE_GENERATION_MODEL", "").strip() or "gemini-3.1-flash-lite"
FALLBACK_GENERATION_MODEL = os.getenv("GOOGLE_FALLBACK_GENERATION_MODEL", "").strip() or "gemini-3.8-flash"

CHROMA_PATH = Path(os.getenv("CHROMA_PATH", str(ROOT / "chroma")))
if not CHROMA_PATH.is_absolute():
    CHROMA_PATH = (ROOT / CHROMA_PATH).resolve()

COLLECTION_NAME = os.getenv("CHROMA_COLLECTION", "legal_mx")

CHUNK_WORDS = env_int("CHUNK_WORDS", 300)
CHUNK_OVERLAP = env_int("CHUNK_OVERLAP", 60)

DEFAULT_TOP_K = env_int("DEFAULT_TOP_K", 4)

MIN_SIMILARITY = env_float("MIN_SIMILARITY", 0.35)
