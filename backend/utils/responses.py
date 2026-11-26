"""
utils/responses.py - one consistent JSON shape for every error.

    {"success": false, "error": "Source code cannot be empty"}
"""
from flask import jsonify


def error_response(message: str, status_code: int):
    return jsonify({"success": False, "error": message}), status_code
