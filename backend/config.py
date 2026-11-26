"""
config.py - central place for application settings.

Responsibility:
    Read environment variables ONCE (via python-dotenv) and expose them as a
    Config class, so the rest of the code never calls os.getenv() directly.

Why environment variables?
    Secrets (API keys, database passwords) must never be hard-coded or
    committed to Git. They live in a local ".env" file that is git-ignored.
"""
import os

from dotenv import load_dotenv

# Reads backend/.env (if it exists) and copies its values into os.environ.
load_dotenv()


def _normalize_database_url(url: str) -> str:
    """Some hosts hand out 'postgres://...' URLs; SQLAlchemy needs 'postgresql://'."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


class Config:
    # --- Database -----------------------------------------------------------
    DATABASE_URL = _normalize_database_url(
        os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/code_analyzer_db")
    )

    # --- Gemini -------------------------------------------------------------
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "30"))
    AI_REQUIRED = os.getenv("AI_REQUIRED", "false").lower() == "true"

    # --- CORS ---------------------------------------------------------------
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    # --- Input limits (protect the server and the AI quota) ------------------
    MAX_SOURCE_CODE_CHARS = 20_000
    SUPPORTED_LANGUAGES = ("java", "python", "javascript", "cpp")

    DEBUG = os.getenv("FLASK_ENV", "production") == "development"
