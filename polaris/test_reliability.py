import pytest
from fastapi.testclient import TestClient
from main import app
from services.parser import deterministic_fallback_parser, parse_candidate_profile
from services.matching import score_candidate_fit
from services.interview import get_deterministic_fallback_probes, generate_interview_probes
from authenticity import compute_authenticity_score
from role_templates import get_template
from unittest.mock import patch

client = TestClient(app)

def test_fallback_parser():
    resume_text = """
    John Doe
    john.doe@example.com
    +1-555-0199
    
    Experienced Software Engineer with 8 years of experience.
    Skills: Python, SQL, Docker, Kubernetes, AWS.
    
    Work History:
    Senior Developer at Tech Corp (2020-2026)
    Developer at Soft Inc (2018-2020)
    """
    
    profile = deterministic_fallback_parser(resume_text)
    
    assert profile["candidate_name"] == "John Doe"
    assert profile["email"] == "john.doe@example.com"
    assert profile["phone"] == "+1-555-0199"
    assert profile["years_experience"] == 8 or profile["years_experience"] >= 6
    assert "Python" in profile["skills"]
    assert "Sql" in profile["skills"]
    assert "Docker" in profile["skills"]
    assert profile["fallback_active"] is True

def test_deterministic_fit_scoring():
    profile = {
        "candidate_name": "Jane Smith",
        "email": "jane@example.com",
        "phone": "N/A",
        "location": "N/A",
        "years_experience": 6,
        "current_role": "Senior ML Engineer",
        "education": [],
        "skills": ["Python", "PyTorch", "TensorFlow", "SQL", "Git"],
        "experience": [
            {
                "role": "Senior ML Engineer",
                "company": "AI Labs",
                "start_date": "2022",
                "end_date": "Present",
                "description": "Built deep learning pipelines with PyTorch and SQL optimization."
            }
        ],
        "projects": [],
        "certifications": [],
        "achievements": []
    }
    
    jd = "Seeking a machine learning engineer with experience in Python, PyTorch, SQL, and Git. Needs at least 4 years of experience."
    template = get_template("machine_learning")
    
    fit_data = score_candidate_fit(profile, jd, template)
    
    assert fit_data["fit_score"] > 50
    assert fit_data["shortlist_recommendation"] in ["Strong Hire", "Hire", "Maybe", "Reject"]
    assert "python" in fit_data["matched_keywords"]
    assert "pytorch" in fit_data["matched_keywords"]
    assert fit_data["years_experience"] == 6
    assert isinstance(fit_data["skills_match"], dict)

def test_fallback_interview_probes():
    profile = {
        "skills": ["Python", "SQL", "Docker"]
    }
    
    probes = get_deterministic_fallback_probes(profile)
    
    assert len(probes) == 3
    # Check that it pulled from Python, SQL, and Docker templates
    claims = [p["claim"] for p in probes]
    assert "Proficiency in Python programming" in claims
    assert "Relational database querying and optimization" in claims
    assert "Containerization using Docker" in claims

def test_profile_aware_authenticity():
    # 1. Test clean profile
    clean_profile = {
        "years_experience": 5,
        "skills": ["Python", "SQL"],
        "experience": [
            {
                "role": "Developer",
                "start_date": "2021",
                "end_date": "2026",
                "description": "Developed features using Python and optimized SQL queries by 20%."
            }
        ]
    }
    text = "Developer with Python and SQL experience. Optimized database queries by 20%."
    auth_clean = compute_authenticity_score(clean_profile, text)
    assert auth_clean["rule_based_authenticity"] >= 90
    assert not auth_clean["rule_flags"]
    
    # 2. Test timeline overlap
    overlap_profile = {
        "years_experience": 10,
        "skills": ["Python"],
        "experience": [
            {
                "role": "Developer A",
                "start_date": "2020",
                "end_date": "2025",
                "description": "Full-time role"
            },
            {
                "role": "Developer B",
                "start_date": "2021",
                "end_date": "2026",
                "description": "Another full-time role"
            }
        ]
    }
    auth_overlap = compute_authenticity_score(overlap_profile, "Full time developer role with overlap.")
    assert "timeline_overlap" in auth_overlap["rule_flags"]
    
    # 3. Test skill inflation
    inflated_profile = {
        "years_experience": 5,
        "skills": [f"Skill{i}" for i in range(35)],
        "experience": []
    }
    auth_inflated = compute_authenticity_score(inflated_profile, "Inflated profile with too many skills.")
    assert "skill_inflation" in auth_inflated["rule_flags"]

