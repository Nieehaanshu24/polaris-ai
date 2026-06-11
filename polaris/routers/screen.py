from fastapi import APIRouter, File, UploadFile, Form, HTTPException, BackgroundTasks
from typing import Optional, List
import json
import hashlib
from datetime import datetime
import asyncio
import aiosqlite
import logging

from role_templates import get_template
from services.batch import batch_manager
from authenticity import compute_authenticity_score
from services.extraction import extract_text
from services.scoring import (
    PROMPT_VERSION,
    SCORING_VERSION,
    apply_explainability_and_hybrid_scoring,
    harden_json,
    summarize_evidence,
)
from services.parser import parse_candidate_profile
from services.matching import score_candidate_fit
from services.interview import generate_interview_probes, generate_interview_blueprint
from services.risk import compute_hiring_risk
from core.config import config
import os

logger = logging.getLogger("polaris.routers.screen")

router = APIRouter()
_screen_semaphore = asyncio.Semaphore(10)
DB_PATH = os.environ.get('DB_PATH', 'cache.db')
import re

def find_real_skill_evidence(profile, skill_name, resume_text):
    skill_lower = skill_name.lower()
    
    # 1. Search in experience descriptions
    for exp in profile.get("experience", []):
        desc = exp.get("description", "")
        if desc and skill_lower in desc.lower():
            sentences = re.split(r'[.!?\n]', desc)
            for s in sentences:
                if skill_lower in s.lower() and len(s.strip()) > 5:
                    return f"From role '{exp.get('role')}' at {exp.get('company')}: \"...{s.strip()}...\""
            return f"Used during role as '{exp.get('role')}' at {exp.get('company')}."
            
    # 2. Search in projects
    for proj in profile.get("projects", []):
        desc = proj.get("description", "")
        if desc and skill_lower in desc.lower():
            return f"Applied in project '{proj.get('title')}': \"...{desc[:120].strip()}...\""
            
    # 3. Search in raw text sentences
    if resume_text:
        sentences = re.split(r'[.!?\n]', resume_text)
        for s in sentences:
            if skill_lower in s.lower() and len(s.strip()) > 10:
                return f"Evidence found in resume details: \"...{s.strip()}...\""
            
    return f"Mentioned in candidate skills list."

def generate_overall_reasoning(profile, fit_data, auth_data):
    name = profile.get("candidate_name") or "The candidate"
    role = profile.get("current_role") or "Candidate"
    rec = fit_data.get("shortlist_recommendation", "Maybe")
    score = fit_data.get("fit_score", 0)
    yoe = profile.get("years_experience", 0)
    
    reasoning = (
        f"{name} is evaluated as a {rec} for this position with an overall fit score of {score}/100. "
        f"They have approximately {yoe} years of professional experience, with their most recent role listed as '{role}'. "
    )
    if fit_data.get("key_strengths"):
        reasoning += f"Key strength areas include alignment on: {', '.join(fit_data['key_strengths'][:4]).lower()}. "
    if fit_data.get("gaps"):
        reasoning += f"Observed gaps or areas for verification include: {', '.join(fit_data['gaps'][:4]).lower()}. "
    if auth_data.get("rule_flags"):
        reasoning += f"Rule-based integrity check flagged the following signals: {', '.join(auth_data['rule_flags'])}."
    else:
        reasoning += "No major integrity flags or timeline anomalies were detected."
    return reasoning

def generate_decision_reason(profile, fit_data):
    rec = fit_data.get("shortlist_recommendation", "Maybe")
    score = fit_data.get("fit_score", 0)
    strengths = ", ".join(fit_data.get("key_strengths", [])[:2])
    if strengths:
        return f"{rec} recommendation based on deterministic fit score of {score}/100, driven by strengths in {strengths.lower()}."
    return f"{rec} recommendation based on deterministic fit score of {score}/100."

