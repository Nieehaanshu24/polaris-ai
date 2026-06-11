import os
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("polaris.config")


class Config:
    """Central configuration loaded from environment variables."""

    def __init__(self) -> None:
        # AI provider keys (server-side only)
        self.gemini_key: str = os.getenv("GEMINI_API_KEY", "").strip()
        self.groq_key: str = os.getenv("GROQ_API_KEY", "").strip()
        self.openrouter_key: str = os.getenv("OPENROUTER_API_KEY", "").strip()
        self.openai_key: str = os.getenv("OPENAI_API_KEY", "").strip()
        self.nvidia_key: str = os.getenv("NVIDIA_API_KEY", "").strip()

        # Auth
        self.jwt_secret: str = os.getenv(
            "JWT_SECRET", "polaris-dev-secret-change-in-production"
        )
        self.jwt_algorithm: str = "HS256"
        self.jwt_expiry_hours: int = 24

    # ------------------------------------------------------------------
    # Provider helpers
    # ------------------------------------------------------------------
    def get_default_provider(self) -> str | None:
        """Return the best available provider name based on configured env keys.

        Preference order: groq > gemini > nvidia > openrouter.
        Returns None if no keys are configured.
        """
        if self.groq_key:
            return "groq"
        if self.gemini_key:
            return "gemini"
        if self.nvidia_key:
            return "nvidia"
        if self.openrouter_key:
            return "openrouter"
        return None

    def has_any_provider(self) -> bool:
        """Return True if at least one AI provider key is configured."""
        return bool(self.groq_key or self.gemini_key or self.openrouter_key or self.nvidia_key)

    # ------------------------------------------------------------------
    # Startup validation
    # ------------------------------------------------------------------
    def validate_startup(self) -> None:
        logger.info("=== Environment Configuration ===")

        if self.gemini_key:
            logger.info("[OK] Gemini API configured")
        else:
            logger.warning("[MISSING] GEMINI_API_KEY")

        if self.groq_key:
            logger.info("[OK] Groq API configured")
        else:
            logger.warning("[MISSING] GROQ_API_KEY")

        if self.openrouter_key:
            logger.info("[OK] OpenRouter API configured")
        else:
            logger.warning("[MISSING] OPENROUTER_API_KEY")
            
        if self.nvidia_key:
            logger.info("[OK] NVIDIA API configured")
        else:
            logger.warning("[MISSING] NVIDIA_API_KEY")

        default = self.get_default_provider()
        if default:
            logger.info(f"[DEFAULT] Primary provider: {default}")
        else:
            logger.error("[CRITICAL] No AI provider keys configured!")

        logger.info("=================================")


config = Config()


def get_ai_service():
    """Factory that creates an AIService using server-side keys only.

    Convenience import so callers can do:
        from core.config import get_ai_service
        svc = get_ai_service()
    """
    from providers.service import AIService

    return AIService()
