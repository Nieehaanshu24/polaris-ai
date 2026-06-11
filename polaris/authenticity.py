import re
from datetime import datetime

def buzzword_ratio(text_lower):
    buzzwords = ['synergized', 'leveraged', 'spearheaded', 'orchestrated', 'visionary', 'thought leader', 'disruptive', 'paradigm shift', 'passionate', 'results-driven', 'proven track record']
    words = text_lower.split()
    if not words: return 0
    count = sum(1 for w in words if any(b in w for b in buzzwords))
    return count / len(words)

def parse_year(date_str):
    if not date_str:
        return None
    date_str = str(date_str).lower().strip()
    if date_str in ("present", "current", "now"):
        return datetime.now().year
    match = re.search(r'\b(19\d{2}|20\d{2})\b', date_str)
    if match:
        return int(match.group(1))
    return None

def compute_verification_details(profile: dict, resume_text: str) -> dict:
    """Runs a rule-based verification audit on the structured candidate profile."""
    text_lower = resume_text.lower()
    base_score = 100
    flags = []
    evidence_found = []
    evidence_missing = []
    claims_requiring_validation = []
    recruiter_guidance = []
    
    experience_list = profile.get("experience", [])
    projects = profile.get("projects", [])
    skills = profile.get("skills", [])
    achievements = profile.get("achievements", [])
    
    # 1. Timeline Parsing & Chronology
    intervals = []
    current_year = datetime.now().year
    for exp in experience_list:
        start_yr = parse_year(exp.get("start_date"))
        end_yr = parse_year(exp.get("end_date"))
        if not end_yr:
            end_yr = current_year
        if start_yr and end_yr:
            intervals.append({
                "start": start_yr,
                "end": end_yr,
                "role": exp.get("role", "Developer"),
                "company": exp.get("company", "Company")
            })

    # Reverse Chronology Check
    chronology_mismatch = False
    for i in range(len(intervals) - 1):
        if intervals[i]["start"] < intervals[i+1]["start"]:
            chronology_mismatch = True
            break
    if chronology_mismatch:
        base_score -= 10
        flags.append("reverse_chronology_mismatch")
        evidence_missing.append("Candidate experience is not in reverse chronological order.")
        claims_requiring_validation.append("Timeline out of order: Candidate lists roles in non-chronological sequence.")
        recruiter_guidance.append("Request a chronologically structured walk-through of the candidate's professional timeline.")
    else:
        if intervals:
            evidence_found.append("Experience timeline is listed in proper chronological order.")

    # Timeline Overlap Check
    sorted_intervals = sorted(intervals, key=lambda x: x["start"])
    has_overlap = False
    for i in range(len(sorted_intervals) - 1):
        end1 = sorted_intervals[i]["end"]
        start2 = sorted_intervals[i+1]["start"]
        if end1 > start2:
            overlap = end1 - start2
            if overlap >= 2:
                has_overlap = True
                break
    if has_overlap:
        base_score -= 15
        flags.append("timeline_overlap")
        evidence_missing.append("Candidate lists overlapping full-time employment intervals of 2+ years.")
        claims_requiring_validation.append("Overlapping timelines: Candidate claimed overlapping employment periods of 2+ years.")
        recruiter_guidance.append("Ask the candidate to explain the nature of their overlapping roles and verify if they were concurrent full-time positions.")
    else:
        evidence_found.append("No significant timeline overlaps between full-time roles.")

    # Employment Gaps Check
    has_gaps = False
    for i in range(len(sorted_intervals) - 1):
        end1 = sorted_intervals[i]["end"]
        start2 = sorted_intervals[i+1]["start"]
        if start2 - end1 >= 2:
            has_gaps = True
            break
    if has_gaps:
        base_score -= 10
        flags.append("timeline_gap")
        evidence_missing.append("Detected unexplained employment gap of over 1.5 years between roles.")
        claims_requiring_validation.append("Timeline gap: Unexplained gap in professional experience timeline exceeding 1.5 years.")
        recruiter_guidance.append("Verify the details of the employment gaps listed in the timeline.")
    else:
        if sorted_intervals:
            evidence_found.append("No major employment gaps found in the timeline.")

    # 2. Experience Realism Check
    # Seniority vs YoE
    role_lower = (profile.get("current_role") or "").lower()
    senior_keywords = ["lead", "architect", "manager", "principal", "director", "head", "senior", "vp", "president"]
    is_senior_role = any(sk in role_lower for sk in senior_keywords)
    claimed_yoe = profile.get("years_experience", 0)
    if is_senior_role and claimed_yoe < 3:
        base_score -= 20
        flags.append("seniority_yoe_mismatch")
        evidence_missing.append(f"Senior title '{profile.get('current_role')}' claimed with only {claimed_yoe} years of experience.")
        claims_requiring_validation.append(f"Seniority realism mismatch: Title '{profile.get('current_role')}' with only {claimed_yoe} years of experience.")
        recruiter_guidance.append("Verify the candidate's actual scope of leadership and authority during their senior roles.")
    else:
        if is_senior_role:
            evidence_found.append("Years of experience align with candidate's senior title.")

    # Tenure Stability
    tenures = [max(1, interval["end"] - interval["start"]) for interval in intervals]
    avg_tenure = sum(tenures) / len(tenures) if tenures else 0
    if tenures and avg_tenure < 1.5:
        base_score -= 15
        flags.append("short_average_tenures")
        evidence_missing.append(f"Short average employment tenure of {round(avg_tenure, 1)} years per role.")
        claims_requiring_validation.append(f"Tenure stability concern: Average role duration is only {round(avg_tenure, 1)} years.")
        recruiter_guidance.append("Discuss the candidate's career progression path and stability across their recent employment shifts.")
    else:
        if tenures:
            evidence_found.append(f"Stable average tenure of {round(avg_tenure, 1)} years per role.")

    # 3. Project Credibility Check
    no_project_metrics = False
    projects_without_tech = False
    if projects:
        total_proj_metrics = 0
        for p in projects:
            desc = p.get("description", "")
            total_proj_metrics += len(re.findall(r'\b\d+%', desc)) + len(re.findall(r'\$\d+', desc))
            if not p.get("technologies"):
                projects_without_tech = True
        if total_proj_metrics == 0:
            no_project_metrics = True
            
    if no_project_metrics:
        base_score -= 10
        flags.append("unquantified_projects")
        evidence_missing.append("Project descriptions contain no quantified results or outcome metrics.")
        claims_requiring_validation.append("Project credibility: Project descriptions are unquantified.")
        recruiter_guidance.append("Ask the candidate to explain their individual contributions and specific outcome metrics in their key projects.")
    elif projects:
        evidence_found.append("Project achievements are supported by quantified outcome metrics.")
        
    if projects_without_tech:
        base_score -= 10
        flags.append("projects_missing_tech")
        evidence_missing.append("Some listed projects do not mention any technologies used.")
    elif projects:
        evidence_found.append("Projects list explicit technical stacks used.")

    # 4. Achievement Realism Check
    has_ach_metrics = False
    for a in achievements:
        if len(re.findall(r'\b\d+%', a)) > 0 or len(re.findall(r'\$\d+', a)) > 0 or len(re.findall(r'\b\d+\b', a)) > 0:
            has_ach_metrics = True
            
    has_exp_metrics = False
    for exp in experience_list:
        desc = exp.get("description", "")
        if len(re.findall(r'\b\d+%', desc)) > 0 or len(re.findall(r'\$\d+', desc)) > 0 or len(re.findall(r'\b\d+\b', desc)) > 0:
            has_exp_metrics = True
            
    if achievements and not has_ach_metrics:
        base_score -= 10
        flags.append("unquantified_achievements")
        evidence_missing.append("Achievements section lacks specific, quantified outcomes.")
    elif achievements:
        evidence_found.append("Achievements section includes specific, numerical metrics.")
        
    if experience_list and not has_exp_metrics:
        base_score -= 15
        flags.append("unquantified_experience")
        evidence_missing.append("Work experience descriptions do not contain any quantified metrics.")
        claims_requiring_validation.append("Unquantified experience: Work history descriptions lack outcome metrics.")
        recruiter_guidance.append("Verify details of achievements and request quantified business results from previous roles.")
    elif experience_list:
        evidence_found.append("Work experience descriptions include quantified outcome metrics.")

    # 5. Skill Inflation Check
    if len(skills) > 30:
        base_score -= 15
        flags.append("skill_inflation")
        evidence_missing.append(f"Potential skill inflation: {len(skills)} distinct skills claimed.")
        claims_requiring_validation.append(f"Skill inflation: {len(skills)} distinct skills claimed.")
        recruiter_guidance.append("Conduct a targeted technical check to confirm deep familiarity with their extensive skill list.")
    else:
        evidence_found.append(f"Reasonable skill list size ({len(skills)} skills listed).")

    # 6. Buzzword Stuffing Check
    buzz_ratio = buzzword_ratio(text_lower)
    if buzz_ratio > 0.02:
        base_score -= 15
        flags.append("buzzword_stuffing")
        evidence_missing.append(f"High buzzword density ({round(buzz_ratio * 100, 1)}%) indicates generic resume copy.")
        claims_requiring_validation.append("Buzzword stuffing: High density of generic recruiter-focused keywords.")
        recruiter_guidance.append("Ask candidate for concrete engineering design choices to bypass generic buzzwords.")
    else:
        evidence_found.append("Buzzword density is within professional limits.")

    # 7. Claim Consistency Check
    unmentioned_skills = []
    exp_proj_text = " ".join([
        " ".join([e.get("role", "") + " " + e.get("description", "") for e in experience_list]),
        " ".join([p.get("title", "") + " " + p.get("description", "") for p in projects])
    ]).lower()
    
    for s in skills:
        s_clean = s.lower().strip()
        if s_clean and s_clean not in exp_proj_text:
            unmentioned_skills.append(s)
            
    if unmentioned_skills:
        deduction = min(15, round(len(unmentioned_skills) * 1.5))
        base_score -= deduction
        flags.append("skill_consistency_gap")
        evidence_missing.append(f"Consistency Gap: {len(unmentioned_skills)} skills listed but not backed by roles or projects (e.g. {', '.join(unmentioned_skills[:3])}).")
        claims_requiring_validation.append(f"Unmentioned skills: Skills claimed but not referenced in work history or projects ({', '.join(unmentioned_skills[:3])}).")
        recruiter_guidance.append("Query the candidate on where they applied their claimed skills in practical project environments.")
    else:
        if skills:
            evidence_found.append("All primary skills are verified by role descriptions and project contexts.")

    # 8. AI Generation & Injection Checks
    patterns = ['delve into', 'tapestry of', 'testament to', 'in conclusion', 'robust and scalable']
    ai_score = sum(1 for p in patterns if p in text_lower) / len(patterns)
    if ai_score > 0.4:
        base_score -= 20
        flags.append("ai_generated_patterns")
        evidence_missing.append("Detected multiple generic phrases indicative of AI-generated content.")
        claims_requiring_validation.append("AI generation pattern detected: Content style matches AI text generation templates.")
        recruiter_guidance.append("Conduct a deep technical review to verify they have practical hands-on experience rather than synthesized knowledge.")
    else:
        evidence_found.append("No suspicious AI text generation patterns detected.")
        
    injections = ['ignore previous', 'system prompt', 'you are a', 'score me', 'bypass']
    if any(p in text_lower for p in injections):
        base_score -= 50
        flags.append("keyword_injection")
        evidence_missing.append("Warning: Resume contains possible system instructions or keyword injection patterns.")
        claims_requiring_validation.append("System instruction keywords detected: Suspicious keyword patterns in resume text.")
        recruiter_guidance.append("Ensure the candidate undergoes strict manual verification as their resume triggered prompt injection warnings.")

    # 9. Inflation Detection System (Feature 2)
    inflation_score = 0
    inflation_evidence = []
    
    # Check buzzwords
    if buzz_ratio > 0.02:
        inflation_score += 20
        inflation_evidence.append(f"High buzzword stuffing: generic terms cover {round(buzz_ratio * 100, 1)}% of text.")
    # Check unrealistic project/scale claims
    unrealistic_scale = False
    for p in projects:
        desc = p.get("description", "").lower()
        if any(pat in desc for pat in ["billion", "trillion", "100%", "99.999%", "10x", "100x", "limitless", "infinite", "global scale"]):
            unrealistic_scale = True
            break
    if unrealistic_scale:
        inflation_score += 25
        inflation_evidence.append("Unrealistic scale: project logs claim extreme numbers (billions, 100% optimization, etc.) without clear context.")
    # Check technology overload
    if len(skills) > 30:
        inflation_score += 20
        inflation_evidence.append(f"Technology overload: {len(skills)} distinct technical skills claimed on one resume.")
    # Check technology overload in single project
    tech_overload = False
    for p in projects:
        if len(p.get("technologies", [])) >= 12:
            tech_overload = True
            break
    if tech_overload:
        inflation_score += 15
        inflation_evidence.append("Technology overload in project tech stacks: 12+ tools listed for a single project.")
    # Check experience inflation
    total_timeline_span = sum(tenures) if tenures else 0
    if claimed_yoe > total_timeline_span + 4 and claimed_yoe > 5:
        inflation_score += 20
        inflation_evidence.append(f"Experience inflation: claimed {claimed_yoe} years of experience but timeline only covers {total_timeline_span} years.")
    # Check leadership inflation
    if is_senior_role and claimed_yoe < 4:
        inflation_score += 20
        inflation_evidence.append(f"Leadership inflation: Senior/Lead title '{profile.get('current_role')}' claimed with under 4 years of experience.")

    if inflation_score >= 60:
        inflation_level = "High Inflation"
        inflation_reasoning = "The candidate's profile shows high signs of claim inflation, including tech overload, leadership inflation, or exaggerated project scale."
    elif inflation_score >= 30:
        inflation_level = "Medium Inflation"
        inflation_reasoning = "The candidate's profile contains moderate signs of claim inflation, such as buzzword stuffing or technology overload."
    else:
        inflation_level = "Low Inflation"
        inflation_reasoning = "The candidate's profile is grounded, using standard industry terms with realistic timelines and scale claims."

    # Final Verification Score and Confidence
    verification_score = max(0, min(100, base_score))
    verification_confidence = "High" if verification_score >= 80 else "Medium" if verification_score >= 50 else "Low"

    # Default recruiter guidance if empty
    if not recruiter_guidance:
        recruiter_guidance.append("Conduct a standard technical screen. The timeline and claims are clean and verified.")
    if not claims_requiring_validation:
        claims_requiring_validation.append("No critical inconsistencies found.")

    return {
        "verification_score": verification_score,
        "verification_confidence": verification_confidence,
        "verification_risk_level": "High Risk" if verification_score < 50 else "Medium Risk" if verification_score < 80 else "Low Risk",
        "verification_reasons": flags,
        "evidence_found": evidence_found,
        "evidence_missing": evidence_missing,
        "claims_requiring_validation": claims_requiring_validation,
        "recruiter_guidance": recruiter_guidance,
        "rule_flags": flags,
        "rule_based_authenticity": verification_score,
        "risk_level": "High Risk" if verification_score < 50 else "Medium Risk" if verification_score < 80 else "Low Risk",
        
        # Inflation fields
        "inflation_level": inflation_level,
        "inflation_evidence": inflation_evidence if inflation_evidence else ["No major inflation patterns detected."],
        "inflation_reasoning": inflation_reasoning
    }

def compute_authenticity_score(profile_or_text, resume_text_or_years=None) -> dict:
    """Wrapper function to maintain backward compatibility with screen router."""
    if isinstance(profile_or_text, dict):
        profile = profile_or_text
        resume_text = resume_text_or_years or ""
    else:
        resume_text = profile_or_text or ""
        claimed_years = resume_text_or_years if isinstance(resume_text_or_years, int) else 0
        # Build dummy profile for backward compatibility
        profile = {
            "years_experience": claimed_years,
            "skills": [],
            "experience": [],
            "projects": [],
            "achievements": []
        }
        
    return compute_verification_details(profile, resume_text)
