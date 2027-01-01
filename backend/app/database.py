"""Isolated demo database. Never attach the former user DB or a remote account."""
from pathlib import Path
from tempfile import TemporaryDirectory
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

# Per-process disposable storage; no DATABASE_URL or previous /tmp/eco_sync.db.
_tempdir = TemporaryDirectory(prefix="eco-sync-demo-")
path = Path(_tempdir.name) / "demo.sqlite"
engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False, "timeout": 5})

@event.listens_for(engine, "connect")
def configure_sqlite(connection, _):
    connection.execute("PRAGMA foreign_keys=ON")
    connection.execute("PRAGMA journal_mode=WAL")

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
