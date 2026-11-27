from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.config import IS_POSTGRES
from app.auth import require_authenticated_user
from app.database import get_db
from app.models import Document, DocumentChunk, Activity
from app.schemas import AskRequest, CompareRequest
from app.services.ai_service import (
    LocalAIError,
    cosine_similarity,
    create_embeddings,
    generate_answer,
    generate_comparison,
)

router = APIRouter(
    tags=["AI Assistant"],
    dependencies=[Depends(require_authenticated_user)],
)


def _retrieve_top_chunks(
    db: Session,
    query_vector: list[float],
    top_k: int,
    document_ids: list[int] | None = None,
) -> list[tuple[DocumentChunk, Document, float]]:
    stmt = select(DocumentChunk, Document).join(Document, Document.id == DocumentChunk.document_id)
    if document_ids:
        stmt = stmt.where(DocumentChunk.document_id.in_(document_ids))

    if IS_POSTGRES:
        distance = DocumentChunk.embedding.cosine_distance(query_vector)
        rows = db.execute(stmt.add_columns(distance).order_by(distance).limit(top_k)).all()
        return [(chunk, doc, max(0.0, (1.0 - float(dist)) * 100.0)) for chunk, doc, dist in rows]

    rows = db.execute(stmt).all()
    scored = []
    for chunk, doc in rows:
        sim = cosine_similarity(query_vector, chunk.embedding)
        scored.append((chunk, doc, max(0.0, sim * 100.0)))
    scored.sort(key=lambda item: item[2], reverse=True)
    return scored[:top_k]


@router.post("/api/ask")
def ask_documind(payload: AskRequest, db: Session = Depends(get_db)):
    doc_count = db.scalar(select(func.count()).select_from(Document)) or 0
    if doc_count == 0:
        structured = generate_answer(payload.question, [])
        return {
            "question": payload.question,
            **structured,
            "sources": [],
            "source_count": 0,
            "review_note": "Upload at least one PDF, DOCX, or TXT document to receive document-grounded answers.",
        }

    try:
        query_vector = create_embeddings([payload.question])[0]
        matches = _retrieve_top_chunks(
            db, query_vector, payload.top_k, document_ids=payload.document_ids
        )

        context, sources = [], []
        seen_keys = set()
        for chunk, doc, relevance in matches:
            context.append(
                {
                    "filename": doc.filename,
                    "page_number": chunk.page_number,
                    "content": chunk.content,
                    "relevance": relevance,
                }
            )
            source_key = (doc.id, chunk.page_number, chunk.chunk_index)
            if source_key not in seen_keys:
                seen_keys.add(source_key)
                sources.append(
                    {
                        "document_id": doc.id,
                        "filename": doc.filename,
                        "page_number": chunk.page_number,
                        "relevance": round(relevance, 1),
                        "excerpt": chunk.content[:380],
                    }
                )

        structured = generate_answer(payload.question, context)
        db.add(Activity(action="Question asked", description=payload.question[:500]))
        db.commit()

        return {
            "question": payload.question,
            **structured,
            "sources": sources,
            "source_count": len(sources),
            "review_note": "Verify the cited document passages and consult the relevant authority before acting.",
        }
    except LocalAIError as exc:
        db.rollback()
        raise HTTPException(503, f"AI service unavailable: {exc}") from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, f"Could not answer the question: {exc}") from exc


@router.post("/api/compare")
def compare_documents(payload: CompareRequest, db: Session = Depends(get_db)):
    if payload.document_ids[0] == payload.document_ids[1]:
        raise HTTPException(400, "Select two different documents to compare.")

    docs = [db.get(Document, item_id) for item_id in payload.document_ids]
    if any(doc is None for doc in docs):
        raise HTTPException(404, "One or both selected documents were not found.")

    try:
        relevant_a, relevant_b = [], []
        if len(docs[0].extracted_text) > 16000 or len(docs[1].extracted_text) > 16000:
            query_vector = create_embeddings([payload.question])[0]
            if len(docs[0].extracted_text) > 16000:
                relevant_a = [
                    f"[Page {c.page_number or 'N/A'}] {c.content}"
                    for c, _, _ in _retrieve_top_chunks(db, query_vector, 5, [docs[0].id])
                ]
            if len(docs[1].extracted_text) > 16000:
                relevant_b = [
                    f"[Page {c.page_number or 'N/A'}] {c.content}"
                    for c, _, _ in _retrieve_top_chunks(db, query_vector, 5, [docs[1].id])
                ]

        comparison = generate_comparison(
            payload.question,
            {"filename": docs[0].filename, "text": docs[0].extracted_text, "relevant_excerpts": relevant_a},
            {"filename": docs[1].filename, "text": docs[1].extracted_text, "relevant_excerpts": relevant_b},
        )
        db.add(
            Activity(
                action="Documents compared",
                description=f"{docs[0].filename} compared with {docs[1].filename}",
            )
        )
        db.commit()
        return {
            "document_a": {"id": docs[0].id, "filename": docs[0].filename},
            "document_b": {"id": docs[1].id, "filename": docs[1].filename},
            "question": payload.question,
            "comparison": comparison,
        }
    except LocalAIError as exc:
        db.rollback()
        raise HTTPException(503, f"AI service unavailable: {exc}") from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, f"Comparison failed: {exc}") from exc
