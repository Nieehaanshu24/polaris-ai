import os
import io
import json
import logging
import zipfile
import uuid
import httpx
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel

from db.database import get_db, SessionLocal
from routers.auth import get_current_user, User
from models.schemas import IngestedFile, GoogleOAuthToken
from services.extraction import extract_text
from services.parser import parse_candidate_profile
from services.matching import score_candidate_fit
from services.risk import compute_hiring_risk
from services.interview import generate_interview_probes
from services.scoring import apply_explainability_and_hybrid_scoring, harden_json
from role_templates import get_template

logger = logging.getLogger("polaris.routers.ingest")
router = APIRouter(prefix="/api/ingest", tags=["ingest"])

UPLOAD_BASE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads")

# --- Helper functions for Google API ---

async def get_google_token(user_id: int, db: Session) -> str:
    token_record = db.query(GoogleOAuthToken).filter(GoogleOAuthToken.user_id == user_id).first()
    if not token_record:
        raise HTTPException(status_code=400, detail="Google Drive is not connected. Please connect in Settings.")
    
    if token_record.expires_at < datetime.utcnow():
        # Check if refresh token is available to automatically renew the access token
        if token_record.refresh_token:
            try:
                client_id = os.getenv("GOOGLE_DRIVE_CLIENT_ID", "")
                client_secret = os.getenv("GOOGLE_DRIVE_CLIENT_SECRET", "")
                if client_id and client_secret:
                    logger.info(f"Renewing expired access token for user {user_id}")
                    token_url = "https://oauth2.googleapis.com/token"
                    data = {
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "refresh_token": token_record.refresh_token,
                        "grant_type": "refresh_token"
                    }
                    async with httpx.AsyncClient() as client:
                        res = await client.post(token_url, data=data)
                        if res.status_code == 200:
                            res_data = res.json()
                            token_record.access_token = res_data["access_token"]
                            expires_in = res_data.get("expires_in", 3600)
                            token_record.expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
                            db.commit()
                            return token_record.access_token
            except Exception as e:
                logger.error(f"Failed to refresh Google token: {e}")
        
        raise HTTPException(
            status_code=401,
            detail="Google access token is expired. Please reconnect your account."
        )
    return token_record.access_token


async def fetch_google_drive_files(access_token: str, folder_id: str = "root", search: str = None):
    headers = {"Authorization": f"Bearer {access_token}"}
    
    q_parts = ["trashed = false"]
    if search:
        clean_search = search.replace("'", "\\'")
        q_parts.append(f"name contains '{clean_search}'")
    else:
        q_parts.append(f"'{folder_id}' in parents")
        
    q = " and ".join(q_parts)
    params = {
        "q": q,
        "fields": "files(id, name, mimeType, size, modifiedTime)",
        "orderBy": "folder,name",
        "pageSize": 150
    }
    
    async with httpx.AsyncClient() as client:
        res = await client.get("https://www.googleapis.com/drive/v3/files", headers=headers, params=params)
        if res.status_code == 401:
            raise HTTPException(status_code=401, detail="Google authentication expired.")
        if res.status_code != 200:
            logger.error(f"Google Drive API error: {res.text}")
            raise HTTPException(status_code=500, detail=f"Google API error: {res.json().get('error', {}).get('message', 'Unknown error')}")
        return res.json().get("files", [])


async def resolve_google_drive_item(access_token: str, item_id: str, mime_type: str) -> list:
    if mime_type == "application/vnd.google-apps.folder":
        files = []
        headers = {"Authorization": f"Bearer {access_token}"}
        page_token = None
        while True:
            q = f"'{item_id}' in parents and trashed = false"
            params = {
                "q": q,
                "fields": "nextPageToken, files(id, name, mimeType, size)",
                "pageSize": 100
            }
            if page_token:
                params["pageToken"] = page_token
                
            async with httpx.AsyncClient() as client:
                res = await client.get("https://www.googleapis.com/drive/v3/files", headers=headers, params=params)
                if res.status_code != 200:
                    logger.error(f"Error listing folder contents: {res.text}")
                    break
                data = res.json()
                for f in data.get("files", []):
                    if f.get("mimeType") == "application/vnd.google-apps.folder":
                        sub_files = await resolve_google_drive_item(access_token, f["id"], f["mimeType"])
                        files.extend(sub_files)
                    else:
                        files.append(f)
                page_token = data.get("nextPageToken")
                if not page_token:
                    break
        return files
    else:
        return [{"id": item_id, "name": item_id, "mimeType": mime_type}]