def generate_outreach_email(profile, template_id):
    name = profile.get("candidate_name") or "Candidate"
    skills = profile.get("skills", [])
    top_skills = ", ".join(skills[:3]) if skills else "your background"
    
    return (
        f"Subject: Opportunity with Polaris - Candidate Outreach\n\n"
        f"Hi {name},\n\n"
        f"I came across your profile and was impressed by your experience with {top_skills}. "
        f"We are currently looking for a talented professional for our team and think your background "
        f"could be a great fit.\n\n"
        f"Let me know if you have 15 minutes to connect this week.\n\n"
        f"Best regards,\n"
        f"Polaris Recruiting Team"
    )

@router.post("/api/extract")
async def extract_endpoint(file: UploadFile = File(...)):
    """Parse text from uploaded file directly (for job descriptions etc)."""
    logger.info(f"Extracting text from: {file.filename}")
    try:
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        if file_size > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="FILE_TOO_LARGE: File exceeds the 10MB size limit.")
            
        raw_content = await file.read()
        text = await extract_text(file.filename, raw_content)

        if text.startswith("ERROR:"):
            logger.error(f"Text extraction failed: {text[:60]}")
            raise HTTPException(status_code=400, detail=text)

        return {"text": text}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Internal Error in extract_endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {e}")

