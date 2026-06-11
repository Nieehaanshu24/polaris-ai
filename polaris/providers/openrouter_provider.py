import logging
import openai
from .base import AIProvider

logger = logging.getLogger("polaris.ai.openrouter")


class OpenRouterProvider(AIProvider):
    """OpenRouter provider using Llama 3.3 70B Instruct."""

    MODEL_NAME = "meta-llama/llama-3.3-70b-instruct"

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        self.client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=self.api_key,
        )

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
            err_msg = str(e).lower()
            if "401" in err_msg or "403" in err_msg or "invalid" in err_msg:
                raise ValueError(f"OpenRouter Authentication Error: {err_msg[:100]}")
            if "429" in err_msg or "rate" in err_msg:
                raise ValueError("OpenRouter Rate Limit Exhausted")
            raise ValueError(f"OpenRouter Connectivity Error: {err_msg[:100]}")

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
        except openai.RateLimitError as e:
            logger.error(f"[OpenRouter] Rate Limit Exhausted: {e}")
            raise PermissionError("RATE_LIMIT")
        except openai.AuthenticationError as e:
            logger.error(f"[OpenRouter] Authentication Error: {e}")
            raise PermissionError("AUTH_ERROR: Invalid OpenRouter Key")
        except Exception as e:
            logger.error(f"[OpenRouter] Unexpected Error: {e}")
            raise RuntimeError(f"API_ERROR: {e}")