async def download_google_file(access_token: str, file_id: str, name: str, mime_type: str) -> tuple[bytes, str]:
    headers = {"Authorization": f"Bearer {access_token}"}
    
    async with httpx.AsyncClient() as client:
        if mime_type == "application/vnd.google-apps.document":
            # Export Google Doc to text
            url = f"https://www.googleapis.com/drive/v3/files/{file_id}/export"
            params = {"mimeType": "text/plain"}
            res = await client.get(url, headers=headers, params=params)
            if res.status_code != 200:
                raise Exception(f"Failed to export Google Doc: {res.text}")
            return res.content, f"{name}.txt"
            
        elif mime_type == "application/vnd.google-apps.spreadsheet":
            # Export Google Sheet to CSV
            url = f"https://www.googleapis.com/drive/v3/files/{file_id}/export"
            params = {"mimeType": "text/csv"}
            res = await client.get(url, headers=headers, params=params)
            if res.status_code != 200:
                raise Exception(f"Failed to export Google Sheet: {res.text}")
            return res.content, f"{name}.csv"
            
        else:
            # Download regular file
            url = f"https://www.googleapis.com/drive/v3/files/{file_id}"
            params = {"alt": "media"}
            res = await client.get(url, headers=headers, params=params)
            if res.status_code != 200:
                raise Exception(f"Failed to download file: {res.text}")
            return res.content, name


# --- Background Worker Task ---