@router.post("/api/screen")
async def screen_endpoint(
    file: UploadFile = File(...),
    template_id: str = Form("general"),
    jd: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None)
):
    logger.info(f"Screening: {file.filename} | Template: {template_id}")

    async with _screen_semaphore:
        try:
            # Validate file size incrementally to prevent OOM
            file.file.seek(0, 2)
            file_size = file.file.tell()
            file.file.seek(0)
            if file_size > 10 * 1024 * 1024:
                logger.warning(f"File rejected: {file.filename} exceeds 10MB limit")
                raise HTTPException(status_code=400, detail="FILE_TOO_LARGE: Resume exceeds the 10MB size limit.")
                
            raw_content = await file.read()
            text = await extract_text(file.filename, raw_content)

            if text.startswith("ERROR:"):
                logger.error(f"Text extraction failed: {text[:60]}")
                raise HTTPException(status_code=400, detail=text)

            final_jd = jd if jd else ""
            if jd_file and jd_file.filename:
                jd_file.file.seek(0, 2)
                jd_size = jd_file.file.tell()
                jd_file.file.seek(0)
                if jd_size > 5 * 1024 * 1024:
                    raise HTTPException(status_code=400, detail="FILE_TOO_LARGE: JD exceeds the 5MB size limit.")
                jd_raw = await jd_file.read()
                extracted_jd = await extract_text(jd_file.filename, jd_raw)
                if extracted_jd.startswith("ERROR:"):
                    raise HTTPException(status_code=400, detail=f"JD extraction failed: {extracted_jd}")
                final_jd = extracted_jd

            if not final_jd.strip():
                raise HTTPException(status_code=400, detail="No Job Description provided.")

            # Truncate text and JD to reduce token usage by 40-60%
            text = text[:7000] if len(text) > 7000 else text
            final_jd = final_jd[:4000] if len(final_jd) > 4000 else final_jd

            # Cache key
            cache_basis = "|".join([PROMPT_VERSION, SCORING_VERSION, template_id, final_jd.strip(), text.strip()])
            cache_hash = hashlib.sha256(cache_basis.encode('utf-8')).hexdigest()
            async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
                await db.execute('PRAGMA journal_mode=WAL;')
                async with db.execute('SELECT response FROM ai_cache WHERE hash = ?', (cache_hash,)) as cursor:
                    row = await cursor.fetchone()
            if row:
                logger.info("  [Cache] HIT - Returning cached result.")
                result = json.loads(row[0])
                result['filename'] = file.filename
                result['screened_at'] = datetime.now().strftime("%d %b %Y, %H:%M")
                return result

            def sync_processing():
                # 1. Structured Candidate Profile parser
                p = parse_candidate_profile(text)
                # 2. Score Fit
                t = get_template(template_id)
                f_data = score_candidate_fit(p, final_jd, t, text)
                
                if not f_data.get("ai_evaluated"):
                    a_data = compute_authenticity_score(p, text)
                    r_data = compute_hiring_risk(p, f_data, a_data, t)
                    pr = generate_interview_probes(p, text, final_jd)
                    # Technical analysis
                    tech = []
                    for skill in f_data.get("matched_keywords", [])[:5]:
                        tech.append({
                            "skill": skill.title(),
                            "evidence": find_real_skill_evidence(p, skill, text),
                            "confidence": "High", "importance": "Critical", "missing_skills": []
                        })
                    for skill in f_data.get("missing_keywords", [])[:5]:
                        tech.append({
                            "skill": skill.title(),
                            "evidence": f"No direct evidence of {skill.title()} found in the candidate profile.",
                            "confidence": "Medium", "importance": "Nice-to-have", "missing_skills": [skill.title()]
                        })

                    # Behavioral analysis
                    behav = []
                    achievements = p.get("achievements", [])
                    if achievements:
                        behav.append({
                            "category": "Ownership & Results",
                            "evidence": f"Candidate listed key achievements: {'; '.join(achievements[:2])}",
                            "signal_strength": "Strong"
                        })
                    else:
                        behav.append({
                            "category": "Ownership & Results",
                            "evidence": "No explicit achievements section listed in the candidate profile.",
                            "signal_strength": "Weak"
                        })

                    projects = p.get("projects", [])
                    if projects:
                        proj_titles = [pr.get("title", "Project") for pr in projects]
                        behav.append({
                            "category": "Initiative & Project Delivery",
                            "evidence": f"Delivered key projects including: {', '.join(proj_titles[:2])}",
                            "signal_strength": "Strong"
                        })
                    else:
                        behav.append({
                            "category": "Initiative & Project Delivery",
                            "evidence": "Candidate did not list structured projects separately; initiatives are integrated into experience history.",
                            "signal_strength": "Medium" if p.get("experience") else "Weak"
                        })

                    # Decision factors
                    df = []
                    for kw in f_data.get("matched_keywords", [])[:5]:
                        df.append({"factor": kw.upper(), "present": True})
                    for kw in f_data.get("missing_keywords", [])[:5]:
                        df.append({"factor": kw.upper(), "present": False})

                    # Outreach Email
                    oe = generate_outreach_email(p, template_id)
                    
                    # Generate Reasoning and Decision reason
                    ores = generate_overall_reasoning(p, f_data, a_data)
                    dres = generate_decision_reason(p, f_data)
                    
                    f_data["auth_data"] = a_data
                    f_data["risk_data"] = r_data
                    f_data["deep_probes"] = pr
                    f_data["technical_analysis"] = tech
                    f_data["behavioral_analysis"] = behav
                    f_data["decision_factors"] = df
                    f_data["outreach_email_draft"] = oe
                    f_data["overall_reasoning"] = ores
                    f_data["decision_reason"] = dres

                return p, f_data, t

            profile, fit_data, template = await asyncio.to_thread(sync_processing)

            auth_data = fit_data.get("auth_data", {})
            risk_data = fit_data.get("risk_data", {})
            probes = fit_data.get("deep_probes", [])
            technical_analysis = fit_data.get("technical_analysis", [])
            behavioral_analysis = fit_data.get("behavioral_analysis", [])
            decision_factors = fit_data.get("decision_factors", [])
            outreach_email = fit_data.get("outreach_email_draft", "")
            overall_reasoning = fit_data.get("overall_reasoning", "")
            decision_reason = fit_data.get("decision_reason", "")

            # 5. Format Education String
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

            # 11. Audit notes and evidence quotes
            audit_notes = "Verification checks run on parsed candidate profile. Fallback active: " + str(profile.get("fallback_active", False))
            evidence_quotes = []
            for exp in profile.get("experience", [])[:2]:
                desc = exp.get("description", "")
                if desc:
                    evidence_quotes.append(desc[:150] + "...")

            # Assemble raw response payload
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
                "audit_notes": audit_notes,
                "evidence_quotes": evidence_quotes,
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
                
                # New Verification & Risk Engine fields
                "hiring_risk_score": risk_data.get("hiring_risk_score", 0),
                "hiring_risk_level": risk_data.get("hiring_risk_level", "Low Risk"),
                "hiring_risk_factors": risk_data.get("hiring_risk_factors", []),
                "hiring_risk_reasoning": risk_data.get("hiring_risk_reasoning", ""),
                "verification_score": auth_data.get("verification_score", 100),
                "verification_confidence": auth_data.get("verification_confidence", "High"),
                "verification_risk_level": auth_data.get("verification_risk_level", "Low Risk"),
                "verification_reasons": auth_data.get("verification_reasons", []),
                "evidence_found": auth_data.get("evidence_found", []),
                "evidence_missing": auth_data.get("evidence_missing", []),
                "claims_requiring_validation": auth_data.get("claims_requiring_validation", []),
                "recruiter_guidance": auth_data.get("recruiter_guidance", []),
                "inflation_level": auth_data.get("inflation_level", "Low Inflation"),
                "inflation_evidence": auth_data.get("inflation_evidence", []),
                "inflation_reasoning": auth_data.get("inflation_reasoning", ""),
                "interview_blueprint": generate_interview_blueprint(profile, text, final_jd, template)
            }

            # Normalize, calculate deterministic overall_score and apply explainability
            result = apply_explainability_and_hybrid_scoring(result, fit_data, auth_data, fit_data, text, final_jd)
            result = harden_json(result, file.filename)

            # Store in cache
            if not result.get('error'):
                async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
                    await db.execute('PRAGMA journal_mode=WAL;')
                    await db.execute('INSERT OR REPLACE INTO ai_cache (hash, response) VALUES (?, ?)', (cache_hash, json.dumps(result)))
                    await db.commit()

            return result

        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Internal Error in screen_endpoint: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Screening failed: {e}")


