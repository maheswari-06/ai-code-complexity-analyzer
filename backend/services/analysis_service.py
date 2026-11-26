"""
services/analysis_service.py - orchestrates the whole "Analyze Code" workflow.

    rule-based analysis -> Gemini (optional, may fail) -> merge -> save -> return

Routes stay thin (HTTP concerns only); all business logic lives here.
"""
import logging

from config import Config
from database.db import session_scope
from models.analysis import Analysis
from services.complexity_analyzer import analyze_code
from services.gemini_service import GeminiUnavailableError, get_ai_insights

logger = logging.getLogger(__name__)

AI_UNAVAILABLE_NOTE = "AI enhancement is temporarily unavailable, so this result shows the rule-based analysis only."


def _merge_unique(first: list, second: list) -> list:
    """Concatenate two lists, dropping exact duplicates but keeping order."""
    return list(dict.fromkeys([*first, *second]))


def build_analysis(language: str, source_code: str) -> dict:
    """Run both layers and return a plain dict (not yet saved)."""
    result = analyze_code(language, source_code).to_dict()  # Layer 1 never needs the network
    result["ai_status"], result["ai_note"] = "ok", ""

    try:
        ai = get_ai_insights(language, source_code, result)  # Layer 2
    except GeminiUnavailableError as exc:
        logger.warning("Gemini unavailable (%s); using rule-based analysis only", exc)
        if Config.AI_REQUIRED:
            raise
        result["ai_status"], result["ai_note"] = "unavailable", AI_UNAVAILABLE_NOTE
        return result

    result["explanation"] = ai["explanation"]
    result["performance_issues"] = _merge_unique(result["performance_issues"], ai["performance_issues"])
    result["optimization_suggestions"] = _merge_unique(result["optimization_suggestions"], ai["optimization_suggestions"])
    if ai["disagreement_note"]:
        result["ai_note"] = "AI note: " + ai["disagreement_note"]
    return result


def analyze_and_store(language: str, source_code: str) -> dict:
    """Full workflow used by POST /api/analyze. Returns the saved analysis as a dict."""
    data = build_analysis(language, source_code)
    row = Analysis(
        language=language,
        source_code=source_code,
        time_complexity=data["time_complexity"],
        space_complexity=data["space_complexity"],
        confidence_level=data["confidence_level"],
        confidence_note=data["confidence_note"],
        explanation=data["explanation"],
        performance_issues=data["performance_issues"],
        optimization_suggestions=data["optimization_suggestions"],
        detected_patterns=data["detected_patterns"],
        ai_status=data["ai_status"],
        ai_note=data["ai_note"],
    )
    with session_scope() as session:
        session.add(row)   # object -> INSERT statement (done by the ORM)
        session.flush()    # sends the INSERT so id / created_at are filled in
        return row.to_dict()  # commit happens when the `with` block ends
