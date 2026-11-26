"""
database/db.py - SQLAlchemy engine, session factory and declarative Base.

Key ideas (good interview material):

* ORM (Object-Relational Mapper): lets us work with Python objects instead of
  hand-written SQL. An `Analysis` object ends up as one row in the
  `analyses` table; each attribute is a column.
* Engine: owns the connection pool to PostgreSQL. Created once.
* Session: a short-lived "unit of work". We open one per request, commit if
  everything succeeded, roll back on error, and always close it.
* How Flask talks to PostgreSQL: route -> service -> Session -> Engine ->
  psycopg2 driver -> PostgreSQL server (over TCP, port 5432).
"""
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import Config


class Base(DeclarativeBase):
    """All ORM models inherit from this class so SQLAlchemy can find them."""


# pool_pre_ping=True checks a connection is alive before using it, which avoids
# "server closed the connection" errors after the database restarts.
engine = create_engine(Config.DATABASE_URL, pool_pre_ping=True)

# expire_on_commit=False keeps objects usable after commit (we serialize them
# to JSON right after saving).
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db(bind_engine=None) -> None:
    """Create tables that do not exist yet. Safe to call on every start-up."""
    # Importing the model registers it on Base.metadata.
    from models import analysis  # noqa: F401

    Base.metadata.create_all(bind=bind_engine or engine)


@contextmanager
def session_scope():
    """
    Provide a transactional scope around a block of work:

        with session_scope() as session:
            session.add(obj)
        # commit happens automatically; rollback if an exception was raised
    """
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
