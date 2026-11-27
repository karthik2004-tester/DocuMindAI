from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.auth import require_authenticated_user
from app.database import get_db
from app.models import SavedInsight, Activity
from app.schemas import InsightCreate

router = APIRouter(
    prefix="/api/insights",
    tags=["Saved Insights"],
    dependencies=[Depends(require_authenticated_user)],
)


@router.get("")
def list_insights(db: Session = Depends(get_db)):
    rows = db.scalars(select(SavedInsight).order_by(SavedInsight.created_at.desc())).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "question": r.question,
            "answer": r.answer,
            "sources": r.sources or [],
            "actions": r.actions or [],
            "missing_info": r.missing_info or "",
            "evidence_status": r.evidence_status or "sufficient",
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("")
def save_insight(payload: InsightCreate, db: Session = Depends(get_db)):
    row = SavedInsight(
        title=payload.title,
        question=payload.question,
        answer=payload.answer,
        sources=payload.sources,
        actions=payload.actions,
        missing_info=payload.missing_info,
        evidence_status=payload.evidence_status,
    )
    db.add(row)
    db.add(Activity(action="Insight saved", description=payload.title))
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "title": row.title,
        "question": row.question,
        "answer": row.answer,
        "sources": row.sources or [],
        "actions": row.actions or [],
        "missing_info": row.missing_info or "",
        "evidence_status": row.evidence_status or "sufficient",
        "created_at": row.created_at.isoformat(),
        "message": "Insight saved successfully.",
    }


@router.delete("/{insight_id}")
def delete_insight(insight_id: int, db: Session = Depends(get_db)):
    row = db.get(SavedInsight, insight_id)
    if not row:
        raise HTTPException(404, "Saved insight not found.")
    title = row.title
    db.delete(row)
    db.add(Activity(action="Insight deleted", description=title))
    db.commit()
    return {"message": "Insight deleted successfully."}