def test_screen_endpoint_integration():
    # We will test the screening endpoint with a dummy file upload
    import io
    from unittest.mock import patch
    
    dummy_resume = io.BytesIO(b"Jane Doe\njane@example.com\n5 years of Python experience.")
    dummy_resume.name = "Jane_Doe_Resume.txt"
    
    # Mock extract_text and parse_candidate_profile to keep test local and reliable
    with patch("routers.screen.extract_text", return_value="Jane Doe\njane@example.com\n5 years of Python experience."), \
         patch("routers.screen.parse_candidate_profile") as mock_parse, \
         patch("routers.screen.generate_interview_probes") as mock_probes:
         
         mock_parse.return_value = {
             "candidate_name": "Jane Doe",
             "email": "jane@example.com",
             "phone": "N/A",
             "location": "N/A",
             "years_experience": 5,
             "current_role": "Developer",
             "education": [],
             "skills": ["Python"],
             "experience": [
                 {
                     "role": "Developer",
                     "company": "Soft Co",
                     "start_date": "2021",
                     "end_date": "2026",
                     "description": "Used Python daily."
                 }
             ],
             "projects": [],
             "certifications": [],
             "achievements": []
         }
         
         mock_probes.return_value = [
             {
                 "claim": "Claim 1",
                 "verification_question": "Q1",
                 "strong_answer_indicators": "S1",
                 "weak_answer_indicators": "W1",
                 "red_flags": "R1",
                 "follow_up_questions": "F1"
             }
         ]
         
         response = client.post(
             "/api/screen",
             files={"file": ("Jane_Doe_Resume.txt", dummy_resume, "text/plain")},
             data={"template_id": "general", "jd": "Need Python developer with 4 years of experience."}
         )
         
         assert response.status_code == 200
         data = response.json()
         
         assert data["candidate_name"] == "Jane Doe"
         assert data["email"] == "jane@example.com"
         assert data["overall_score"] > 0
         assert data["shortlist_recommendation"] in ["Strong Hire", "Hire", "Maybe", "Reject"]
         assert data["years_experience"] == 5
         assert data["authenticity_score"] > 0
         assert len(data["deep_probes"]) > 0

def test_new_parser_extractions():
    resume_text = """
    Alice Johnson
    Email: alice@example.com
    Phone: +1-234-567-8900
    Location: Seattle, WA

    EDUCATION
    M.S. in Computer Science, University of Washington, 2019
    Bachelor of Science in Software Engineering, Stanford University, 2017

    EXPERIENCE
    Senior ML Engineer at Tech Solutions (2021-Present)
    Built and optimized deep learning models with PyTorch.
    Reduced inference latency by 45% using model quantization.
    
    Software Developer at Startup Inc (2019-2021)
    Maintained Go/Golang backend APIs and microservices.
    Designed PostgreSQL schemas and optimized queries.

    PROJECTS
    Project: Intelligent Search Engine (Technologies: Python, Elasticsearch, AWS)
    Built a RAG search engine parsing 10K queries/sec.

    CERTIFICATIONS
    AWS Certified Solutions Architect
    PMP (Project Management Professional)

    ACHIEVEMENTS
    Award: Best Engineering Project (UW, 2019)
    Won Seattle Hackathon 2023
    """

    profile = deterministic_fallback_parser(resume_text)

    # Basic Info
    assert profile["candidate_name"] == "Alice Johnson"
    assert profile["email"] == "alice@example.com"
    assert profile["phone"] == "+1-234-567-8900"
    assert profile["location"] == "Seattle, Seattle, WA" or profile["location"] == "Seattle, WA" or "Seattle" in profile["location"]

    # Education
    assert len(profile["education"]) == 2
    assert "Master's" in profile["education"][0]["degree"]
    assert "University of Washington" in profile["education"][0]["institution"]
    assert profile["education"][0]["year"] == "2019"
    assert "Bachelor's" in profile["education"][1]["degree"]
    assert "Stanford University" in profile["education"][1]["institution"]
    assert profile["education"][1]["year"] == "2017"

    # Experience
    assert len(profile["experience"]) == 2
    assert profile["experience"][0]["role"] == "Senior ML Engineer"
    assert profile["experience"][0]["company"] == "Tech Solutions"
    assert profile["experience"][0]["start_date"] == "2021"
    assert profile["experience"][0]["end_date"] == "Present"
    assert "PyTorch" in profile["experience"][0]["description"]
    
    assert profile["experience"][1]["role"] == "Software Developer"
    assert profile["experience"][1]["company"] == "Startup Inc"


