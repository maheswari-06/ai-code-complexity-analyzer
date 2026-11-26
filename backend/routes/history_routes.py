"""
routes/history_routes.py - read / delete saved analyses.

    GET    /api/history         list (newest first)
    GET    /api/history/<id>    full details
    DELETE /api/history/<id>    delete
"""
import logging

from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from database.db import session_scope
from models.analysis import Analysis
from utils.responses import error_response

logger = logging.getLogger(__name__)
history_bp = Blueprint("history", __name__, url_prefix="/api")


def _db_error(exc: SQLAlchemyError):
    logger.exception("Database error in history route")
    if isinstance(exc, OperationalError):
        return error_response("The database is temporarily unavailable. Please try again later.", 503)
    return error_response("A database error occurred", 500)


@history_bp.get("/history")
def list_history():
    limit = request.args.get("limit", default=50, type=int)
    limit = max(1, min(limit, 200))  # clamp to a safe range
    try:
        with session_scope() as session:
            rows = session.scalars(
                select(Analysis).order_by(Analysis.created_at.desc(), Analysis.id.desc()).limit(limit)
            ).all()
            analyses = [row.to_summary() for row in rows]
    except SQLAlchemyError as exc:
        return _db_error(exc)
    return jsonify({"success": True, "count": len(analyses), "analyses": analyses}), 200


@history_bp.get("/history/<int:analysis_id>")
def get_analysis(analysis_id: int):
    try:
        with session_scope() as session:
            row = session.get(Analysis, analysis_id)
            analysis = row.to_dict() if row else None
    except SQLAlchemyError as exc:
        return _db_error(exc)
    if analysis is None:
        return error_response(f"Analysis with id {analysis_id} was not found", 404)
    return jsonify({"success": True, "analysis": analysis}), 200


@history_bp.delete("/history/<int:analysis_id>")
def delete_analysis(analysis_id: int):
    try:
        with session_scope() as session:
            row = session.get(Analysis, analysis_id)
            found = row is not None
            if found:
                session.delete(row)
    except SQLAlchemyError as exc:
        return _db_error(exc)
    if not found:
        return error_response(f"Analysis with id {analysis_id} was not found", 404)
    return jsonify({"success": True, "message": f"Analysis {analysis_id} deleted"}), 200