async def process_batch_resumes(
    batch_id: str, 
    files_data: List[tuple[str, bytes]], 
    template_id: str, 
    final_jd: str
):
    batch = batch_manager.get_batch(batch_id)
    if not batch:
        return

    # Create a semaphore for concurrency control (up to 10 concurrent screens)
    semaphore = asyncio.Semaphore(10)

    async def screen_single_file(filename: str, file_bytes: bytes):
        async with semaphore:
            batch.update_resume(filename, "processing")
            
            # Implementation of retry logic (up to 1 retry)
            max_retries = 2 # 1 initial try + 1 retry
            for attempt in range(max_retries):
                try:
                    # Extract text
                    text = await extract_text(filename, file_bytes)
                    if text.startswith("ERROR:"):
                        raise ValueError(text)

                    # Truncate text and JD
                    text = text[:7000] if len(text) > 7000 else text
                    
                    # Cache check
                    cache_basis = "|".join([PROMPT_VERSION, SCORING_VERSION, template_id, final_jd.strip(), text.strip()])
                    cache_hash = hashlib.sha256(cache_basis.encode('utf-8')).hexdigest()
                    
                    async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
                        await db.execute('PRAGMA journal_mode=WAL;')
                        async with db.execute('SELECT response FROM ai_cache WHERE hash = ?', (cache_hash,)) as cursor:
                            row = await cursor.fetchone()
                    if row:
                        result = json.loads(row[0])
                        result['filename'] = filename
                        result['screened_at'] = datetime.now().strftime("%d %b %Y, %H:%M")
                        batch.update_resume(filename, "completed", result=result)
                        return

                    def batch_sync_processing():
                        p = parse_candidate_profile(text)
                        t = get_template(template_id)
                        f_data = score_candidate_fit(p, final_jd, t, text)

                        if not f_data.get("ai_evaluated"):
                            a_data = compute_authenticity_score(p, text)
                            r_data = compute_hiring_risk(p, f_data, a_data, t)
                            pr = generate_interview_probes(p, text, final_jd)

                            tech = []
                            for skill in f_data.get("matched_keywords", [])[:5]:
                                tech.append({
                                    "skill": skill.title(),
                                    "evidence": find_real_skill_evidence(p, skill, text),
                                    "confidence": "High", "importance": "Critical", "missing_skills": []
                                })
                            for skill in f_data.get("missing_keywords", [])[:5]:
                                tech.append({
                                    "skill": skill.title(),
                                    "evidence": f"No direct evidence of {skill.title()} found in the candidate profile.",
                                    "confidence": "Medium", "importance": "Nice-to-have", "missing_skills": [skill.title()]
                                })

                            behav = []
                            achievements = p.get("achievements", [])
                            if achievements:
                                behav.append({
                                    "category": "Ownership & Results",
                                    "evidence": f"Candidate listed key achievements: {'; '.join(achievements[:2])}",
                                    "signal_strength": "Strong"
                                })
                            else:
                                behav.append({
                                    "category": "Ownership & Results",
                                    "evidence": "No explicit achievements section listed in the candidate profile.",
                                    "signal_strength": "Weak"
                                })

                            projects = p.get("projects", [])
                            if projects:
                                proj_titles = [pr.get("title", "Project") for pr in projects]
                                behav.append({
                                    "category": "Initiative & Project Delivery",
                                    "evidence": f"Delivered key projects including: {', '.join(proj_titles[:2])}",
                                    "signal_strength": "Strong"
                                })
                            else:
                                behav.append({
                                    "category": "Initiative & Project Delivery",
                                    "evidence": "Candidate did not list structured projects separately; initiatives are integrated into experience history.",
                                    "signal_strength": "Medium" if p.get("experience") else "Weak"
                                })

                            df = []
                            for kw in f_data.get("matched_keywords", [])[:5]:
                                df.append({"factor": kw.upper(), "present": True})
                            for kw in f_data.get("missing_keywords", [])[:5]:
                                df.append({"factor": kw.upper(), "present": False})

                            oe = generate_outreach_email(p, template_id)
                            ores = generate_overall_reasoning(p, f_data, a_data)
                            dres = generate_decision_reason(p, f_data)
                            
                            f_data["auth_data"] = a_data
                            f_data["risk_data"] = r_data
                            f_data["deep_probes"] = pr
                            f_data["technical_analysis"] = tech
                            f_data["behavioral_analysis"] = behav
                            f_data["decision_factors"] = df
                            f_data["outreach_email_draft"] = oe
                            f_data["overall_reasoning"] = ores
                            f_data["decision_reason"] = dres

                        return p, f_data, t

                    profile, fit_data, template = await asyncio.to_thread(batch_sync_processing)

                    auth_data = fit_data.get("auth_data", {})
                    risk_data = fit_data.get("risk_data", {})
                    probes = fit_data.get("deep_probes", [])
                    technical_analysis = fit_data.get("technical_analysis", [])
                    behavioral_analysis = fit_data.get("behavioral_analysis", [])
                    decision_factors = fit_data.get("decision_factors", [])
                    outreach_email = fit_data.get("outreach_email_draft", "")
                    overall_reasoning = fit_data.get("overall_reasoning", "")
                    decision_reason = fit_data.get("decision_reason", "")

                    # Education formatting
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

                    audit_notes = "Verification checks run on parsed candidate profile. Fallback active: " + str(profile.get("fallback_active", False))
                    evidence_quotes = []
                    for exp in profile.get("experience", [])[:2]:
                        desc = exp.get("description", "")
                        if desc:
                            evidence_quotes.append(desc[:150] + "...")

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
                        "audit_notes": audit_notes,
                        "evidence_quotes": evidence_quotes,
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
                        "verification_confidence": auth_data.get("verification_confidence", "High"),
                        "verification_risk_level": auth_data.get("verification_risk_level", "Low Risk"),
                        "verification_reasons": auth_data.get("verification_reasons", []),
                        "evidence_found": auth_data.get("evidence_found", []),
                        "evidence_missing": auth_data.get("evidence_missing", []),
                        "claims_requiring_validation": auth_data.get("claims_requiring_validation", []),
                        "recruiter_guidance": auth_data.get("recruiter_guidance", []),
                        "inflation_level": auth_data.get("inflation_level", "Low Inflation"),
                        "inflation_evidence": auth_data.get("inflation_evidence", []),
                        "inflation_reasoning": auth_data.get("inflation_reasoning", ""),
                        "interview_blueprint": generate_interview_blueprint(profile, text, final_jd, template)
                    }

                    result = apply_explainability_and_hybrid_scoring(result, fit_data, auth_data, fit_data, text, final_jd)
                    result = harden_json(result, filename)

                    # Store in cache
                    if not result.get('error'):
                        async with aiosqlite.connect(DB_PATH, timeout=30.0) as db:
                            await db.execute('PRAGMA journal_mode=WAL;')
                            await db.execute('INSERT OR REPLACE INTO ai_cache (hash, response) VALUES (?, ?)', (cache_hash, json.dumps(result)))
                            await db.commit()

                    batch.update_resume(filename, "completed", result=result)
                    return # success, exit retry loop
                    
                except Exception as e:
                    logger.error(f"Error screening {filename} on attempt {attempt+1}: {e}", exc_info=True)
                    if attempt == max_retries - 1:
                        # Final attempt failed
                        batch.update_resume(filename, "failed", error=str(e))
                    else:
                        # Update retry count and try again
                        if filename in batch.resumes:
                            batch.resumes[filename]["retry_count"] += 1

    tasks = [screen_single_file(name, b) for name, b in files_data]
    await asyncio.gather(*tasks)


