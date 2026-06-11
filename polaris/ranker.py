RANKING_WEIGHTS = {
    "overall_score":      0.30,
    "fit_score":          0.25,
    "authenticity_score": 0.20,
    "skill_depth":        0.15,   # avg of top-3 dimension scores
    "experience_match":   0.10,
}

def rank_candidates(candidates: list[dict]) -> list[dict]:
    for c in candidates:
        # safely handle missing keys
        overall = c.get("overall_score", 0)
        fit = c.get("score_explainability", {}).get("fit_score", 0)
        auth = c.get("authenticity_score", 100)
        
        # calculate skill depth from LLM skills match
        skills = c.get("skills_match", {})
        skill_vals = sorted([v for v in skills.values() if isinstance(v, (int, float))], reverse=True)
        skill_depth = sum(skill_vals[:3]) / 3 * 10 if len(skill_vals) >= 3 else (sum(skill_vals) / max(len(skill_vals), 1) * 10)
        
        exp_match = c.get("score_explainability", {}).get("factor_breakdown", {}).get("experience_match", 50)
        
        scores = {
            "overall_score": overall,
            "fit_score": fit,
            "authenticity_score": auth,
            "skill_depth": skill_depth,
            "experience_match": exp_match
        }
        
        c["rank_score"] = round(sum(scores[k] * w for k, w in RANKING_WEIGHTS.items()), 1)
        
        if c["rank_score"] >= 80:
            reason = "Top Tier: Exceptional alignment across skills, experience, and authenticity."
        elif c["rank_score"] >= 65:
            reason = "Strong Fit: Good overall match but may lack depth in a specific area."
        else:
            reason = "Moderate/Low Fit: Gaps identified in experience or authenticity."
            
        c["rank_reasoning"] = reason
        
    return sorted(candidates, key=lambda x: x.get("rank_score", 0), reverse=True)
