"""
utils/validators.py - request validation.

Responsibility:
    Check incoming JSON BEFORE any expensive work happens. The frontend also
    validates, but the backend must never trust the client.
"""
from config import Config


class ValidationError(Exception):
    """Raised when the client sent bad data. Routes turn it into HTTP 400."""


def validate_analyze_request(payload) -> tuple[str, str]:
    """Return (language, source_code) or raise ValidationError."""
    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object")

    language = payload.get("language")
    source_code = payload.get("source_code")

    if not isinstance(language, str) or not language.strip():
        raise ValidationError("Programming language is required")
    language = language.strip().lower()
    if language not in Config.SUPPORTED_LANGUAGES:
        supported = ", ".join(Config.SUPPORTED_LANGUAGES)
        raise ValidationError(f"Unsupported language '{language}'. Supported languages: {supported}")

    if not isinstance(source_code, str) or not source_code.strip():
        raise ValidationError("Source code cannot be empty")
    if len(source_code) > Config.MAX_SOURCE_CODE_CHARS:
        raise ValidationError(
            f"Source code is too long (maximum {Config.MAX_SOURCE_CODE_CHARS} characters)"
        )

    return language, source_code
