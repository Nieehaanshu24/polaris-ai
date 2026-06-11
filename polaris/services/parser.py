import logging
import re
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger("polaris.services.parser")

# ──────────────────────────────────────────────────────────────────────
#  Keyword / Pattern Banks
# ──────────────────────────────────────────────────────────────────────

COMMON_TECH_KEYWORDS = [
    "python", "sql", "java", "javascript", "typescript", "react", "angular", "vue", "node", "express",
    "aws", "gcp", "azure", "docker", "kubernetes", "k8s", "c++", "c#", "rust", "go", "golang",
    "machine learning", "data science", "pytorch", "tensorflow", "ci/cd", "git", "scikit-learn",
    "spark", "databricks", "etl", "snowflake", "tableau", "jira", "terraform", "ansible", "jenkins",
    "html", "css", "mongodb", "postgresql", "mysql", "redis", "kafka", "scrum", "agile",
    "product management", "figma", "graphql", "fastapi", "flask", "django", "spring", "rails",
    "pandas", "numpy", "airflow", "dbt", "power bi", "excel", "salesforce", "hubspot",
    "linux", "bash", "powershell", "swift", "kotlin", "flutter", "react native",
    "elasticsearch", "rabbitmq", "nginx", "apache", "selenium", "cypress", "jest",
    "microservices", "rest api", "grpc", "oauth", "jwt",
    "deep learning", "nlp", "computer vision", "generative ai", "llm", "rag",
    "langchain", "openai", "bert", "transformers",
]

CERTIFICATION_PATTERNS = [
    r"(?:AWS|Amazon)\s+Certified",
    r"(?:Google|GCP)\s+(?:Cloud\s+)?Certified",
    r"(?:Azure|Microsoft)\s+Certified",
    r"(?:Certified\s+)?(?:Kubernetes|CKA|CKAD|CKS)",
    r"PMP\b", r"PRINCE2\b", r"Six Sigma", r"ITIL\b",
    r"Certified\s+Scrum\s+(?:Master|Product\s+Owner)",
    r"CSM\b", r"CSPO\b", r"SAFe\b",
    r"CompTIA\s+\w+", r"CISSP\b", r"CISA\b", r"CEH\b",
    r"TOGAF\b", r"CCNA\b", r"CCNP\b",
    r"Tableau\s+(?:Desktop|Server)\s+(?:Specialist|Certified)",
    r"Salesforce\s+(?:Certified|Administrator)",
    r"(?:TensorFlow|Databricks|Snowflake)\s+(?:Certified|Certificate)",
    r"Professional\s+(?:Data\s+Engineer|Machine\s+Learning)",
    r"(?:Oracle|IBM|Red Hat)\s+Certified",
    r"CPA\b", r"CFA\b", r"FRM\b",
]

DEGREE_PATTERNS = [
    (r"\b(?:Ph\.?D|Doctorate|Doctor\s+of\s+Philosophy)\b", "PhD"),
    (r"\b(?:M\.?B\.?A)\b", "MBA"),
    (r"\b(?:M\.?S\.?c?|Master(?:'?s)?(?:\s+of\s+(?:Science|Arts|Engineering|Technology|Business))?)\.?\b", "Master's"),
    (r"\b(?:B\.?S\.?c?|B\.?A\.?|B\.?E\.?|B\.?Tech|Bachelor(?:'?s)?(?:\s+of\s+(?:Science|Arts|Engineering|Technology))?)\.?\b", "Bachelor's"),
    (r"\b(?:Associate(?:'?s)?(?:\s+(?:Degree|of\s+(?:Science|Arts)))?)\.?\b", "Associate's"),
    (r"\b(?:Diploma|High\s+School|GED)\b", "Diploma"),
]

