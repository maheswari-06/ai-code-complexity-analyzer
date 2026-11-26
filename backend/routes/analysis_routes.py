"""
routes/analysis_routes.py - POST /api/analyze

Routes only translate between HTTP and Python: parse JSON, call a service,
choose the status code. No business logic here.
"""
import logging

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from services.analysis_service import analyze_and_store
from services.gemini_service import GeminiUnavailableError
from utils.responses import error_response
from utils.validators import ValidationError, validate_analyze_request

logger = logging.getLogger(__name__)
analysis_bp = Blueprint("analysis", __name__, url_prefix="/api")


@analysis_bp.post("/analyze")
def analyze():
    payload = request.get_json(silent=True)  # None if the body is missing / not valid JSON
    if payload is None:
        return error_response("Request body must be valid JSON", 400)

    try:
        language, source_code = validate_analyze_request(payload)
    except ValidationError as exc:
        return error_response(str(exc), 400)

    try:
        analysis = analyze_and_store(language, source_code)
    except GeminiUnavailableError:  # only when AI_REQUIRED=true
        return error_response("The AI service is temporarily unavailable. Please try again later.", 503)
    except OperationalError:  # cannot reach / use the database
        logger.exception("Database unavailable while saving analysis")
        return error_response("The database is temporarily unavailable. Please try again later.", 503)
    except SQLAlchemyError:
        logger.exception("Database error while saving analysis")
        return error_response("Could not save the analysis because of a database error", 500)
    except Exception:
        logger.exception("Unexpected error during analysis")
        return error_response("Unexpected server error while analysing the code", 500)

    return jsonify({"success": True, "analysis": analysis}), 201
