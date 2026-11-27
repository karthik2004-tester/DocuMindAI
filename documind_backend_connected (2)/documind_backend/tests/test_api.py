import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException


class _DummyUploadFile:
    def __init__(self, filename: str, data: bytes):
        self.filename = filename
        self._data = data

    async def read(self) -> bytes:
        return self._data


BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = Path(tempfile.gettempdir()) / "documind_test.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["AI_PROVIDER"] = "ollama"
os.environ["OLLAMA_CHAT_MODEL"] = "qwen2.5:1.5b"
os.environ["OLLAMA_EMBEDDING_MODEL"] = "nomic-embed-text"

from app.config import OLLAMA_CHAT_MODEL, OLLAMA_EMBEDDING_MODEL  # noqa: E402
from app.database import SessionLocal, initialize_database  # noqa: E402
from app.main import health  # noqa: E402
from app.routers.chat import ask_documind, compare_documents  # noqa: E402
from app.routers.dashboard import activity_history, overview  # noqa: E402
from app.routers.documents import delete_document, list_documents, upload_document  # noqa: E402
from app.routers.insights import delete_insight, list_insights, save_insight  # noqa: E402
from app.schemas import AskRequest, CompareRequest, InsightCreate  # noqa: E402
from app.services.ai_service import LocalAIError  # noqa: E402
from app.services.document_processor import extract_pages, make_chunks  # noqa: E402


def _fake_ollama_request(path, payload=None, timeout=None):
    if path == "/api/tags":
        return {
            "models": [
                {"name": OLLAMA_CHAT_MODEL},
                {"name": f"{OLLAMA_EMBEDDING_MODEL}:latest"},
            ]
        }
    if path == "/api/embed":
        return {"embeddings": [[0.1] * 768 for _ in payload["input"]]}
    if path == "/api/chat":
        user_msg = payload["messages"][-1]["content"]
        if "Comparison Request:" in user_msg:
            response = {
                "summary": "Policy B extends the notice period compared to Policy A.",
                "similarities": [
                    {"topic": "Approval", "detail": "Both require manager sign-off."}
                ],
                "differences": [
                    {
                        "topic": "Notice Period",
                        "doc_a_detail": "14 days",
                        "doc_b_detail": "30 days",
                        "implication": "Submit requests earlier under Policy B.",
                    }
                ],
                "missing_details": ["Remote work exceptions are not specified."],
                "recommendations": ["Confirm effective date with HR."],
            }
        else:
            response = {
                "answer": "Prior approval is required 14 days before starting [policy_a.txt].",
                "evidence_status": "sufficient",
                "key_insights": ["14-day advance approval is mandatory."],
                "actions": ["Submit the approval form 14 days in advance."],
                "missing_info": "Verify whether department head countersignature is needed.",
            }
        return {"message": {"content": json.dumps(response)}}
    raise AssertionError(f"Unexpected Ollama endpoint: {path}")


async def run_end_to_end():
    sample_a = b"Internship Policy: Students must obtain prior department approval 14 days before starting. Minimum duration is 8 weeks."
    sample_b = b"Updated Policy 2026: Students must obtain prior department approval 30 days before starting. Manager sign-off is required."

    pages = extract_pages("policy_a.txt", sample_a)
    chunks = make_chunks(pages)
    assert len(chunks) == 1

    print("initializing db...", flush=True)
    initialize_database()
    db = SessionLocal()
    try:
        with patch(
            "app.routers.documents.create_embeddings",
            side_effect=LocalAIError("Cannot reach local Ollama"),
        ):
            try:
                await upload_document(
                    file=_DummyUploadFile("ollama_unavailable_test.txt", sample_a),
                    category="Test",
                    db=db,
                )
                raise AssertionError("Unavailable Ollama should fail document indexing.")
            except HTTPException as exc:
                assert exc.status_code == 503
                assert "Cannot reach local Ollama" in exc.detail

        with patch(
            "app.services.ai_service._ollama_request",
            return_value={"models": []},
        ):
            unavailable = health()
            assert unavailable["ai_configured"] is False
            assert "ollama pull" in unavailable["ai_message"]

        with patch("app.services.ai_service._ollama_request", side_effect=_fake_ollama_request):
            print("checking health...", flush=True)
            h = health()
            assert h["status"] == "healthy"
            assert h["ai_configured"] is True
            assert h["ai_provider"] == "Ollama (local)"
            assert h["vector_backend"] == "sqlite+cosine"

            print("uploading docs...", flush=True)
            up_a = await upload_document(
                file=_DummyUploadFile("policy_a.txt", sample_a),
                category="Academic",
                db=db,
            )
            doc_a_id = up_a["id"]
            assert up_a["category"] == "Academic"

            up_b = await upload_document(
                file=_DummyUploadFile("policy_b.txt", sample_b),
                category="Policy",
                db=db,
            )
            doc_b_id = up_b["id"]

            docs = list_documents(db=db)
            assert len(docs) == 2

            ask_data = ask_documind(
                AskRequest(
                    question="How many days before starting is approval required?",
                    top_k=3,
                ),
                db=db,
            )
            assert ask_data["evidence_status"] == "sufficient"
            assert len(ask_data["sources"]) >= 1
            assert len(ask_data["actions"]) == 1
            assert len(ask_data["key_insights"]) == 1

            cmp_data = compare_documents(
                CompareRequest(
                    document_ids=[doc_a_id, doc_b_id],
                    question="Compare notice periods",
                ),
                db=db,
            )
            assert cmp_data["comparison"]["differences"][0]["topic"] == "Notice Period"

            saved = save_insight(
                InsightCreate(
                    title="Approval window",
                    question=ask_data["question"],
                    answer=ask_data["answer"],
                    sources=ask_data["sources"],
                    actions=ask_data["actions"],
                    missing_info=ask_data["missing_info"],
                    evidence_status=ask_data["evidence_status"],
                ),
                db=db,
            )
            insight_id = saved["id"]
            assert len(list_insights(db=db)) == 1

            ov = overview(db=db)
            assert ov["total_documents"] == 2
            assert ov["questions_asked"] == 1
            assert ov["saved_insights"] == 1
            assert len(activity_history(db=db)) >= 4

            delete_insight(insight_id, db=db)
            delete_document(doc_a_id, db=db)
            delete_document(doc_b_id, db=db)
    finally:
        db.close()


def _run_coro(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as stop:
        return stop.value


if __name__ == "__main__":
    _run_coro(run_end_to_end())
    print("ALL BACKEND TESTS PASSED", flush=True)