SECTION_HEADERS = {
    "education": [r"education", r"academic", r"qualifications", r"degrees"],
    "experience": [r"experience", r"employment", r"work\s*history", r"professional\s*background", r"career\s*history"],
    "projects": [r"projects", r"portfolio", r"key\s*projects", r"notable\s*projects"],
    "skills": [r"skills", r"technical\s*skills", r"core\s*competencies", r"proficiencies", r"expertise"],
    "certifications": [r"certifications?", r"licenses?", r"accreditations?", r"professional\s*development"],
    "achievements": [r"achievements?", r"awards?", r"honors?", r"recognition", r"accomplishments?", r"publications?"],
}

ACHIEVEMENT_SIGNAL_PATTERNS = [
    r"\b(?:award|won|winner|recognized|published|patent|speaker|keynote|scholarship|fellowship|honor|medal|distinction)\b",
]

# ──────────────────────────────────────────────────────────────────────
#  Section Splitter
# ──────────────────────────────────────────────────────────────────────

def _build_section_regex() -> re.Pattern:
    """Build a compiled regex that matches any known section header."""
    all_headers = []
    for patterns in SECTION_HEADERS.values():
        all_headers.extend(patterns)
    combined = "|".join(all_headers)
    return re.compile(rf"^\s*(?:{combined})\s*:?\s*$", re.IGNORECASE | re.MULTILINE)

_SECTION_RE = _build_section_regex()


def _split_into_sections(text: str) -> Dict[str, str]:
    """Split resume text into labeled sections based on header detection."""
    matches = list(_SECTION_RE.finditer(text))
    if not matches:
        return {"_full": text}

    sections: Dict[str, str] = {}
    # Content before first header
    if matches[0].start() > 0:
        sections["_header"] = text[:matches[0].start()].strip()

    for i, m in enumerate(matches):
        header_text = m.group(0).strip().lower().rstrip(":")
        # Determine category
        category = "_other"
        for cat, patterns in SECTION_HEADERS.items():
            for p in patterns:
                if re.search(p, header_text, re.IGNORECASE):
                    category = cat
                    break
            if category != "_other":
                break

        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()
        if category in sections:
            sections[category] += "\n" + content
        else:
            sections[category] = content

    return sections


# ──────────────────────────────────────────────────────────────────────
#  Contact Extraction
# ──────────────────────────────────────────────────────────────────────

def _extract_email(text: str) -> str:
    m = re.search(r'[\w\.\-\+]+@[\w\.\-]+\.\w+', text)
    return m.group(0) if m else "N/A"


def _extract_phone(text: str) -> str:
    m = re.search(r'\+?\(?\d{1,4}\)?[\s\-\.]?\d{2,4}[\s\-\.]?\d{3,4}[\s\-\.]?\d{0,4}', text)
    if m:
        phone = m.group(0).strip()
        digits = re.sub(r'\D', '', phone)
        if len(digits) >= 7:
            return phone
    return "N/A"


def _extract_name(text: str) -> str:
    """Extract candidate name from the first few lines."""
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    for line in lines[:5]:
        # Skip lines that look like emails, phones, URLs, or long descriptions
        if "@" in line or re.search(r'\d{5,}', line) or "http" in line.lower():
            continue
        if len(line) > 60:
            continue
        words = line.split()
        if 2 <= len(words) <= 5:
            # Check if it looks like a name (capitalized words, no common non-name patterns)
            if all(w[0].isupper() or w in ("van", "de", "von", "al", "el", "bin") for w in words if w):
                if not any(kw in line.lower() for kw in ["resume", "curriculum", "vitae", "cv", "summary", "objective", "profile"]):
                    return line
    return "Candidate Profile"


