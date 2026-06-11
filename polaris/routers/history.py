import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
import json

from db.database import get_db
from models.schemas import ScreeningSession
from routers.auth import get_current_user, User

logger = logging.getLogger("polaris.routers.history")
router = APIRouter(prefix="/api/history", tags=["history"])

class SessionSaveRequest(BaseModel):
    job_description: Optional[str] = None
    template_id: Optional[str] = None
    results_json: str  # Serialized results string

@router.post("/save")
def save_session(
    payload: SessionSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        session = ScreeningSession(
            user_id=current_user.id,
            job_description=payload.job_description,
            template_id=payload.template_id,
            results_json=payload.results_json
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        return {"success": True, "session_id": session.id}
    except Exception as e:
        logger.error(f"Failed to save screening session: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save screening session: {str(e)}"
        )

@router.get("")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    sessions = db.query(ScreeningSession).filter(
        ScreeningSession.user_id == current_user.id
    ).order_by(ScreeningSession.created_at.desc()).all()
    
    result = []
    for s in sessions:
        try:
            parsed_results = json.loads(s.results_json)
        except Exception:
            parsed_results = []
        result.append({
            "id": s.id,
            "job_description": s.job_description,
            "template_id": s.template_id,
            "created_at": s.created_at,
            "results": parsed_results
        })
    return result

@router.get("/{id}")
def get_session_by_id(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = db.query(ScreeningSession).filter(
        ScreeningSession.id == id,
        ScreeningSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    try:
        parsed_results = json.loads(session.results_json)
    except Exception:
        parsed_results = []
        
    return {
        "id": session.id,
        "job_description": session.job_description,
        "template_id": session.template_id,
        "created_at": session.created_at,
        "results": parsed_results
    }

@router.delete("/{id}")
def delete_session(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = db.query(ScreeningSession).filter(
        ScreeningSession.id == id,
        ScreeningSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )
    
    db.delete(session)
    db.commit()
    return {"success": True, "message": "Session deleted successfully"}