def test_ai_parser_only_enriches_missing_fields(monkeypatch):
    from core.config import config
    monkeypatch.setattr(config, "has_any_provider", lambda: True)

    class FakeAIService:
        def generate_json(self, prompt, system_prompt):
            return {
                "candidate_name": "Candidate Profile",
                "email": "wrong@example.com",
                "phone": "",
                "location": "Seattle, WA",
                "years_experience": 99,
                "current_role": "Principal Engineer",
                "education": [],
                "skills": ["Python", "AWS", "SQL"],
                "experience": [],
                "projects": [],
                "certifications": [],
                "achievements": []
            }

    resume_text = """
    Alice Johnson
    alice@example.com
    +1-234-567-8900
    Senior Engineer
    Skills: Python, SQL
    Experience:
    Senior Engineer at Example Co (2021-Present)
    Built APIs and data services.
    """

    with patch("core.config.get_ai_service", return_value=FakeAIService()):
        profile = parse_candidate_profile(resume_text)

    assert profile["email"] == "alice@example.com"
    assert profile["candidate_name"] == "Alice Johnson"
    assert "AWS" in profile["skills"]
    assert profile["years_experience"] < 20


def test_ai_fit_cannot_override_deterministic_score(monkeypatch):
    from core.config import config
    monkeypatch.setattr(config, "has_any_provider", lambda: True)

    class FakeAIService:
        def generate_json(self, prompt, system_prompt):
            return {
                "fit_score": 99,
                "shortlist_recommendation": "Strong Hire",
                "hiring_confidence": "High",
                "factor_breakdown": {
                    "skill_match": 99,
                    "experience_match": 99,
                    "domain_relevance": 99,
                    "education_match": 99,
                    "seniority_match": 99
                },
                "skills_match": {},
                "matched_keywords": ["fake"],
                "missing_keywords": [],
                "missing_must_haves": [],
                "key_strengths": ["Fake"],
                "gaps": [],
                "score_rationale": "AI says perfect.",
                "auth_data": {},
                "risk_data": {},
                "deep_probes": [],
                "technical_analysis": [],
                "behavioral_analysis": [],
                "outreach_email_draft": "",
                "overall_reasoning": ""
            }

    profile = {
        "candidate_name": "Jane Smith",
        "email": "jane@example.com",
        "years_experience": 1,
        "current_role": "Junior Developer",
        "education": [],
        "skills": ["HTML"],
        "experience": [],
        "projects": [],
        "certifications": [],
        "achievements": []
    }
    jd = "Need a senior machine learning engineer with Python, SQL, AWS, and 6 years of experience."
    template = get_template("machine_learning")

    with patch("core.config.get_ai_service", return_value=FakeAIService()):
        fit_data = score_candidate_fit(profile, jd, template)

    assert fit_data["fit_score"] < 70
    assert fit_data["shortlist_recommendation"] in ["Maybe", "Reject"]
    assert "python" in fit_data["missing_keywords"]
