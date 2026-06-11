import re


PROMPT_VERSION = "screening-v2-evidence-grounded"
SCORING_VERSION = "hybrid-v2"


def clamp_int(value, default=0):
    try:
        return max(0, min(100, int(round(float(value)))))
    except (ValueError, TypeError):
        return default


def summarize_evidence(resume_text: str, jd: str, local_data: dict, auth_data: dict, fit_data: dict) -> dict:
    words = resume_text.split()
    word_count = len(words)
    metric_count = len(re.findall(r"\b\d+(?:\.\d+)?%|\$\s?\d+|\b\d+x\b|\b\d+\+\b", resume_text, flags=re.I))
    matches = local_data.get("matches") or local_data.get("matched_keywords", [])
    missing = local_data.get("missing") or local_data.get("missing_keywords", [])
    target_total = len(matches) + len(missing)
    keyword_coverage = round((len(matches) / target_total) * 100) if target_total else 0

    if word_count < 200:
        extraction_quality = "thin"
    elif word_count > 2500:
        extraction_quality = "long"
    else:
        extraction_quality = "usable"

    return {
        "resume_word_count": word_count,
        "metric_count": metric_count,
        "keyword_coverage": keyword_coverage,
        "matched_keywords": matches,
        "missing_keywords": missing,
        "estimated_years": local_data.get("estimated_years", 0),
        "fit_score": fit_data.get("fit_score", 0),
        "rule_based_authenticity": auth_data.get("rule_based_authenticity", 100),
        "authenticity_flags": auth_data.get("rule_flags", []),
        "extraction_quality": extraction_quality,
    }


