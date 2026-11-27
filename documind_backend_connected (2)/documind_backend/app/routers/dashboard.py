from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.auth import require_authenticated_user
from app.database import get_db
from app.models import Document, SavedInsight, Activity
from app.services.ai_service import get_ai_status

router = APIRouter(
    tags=["Overview and Activity"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.get("/api/overview")
def overview(db: Session = Depends(get_db)):
    docs_count = db.scalar(select(func.count()).select_from(Document)) or 0
    insights_count = db.scalar(select(func.count()).select_from(SavedInsight)) or 0
    activity_count = db.scalar(select(func.count()).select_from(Activity)) or 0
    questions_count = (
        db.scalar(
            select(func.count())
            .select_from(Activity)
            .where(Activity.action == "Question asked")
        )
        or 0
    )
    docs = db.scalars(select(Document).order_by(Document.created_at.desc()).limit(5)).all()
    activities = db.scalars(select(Activity).order_by(Activity.created_at.desc()).limit(8)).all()
    return {
        "total_documents": docs_count,
        "questions_asked": questions_count,
        "saved_insights": insights_count,
        "total_activities": activity_count,
        "ai_status": get_ai_status(),
        "recent_documents": [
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
        ],
        "recent_activity": [
            {
                "id": a.id,
                "action": a.action,
                "description": a.description,
                "created_at": a.created_at.isoformat(),
            }
            for a in activities
        ],
    }


@router.get("/api/activity")
def activity_history(db: Session = Depends(get_db)):
    rows = db.scalars(select(Activity).order_by(Activity.created_at.desc()).limit(100)).all()
    return [
        {
            "id": r.id,
            "action": r.action,
            "description": r.description,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]
