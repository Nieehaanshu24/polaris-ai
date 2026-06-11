import logging
import openai
from .base import AIProvider

logger = logging.getLogger("polaris.ai.nvidia")


class NvidiaProvider(AIProvider):
    """Nvidia provider using Nemotron 3 Ultra 550B via NIM."""

    MODEL_NAME = "nvidia/nemotron-3-ultra-550b-a55b" # Precise model from user

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        self.client = openai.OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key,
            max_retries=0,
            timeout=15.0,
        )

    def health_check(self) -> bool:
        try:
            self.client.chat.completions.create(
                model=self.MODEL_NAME,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
                timeout=10.0,
            )
            return True
        except Exception as e:
            err_msg = str(e).lower()
            if "401" in err_msg or "403" in err_msg or "invalid" in err_msg:
                raise ValueError(f"Nvidia Authentication Error: {err_msg[:100]}")
            if "429" in err_msg or "rate" in err_msg:
                raise ValueError("Nvidia Rate Limit Exhausted")
            raise ValueError(f"Nvidia Connectivity Error: {err_msg[:100]}")

    def generate(self, prompt: str, system_prompt: str = None, is_json: bool = True) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        kwargs = {
            "model": self.MODEL_NAME,
            "messages": messages,
            "temperature": 0.0,
            "max_tokens": 4096,
        }
        if is_json:
            kwargs["response_format"] = {"type": "json_object"}

        try:
            response = self.client.chat.completions.create(timeout=15.0, **kwargs)
            return response.choices[0].message.content
        except openai.RateLimitError as e:
            logger.error(f"[Nvidia] Rate Limit Exhausted: {e}")
            raise PermissionError("RATE_LIMIT")
        except openai.AuthenticationError as e:
            logger.error(f"[Nvidia] Authentication Error: {e}")
            raise PermissionError("AUTH_ERROR: Invalid Nvidia Key")
        except Exception as e:
            logger.error(f"[Nvidia] Unexpected Error: {e}")
            raise RuntimeError(f"API_ERROR: {e}")
