from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

from main import app
from services.matching import score_candidate_fit
from role_templates import get_template
from services.scoring import harden_json, apply_explainability_and_hybrid_scoring


client = TestClient(app)


def test_harden_json_defaults_and_normalizes_recommendation():
    result = harden_json({"overall_score": "95", "shortlist_recommendation": "Hire"}, "John_Doe_Resume.pdf")

    assert result["candidate_name"] == "John_Doe_Resume"
    assert result["overall_score"] == 95
    assert result["email"] == "N/A"
    assert result["shortlist_recommendation"] == "Hire"
    assert result["authenticity_score"] == 100
    assert "ml_data_science" in result["skills_match"]


def test_local_heuristic_signals(monkeypatch):
    from core.config import config
    monkeypatch.setattr(config, "has_any_provider", lambda: False)

    jd = "We need experience with Python, Machine Learning, and cloud platforms."
    profile = {
        "skills": ["Python", "Cloud Platforms"],
        "years_experience": 5,
        "experience": []
    }

    result = score_candidate_fit(profile, jd, get_template("general"))
    assert "python" in result["matched_keywords"]
    assert "cloud" in result["matched_keywords"]
    assert "machine" in result["missing_keywords"]
    assert result["years_experience"] == 5


def test_backend_derives_confidence_and_evidence_summary():
    data = {
        "overall_score": 80,
        "shortlist_recommendation": "Strong Hire",
        "technical_analysis": [{"skill": "Python", "evidence": "Built Python pipelines"}],
        "deep_probes": [{"claim": "Built pipelines"}],
        "decision_factors": [{"factor": "Python", "present": True}],
    }
    local = {
        "matches": ["python", "cloud"],
        "missing": ["spark"],
        "estimated_years": 5,
        "keyword_match_rate": 0.66,
    }
    auth = {"rule_based_authenticity": 90, "rule_flags": []}
    fit = {"fit_score": 75, "hiring_confidence": "High", "factor_breakdown": {}}

    result = apply_explainability_and_hybrid_scoring(
        data,
        local,
        auth,
        fit,
        "Built Python pipelines with 30% latency reduction over 5 years.",
        "Need Python, cloud, and Spark.",
    )

    assert result["decision_confidence"] > 0
    assert result["confidence_basis"]
    assert result["evidence_summary"]["keyword_coverage"] == 67
    assert result["score_explainability"]["overall_score"]["value"] == result["overall_score"]


def test_evidence_summary_uses_matched_keyword_fallback_keys():
    data = {
        "technical_analysis": [],
        "deep_probes": [],
        "decision_factors": [],
    }
    local = {
        "matched_keywords": ["python", "sql", "docker"],
        "missing_keywords": ["spark"],
        "estimated_years": 4,
    }
    auth = {"rule_based_authenticity": 88, "rule_flags": []}
    fit = {"fit_score": 72, "hiring_confidence": "Medium", "factor_breakdown": {}}

    result = apply_explainability_and_hybrid_scoring(
        data,
        local,
        auth,
        fit,
        "Python SQL Docker with 20% latency reduction.",
        "Need Python SQL Docker and Spark.",
    )

    assert result["evidence_summary"]["keyword_coverage"] == 75


def test_cors_headers():
    cors_classes = [m.cls for m in app.user_middleware]
    assert CORSMiddleware in cors_classes


def test_batch_screening_flow():
    import io
    dummy_resume1 = io.BytesIO(b"John Doe\njohn@example.com\n5 years of Python experience.")
    dummy_resume1.name = "John_Doe_Resume.txt"
    dummy_resume2 = io.BytesIO(b"Jane Doe\njane@example.com\n8 years of React experience.")
    dummy_resume2.name = "Jane_Doe_Resume.txt"

    response = client.post(
        "/api/screen/batch",
        files=[
            ("files", ("John_Doe_Resume.txt", dummy_resume1, "text/plain")),
            ("files", ("Jane_Doe_Resume.txt", dummy_resume2, "text/plain"))
        ],
        data={"template_id": "general", "jd": "Need Python or React developer."}
    )

    assert response.status_code == 200
    data = response.json()
    assert "batch_id" in data
    assert data["total"] == 2
    assert data["status"] == "processing"

    batch_id = data["batch_id"]
    
    # Check status endpoint
    status_response = client.get(f"/api/screen/batch/{batch_id}/status")
    assert status_response.status_code == 200
    status_data = status_response.json()
    assert status_data["batch_id"] == batch_id
    assert status_data["total"] == 2
    assert len(status_data["resumes"]) == 2
