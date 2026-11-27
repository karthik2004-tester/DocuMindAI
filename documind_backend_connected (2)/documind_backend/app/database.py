from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import DATABASE_URL, IS_POSTGRES, IS_VERCEL

_engine_kwargs = {"pool_pre_ping": True}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
elif IS_VERCEL:
    _engine_kwargs.update(pool_size=1, max_overflow=0, pool_recycle=300)

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_column(table_name: str, column_name: str, ddl_sql: str):
    """Add a missing column safely for lightweight local schema upgrades."""
    inspector = inspect(engine)
    if table_name not in inspector.get_table_names():
        return
    existing = {col["name"] for col in inspector.get_columns(table_name)}
    if column_name not in existing:
        with engine.begin() as connection:
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {ddl_sql}"))


def initialize_database():
    if IS_POSTGRES:
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _ensure_column("documents", "chunk_count", "chunk_count INTEGER DEFAULT 0")
    _ensure_column("saved_insights", "actions", "actions JSON DEFAULT '[]'")
    _ensure_column("saved_insights", "missing_info", "missing_info TEXT DEFAULT ''")
    _ensure_column("saved_insights", "evidence_status", "evidence_status VARCHAR(40) DEFAULT 'sufficient'")