def _extract_location(text: str) -> str:
    """Extract location from near-top of resume."""
    header_text = "\n".join(text.split("\n")[:15])
    loc = re.search(
        r'\b([A-Z][a-z]+(?:[ \t][A-Z][a-z]+)?)[ \t]*(?:,[ \t]*([A-Z]{2})\b|,[ \t]*([A-Z][a-z]+(?:[ \t][A-Z][a-z]+)?)\b|[ \t]+([A-Z]{2})\b)',
        header_text
    )
    if loc:
        city = loc.group(1)
        state_or_country = loc.group(2) or loc.group(3) or loc.group(4)
        if state_or_country and state_or_country.lower() not in ("resume", "cv", "summary", "objective", "profile", "email", "phone", "mobile", "address"):
            return f"{city}, {state_or_country}"
    # Fallback: look for common location indicators
    loc2 = re.search(r'(?:location|based\s+in|located\s+in|address)\s*:?\s*(.+)', header_text, re.IGNORECASE)
    if loc2:
        return loc2.group(1).strip()[:60]
    return "N/A"


# ──────────────────────────────────────────────────────────────────────
#  Education Extraction
# ──────────────────────────────────────────────────────────────────────

def _extract_education(sections: Dict[str, str], full_text: str) -> List[Dict[str, str]]:
    """Extract education entries from the education section or full text."""
    edu_text = sections.get("education", "")
    if not edu_text:
        edu_text = full_text

    results = []
    for pattern, degree_label in DEGREE_PATTERNS:
        for m in re.finditer(pattern, edu_text, re.IGNORECASE):
            # Get surrounding context (the line containing the match)
            start = edu_text.rfind("\n", 0, m.start())
            end = edu_text.find("\n", m.end())
            if start == -1:
                start = 0
            if end == -1:
                end = len(edu_text)
            line = edu_text[start:end].strip()

            # Extract year
            year_match = re.search(r'\b(19\d{2}|20\d{2})\b', line)
            year = year_match.group(1) if year_match else "N/A"

            # Extract institution: look for words after "from", "at", or just capitalized sequences
            institution = "N/A"
            inst_match = re.search(r'(?:from|at|,)\s+(.+?)(?:\d{4}|\(|$)', line, re.IGNORECASE)
            if inst_match:
                inst = inst_match.group(1).strip().rstrip(",;-–—|")
                if len(inst) > 2 and len(inst) < 100:
                    institution = inst

            # Extract field of study
            field_match = re.search(r'(?:in|of)\s+([A-Z][a-zA-Z\s&]+?)(?:from|at|,|\d{4}|$)', line)
            full_degree = degree_label
            if field_match:
                field = field_match.group(1).strip()
                if len(field) > 2 and len(field) < 60:
                    full_degree = f"{degree_label} in {field}"

            # Avoid duplicates
            if not any(e["degree"] == full_degree and e["institution"] == institution for e in results):
                results.append({
                    "degree": full_degree,
                    "institution": institution,
                    "year": year
                })

    return results


# ──────────────────────────────────────────────────────────────────────
#  Experience Extraction
# ──────────────────────────────────────────────────────────────────────

_DATE_RANGE_RE = re.compile(
    r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]*)?'
    r'(19\d{2}|20\d{2})'
    r'\s*[-–—to]+\s*'
    r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s,]*)?'
    r'(19\d{2}|20\d{2}|[Pp]resent|[Cc]urrent|[Nn]ow)',
    re.IGNORECASE
)

_ROLE_COMPANY_PATTERNS = [
    # "Role at Company" or "Role, Company"
    re.compile(r'^(.+?)\s+(?:at|@)\s+(.+?)(?:\s*[\(\|,]|$)', re.IGNORECASE),
    # "Company — Role" or "Company | Role"
    re.compile(r'^(.+?)\s*[—\|]\s*(.+?)(?:\s*[\(,]|$)', re.IGNORECASE),
]