def derive_decision_confidence(data: dict, evidence: dict) -> tuple[int, str]:
    word_count = evidence.get("resume_word_count", 0)
    metric_count = evidence.get("metric_count", 0)
    keyword_coverage = evidence.get("keyword_coverage", 0)
    tech_items = len(data.get("technical_analysis") or [])
    probes = len(data.get("deep_probes") or [])
    decision_factors = len(data.get("decision_factors") or [])

    confidence = 35
    confidence += min(20, word_count // 60)
    confidence += min(12, metric_count * 3)
    confidence += min(18, keyword_coverage // 5)
    confidence += min(10, tech_items * 2)
    confidence += min(5, probes)
    confidence += min(5, decision_factors)

    if evidence.get("extraction_quality") == "thin":
        confidence = min(confidence, 60)
    if evidence.get("authenticity_flags"):
        confidence -= min(10, len(evidence["authenticity_flags"]) * 3)

    confidence = clamp_int(confidence, 50)

    basis = (
        f"{evidence.get('resume_word_count', 0)} resume words, "
        f"{evidence.get('metric_count', 0)} quantified claims, "
        f"{evidence.get('keyword_coverage', 0)}% JD keyword coverage, "
        f"{tech_items} technical evidence items, and "
        f"{probes} verification probes."
    )
    return confidence, basis


def as_list(value):
    if value is None or value == "":
        return []
    if isinstance(value, list):
        return value
    return [str(value)]


def normalize_recommendation(value):
    rec = str(value or "").strip().lower()
    if "strong" in rec:
        return "Strong Hire"
    if "hire" in rec or "yes" in rec:
        return "Hire"
    if "maybe" in rec:
        return "Maybe"
    return "Reject"

def apply_explainability_and_hybrid_scoring(data, local_data, auth_data, fit_data, resume_text="", jd=""):
    fit_score = fit_data.get("fit_score", 0)
    auth_score = auth_data.get("rule_based_authenticity", 100)
    
    # Deterministic Overall Score (80% fit_score + 20% auth_score)
    final_overall = round(
        (fit_score * 0.80) +
        (auth_score * 0.20)
    )
    
    evidence = summarize_evidence(resume_text, jd, local_data, auth_data, fit_data)
    confidence, confidence_basis = derive_decision_confidence(data, evidence)

    data["overall_score"] = final_overall
    data["authenticity_score"] = auth_score
    data["decision_confidence"] = confidence
    data["confidence_basis"] = confidence_basis
    data["evidence_summary"] = evidence
    data["bs_detector_flags"] = list(dict.fromkeys((data.get("bs_detector_flags") or []) + auth_data.get("rule_flags", [])))
    
    data["score_explainability"] = {
        "overall_score": {
            "value": final_overall,
            "reasoning": f"Calculated from Fit Score ({fit_score}) weighted at 80% and Authenticity Score ({auth_score}) weighted at 20%.",
            "confidence": fit_data.get("hiring_confidence", "Medium"),
            "contributing_factors": {
                "fit_score_contribution": round(fit_score * 0.80, 1),
                "authenticity_contribution": round(auth_score * 0.20, 1),
                "llm_score_contribution": 0.0
            }
        },
        "fit_score": fit_score,
        "factor_breakdown": fit_data.get("factor_breakdown", {}),
        "scoring_version": SCORING_VERSION,
    }
    return data


def harden_json(data, filename):
    defaults = {
        "filename": filename,
        "candidate_name": re.sub(r"\.(pdf|docx|txt)$", "", filename, flags=re.I),
        "email": "N/A", "phone": "N/A", "location": "N/A",
        "years_experience": 0, "current_role": "Candidate", "education": "N/A",
        "overall_score": 0,
        "shortlist_recommendation": "No",
        "overall_reasoning": "",
        "decision_confidence": 0,
        "decision_reason": "",
        "decision_factors": [],
        "audit_notes": "",
        "confidence_basis": "",
        "evidence_summary": {},
        "evidence_quotes": [],
        "missing_must_haves": [],
        "score_rationale": "",
        "key_strengths": [], "gaps": [],
        "skills_match": {
            "ml_data_science": 0, "genai_llm": 0, "mlops": 0,
            "cloud_platforms": 0, "consulting_stakeholder": 0, "data_engineering": 0,
            "culture_fit": 0, "leadership_potential": 0
        },
        "matched_keywords": [], "missing_keywords": [], "red_flags": [],
        "outreach_email_draft": "",
        "authenticity_score": 100,
        "bs_detector_flags": [],
        "technical_analysis": [],
        "behavioral_analysis": [],
        "deep_probes": [],
        
        # Risk & Verification defaults
        "hiring_risk_score": 0,
        "hiring_risk_level": "Low Risk",
        "hiring_risk_factors": [],
        "hiring_risk_reasoning": "",
        "verification_score": 100,
        "verification_confidence": "High",
        "verification_risk_level": "Low Risk",
        "verification_reasons": [],
        "evidence_found": [],
        "evidence_missing": [],
        "claims_requiring_validation": [],
        "recruiter_guidance": [],
        "inflation_level": "Low Inflation",
        "inflation_evidence": [],
        "inflation_reasoning": "",
        "interview_blueprint": {
            "career_review": "",
            "technical_validation": [],
            "project_deep_dive": [],
            "behavioral_assessment": [],
            "verification_questions": [],
            "follow_up_questions": [],
            "expected_strong_signals": [],
            "expected_weak_signals": [],
            "red_flags": []
        }
    }
    for key, default_val in defaults.items():
        if key not in data or data[key] is None or data[key] == "":
            data[key] = default_val
        elif isinstance(default_val, dict) and isinstance(data.get(key), dict):
            for sub_key, sub_val in default_val.items():
                if sub_key not in data[key]:
                    data[key][sub_key] = sub_val
    for key in [
        "key_strengths", "gaps", "matched_keywords", "missing_keywords",
        "red_flags", "bs_detector_flags", "technical_analysis",
        "behavioral_analysis", "deep_probes", "decision_factors",
        "evidence_quotes", "missing_must_haves", "hiring_risk_factors",
        "verification_reasons", "evidence_found", "evidence_missing",
        "claims_requiring_validation", "recruiter_guidance", "inflation_evidence"
    ]:
        data[key] = as_list(data.get(key))

    data["shortlist_recommendation"] = normalize_recommendation(data.get("shortlist_recommendation"))
    try:
        data["years_experience"] = int(float(data.get("years_experience", 0)))
    except (ValueError, TypeError):
        data["years_experience"] = 0
    data["overall_score"] = clamp_int(data.get("overall_score", 0))
    data["decision_confidence"] = clamp_int(data.get("decision_confidence", 0))
    
    # Process and harden Deep Probes items keys for UI compatibility
    if isinstance(data.get("deep_probes"), list):
        for probe in data["deep_probes"]:
            if isinstance(probe, dict):
                # Map old keys to new keys if they exist in cache
                if "expected_good_answer" in probe and "strong_answer_indicators" not in probe:
                    probe["strong_answer_indicators"] = probe.pop("expected_good_answer")
                if "warning_signs" in probe and "weak_answer_indicators" not in probe:
                    probe["weak_answer_indicators"] = probe.pop("warning_signs")
                
                # Apply defaults
                probe.setdefault("claim", "")
                probe.setdefault("verification_question", "")
                probe.setdefault("strong_answer_indicators", "")
                probe.setdefault("weak_answer_indicators", "")
                probe.setdefault("red_flags", "")
                probe.setdefault("follow_up_questions", "")

    # Always clear any AI-hallucinated error field — only the backend should set this
    data["error"] = False
    return data
