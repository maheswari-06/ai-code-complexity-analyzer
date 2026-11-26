"""
Test package setup. Runs before any test module is imported, so we can point the
app at a throw-away SQLite file instead of PostgreSQL and make sure no real API
key is used. (SQLAlchemy works with both databases because we use the ORM.)
"""
import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="complexity_tests_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
os.environ["GEMINI_API_KEY"] = "test-key-not-real"
os.environ["AI_REQUIRED"] = "false"