def _extract_experience(sections: Dict[str, str], full_text: str) -> List[Dict[str, Any]]:
    """Extract work experience entries."""
    exp_text = sections.get("experience", "")
    if not exp_text:
        exp_text = full_text

    experiences = []
    lines = exp_text.split("\n")
    current_entry: Optional[Dict[str, Any]] = None
    description_lines: List[str] = []

    def _save_current():
        nonlocal current_entry, description_lines
        if current_entry:
            current_entry["description"] = " ".join(description_lines).strip()
            if current_entry.get("role", "N/A") != "N/A" or current_entry.get("company", "N/A") != "N/A":
                experiences.append(current_entry)
        current_entry = None
        description_lines = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Check for date range
        date_match = _DATE_RANGE_RE.search(stripped)
        if date_match:
            _save_current()

            start_date = date_match.group(2)
            end_date = date_match.group(4)
            if date_match.group(1):
                start_date = f"{date_match.group(1).strip()} {start_date}"
            if date_match.group(3):
                end_date = f"{date_match.group(3).strip()} {end_date}"

            # Remove date portion to extract role/company from rest of line
            rest = stripped[:date_match.start()].strip().rstrip("(,|-–—")
            role = "N/A"
            company = "N/A"

            for pat in _ROLE_COMPANY_PATTERNS:
                m = pat.match(rest)
                if m:
                    role = m.group(1).strip()
                    company = m.group(2).strip()
                    break
            else:
                # If no pattern matched, try splitting on common delimiters
                parts = re.split(r'\s*[,|]\s*', rest, maxsplit=1)
                if len(parts) == 2:
                    role = parts[0].strip()
                    company = parts[1].strip()
                elif rest:
                    role = rest

            current_entry = {
                "role": role[:80],
                "company": company[:80],
                "start_date": start_date.strip(),
                "end_date": end_date.strip(),
            }
            description_lines = []
            continue

        # If we have a current entry, accumulate description lines
        if current_entry:
            # Bullet points or indented lines are descriptions
            clean = re.sub(r'^[\-•◦▪*·→►]\s*', '', stripped)
            if clean:
                description_lines.append(clean)
        else:
            # Check if this line looks like a role/company header without dates
            for pat in _ROLE_COMPANY_PATTERNS:
                m = pat.match(stripped)
                if m:
                    _save_current()
                    current_entry = {
                        "role": m.group(1).strip()[:80],
                        "company": m.group(2).strip()[:80],
                        "start_date": "N/A",
                        "end_date": "N/A",
                    }
                    description_lines = []
                    break

    _save_current()
    return experiences


# ──────────────────────────────────────────────────────────────────────
#  Projects Extraction
# ──────────────────────────────────────────────────────────────────────

def _extract_projects(sections: Dict[str, str]) -> List[Dict[str, Any]]:
    """Extract project entries from the projects section."""
    proj_text = sections.get("projects", "")
    if not proj_text:
        return []

    projects = []
    lines = proj_text.split("\n")
    current_title = None
    desc_lines: List[str] = []
    tech_set: set = set()

    def _save_project():
        nonlocal current_title, desc_lines, tech_set
        if current_title:
            description = " ".join(desc_lines).strip()
            # Extract tech from description
            desc_lower = description.lower()
            for kw in COMMON_TECH_KEYWORDS:
                if re.search(rf"\b{re.escape(kw)}\b", desc_lower):
                    tech_set.add(kw.title())
            projects.append({
                "title": current_title,
                "description": description[:300],
                "technologies": list(tech_set)[:10]
            })
        current_title = None
        desc_lines = []
        tech_set = set()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Project title: a short line (< 80 chars) that starts with a capital letter or bullet
        clean = re.sub(r'^[\-•◦▪*·→►]\s*', '', stripped)
        clean = re.sub(r'^(?:Project|Projects)\s*[-:–—]\s*', '', clean, flags=re.IGNORECASE)
        clean = re.sub(r'\s*[\(\[]\s*tech(?:nologies)?\s*[-:–—]\s*([^\)\]]+)[\)\]]', r' - \1', clean, flags=re.IGNORECASE)
        if len(clean) < 120 and clean and clean[0].isupper() and not re.search(r'\b\d{4}\b', clean):
            # Check if it has a colon or dash separator (common in project listings)
            title_match = re.match(r'^(.+?)(?:\s*[-:–—]\s*(.+))?$', clean)
            if title_match:
                potential_title = title_match.group(1).strip()
                rest = title_match.group(2) or ""
                # If the line is very short and capitalized, it's probably a title
                if len(potential_title) < 60 and not desc_lines:
                    _save_project()
                    current_title = potential_title
                    if rest:
                        desc_lines.append(rest)
                    continue
                elif current_title is None and len(potential_title.split()) <= 6:
                    _save_project()
                    current_title = potential_title
                    if rest:
                        desc_lines.append(rest)
                    continue

        if current_title:
            desc_lines.append(clean)
        elif not current_title and len(stripped) < 60:
            _save_project()
            current_title = clean
            desc_lines = []

    _save_project()
    return projects


