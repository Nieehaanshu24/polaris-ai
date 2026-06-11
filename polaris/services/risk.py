import logging

logger = logging.getLogger("polaris.services.risk")

def compute_hiring_risk(profile: dict, fit_data: dict, verification_data: dict, template: dict) -> dict:
    """Computes deterministic hiring risk based on tenure stability, experience, skill alignment, and integrity flags."""
    logger.info("Computing candidate hiring risk factors")
    risk_score = 0
    risk_factors = []
    
    reasons = verification_data.get("verification_reasons", [])
    
    # 1. Job Hopping Indicator
    if "short_average_tenures" in reasons:
        risk_score += 25
        risk_factors.append({
            "factor": "Job Hopping",
            "severity": "Medium",
            "details": "Candidate has a history of short employment durations (average tenure < 1.5 years)."
        })
        
    # 2. Skill Inflation Check
    if "skill_inflation" in reasons or "skill_consistency_gap" in reasons:
        risk_score += 15
        risk_factors.append({
            "factor": "Skill Inflation",
            "severity": "Medium",
            "details": "High volume of claimed skills lacking supporting project or work experience context."
        })
        
    # 3. Weak Evidence Check
    if "unquantified_experience" in reasons or "unquantified_projects" in reasons:
        risk_score += 20
        risk_factors.append({
            "factor": "Weak Evidence",
            "severity": "Low",
            "details": "Work experience or project logs lack quantified results or outcome metrics."
        })
        
    # 4. Missing Required Years of Experience
    min_exp = template.get("min_exp", 0)
    years_experience = profile.get("years_experience", 0)
    if min_exp > 0 and years_experience < min_exp:
        deficit = min_exp - years_experience
        severity = "High" if deficit >= 3 else "Medium"
        risk_score += 30 if severity == "High" else 20
        risk_factors.append({
            "factor": "Missing Experience",
            "severity": severity,
            "details": f"Candidate has {years_experience} years of experience vs target requirement of {min_exp} years."
        })
        
    # 5. Domain / Seniority Mismatch
    factor_breakdown = fit_data.get("factor_breakdown", {})
    domain_relevance = factor_breakdown.get("domain_relevance", 100)
    seniority_match = factor_breakdown.get("seniority_match", 100)
    if domain_relevance < 60:
        risk_score += 20
        risk_factors.append({
            "factor": "Domain Mismatch",
            "severity": "Medium",
            "details": f"Low industry or domain relevance match ({domain_relevance}%)."
        })
    if seniority_match < 80:
        risk_score += 20
        risk_factors.append({
            "factor": "Seniority Mismatch",
            "severity": "Medium",
            "details": "Candidate lacks titles or seniority indicators requested for the role."
        })
        
    # 6. Critical Skill Gap
    missing_kws = fit_data.get("missing_keywords", [])
    target_kws = fit_data.get("matched_keywords", []) + missing_kws
    if target_kws:
        gap_ratio = len(missing_kws) / len(target_kws)
        if gap_ratio > 0.4:
            risk_score += 25
            risk_factors.append({
                "factor": "Critical Skill Gap",
                "severity": "High",
                "details": f"Missing {len(missing_kws)} core tech keywords requested in the JD ({round(gap_ratio * 100)}% gap)."
            })
            
    risk_score = min(100, risk_score)
    hiring_risk_level = "High Risk" if risk_score >= 60 else "Medium Risk" if risk_score >= 30 else "Low Risk"
    
    # Generate Reasoning Summary
    if not risk_factors:
        reasoning = "Candidate represents a low hiring risk with stable tenure, aligned skills, and appropriate experience level."
    else:
        reasons_list = [rf["details"] for rf in risk_factors]
        reasoning = f"Evaluated as {hiring_risk_level} (Risk Score: {risk_score}/100) due to: " + " ".join(reasons_list)
        
    return {
        "hiring_risk_score": risk_score,
        "hiring_risk_level": hiring_risk_level,
        "hiring_risk_factors": risk_factors,
        "hiring_risk_reasoning": reasoning
    }
