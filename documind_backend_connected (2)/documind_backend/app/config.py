import os
from dotenv import load_dotenv

load_dotenv()

IS_VERCEL = os.getenv("VERCEL") == "1"
_raw_db_url = os.getenv("DATABASE_URL", "").strip()
if IS_VERCEL and (
    not _raw_db_url
    or "YOUR_PASSWORD" in _raw_db_url
    or _raw_db_url.startswith("sqlite")
):
    raise RuntimeError("Set DATABASE_URL to a persistent PostgreSQL database on Vercel.")

if not _raw_db_url or "YOUR_PASSWORD" in _raw_db_url:
    DATABASE_URL = "sqlite:///./documind.db"
    USING_SQLITE_FALLBACK = True
else:
    DATABASE_URL = _raw_db_url
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgres://") :]
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = "postgresql+psycopg://" + DATABASE_URL[len("postgresql://") :]
    USING_SQLITE_FALLBACK = False

IS_POSTGRES = DATABASE_URL.startswith("postgresql")
AI_PROVIDER = os.getenv("AI_PROVIDER", "ollama").strip().lower() or "ollama"
if AI_PROVIDER not in {"ollama", "openai_compatible"}:
    raise RuntimeError("AI_PROVIDER must be 'ollama' or 'openai_compatible'.")

OLLAMA_BASE_URL = (
    os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/")
    or "http://127.0.0.1:11434"
)
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:1.5b").strip() or "qwen2.5:1.5b"
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text").strip() or "nomic-embed-text"
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300"))
OPENAI_BASE_URL = (
    os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
    or "https://api.openai.com/v1"
)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_CHAT_MODEL = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini").strip()
OPENAI_EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"
).strip()
AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "120"))
SUPABASE_URL = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "").strip()
DOCUMIND_ALLOWED_USER_ID = os.getenv("DOCUMIND_ALLOWED_USER_ID", "").strip()
AUTH_REQUIRED = IS_VERCEL or os.getenv("DOCUMIND_AUTH_REQUIRED", "").lower() == "true"
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").strip() or "http://localhost:5173"
_configured_max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "4" if IS_VERCEL else "15"))
if _configured_max_upload_mb < 1:
    raise RuntimeError("MAX_UPLOAD_MB must be a positive integer.")
MAX_UPLOAD_MB = (
    min(_configured_max_upload_mb, 4)
    if IS_VERCEL
    else _configured_max_upload_mb
)
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K = int(os.getenv("TOP_K", "5"))
EMBEDDING_DIMENSIONS = 768
