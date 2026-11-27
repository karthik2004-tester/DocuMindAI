import os
from dotenv import load_dotenv

load_dotenv()

_raw_db_url = os.getenv("DATABASE_URL", "").strip()
if not _raw_db_url or "YOUR_PASSWORD" in _raw_db_url:
    DATABASE_URL = "sqlite:///./documind.db"
    USING_SQLITE_FALLBACK = True
else:
    DATABASE_URL = _raw_db_url
    USING_SQLITE_FALLBACK = False

IS_POSTGRES = DATABASE_URL.startswith("postgresql")

OLLAMA_BASE_URL = (
    os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/")
    or "http://127.0.0.1:11434"
)
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:1.5b").strip() or "qwen2.5:1.5b"
OLLAMA_EMBEDDING_MODEL = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text").strip() or "nomic-embed-text"
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "300"))
FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173").strip() or "http://localhost:5173"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K = int(os.getenv("TOP_K", "5"))
EMBEDDING_DIMENSIONS = 768