# ──────────────────────────────────────────────────────────────────────
#  Skills, Certifications, Achievements Extraction
# ──────────────────────────────────────────────────────────────────────

def _extract_skills(sections: Dict[str, str], full_text: str) -> List[str]:
    """Extract skills from skills section and full text scan."""
    text_lower = full_text.lower()
    matched = []
    for skill in COMMON_TECH_KEYWORDS:
        if re.search(rf"\b{re.escape(skill)}\b", text_lower):
            matched.append(skill.title())

    # Also extract skills from the skills section if it exists
    skills_text = sections.get("skills", "")
    if skills_text:
        # Parse comma/pipe/semicolon/bullet separated lists
        items = re.split(r'[,;|•◦▪\n]+', skills_text)
        for item in items:
            clean = item.strip().strip("-*· ")
            if clean and 2 <= len(clean) <= 40 and clean.title() not in matched:
                if not re.match(r'^\d+$', clean):
                    matched.append(clean.title())

    return matched[:50]  # Cap at 50 skills


def _extract_certifications(sections: Dict[str, str], full_text: str) -> List[str]:
    """Extract certifications using pattern matching."""
    certs = []
    search_text = sections.get("certifications", full_text)

    for pattern in CERTIFICATION_PATTERNS:
        for m in re.finditer(pattern, search_text, re.IGNORECASE):
            # Get surrounding context
            start = search_text.rfind("\n", 0, m.start())
            end = search_text.find("\n", m.end())
            if start == -1:
                start = max(0, m.start() - 30)
            if end == -1:
                end = min(len(search_text), m.end() + 50)
            cert_line = search_text[start:end].strip()
            # Clean up
            cert_clean = re.sub(r'^[\-•◦▪*·→►\s]+', '', cert_line).strip()
            if cert_clean and len(cert_clean) < 100 and cert_clean not in certs:
                certs.append(cert_clean)

    return certs[:15]


def _extract_achievements(sections: Dict[str, str], full_text: str) -> List[str]:
    """Extract achievements from achievements section or signal patterns."""
    achievements = []

    ach_text = sections.get("achievements", "")
    if ach_text:
        lines = ach_text.split("\n")
        for line in lines:
            clean = re.sub(r'^[\-•◦▪*·→►\s]+', '', line.strip())
            if clean and len(clean) > 10 and len(clean) < 200:
                achievements.append(clean)

    # Also scan full text for achievement signals
    if not achievements:
        for pattern in ACHIEVEMENT_SIGNAL_PATTERNS:
            for m in re.finditer(pattern, full_text, re.IGNORECASE):
                start = full_text.rfind("\n", 0, m.start())
                end = full_text.find("\n", m.end())
                if start == -1:
                    start = max(0, m.start() - 50)
                if end == -1:
                    end = min(len(full_text), m.end() + 100)
                line = full_text[start:end].strip()
                clean = re.sub(r'^[\-•◦▪*·→►\s]+', '', line)
                if clean and len(clean) > 10 and len(clean) < 200 and clean not in achievements:
                    achievements.append(clean)

    return achievements[:10]


# ──────────────────────────────────────────────────────────────────────
#  Years of Experience Estimation
# ──────────────────────────────────────────────────────────────────────

