from fastapi import APIRouter, Form, HTTPException
from typing import Optional
from providers.service import AIService
import json
import asyncio
import logging

logger = logging.getLogger("polaris.routers.copilot")
router = APIRouter()

@router.post("/api/copilot")
async def copilot_endpoint(
    candidate_data: str = Form(...),
    question: str = Form(...),
    jd: Optional[str] = Form(None),
    batch_candidates: Optional[str] = Form(None),
    chat_history: Optional[str] = Form(None),
):
    """AI copilot chat — answers recruiter questions using context-grounded LLMs with local pre-computed fallbacks."""
    try:
        candidate = json.loads(candidate_data)
    except Exception as e:
        logger.error(f"Failed to parse candidate data in copilot: {e}")
        raise HTTPException(status_code=400, detail="Invalid candidate report JSON data.")

    q_clean = question.strip().lower()

    # ── Redesigned Zero-Latency Local Audits (Fast path for standard playbooks) ──
    if q_clean == "explain score":
        fit_score = candidate.get("score_explainability", {}).get("fit_score", 0)
        auth_score = candidate.get("authenticity_score", 100)
        overall = candidate.get("overall_score", 0)
        explain_reasoning = candidate.get("score_explainability", {}).get("overall_score", {}).get("reasoning", "")
        
        answer = "### 📊 Fit & Verification Score Explanation\n\n"
        answer += f"**Overall Suitability Score**: **{overall}/100**\n"
        answer += f"- **Heuristic Fit Match Score (80% Weight)**: {fit_score}/100\n"
        answer += f"- **Timeline & Authenticity Score (20% Weight)**: {auth_score}/100\n\n"
        if explain_reasoning:
            answer += f"**Calculation Basis:** {explain_reasoning}\n\n"
        else:
            answer += f"The overall score is computed deterministically from candidate skill alignment (80%) and integrity metrics (20%).\n\n"
        
        # Add breakdowns
        factor_breakdown = candidate.get("score_explainability", {}).get("factor_breakdown", {})
        if factor_breakdown:
            answer += "**Dimension Alignments:**\n"
            for dimension, score_val in factor_breakdown.items():
                dim_label = dimension.replace("_", " ").title()
                answer += f"- {dim_label}: {score_val}/100\n"
        return {"answer": answer}

    elif q_clean == "identify risks":
        risk_level = candidate.get("hiring_risk_level", "Low Risk")
        risk_score = candidate.get("hiring_risk_score", 0)
        risk_factors = candidate.get("hiring_risk_factors", [])
        verif_flags = candidate.get("verification_reasons", [])
        
        answer = "### ⚠️ Hiring Risk & Verification Audit\n\n"
        answer += f"**Hiring Risk Level**: **{risk_level}** (Risk Score: {risk_score}/100)\n"
        answer += f"**Verification Risk Level**: **{candidate.get('verification_risk_level', 'Low Risk')}**\n\n"
        
        if risk_factors:
            answer += "**Hiring Concerns Mapped:**\n"
            for rf in risk_factors:
                answer += f"- **[{rf.get('severity', 'Medium').upper()}] {rf.get('factor')}**: {rf.get('details')}\n"
        else:
            answer += "✅ No major hiring risk factors identified in core experience intervals.\n"
            
        if verif_flags:
            answer += "\n**Authenticity & Verification Flags Triggered:**\n"
            for flag in verif_flags:
                clean_flag = flag.replace("_", " ").title()
                answer += f"- **{clean_flag}**: Checked by the rule-based integrity check engine.\n"
        return {"answer": answer}

    elif q_clean == "show evidence":
        evidence_found = candidate.get("evidence_found", [])
        evidence_missing = candidate.get("evidence_missing", [])
        
        answer = "### 🔍 Ground-Truth Evidence Explorer\n\n"
        answer += "**Verified Positive Claims & Strengths:**\n"
        if evidence_found:
            for item in evidence_found[:6]:
                answer += f"- ✅ {item}\n"
        else:
            answer += "- No primary positive evidence claims logged.\n"
            
        answer += "\n**Missing Claims & Alignment Deficits:**\n"
        if evidence_missing:
            for item in evidence_missing[:6]:
                answer += f"- ❌ {item}\n"
        else:
            answer += "- No critical alignment deficits or template gaps identified.\n"
        return {"answer": answer}

    elif "compare" in q_clean or "rankings" in q_clean:
        if not batch_candidates:
            return {"answer": "No cohort data is available to compare. Please make sure you are screening multiple resumes as a batch."}
        try:
            cohort = json.loads(batch_candidates)
        except Exception as e:
            logger.error(f"Failed to parse cohort data: {e}")
            return {"answer": "Error parsing batch candidates comparison data."}
            
        if not cohort:
            return {"answer": "The batch comparison cohort is empty."}
            
        # Sort by score descending
        sorted_cohort = sorted(cohort, key=lambda x: x.get("score", 0), reverse=True)
        
        answer = "### 📊 Batch Cohort Comparison & Rankings\n\n"
        answer += f"Here is how **{candidate.get('candidate_name', 'Current Candidate')}** compares within the batch cohort:\n\n"
        answer += "| Rank | Candidate | Fit Score | Recommendation | Experience | Hiring Risk |\n"
        answer += "| :--- | :--- | :---: | :---: | :---: | :---: |\n"
        
        for idx, member in enumerate(sorted_cohort):
            rank = idx + 1
            name = member.get("name", "Unknown")
            is_current = (name.lower().strip() == candidate.get("candidate_name", "").lower().strip())
            
            name_display = f"**{name} (This Candidate)**" if is_current else name
            score = member.get("score", 0)
            rec = member.get("rec", "N/A")
            yoe = f"{member.get('yoe', 0)} YoE"
            risk = member.get("risk", "Low Risk")
            
            answer += f"| {rank} | {name_display} | **{score}** | {rec} | {yoe} | {risk} |\n"
            
        answer += "\n*Note: Rankings are calculated dynamically based on Heuristic Fit and Claim Verification metrics.*"
        return {"answer": answer}

    elif "interview" in q_clean or "blueprint" in q_clean or "plan" in q_clean:
        blueprint = candidate.get("interview_blueprint")
        if not blueprint or not isinstance(blueprint, dict):
            return {"answer": "No Interview Blueprint could be found or generated for this candidate. Please run a new screening session."}
            
        name = candidate.get("candidate_name", "the candidate")
        answer = f"### 📋 Structured Interview Blueprint: {name}\n\n"
        
        # 1. Career Review
        career = blueprint.get("career_review", "")
        if career:
            answer += f"#### 🔍 Career Trajectory Review\n{career}\n\n"
            
        # 2. Technical Validation
        techs = blueprint.get("technical_validation", [])
        if techs:
            answer += "#### 🛠️ Technical Validation Questions\n"
            for t in techs:
                answer += f"- **Area: {t.get('area')}**\n"
                answer += f"  - **Question**: *{t.get('question')}*\n"
                answer += f"  - **Strong Signal**: {t.get('expected_signal')}\n"
                answer += f"  - **Red Flag**: {t.get('red_flag')}\n\n"
                
        # 3. Project Deep Dive
        projs = blueprint.get("project_deep_dive", [])
        if projs:
            answer += "#### 🏗️ Project Architecture Deep Dives\n"
            for p in projs:
                answer += f"- **Project: {p.get('project')}**\n"
                answer += f"  - **Question**: *{p.get('question')}*\n"
                answer += f"  - **Strong Signal**: {p.get('expected_signal')}\n"
                answer += f"  - **Red Flag**: {p.get('red_flag')}\n\n"
                
        # 4. Behavioral Assessment
        behav = blueprint.get("behavioral_assessment", [])
        if behav:
            answer += "#### 👥 Behavioral & Collaboration Probes\n"
            for b in behav:
                answer += f"- **Topic: {b.get('topic')}**\n"
                answer += f"  - **Question**: *{b.get('question')}*\n"
                answer += f"  - **Strong Signal**: {b.get('expected_signal')}\n"
                answer += f"  - **Red Flag**: {b.get('red_flag')}\n\n"
                
        # 5. Verification Questions (Timeline / Claim mismatches)
        verif = blueprint.get("verification_questions", [])
        if verif:
            answer += "#### ⚠️ Claim Inconsistencies & Timeline Verification\n"
            for v in verif:
                answer += f"- **Claim/Overlap**: *\"{v.get('claim')}\"*\n"
                answer += f"  - **Verification Question**: *{v.get('question')}*\n"
                answer += f"  - **Strong Signal**: {v.get('expected_signal')}\n"
                answer += f"  - **Red Flag**: {v.get('red_flag')}\n"
                if v.get("guidance"):
                    answer += f"  - **Recruiter Guidance**: {v.get('guidance')}\n"
                answer += "\n"
                
        # 6. Expected Signals & Red Flags
        strong = blueprint.get("expected_strong_signals", [])
        weak = blueprint.get("expected_weak_signals", [])
        flags = blueprint.get("red_flags", [])
        
        if strong or weak or flags:
            answer += "#### 🎯 Target Signals & Absolute Red Flags\n"
            if strong:
                answer += "**Positive Indicators (Strong Signals):**\n"
                for s in strong:
                    answer += f"- ✅ {s}\n"
                answer += "\n"
            if weak:
                answer += "**Caution Indicators (Weak Signals):**\n"
                for w in weak:
                    answer += f"- ⚠️ {w}\n"
                answer += "\n"
            if flags:
                answer += "**Domain Red Flags:**\n"
                for f in flags:
                    answer += f"- 🚨 {f}\n"
                answer += "\n"
                
        return {"answer": answer}

    # ── Custom Recruiter Question or Complex Action: LLM assistant with full context ──
    system_prompt = f"""You are a senior recruiter copilot for Polaris, a premium Candidate Verification & Hiring Intelligence Platform.
You have access to the candidate's detailed screening report, the target job description (JD), and metadata about other candidates in the same batch.
Your role is to assist the recruiter in verifying candidate claims, assessing hiring risks, and preparing for interviews.

Guidelines:
1. Always base your answers on verified evidence and the data provided in the screening report.
2. Be objective, concise, and professional. Use clean Markdown styling.
3. Highlight risk indicators, skill gaps, or inconsistencies clearly.
4. If comparing candidates, draw clear contrasts on experience, alignment, and verification risk.
5. Do not make up information. If something is missing from the report, state that it was not extracted.

<JOB_DESCRIPTION>
{jd or "No job description context provided."}
</JOB_DESCRIPTION>

<CANDIDATE_REPORT>
{candidate_data}
</CANDIDATE_REPORT>

<BATCH_COHORT_SUMMARY>
{batch_candidates or "No cohort data provided."}
</BATCH_COHORT_SUMMARY>
"""

    full_prompt = ""
    if chat_history:
        try:
            history_list = json.loads(chat_history)
            for msg in history_list:
                role = "User" if msg.get("role") == "user" else "Assistant"
                full_prompt += f"{role}: {msg.get('content')}\n"
        except Exception as e:
            logger.warning(f"Failed to parse chat history: {e}")
            
    full_prompt += f"User: {question}\nAssistant:"

    try:
        service = AIService()
        answer = await asyncio.to_thread(service.generate_text, full_prompt, system_prompt)
        return {"answer": answer}
    except RuntimeError as e:
        logger.error(f"Copilot LLM error: {e}")
        # Local fallback message
        fallback = "All AI providers are currently offline. Here is the local candidate summary:\n\n"
        fallback += f"Name: {candidate.get('candidate_name', 'Candidate')}\n"
        fallback += f"Overall Score: {candidate.get('overall_score', 0)}/100\n"
        fallback += f"Recommendation: {candidate.get('shortlist_recommendation', 'N/A')}\n"
        fallback += f"Decision Rationale: {candidate.get('decision_reason', candidate.get('overall_reasoning', 'N/A'))}"
        return {"answer": fallback}
    except Exception as e:
        logger.error(f"Copilot error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Copilot failed: {e}")
