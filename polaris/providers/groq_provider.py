import logging
import groq
from .base import AIProvider

logger = logging.getLogger("polaris.ai.groq")


class GroqProvider(AIProvider):
    """Groq Cloud provider using Llama 3.3 70B."""

    MODEL_NAME = "llama-3.3-70b-versatile"

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        self.client = groq.Groq(api_key=self.api_key)

    def health_check(self) -> bool:
        try:
            self.client.chat.completions.create(
                model=self.MODEL_NAME,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
                timeout=35.0,
            )
            return True
        except Exception as e:
            err_msg = str(e)
            if "401" in err_msg or "403" in err_msg or "invalid" in err_msg.lower():
                raise ValueError(f"Groq Authentication Error: {err_msg[:100]}")
            if "429" in err_msg or "rate" in err_msg.lower():
                raise ValueError("Groq Rate Limit Exhausted")
            raise ValueError(f"Groq Connectivity Error: {err_msg[:100]}")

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
            response = self.client.chat.completions.create(timeout=35.0, **kwargs)
            return response.choices[0].message.content
        except groq.RateLimitError as e:
            logger.error(f"[Groq] Rate Limit Exhausted: {e}")
            raise PermissionError("RATE_LIMIT")
        except groq.AuthenticationError as e:
            logger.error(f"[Groq] Authentication Error: {e}")
            raise PermissionError("AUTH_ERROR: Invalid Groq Key")
        except Exception as e:
            logger.error(f"[Groq] Unexpected Error: {e}")
            raise RuntimeError(f"API_ERROR: {e}")