def _estimate_years(text: str, experience: List[Dict]) -> int:
    """Estimate total years of experience from explicit claims and date ranges."""
    text_lower = text.lower()

    # 1. Explicit YoE claims
    yoe_matches = re.findall(r'\b(\d+)\+?\s*(?:years|yrs|yr)\b', text_lower)
    explicit = 0
    if yoe_matches:
        explicit = max([int(y) for y in yoe_matches if int(y) < 50], default=0)

    # 2. Calculate from experience date ranges
    current_year = 2026
    total_from_dates = 0
    for exp in experience:
        start = _parse_year(exp.get("start_date"))
        end = _parse_year(exp.get("end_date"))
        if start and end and end >= start:
            total_from_dates += (end - start)

    # 3. Fallback: scan all date ranges in text
    if total_from_dates == 0:
        date_pairs = re.findall(r'\b(19\d{2}|20\d{2})\s*[-–—]\s*(20\d{2}|[Pp]resent|[Cc]urrent)', text_lower)
        for start_yr, end_yr in date_pairs:
            try:
                s = int(start_yr)
                e = current_year if end_yr.lower() in ("present", "current") else int(end_yr)
                if e >= s:
                    total_from_dates += (e - s)
            except ValueError:
                pass

    return max(explicit, min(40, total_from_dates))


def _parse_year(date_str) -> Optional[int]:
    if not date_str:
        return None
    date_str = str(date_str).lower().strip()
    if date_str in ("present", "current", "now"):
        return 2026
    m = re.search(r'\b(19\d{2}|20\d{2})\b', date_str)
    return int(m.group(1)) if m else None


# ──────────────────────────────────────────────────────────────────────
#  Main Parser
# ──────────────────────────────────────────────────────────────────────

def deterministic_fallback_parser(resume_text: str) -> Dict[str, Any]:
    """Production-grade deterministic resume parser.

    Extracts all structured fields using regex, heuristics, and
    section-based parsing. No LLM calls. Designed to be the PRIMARY
    parser for all resume processing.
    """
    logger.info("Executing deterministic resume parser")

    sections = _split_into_sections(resume_text)
    full_text = resume_text

    # Contact Info
    name = _extract_name(full_text)
    email = _extract_email(full_text)
    phone = _extract_phone(full_text)
    location = _extract_location(full_text)

    # Structured Sections
    education = _extract_education(sections, full_text)
    experience = _extract_experience(sections, full_text)
    projects = _extract_projects(sections)
    skills = _extract_skills(sections, full_text)
    certifications = _extract_certifications(sections, full_text)
    achievements = _extract_achievements(sections, full_text)

    # Derived Fields
    years_experience = _estimate_years(full_text, experience)
    current_role = experience[0]["role"] if experience else "N/A"

    return {
        "candidate_name": name,
        "email": email,
        "phone": phone,
        "location": location,
        "years_experience": years_experience,
        "current_role": current_role,
        "education": education,
        "skills": skills,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "fallback_active": True
    }


