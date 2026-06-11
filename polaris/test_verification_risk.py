import pytest
from fastapi.testclient import TestClient
from main import app
from authenticity import compute_verification_details
from services.risk import compute_hiring_risk
from services.interview import get_deterministic_fallback_probes
from role_templates import get_template

client = TestClient(app)

def test_timeline_reasons_and_overlaps():
    profile = {
        "candidate_name": "Test Candidate",
        "years_experience": 10,
        "current_role": "Lead Engineer",
        "skills": ["Python", "SQL"],
        "experience": [
            # Job 1: 2020-2025 (5 years)
            {
                "role": "Lead Engineer",
                "company": "Company A",
                "start_date": "2020",
                "end_date": "2025",
                "description": "Led backend development with Python and SQL. Quantified results by 15%."
            },
            # Job 2: 2021-2024 (Overlap of 3 years)
            {
                "role": "Architect",
                "company": "Company B",
                "start_date": "2021",
                "end_date": "2024",
                "description": "Architected cloud pipelines."
            }
        ]
    }
    
    text = "Lead Engineer at Company A and Architect at Company B."
    details = compute_verification_details(profile, text)
    
    assert details["verification_score"] < 100
    assert "timeline_overlap" in details["verification_reasons"]
    assert "Candidate lists overlapping full-time employment intervals of 2+ years." in details["evidence_missing"]

def test_unexplained_timeline_gaps():
    profile = {
        "candidate_name": "Test Gaps",
        "years_experience": 5,
        "current_role": "Developer",
        "skills": ["React"],
        "experience": [
            {
                "role": "Developer",
                "company": "Company A",
                "start_date": "2018",
                "end_date": "2020",
                "description": "Built React apps."
            },
            # Gap of 3 years: 2020-2023
            {
                "role": "Developer",
                "company": "Company B",
                "start_date": "2023",
                "end_date": "2026",
                "description": "Built React components. Improved speed by 30%."
            }
        ]
    }
    
    details = compute_verification_details(profile, "Developer at Company A and Company B.")
    assert "timeline_gap" in details["verification_reasons"]
    assert "Detected unexplained employment gap of over 1.5 years between roles." in details["evidence_missing"]

def test_hiring_risk_computation():
    profile = {
        "candidate_name": "Risk Candidate",
        "years_experience": 2, # Missing experience vs 8 yrs template
        "current_role": "Developer",
        "skills": ["Python"],
        "experience": []
    }
    fit_data = {
        "factor_breakdown": {
            "domain_relevance": 45, # Mismatch
            "seniority_match": 50 # Mismatch
        },
        "missing_keywords": ["sql", "docker", "kubernetes", "aws", "git"],
        "matched_keywords": ["python"]
    }
    # Verification details has short tenures
    verification_data = {
        "verification_reasons": ["short_average_tenures", "unquantified_experience"]
    }
    template = {
        "min_exp": 8
    }
    
    risk = compute_hiring_risk(profile, fit_data, verification_data, template)
    
    assert risk["hiring_risk_score"] >= 60
    assert risk["hiring_risk_level"] == "High Risk"
    
    factors = [r["factor"] for r in risk["hiring_risk_factors"]]
    assert "Job Hopping" in factors
    assert "Missing Experience" in factors
    assert "Domain Mismatch" in factors
    assert "Critical Skill Gap" in factors

def test_playbook_interview_probes():
    profile = {
        "skills": ["Python", "SQL"],
        "experience": [
            {
                "role": "Developer",
                "company": "Company A",
                "start_date": "2022",
                "end_date": "2026"
            }
        ],
        "projects": [
            {
                "title": "Data Pipeline",
                "technologies": ["Python", "Docker"]
            }
        ]
    }
    
    probes = get_deterministic_fallback_probes(profile)
    # Experience role, project, and matching skill templates
    assert len(probes) >= 3
    claims = [p["claim"] for p in probes]
    assert any("Proficiency in Python programming" in c or "Relational database querying and optimization" in c for c in claims)
    assert any("Professional experience as Developer at Company A" in c for c in claims)
    assert any("Delivery of project: Data Pipeline using Python, Docker" in c for c in claims)

def test_integrated_screen_endpoint_retains_all_verification_keys():
    import io
    from unittest.mock import patch
    
    dummy_resume = io.BytesIO(b"Candidate Name\nEmail: test@example.com\nExperience at Tech Corp.")
    dummy_resume.name = "Candidate_Resume.txt"
    
    with patch("routers.screen.extract_text", return_value="Candidate Name\nEmail: test@example.com\nExperience at Tech Corp."), \
         patch("routers.screen.parse_candidate_profile") as mock_parse:
         
         mock_parse.return_value = {
             "candidate_name": "Candidate Name",
             "email": "test@example.com",
             "phone": "N/A",
             "location": "N/A",
             "years_experience": 5,
             "current_role": "Developer",
             "education": [],
             "skills": ["Python"],
             "experience": [
                 {
                     "role": "Developer",
                     "company": "Tech Corp",
                     "start_date": "2022",
                     "end_date": "2026",
                     "description": "Quantified metrics by 20%."
                 }
             ],
             "projects": [],
             "certifications": [],
             "achievements": []
         }
         
         response = client.post(
             "/api/screen",
             files={"file": ("Candidate_Resume.txt", dummy_resume, "text/plain")},
             data={"template_id": "general", "jd": "Need Python experience."}
         )
         
         assert response.status_code == 200
         data = response.json()
         
         # Assert all verification and hiring risk metrics are present
         assert "hiring_risk_score" in data
         assert "hiring_risk_level" in data
         assert "hiring_risk_factors" in data
         assert "hiring_risk_reasoning" in data
         assert "verification_score" in data
         assert "verification_risk_level" in data
         assert "verification_reasons" in data
         assert "evidence_found" in data
         assert "evidence_missing" in data