@router.post("/api/screen/batch")
async def batch_screen_endpoint(
    background_tasks: BackgroundTasks,
    files: List[UploadFile] = File(...),
    template_id: str = Form("general"),
    jd: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None)
):
    logger.info(f"Batch screening {len(files)} resumes | Template: {template_id}")
    
    # Check total files
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")

    # 1. Resolve JD
    final_jd = jd if jd else ""
    if jd_file and jd_file.filename:
        jd_file.file.seek(0, 2)
        jd_size = jd_file.file.tell()
        jd_file.file.seek(0)
        if jd_size > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="FILE_TOO_LARGE: JD exceeds the 5MB size limit.")
        jd_raw = await jd_file.read()
        extracted_jd = await extract_text(jd_file.filename, jd_raw)
        if extracted_jd.startswith("ERROR:"):
            raise HTTPException(status_code=400, detail=f"JD extraction failed: {extracted_jd}")
        final_jd = extracted_jd

    if not final_jd.strip():
        raise HTTPException(status_code=400, detail="No Job Description provided.")

    final_jd = final_jd[:4000] if len(final_jd) > 4000 else final_jd

    # 2. Read all files into memory before request closes
    files_data = []
    for file in files:
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        if file_size > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"FILE_TOO_LARGE: Resume {file.filename} exceeds the 10MB size limit.")
        
        content = await file.read()
        files_data.append((file.filename, content))

    # 3. Create batch
    batch_id = batch_manager.create_batch(len(files))
    batch = batch_manager.get_batch(batch_id)
    for name, _ in files_data:
        batch.add_resume(name)

    # 4. Start background processing task
    background_tasks.add_task(process_batch_resumes, batch_id, files_data, template_id, final_jd)

    return {"batch_id": batch_id, "total": len(files), "status": "processing"}


@router.get("/api/screen/batch/{batch_id}/status")
async def get_batch_status(batch_id: str):
    batch = batch_manager.get_batch(batch_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Batch not found")
    return batch.to_dict()