def _coerce_list_of_dicts(value: Any) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _coerce_list_of_strings(value: Any) -> List[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def _merge_ai_profile_with_deterministic(ai_profile: Dict[str, Any], deterministic_profile: Dict[str, Any]) -> Dict[str, Any]:
    """Prefer deterministic extraction and only use AI to fill likely-missing gaps."""
    merged = dict(deterministic_profile)

    simple_fields = ["candidate_name", "email", "phone", "location", "current_role"]
    for field in simple_fields:
        det_val = deterministic_profile.get(field)
        ai_val = ai_profile.get(field)
        if (not det_val or det_val in ("N/A", "Candidate", "Candidate Profile")) and ai_val:
            merged[field] = ai_val

    det_years = int(deterministic_profile.get("years_experience") or 0)
    ai_years = ai_profile.get("years_experience", 0)
    try:
        ai_years = int(float(ai_years))
    except (ValueError, TypeError):
        ai_years = 0
    if ai_years and (det_years == 0 or abs(ai_years - det_years) <= 2):
        merged["years_experience"] = max(det_years, ai_years)

    for list_field in ("education", "experience", "projects"):
        det_items = _coerce_list_of_dicts(deterministic_profile.get(list_field))
        ai_items = _coerce_list_of_dicts(ai_profile.get(list_field))
        if not det_items and ai_items:
            merged[list_field] = ai_items

    for list_field in ("skills", "certifications", "achievements"):
        det_items = _coerce_list_of_strings(deterministic_profile.get(list_field))
        ai_items = _coerce_list_of_strings(ai_profile.get(list_field))
        if det_items and ai_items:
            merged[list_field] = list(dict.fromkeys(det_items + ai_items))
        elif ai_items:
            merged[list_field] = ai_items

    merged["fallback_active"] = deterministic_profile.get("fallback_active", True)
    return merged


def parse_candidate_profile(resume_text: str) -> Dict[str, Any]:
    """Parse resume text to a Structured Candidate Profile.

    Uses the AI service when keys are available, falling back to
    the deterministic parser on key absence or generation failure.
    """
    from core.config import config, get_ai_service
    deterministic_profile = deterministic_fallback_parser(resume_text)

    if config.has_any_provider():
        try:
            logger.info("Executing AI-based resume parser")
            ai_service = get_ai_service()
            
            system_prompt = """You are an expert resume parser. Extract structured details from the provided resume text.
Your response MUST be a single valid JSON object matching this schema:
{
  "candidate_name": "Full Name",
  "email": "email@example.com",
  "phone": "Phone Number",
  "location": "City, State/Country",
  "years_experience": 5, // Estimated total years of professional experience as an integer (e.g. 5)
  "current_role": "Most recent job title",
  "education": [
    {
      "degree": "Degree/Diploma Name",
      "institution": "University/School Name",
      "year": "Graduation Year"
    }
  ],
  "skills": ["Skill1", "Skill2", ...],
  "experience": [
    {
      "role": "Job Title",
      "company": "Company Name",
      "start_date": "Start Date",
      "end_date": "End Date/Present",
      "description": "Responsibilities and key achievements"
    }
  ],
  "projects": [
    {
      "title": "Project Name",
      "description": "Short description of what was built and achieved",
      "technologies": ["Tech1", "Tech2", ...]
    }
  ],
  "certifications": ["Certification1", ...],
  "achievements": ["Achievement1", ...]
}
Return only valid JSON. Do not write any explanations before or after the JSON."""
            
            prompt = f"Resume text:\n{resume_text}"
            parsed = ai_service.generate_json(prompt, system_prompt)
            
            # If the response contains error: True, fall back
            if parsed.get("error"):
                logger.warning(f"AI parsing failed, falling back to deterministic parser. Error: {parsed.get('message')}")
                return deterministic_profile
                
            # Basic validation/normalization of keys
            parsed.setdefault("candidate_name", "Candidate Profile")
            parsed.setdefault("email", "N/A")
            parsed.setdefault("phone", "N/A")
            parsed.setdefault("location", "N/A")
            parsed.setdefault("current_role", "Candidate")
            try:
                parsed["years_experience"] = int(float(parsed.get("years_experience", 0)))
            except (ValueError, TypeError):
                parsed["years_experience"] = 0
            parsed.setdefault("education", [])
            parsed.setdefault("skills", [])
            parsed.setdefault("experience", [])
            parsed.setdefault("projects", [])
            parsed.setdefault("certifications", [])
            parsed.setdefault("achievements", [])
            parsed["fallback_active"] = False
            return _merge_ai_profile_with_deterministic(parsed, deterministic_profile)
        except Exception as e:
            logger.error(f"Failed to parse resume with AI, falling back to deterministic: {e}", exc_info=True)
            return deterministic_profile
    else:
        return deterministic_profile
