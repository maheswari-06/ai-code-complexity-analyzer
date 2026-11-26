"""
models/analysis.py - the `Analysis` ORM model (one row = one saved analysis).

Responsibility:
    Describe the database table AND know how to turn a row into a dict that
    can be returned as JSON.

Lists (performance issues, suggestions, detected patterns) are stored in JSON
columns. PostgreSQL stores them natively, which is simpler than creating extra
tables for a project of this size.

FUTURE EXTENSION - user accounts (kept out of v1 on purpose):
    class User(Base):
        id, name, email (unique), password_hash
        analyses = relationship("Analysis", back_populates="user")
    and on Analysis:
        user_id = mapped_column(ForeignKey("users.id"), nullable=True)
        user = relationship("User", back_populates="analyses")
    One User -> Many Analyses. A nullable user_id keeps old rows valid.
"""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from database.db import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)

    time_complexity: Mapped[str] = mapped_column(String(40), nullable=False)
    space_complexity: Mapped[str] = mapped_column(String(40), nullable=False)
    confidence_level: Mapped[str] = mapped_column(String(10), nullable=False, default="medium")
    confidence_note: Mapped[str] = mapped_column(Text, nullable=False, default="")

    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    performance_issues: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    optimization_suggestions: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    detected_patterns: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    # "ok" when Gemini contributed, "unavailable" when we fell back to rules only.
    ai_status: Mapped[str] = mapped_column(String(20), nullable=False, default="ok")
    ai_note: Mapped[str] = mapped_column(Text, nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    # ---- serialization helpers ------------------------------------------------
    def to_dict(self) -> dict:
        """Full representation, used by POST /api/analyze and GET /api/history/<id>."""
        return {
            "id": self.id,
            "language": self.language,
            "source_code": self.source_code,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "confidence_level": self.confidence_level,
            "confidence_note": self.confidence_note,
            "explanation": self.explanation,
            "performance_issues": self.performance_issues or [],
            "optimization_suggestions": self.optimization_suggestions or [],
            "detected_patterns": self.detected_patterns or [],
            "ai_status": self.ai_status,
            "ai_note": self.ai_note,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def to_summary(self) -> dict:
        """Short representation for the history list (no full source code)."""
        preview_lines = self.source_code.strip().splitlines()[:3]
        return {
            "id": self.id,
            "language": self.language,
            "time_complexity": self.time_complexity,
            "space_complexity": self.space_complexity,
            "code_preview": "\n".join(preview_lines),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
