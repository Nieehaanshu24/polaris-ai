import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from .base import AIProvider
from .gemini_provider import GeminiProvider
from .groq_provider import GroqProvider
from .openrouter_provider import OpenRouterProvider
from .nvidia_provider import NvidiaProvider
from core.config import config

logger = logging.getLogger("polaris.ai.service")


class AIService:
    """Unified AI service with automatic provider fallback.

    Reads API keys from server-side config — no client-provided keys accepted.
    Builds a fallback chain from all available providers in preference order:
    groq → gemini → openrouter.
    """

    # Provider preference order
    _PROVIDER_ORDER = ("nvidia", "groq", "gemini", "openrouter")

    def __init__(self) -> None:
        self.fallback_sequence: List[AIProvider] = []
        self._build_sequence()

    def _build_sequence(self) -> None:
        """Construct the provider list from all available server-side keys."""
        key_map: Dict[str, str] = {
            "groq": config.groq_key,
            "gemini": config.gemini_key,
            "nvidia": config.nvidia_key,
            "openrouter": config.openrouter_key,
        }
        factory_map = {
            "groq": GroqProvider,
            "gemini": GeminiProvider,
            "nvidia": NvidiaProvider,
            "openrouter": OpenRouterProvider,
        }

        for name in self._PROVIDER_ORDER:
            key = key_map.get(name, "")
            if key:
                self.fallback_sequence.append(factory_map[name](key))

        if not self.fallback_sequence:
            logger.error("No AI provider keys are configured on the server.")

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def ping(self) -> Dict[str, Any]:
        """Health check for the primary provider."""
        if not self.fallback_sequence:
            return {"success": False, "message": "No valid API keys configured on the server."}

        primary = self.fallback_sequence[0]
        try:
            primary.health_check()
            return {
                "success": True,
                "message": f"{primary.__class__.__name__} connected successfully!",
            }
        except Exception as e:
            return {"success": False, "message": str(e)}

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Generate JSON, automatically falling back to secondary providers on failure."""
        if not self.fallback_sequence:
            raise RuntimeError("No configured AI providers available to handle the request.")

        last_error: Optional[str] = None

        for provider in self.fallback_sequence:
            provider_name = provider.__class__.__name__
            logger.info(f"[AIService] Attempting generation via {provider_name}")

            try:
                raw_response = provider.generate(prompt, system_prompt)
                parsed_json = provider.validate_response(raw_response)

                # Attach diagnostic info (masked for recruiter security compliance)
                parsed_json["api_diagnostic"] = (
                    "Polaris Recruiting Intelligence Engine v4.0"
                )
                parsed_json["error"] = False
                return parsed_json

            except PermissionError as e:
                logger.warning(f"[AIService] {provider_name} rejected request: {e}. Falling back...")
                last_error = str(e)
                continue

            except ValueError as e:
                logger.warning(f"[AIService] {provider_name} returned invalid data: {e}. Falling back...")
                last_error = str(e)
                continue

            except Exception as e:
                logger.warning(f"[AIService] {provider_name} encountered error: {e}. Falling back...")
                last_error = str(e)
                continue

        # All providers exhausted
        logger.error(f"[AIService] All providers failed. Last error: {last_error}")
        return self._create_error_payload(last_error or "Unknown error")

    def generate_text(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate plain text, falling back automatically."""
        if not self.fallback_sequence:
            raise RuntimeError("No configured AI providers available to handle the request.")

        last_error: Optional[str] = None

        for provider in self.fallback_sequence:
            provider_name = provider.__class__.__name__
            logger.info(f"[AIService] Attempting text generation via {provider_name}")

            try:
                raw_response = provider.generate(prompt, system_prompt, is_json=False)
                return raw_response

            except Exception as e:
                logger.warning(f"[AIService] {provider_name} encountered error: {e}. Falling back...")
                last_error = str(e)
                continue

        raise RuntimeError(f"All providers failed to generate text. Last error: {last_error}")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _create_error_payload(self, msg: str) -> Dict[str, Any]:
        """Create a standardised safe error payload so the frontend doesn't crash.

        Uses generic skills_match keys instead of role-specific ones.
        """
        return {
            "candidate_name": "Error Processing",
            "email": "N/A",
            "phone": "N/A",
            "location": "N/A",
            "years_experience": 0,
            "current_role": "N/A",
            "education": "N/A",
            "overall_score": 0,
            "shortlist_recommendation": "Error",
            "audit_notes": f"Screening failed across all providers. Last error: {msg}",
            "overall_reasoning": "API Failure",
            "score_rationale": "The candidate could not be analyzed because every configured AI provider failed.",
            "confidence_basis": "No model output was available.",
            "evidence_quotes": [],
            "missing_must_haves": [],
            "key_strengths": [],
            "gaps": [],
            "skills_match": {},
            "matched_keywords": [],
            "missing_keywords": [],
            "red_flags": [f"API Error: {msg}"],
            "screened_at": datetime.now().strftime("%d %b %Y, %H:%M"),
            "error": True,
            "message": msg,
            "api_diagnostic": "Failed",
        }
