from fastapi import APIRouter, Body, HTTPException, Depends
from sqlalchemy.orm import Session
from db.database import get_db
from routers.auth import get_current_user, User
from providers.service import AIService
from role_templates import TEMPLATE_LIST
from ranker import rank_candidates
from core.config import config
import asyncio
import logging

logger = logging.getLogger("polaris.routers.system")
router = APIRouter()


@router.get("/api/health")
async def health_check():
    """Lightweight liveness probe — no external calls."""
    return {"status": "ok", "version": "4.0.0"}


@router.get("/api/templates")
async def get_templates():
    """Return the list of available role templates."""
    return TEMPLATE_LIST


@router.post("/api/ping")
async def ping_endpoint():
    """Test AI connectivity using the best available server-side provider."""
    if not config.has_any_provider():
        return {
            "success": False,
            "message": "No AI provider API keys are configured on the server.",
        }

    service = AIService()
    return service.ping()


@router.post("/api/rank")
async def rank_endpoint(payload: dict = Body(...)):
    """Rank a list of already-screened candidates."""
    candidates = payload.get("candidates", [])
    ranked = rank_candidates(candidates)
    return {"ranked_candidates": ranked}


@router.post("/api/export")
async def export_endpoint(
    payload: dict = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Export screened candidates to Google Sheets using user OAuth credentials."""
    candidates = payload.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=400, detail="No candidates provided for export.")
    try:
        from routers.ingest import get_google_token
        # Attempt to export via user's connected Google account
        token = await get_google_token(current_user.id, db)
        import export_sheets
        sheet_url = await asyncio.to_thread(export_sheets.export_to_sheets_oauth, candidates, token)
        if not sheet_url:
            raise HTTPException(status_code=500, detail="Export failed: Empty candidate list or Sheets API error")
        return {"success": True, "sheet_url": sheet_url}
    except HTTPException:
        raise
    except Exception as e:
        logger.warning(f"OAuth export failed: {e}. Trying service account fallback...")
        try:
            import export_sheets
            sheet_url = await asyncio.to_thread(export_sheets.export_to_sheets, candidates)
            return {"success": True, "sheet_url": sheet_url}
        except Exception as fallback_err:
            logger.error(f"All Sheets export methods failed: {fallback_err}")
            raise HTTPException(
                status_code=500,
                detail=f"Google Sheets export failed. Please connect Google Drive first. Reason: {str(e)}"
            )


@router.get("/api/config")
async def get_config():
    """Return public client-side configuration parameters and readiness flags."""
    import os
    return {
        "google_drive_client_id": os.getenv("GOOGLE_DRIVE_CLIENT_ID", ""),
        "google_picker_api_key": os.getenv("GOOGLE_PICKER_API_KEY", ""),
        "google_signin_client_id": os.getenv("VITE_GOOGLE_CLIENT_ID", ""),
        "google_drive_ready": bool(os.getenv("GOOGLE_DRIVE_CLIENT_ID", "") and os.getenv("GOOGLE_PICKER_API_KEY", "")),
        "auth_ready": bool(os.getenv("JWT_SECRET", "")),
        "ai_ready": config.has_any_provider(),
    }
