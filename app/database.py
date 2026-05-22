# database.py
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# Always load .env from project root (same folder as requirements.txt)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_PROJECT_ROOT / ".env")

USE_SQLITE = os.getenv("USE_SQLITE", "").lower() in ("1", "true", "yes")

if USE_SQLITE:
    _db_path = _PROJECT_ROOT / "parseflow_ai.db"
    # When USE_SQLITE=true, ignore MySQL DATABASE_URL unless it is already sqlite
    _env_url = os.getenv("DATABASE_URL", "")
    if _env_url.startswith("sqlite"):
        DATABASE_URL = _env_url
    else:
        DATABASE_URL = f"sqlite:///{_db_path.as_posix()}"
    _connect_args = {"check_same_thread": False}
else:
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:password@localhost:3306/parseflow_ai",
    )
    _connect_args = {}

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
    pool_recycle=1800,
    echo=False,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
