"""
Database configuration — supports MySQL (preferred) and PostgreSQL.

Connection resolution order:
  1. DATABASE_URL env var (full SQLAlchemy URL, e.g.
     mysql+pymysql://user:pass@localhost:3306/copo_attainment)
  2. MYSQL_* env vars (MYSQL_HOST, MYSQL_PORT, MYSQL_USER,
     MYSQL_PASSWORD, MYSQL_DB) — used when MYSQL_USER is set
  3. Fallback: local PostgreSQL (legacy default)

The app works even when no database is reachable — persistence calls are
wrapped in try/except at the call sites.
"""

import os
from pathlib import Path
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


def _load_dotenv() -> None:
    """Load backend/.env (KEY=VALUE lines) without overriding existing env."""
    env_file = Path(__file__).resolve().parents[2] / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def _resolve_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if url:
        return url

    mysql_user = os.getenv("MYSQL_USER")
    if mysql_user:
        host = os.getenv("MYSQL_HOST", "localhost")
        port = os.getenv("MYSQL_PORT", "3306")
        # quote_plus so special characters (@, :, /, #) in credentials
        # cannot break the URL
        user = quote_plus(mysql_user)
        password = quote_plus(os.getenv("MYSQL_PASSWORD", ""))
        db = os.getenv("MYSQL_DB", "copo_attainment")
        return f"mysql+pymysql://{user}:{password}@{host}:{port}/{db}?charset=utf8mb4"

    # Legacy local default (PostgreSQL)
    return "postgresql://postgres:Varun1234@localhost/copo_attainment"


DATABASE_URL = _resolve_database_url()

# pool_pre_ping avoids stale-connection errors (important for MySQL,
# whose server closes idle connections after wait_timeout)
engine = create_engine(DATABASE_URL, echo=False, pool_pre_ping=True,
                       pool_recycle=3600)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