async def process_single_file_task(
    file_id: int,
    file_bytes: bytes,
    filename: str,
    user_id: int,
    template_id: Optional[str] = None,
    jd_text: Optional[str] = None
):
    db = SessionLocal()
    try:
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if not file_rec:
            return
        
        file_rec.status = "Processing"
        db.commit()
        
        # Save file locally for future reprocess actions
        user_dir = os.path.join(UPLOAD_BASE_DIR, str(user_id))
        os.makedirs(user_dir, exist_ok=True)
        # Avoid file collision by appending unique ID if file already exists
        safe_filename = filename
        local_path = os.path.join(user_dir, safe_filename)
        if os.path.exists(local_path):
            name_part, ext_part = os.path.splitext(filename)
            safe_filename = f"{name_part}_{uuid.uuid4().hex[:6]}{ext_part}"
            local_path = os.path.join(user_dir, safe_filename)
            
        with open(local_path, "wb") as f:
            f.write(file_bytes)
            
        file_rec.file_path = os.path.join("uploads", str(user_id), safe_filename)
        db.commit()
        
        # 1. Extract plain text
        text = await extract_text(filename, file_bytes)
        if text.startswith("ERROR:"):
            raise ValueError(text)
            
        file_rec.extracted_text = text
        text_truncated = text[:7000] if len(text) > 7000 else text
        
        # 2. Parse candidate profile details (name, YOE, education, role etc)
        profile = parse_candidate_profile(text_truncated)
        file_rec.candidate_name = profile.get("candidate_name") or "Candidate"
        file_rec.file_type = "Resume"
        db.commit()
        
        # 3. If screening criteria provided, evaluate candidate
        if template_id and jd_text and jd_text.strip():
            template = get_template(template_id)
            fit_data = score_candidate_fit(profile, jd_text, template, text_truncated)
            
            if fit_data.get("ai_evaluated"):
                auth_data = fit_data["auth_data"]
                risk_data = fit_data["risk_data"]
                probes = fit_data["deep_probes"]
                technical_analysis = fit_data.get("technical_analysis", [])
                behavioral_analysis = fit_data.get("behavioral_analysis", [])
                decision_factors = fit_data.get("decision_factors", [])
                outreach_email = fit_data.get("outreach_email_draft", "")
                overall_reasoning = fit_data.get("overall_reasoning", "")
                decision_reason = fit_data.get("decision_reason", "")
            else:
                from authenticity import compute_authenticity_score
                auth_data = compute_authenticity_score(profile, text_truncated)
                risk_data = compute_hiring_risk(profile, fit_data, auth_data, template)
                probes = generate_interview_probes(profile, text_truncated, jd_text)
                
                # Technical Analysis
                technical_analysis = []
                for skill in fit_data.get("matched_keywords", [])[:5]:
                    technical_analysis.append({
                        "skill": skill.title(),
                        "evidence": f"Candidate demonstrates proficiency in {skill.title()} based on resume alignment.",
                        "confidence": "High",
                        "importance": "Critical",
                        "missing_skills": []
                    })
                for skill in fit_data.get("missing_keywords", [])[:5]:
                    technical_analysis.append({
                        "skill": skill.title(),
                        "evidence": f"No direct evidence of {skill.title()} found in the candidate profile.",
                        "confidence": "Medium",
                        "importance": "Nice-to-have",
                        "missing_skills": [skill.title()]
                    })

                # Behavioral Analysis
                behavioral_analysis = []
                achievements = profile.get("achievements", [])
                if achievements:
                    behavioral_analysis.append({
                        "category": "Ownership & Results",
                        "evidence": f"Candidate listed key achievements: {'; '.join(achievements[:2])}",
                        "signal_strength": "Strong"
                    })
                else:
                    behavioral_analysis.append({
                        "category": "Ownership & Results",
                        "evidence": "No explicit achievements section listed in the candidate profile.",
                        "signal_strength": "Weak"
                    })

                projects = profile.get("projects", [])
                if projects:
                    proj_titles = [p.get("title", "Project") for p in projects]
                    behavioral_analysis.append({
                        "category": "Initiative & Project Delivery",
                        "evidence": f"Delivered key projects including: {', '.join(proj_titles[:2])}",
                        "signal_strength": "Strong"
                    })

                decision_factors = []
                for kw in fit_data.get("matched_keywords", [])[:5]:
                    decision_factors.append({"factor": kw.upper(), "present": True})
                for kw in fit_data.get("missing_keywords", [])[:5]:
                    decision_factors.append({"factor": kw.upper(), "present": False})

                from routers.screen import generate_outreach_email, generate_overall_reasoning, generate_decision_reason
                outreach_email = generate_outreach_email(profile, template_id)
                overall_reasoning = generate_overall_reasoning(profile, fit_data, auth_data)
                decision_reason = generate_decision_reason(profile, fit_data)

            # Education Formatting
            edu_str = "N/A"
            if profile.get("education"):
                edu_list = []
                for edu in profile["education"]:
                    deg = edu.get("degree", "Degree")
                    inst = edu.get("institution", "Institution")
                    yr = edu.get("year", "N/A")
                    edu_list.append(f"{deg} from {inst} ({yr})")
                edu_str = " | ".join(edu_list)
            elif isinstance(profile.get("education"), str):
                edu_str = profile.get("education")

            result = {
                "candidate_name": profile.get("candidate_name") or "Candidate",
                "email": profile.get("email") or "N/A",
                "phone": profile.get("phone") or "N/A",
                "location": profile.get("location") or "N/A",
                "years_experience": fit_data.get("years_experience", 0),
                "current_role": profile.get("current_role") or "Candidate",
                "education": edu_str,
                "overall_score": 0,
                "shortlist_recommendation": fit_data.get("shortlist_recommendation", "Maybe"),
                "overall_reasoning": overall_reasoning,
                "score_rationale": fit_data.get("score_rationale", ""),
                "audit_notes": "Verification checks run on ingested file.",
                "evidence_quotes": [exp.get("description", "")[:150] + "..." for exp in profile.get("experience", [])[:2] if exp.get("description")],
                "missing_must_haves": fit_data.get("missing_must_haves", []),
                "decision_confidence": 0,
                "confidence_basis": "",
                "decision_reason": decision_reason,
                "decision_factors": decision_factors,
                "key_strengths": fit_data.get("key_strengths", []),
                "gaps": fit_data.get("gaps", []),
                "skills_match": fit_data.get("skills_match", {}),
                "technical_analysis": technical_analysis,
                "behavioral_analysis": behavioral_analysis,
                "deep_probes": probes,
                "matched_keywords": fit_data.get("matched_keywords", []),
                "missing_keywords": fit_data.get("missing_keywords", []),
                "red_flags": auth_data.get("rule_flags", []),
                "outreach_email_draft": outreach_email,
                "authenticity_score": auth_data.get("rule_based_authenticity", 100),
                "bs_detector_flags": auth_data.get("rule_flags", []),
                
                "hiring_risk_score": risk_data.get("hiring_risk_score", 0),
                "hiring_risk_level": risk_data.get("hiring_risk_level", "Low Risk"),
                "hiring_risk_factors": risk_data.get("hiring_risk_factors", []),
                "hiring_risk_reasoning": risk_data.get("hiring_risk_reasoning", ""),
                "verification_score": auth_data.get("verification_score", 100),
                "verification_risk_level": auth_data.get("verification_risk_level", "Low Risk"),
                "verification_reasons": auth_data.get("verification_reasons", []),
                "evidence_found": auth_data.get("evidence_found", []),
                "evidence_missing": auth_data.get("evidence_missing", [])
            }

            result = apply_explainability_and_hybrid_scoring(result, fit_data, auth_data, fit_data, text_truncated, jd_text)
            result = harden_json(result, filename)
            
            candidate_id = result.get("_id") or str(uuid.uuid4())
            result["_id"] = candidate_id
            
            file_rec.candidate_id = candidate_id
            file_rec.overall_score = result.get("overall_score", 0)
            file_rec.shortlist_recommendation = result.get("shortlist_recommendation", "Maybe")
            file_rec.results_json = json.dumps(result)
            
        file_rec.status = "Completed"
        file_rec.processed_at = datetime.utcnow()
        db.commit()
    except Exception as e:
        logger.error(f"Error processing ingested file {filename}: {e}", exc_info=True)
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if file_rec:
            file_rec.status = "Failed"
            file_rec.error_message = str(e)
            db.commit()
    finally:
        db.close()


