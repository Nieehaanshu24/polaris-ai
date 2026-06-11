import providers.service as service_module
from providers.service import AIService


def test_ai_service_reports_missing_keys(monkeypatch):
    monkeypatch.setattr(service_module.config, "gemini_key", "")
    monkeypatch.setattr(service_module.config, "groq_key", "")
    monkeypatch.setattr(service_module.config, "openrouter_key", "")

    service = AIService()

    assert service.fallback_sequence == []
    assert service.ping()["success"] is False
