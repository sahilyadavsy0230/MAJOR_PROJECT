import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool
from backend.app.config import settings

db_url = settings.DATABASE_URL
# Automatically normalize cloud postgres URLs (Neon, Supabase, Render) for SQLAlchemy + psycopg2
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://") and not db_url.startswith("postgresql+"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

is_sqlite = db_url.startswith("sqlite")
is_vercel = bool(os.environ.get("VERCEL"))

connect_args = {}
if is_sqlite:
    connect_args = {"check_same_thread": False}
else:
    connect_args = {"connect_timeout": 5}
    if ("supabase.co" in db_url or "supabase.com" in db_url) and "sslmode=" not in db_url:
        connect_args["sslmode"] = "require"

engine_kwargs = {
    "pool_pre_ping": True,
    "connect_args": connect_args,
}
# Serverless (Vercel) + Supabase Pooler should not hold persistent QueuePool connections
if is_vercel and not is_sqlite:
    engine_kwargs["poolclass"] = NullPool

engine = create_engine(db_url, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
