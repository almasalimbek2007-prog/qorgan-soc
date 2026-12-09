from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    # Sync endpoints run in a 40-thread pool. If fewer DB connections than threads exist, a burst of
    # parallel requests can starve the pool and hang the whole app (this happened with a 40-alert bulk
    # update). Keep pool capacity >= the thread limit and fail fast instead of waiting 30 s.
    pool_size=10,
    max_overflow=30,
    pool_timeout=10,
    pool_recycle=1800,
    connect_args={"options": "-c timezone=UTC"},  # date_trunc buckets in UTC
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
