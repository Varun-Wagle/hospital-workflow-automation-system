from collections.abc import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Shared SQLAlchemy 2.0 declarative base."""


def get_db() -> Generator[Session, None, None]:
    """Yield a database session per request and guarantee closure."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