# --- Endpoint Definitions ---

@router.get("/google/files")
async def get_google_files(
    folder_id: Optional[str] = "root",
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    token = await get_google_token(current_user.id, db)
    files = await fetch_google_drive_files(token, folder_id, search)
    return files


class GoogleImportItem(BaseModel):
    id: str
    name: str
    mimeType: str


class GoogleImportRequest(BaseModel):
    items: List[GoogleImportItem]
    template_id: Optional[str] = None
    jd_text: Optional[str] = None


@router.post("/google/import")
async def import_google_files(
    payload: GoogleImportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    token = await get_google_token(current_user.id, db)
    imported_count = 0
    
    # We resolve items recursively (supporting folders)
    resolved_files = []
    for item in payload.items:
        resolved = await resolve_google_drive_item(token, item.id, item.mimeType)
        resolved_files.extend(resolved)
        
    for file in resolved_files:
        filename = file.get("name")
        file_id = file.get("id")
        mime = file.get("mimeType")
        
        # Skip directories just in case
        if mime == "application/vnd.google-apps.folder":
            continue
            
        # Create queued record
        ingested = IngestedFile(
            user_id=current_user.id,
            filename=filename,
            file_type="Resume",
            source="Google Drive",
            external_id=file_id,
            status="Queued"
        )
        db.add(ingested)
        db.commit()
        db.refresh(ingested)
        imported_count += 1
        
        # Queue background task to download and screen
        background_tasks.add_task(
            download_and_process_google_file,
            token=token,
            file_id=file_id,
            ingested_id=ingested.id,
            filename=filename,
            mime_type=mime,
            user_id=current_user.id,
            template_id=payload.template_id,
            jd_text=payload.jd_text
        )
        
    return {"success": True, "count": imported_count}


async def download_and_process_google_file(
    token: str,
    file_id: str,
    ingested_id: int,
    filename: str,
    mime_type: str,
    user_id: int,
    template_id: Optional[str],
    jd_text: Optional[str]
):
    db = SessionLocal()
    try:
        file_bytes, final_name = await download_google_file(token, file_id, filename, mime_type)
        
        # Check if downloaded file is a zip archive
        if final_name.lower().endswith(".zip"):
            # Update root record to completed (since we unpack it)
            root_rec = db.query(IngestedFile).filter(IngestedFile.id == ingested_id).first()
            if root_rec:
                root_rec.status = "Completed"
                root_rec.filename = f"{filename} (Unpacked)"
                db.commit()
            
            # Extract zip in memory
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
                for info in z.infolist():
                    if info.is_dir():
                        continue
                    sub_filename = os.path.basename(info.filename)
                    if not sub_filename or sub_filename.startswith("."):
                        continue
                    
                    sub_bytes = z.read(info.filename)
                    sub_ingested = IngestedFile(
                        user_id=user_id,
                        filename=sub_filename,
                        file_type="Resume",
                        source="Google Drive (ZIP)",
                        status="Queued"
                    )
                    db.add(sub_ingested)
                    db.commit()
                    db.refresh(sub_ingested)
                    
                    # Spawn sub-task
                    await process_single_file_task(
                        file_id=sub_ingested.id,
                        file_bytes=sub_bytes,
                        filename=sub_filename,
                        user_id=user_id,
                        template_id=template_id,
                        jd_text=jd_text
                    )
        else:
            # Standard single file processing
            await process_single_file_task(
                file_id=ingested_id,
                file_bytes=file_bytes,
                filename=final_name,
                user_id=user_id,
                template_id=template_id,
                jd_text=jd_text
            )
    except Exception as e:
        logger.error(f"Failed to import/process Google Drive file {filename}: {e}", exc_info=True)
        rec = db.query(IngestedFile).filter(IngestedFile.id == ingested_id).first()
        if rec:
            rec.status = "Failed"
            rec.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/upload")
async def upload_local_files(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    template_id: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    uploaded_count = 0
    
    for file in files:
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > 30 * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"FILE_TOO_LARGE: File {file.filename} exceeds 30MB size limit.")
            
        file_bytes = await file.read()
        filename = file.filename
        
        # Check if file is ZIP
        if filename.lower().endswith(".zip"):
            try:
                # Unzip contents
                with zipfile.ZipFile(io.BytesIO(file_bytes)) as z:
                    for info in z.infolist():
                        if info.is_dir():
                            continue
                        sub_filename = os.path.basename(info.filename)
                        if not sub_filename or sub_filename.startswith("."):
                            continue
                        
                        sub_bytes = z.read(info.filename)
                        ingested = IngestedFile(
                            user_id=current_user.id,
                            filename=sub_filename,
                            file_type="Resume",
                            source="Local (ZIP)",
                            status="Queued"
                        )
                        db.add(ingested)
                        db.commit()
                        db.refresh(ingested)
                        uploaded_count += 1
                        
                        background_tasks.add_task(
                            process_single_file_task,
                            file_id=ingested.id,
                            file_bytes=sub_bytes,
                            filename=sub_filename,
                            user_id=current_user.id,
                            template_id=template_id,
                            jd_text=jd_text
                        )
            except Exception as e:
                logger.error(f"Failed to process uploaded ZIP file: {e}")
                raise HTTPException(status_code=400, detail=f"Failed to extract ZIP archive: {str(e)}")
        else:
            ingested = IngestedFile(
                user_id=current_user.id,
                filename=filename,
                file_type="Resume",
                source="Local",
                status="Queued"
            )
            db.add(ingested)
            db.commit()
            db.refresh(ingested)
            uploaded_count += 1
            
            background_tasks.add_task(
                process_single_file_task,
                file_id=ingested.id,
                file_bytes=file_bytes,
                filename=filename,
                user_id=current_user.id,
                template_id=template_id,
                jd_text=jd_text
            )
            
    return {"success": True, "count": uploaded_count}


@router.get("/files")
def get_ingested_files(
    status_filter: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(IngestedFile).filter(IngestedFile.user_id == current_user.id)
    
    if status_filter:
        query = query.filter(IngestedFile.status == status_filter)
        
    if search:
        query = query.filter(IngestedFile.filename.ilike(f"%{search}%") | IngestedFile.candidate_name.ilike(f"%{search}%"))
        
    files = query.order_by(IngestedFile.created_at.desc()).all()
    
    result = []
    for f in files:
        eval_result = None
        if f.results_json:
            try:
                eval_result = json.loads(f.results_json)
            except Exception:
                pass
                
        result.append({
            "id": f.id,
            "filename": f.filename,
            "file_type": f.file_type,
            "source": f.source,
            "status": f.status,
            "error_message": f.error_message,
            "candidate_name": f.candidate_name,
            "overall_score": f.overall_score,
            "shortlist_recommendation": f.shortlist_recommendation,
            "created_at": f.created_at,
            "processed_at": f.processed_at,
            "candidate_id": f.candidate_id,
            "has_eval": eval_result is not None,
            "result": eval_result
        })
    return result


@router.post("/files/{id}/reprocess")
def reprocess_file(
    id: int,
    background_tasks: BackgroundTasks,
    template_id: Optional[str] = Form(None),
    jd_text: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    file_rec = db.query(IngestedFile).filter(IngestedFile.id == id, IngestedFile.user_id == current_user.id).first()
    if not file_rec:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Reprocessing requires the saved local file
    if not file_rec.file_path:
        # If it was a Google Drive file, we can redownload it
        if file_rec.source == "Google Drive" and file_rec.external_id:
            file_rec.status = "Queued"
            file_rec.error_message = None
            db.commit()
            
            # Redownload task
            background_tasks.add_task(
                redownload_and_reprocess_google,
                file_id=file_rec.id,
                user_id=current_user.id,
                template_id=template_id,
                jd_text=jd_text
            )
            return {"success": True, "message": "Reprocessing started by downloading from Google Drive."}
        else:
            raise HTTPException(status_code=400, detail="Cannot reprocess file: original file data is not available.")
            
    # Read local file path
    full_path = os.path.join(os.path.dirname(UPLOAD_BASE_DIR), file_rec.file_path)
    if not os.path.exists(full_path):
        # Fallback: if we have the extracted text, we can still reprocess the evaluation
        if file_rec.extracted_text:
            file_rec.status = "Queued"
            file_rec.error_message = None
            db.commit()
            background_tasks.add_task(
                process_text_only_reprocess,
                file_id=file_rec.id,
                template_id=template_id,
                jd_text=jd_text
            )
            return {"success": True, "message": "Reprocessing started using existing parsed text."}
        else:
            raise HTTPException(status_code=400, detail="Local copy missing and no parsed text available.")
            
    with open(full_path, "rb") as f:
        file_bytes = f.read()
        
    file_rec.status = "Queued"
    file_rec.error_message = None
    db.commit()
    
    background_tasks.add_task(
        process_single_file_task,
        file_id=file_rec.id,
        file_bytes=file_bytes,
        filename=file_rec.filename,
        user_id=current_user.id,
        template_id=template_id,
        jd_text=jd_text
    )
    
    return {"success": True, "message": "Reprocessing started."}


async def redownload_and_reprocess_google(file_id: int, user_id: int, template_id: str, jd_text: str):
    db = SessionLocal()
    try:
        token = await get_google_token(user_id, db)
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if not file_rec or not file_rec.external_id:
            return
            
        file_bytes, final_name = await download_google_file(token, file_rec.external_id, file_rec.filename, "")
        
        await process_single_file_task(
            file_id=file_id,
            file_bytes=file_bytes,
            filename=final_name,
            user_id=user_id,
            template_id=template_id,
            jd_text=jd_text
        )
    except Exception as e:
        logger.error(f"Failed to redownload and reprocess Google file: {e}")
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if file_rec:
            file_rec.status = "Failed"
            file_rec.error_message = f"Google Drive download failed: {str(e)}"
            db.commit()
    finally:
        db.close()


async def process_text_only_reprocess(file_id: int, template_id: str, jd_text: str):
    db = SessionLocal()
    try:
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if not file_rec or not file_rec.extracted_text:
            return
            
        file_rec.status = "Processing"
        db.commit()
        
        text_truncated = file_rec.extracted_text[:7000] if len(file_rec.extracted_text) > 7000 else file_rec.extracted_text
        profile = parse_candidate_profile(text_truncated)
        
        if template_id and jd_text and jd_text.strip():
            template = get_template(template_id)
            fit_data = score_candidate_fit(profile, jd_text, template, text_truncated)
            
            if fit_data.get("ai_evaluated"):
                auth_data = fit_data["auth_data"]
                risk_data = fit_data["risk_data"]
                probes = fit_data["deep_probes"]
                technical_analysis = fit_data.get("technical_analysis", [])
                behavioral_analysis = fit_data.get("behavioral_analysis", [])
                decision_factors = fit_data.get("decision_factors", [])
                outreach_email = fit_data.get("outreach_email_draft", "")
                overall_reasoning = fit_data.get("overall_reasoning", "")
                decision_reason = fit_data.get("decision_reason", "")
            else:
                from authenticity import compute_authenticity_score
                auth_data = compute_authenticity_score(profile, text_truncated)
                risk_data = compute_hiring_risk(profile, fit_data, auth_data, template)
                probes = generate_interview_probes(profile, text_truncated, jd_text)
                
                # Tech Analysis
                technical_analysis = []
                for skill in fit_data.get("matched_keywords", [])[:5]:
                    technical_analysis.append({
                        "skill": skill.title(),
                        "evidence": f"Candidate demonstrates proficiency in {skill.title()} based on resume alignment.",
                        "confidence": "High",
                        "importance": "Critical",
                        "missing_skills": []
                    })
                for skill in fit_data.get("missing_keywords", [])[:5]:
                    technical_analysis.append({
                        "skill": skill.title(),
                        "evidence": f"No direct evidence of {skill.title()} found in the candidate profile.",
                        "confidence": "Medium",
                        "importance": "Nice-to-have",
                        "missing_skills": [skill.title()]
                    })

                # Behavioral
                behavioral_analysis = []
                achievements = profile.get("achievements", [])
                if achievements:
                    behavioral_analysis.append({
                        "category": "Ownership & Results",
                        "evidence": f"Candidate listed key achievements: {'; '.join(achievements[:2])}",
                        "signal_strength": "Strong"
                    })
                projects = profile.get("projects", [])
                if projects:
                    proj_titles = [p.get("title", "Project") for p in projects]
                    behavioral_analysis.append({
                        "category": "Initiative & Project Delivery",
                        "evidence": f"Delivered key projects including: {', '.join(proj_titles[:2])}",
                        "signal_strength": "Strong"
                    })

                decision_factors = []
                for kw in fit_data.get("matched_keywords", [])[:5]:
                    decision_factors.append({"factor": kw.upper(), "present": True})
                for kw in fit_data.get("missing_keywords", [])[:5]:
                    decision_factors.append({"factor": kw.upper(), "present": False})

                from routers.screen import generate_outreach_email, generate_overall_reasoning, generate_decision_reason
                outreach_email = generate_outreach_email(profile, template_id)
                overall_reasoning = generate_overall_reasoning(profile, fit_data, auth_data)
                decision_reason = generate_decision_reason(profile, fit_data)

            # Education
            edu_str = "N/A"
            if profile.get("education"):
                edu_list = []
                for edu in profile["education"]:
                    deg = edu.get("degree", "Degree")
                    inst = edu.get("institution", "Institution")
                    yr = edu.get("year", "N/A")
                    edu_list.append(f"{deg} from {inst} ({yr})")
                edu_str = " | ".join(edu_list)

            result = {
                "candidate_name": profile.get("candidate_name") or "Candidate",
                "email": profile.get("email") or "N/A",
                "phone": profile.get("phone") or "N/A",
                "location": profile.get("location") or "N/A",
                "years_experience": fit_data.get("years_experience", 0),
                "current_role": profile.get("current_role") or "Candidate",
                "education": edu_str,
                "overall_score": 0,
                "shortlist_recommendation": fit_data.get("shortlist_recommendation", "Maybe"),
                "overall_reasoning": overall_reasoning,
                "score_rationale": fit_data.get("score_rationale", ""),
                "audit_notes": "Verification checks run on text reprocess.",
                "evidence_quotes": [exp.get("description", "")[:150] + "..." for exp in profile.get("experience", [])[:2] if exp.get("description")],
                "missing_must_haves": fit_data.get("missing_must_haves", []),
                "decision_confidence": 0,
                "confidence_basis": "",
                "decision_reason": decision_reason,
                "decision_factors": decision_factors,
                "key_strengths": fit_data.get("key_strengths", []),
                "gaps": fit_data.get("gaps", []),
                "skills_match": fit_data.get("skills_match", {}),
                "technical_analysis": technical_analysis,
                "behavioral_analysis": behavioral_analysis,
                "deep_probes": probes,
                "matched_keywords": fit_data.get("matched_keywords", []),
                "missing_keywords": fit_data.get("missing_keywords", []),
                "red_flags": auth_data.get("rule_flags", []),
                "outreach_email_draft": outreach_email,
                "authenticity_score": auth_data.get("rule_based_authenticity", 100),
                "bs_detector_flags": auth_data.get("rule_flags", []),
                
                "hiring_risk_score": risk_data.get("hiring_risk_score", 0),
                "hiring_risk_level": risk_data.get("hiring_risk_level", "Low Risk"),
                "hiring_risk_factors": risk_data.get("hiring_risk_factors", []),
                "hiring_risk_reasoning": risk_data.get("hiring_risk_reasoning", ""),
                "verification_score": auth_data.get("verification_score", 100),
                "verification_risk_level": auth_data.get("verification_risk_level", "Low Risk"),
                "verification_reasons": auth_data.get("verification_reasons", []),
                "evidence_found": auth_data.get("evidence_found", []),
                "evidence_missing": auth_data.get("evidence_missing", [])
            }

            result = apply_explainability_and_hybrid_scoring(result, fit_data, auth_data, fit_data, text_truncated, jd_text)
            result = harden_json(result, file_rec.filename)
            
            candidate_id = result.get("_id") or str(uuid.uuid4())
            result["_id"] = candidate_id
            
            file_rec.overall_score = result.get("overall_score", 0)
            file_rec.shortlist_recommendation = result.get("shortlist_recommendation", "Maybe")
            file_rec.results_json = json.dumps(result)
            file_rec.candidate_id = candidate_id
            
        file_rec.status = "Completed"
        file_rec.processed_at = datetime.utcnow()
        db.commit()
    except Exception as e:
        logger.error(f"Failed to process parsed text for file_id {file_id}: {e}")
        file_rec = db.query(IngestedFile).filter(IngestedFile.id == file_id).first()
        if file_rec:
            file_rec.status = "Failed"
            file_rec.error_message = f"Reprocessing failed: {str(e)}"
            db.commit()
    finally:
        db.close()


@router.delete("/files/{id}")
def delete_file(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    file_rec = db.query(IngestedFile).filter(IngestedFile.id == id, IngestedFile.user_id == current_user.id).first()
    if not file_rec:
        raise HTTPException(status_code=404, detail="File not found")
        
    # Delete local copy if present
    if file_rec.file_path:
        try:
            full_path = os.path.join(os.path.dirname(UPLOAD_BASE_DIR), file_rec.file_path)
            if os.path.exists(full_path):
                os.remove(full_path)
        except Exception as e:
            logger.warning(f"Failed to delete local copy of file {file_rec.filename}: {e}")
            
    db.delete(file_rec)
    db.commit()
    return {"success": True, "message": "File deleted successfully"}
