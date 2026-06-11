import logging
from google import genai
from google.genai import types
from google.genai.errors import APIError
from .base import AIProvider

logger = logging.getLogger("polaris.ai.gemini")


class GeminiProvider(AIProvider):
    """Google Gemini provider using Gemini 2.0 Flash."""

    MODEL_NAME = "gemini-2.0-flash"

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        self.client = genai.Client(api_key=self.api_key, http_options={'timeout': 35.0})

    def health_check(self) -> bool:
        try:
            self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents="ping",
            )
            return True
        except Exception as e:
            err_msg = str(e)
            if "404" in err_msg or "resource_exhausted" in err_msg.lower() or "quota" in err_msg.lower() or "api_key" in err_msg.lower():
                raise ValueError(f"Gemini Health Check Failed: {err_msg[:100]}")
            raise ValueError(f"Gemini Connectivity Error: {err_msg[:100]}")

    def generate(self, prompt: str, system_prompt: str = None, is_json: bool = True) -> str:
        gen_config = types.GenerateContentConfig(
            temperature=0.0,
            max_output_tokens=4096,
        )
        if is_json:
            gen_config.response_mime_type = "application/json"

        if system_prompt:
            gen_config.system_instruction = system_prompt

        try:
            response = self.client.models.generate_content(
                model=self.MODEL_NAME,
                contents=prompt,
                config=gen_config,
            )
            return response.text
        except APIError as e:
            err_msg = str(e).lower()
            if "429" in err_msg or "resource_exhausted" in err_msg or "quota" in err_msg:
                logger.error(f"[Gemini] Rate Limit Exhausted: {e}")
                raise PermissionError("RATE_LIMIT")
            if "403" in err_msg or "401" in err_msg or "invalid" in err_msg:
                logger.error(f"[Gemini] Authentication Error: {e}")
                raise PermissionError("AUTH_ERROR: Invalid Gemini Key")
            logger.error(f"[Gemini] API Error: {e}")
            raise RuntimeError(f"API_ERROR: {e}")
        except Exception as e:
            logger.error(f"[Gemini] Unexpected Error: {e}")
            raise RuntimeError(f"Unexpected Error: {e}")
