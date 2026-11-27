from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.auth import require_authenticated_user
from app.database import get_db
from app.models import Document, DocumentChunk, Activity
from app.config import MAX_UPLOAD_MB
from app.services.document_processor import extract_pages, make_chunks
from app.services.ai_service import LocalAIError, create_embeddings

router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
    dependencies=[Depends(require_authenticated_user)],
)
ALLOWED = {".pdf", ".docx", ".txt"}


@router.post("")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("General"),
    db: Session = Depends(get_db),
):
    filename = file.filename or "uploaded_document"
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED:
        raise HTTPException(400, "Upload only PDF, DOCX or TXT files.")
    content = await file.read()
    if not content:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {MAX_UPLOAD_MB} MB.")
    clean_category = (category or "General").strip()[:100] or "General"
    try:
        pages = extract_pages(filename, content)
        chunks = make_chunks(pages)
        if not chunks:
            raise HTTPException(422, "No selectable text found. Scanned PDFs need OCR.")
        vectors = create_embeddings([c["content"] for c in chunks])
        doc = Document(
            filename=filename,
            file_type=ext[1:],
            file_size=len(content),
            category=clean_category,
            chunk_count=len(chunks),
            extracted_text="\n\n".join(p["text"] for p in pages),
        )
        db.add(doc)
        db.flush()
        for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
            db.add(
                DocumentChunk(
                    document_id=doc.id,
                    chunk_index=i,
                    page_number=chunk["page_number"],
                    content=chunk["content"],
                    embedding=vector,
                )
            )
        db.add(
            Activity(
                action="Document uploaded",
                description=f"{filename} ({len(chunks)} chunks indexed under {clean_category}).",
            )
        )
        db.commit()
        db.refresh(doc)
        return {
            "id": doc.id,
            "filename": doc.filename,
            "file_type": doc.file_type,
            "file_size": doc.file_size,
            "category": doc.category,
            "chunk_count": doc.chunk_count,
            "chunks_created": len(chunks),
            "created_at": doc.created_at.isoformat(),
            "message": "Document uploaded, processed and indexed.",
        }
    except HTTPException:
        db.rollback()
        raise
    except LocalAIError as exc:
        db.rollback()
        raise HTTPException(503, f"Local AI service unavailable: {exc}") from exc
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, f"Document processing failed: {exc}") from exc


@router.get("")
def list_documents(db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).order_by(Document.created_at.desc())).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "file_type": d.file_type,
            "file_size": d.file_size,
            "category": d.category,
            "chunk_count": d.chunk_count or 0,
            "created_at": d.created_at.isoformat(),
        }
        for d in docs
    ]


@router.delete("/{document_id}")
def delete_document(document_id: int, db: Session = Depends(get_db)):
    doc = db.get(Document, document_id)
    if not doc:
        raise HTTPException(404, "Document not found.")
    name = doc.filename
    db.delete(doc)
    db.add(Activity(action="Document deleted", description=f"{name} was deleted from your library."))
    db.commit()
    return {"message": f"{name} deleted successfully."}
