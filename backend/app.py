"""
app.py - application entry point (the Flask "app factory").

Responsibilities
    * create the Flask app
    * configure CORS
    * create database tables
    * register blueprints (route groups)
    * register JSON error handlers

Run:  python app.py        (development server on http://localhost:5000)

Why CORS?
    Browsers enforce the "same-origin policy". React runs on http://localhost:5173
    and Flask on http://localhost:5000 - different PORTS mean different ORIGINS, so
    the browser blocks the React code from reading Flask's responses unless Flask
    sends an `Access-Control-Allow-Origin` header naming the React origin.
    Flask-CORS adds that header. We allow only the origins listed in CORS_ORIGINS,
    and only for /api/* routes.
"""
import logging

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config import Config
from database.db import init_db
from routes.analysis_routes import analysis_bp
from routes.history_routes import history_bp
from utils.responses import error_response

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 200_000  # reject huge request bodies (HTTP 413)

    CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS}})

    try:
        init_db()
    except Exception:
        # Keep the server running so /api/health works and routes return a clear 503.
        logger.exception("Could not initialise the database. Check DATABASE_URL and that PostgreSQL is running.")

    app.register_blueprint(analysis_bp)
    app.register_blueprint(history_bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "ai_configured": bool(Config.GEMINI_API_KEY)}), 200

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):  # 404, 405, 413 ... as JSON instead of HTML
        return error_response(exc.description or exc.name, exc.code or 500)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        logger.exception("Unhandled exception")
        return error_response("Unexpected server error", 500)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=Config.DEBUG)
