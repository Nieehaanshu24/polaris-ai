from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class AIProvider(ABC):
    def __init__(self, api_key: str):
        self.api_key = api_key

    @abstractmethod
    def health_check(self) -> bool:
        """Pings the API to ensure the key and network are valid."""
        pass

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None, is_json: bool = True) -> str:
        """Sends the prompt to the model and returns the raw string response."""
        pass

    def validate_response(self, raw_response: str) -> Dict[str, Any]:
        """
        Parses and validates the JSON response.
        Raises ValueError if invalid.
        """
        import json
        import re

        if not raw_response:
            raise ValueError("Empty response from provider.")

        text = raw_response.strip()

        # Remove markdown code blocks if the model hallucinates them
        text = re.sub(r"^```(?:json)?", "", text, flags=re.IGNORECASE).strip()
        text = re.sub(r"```$", "", text).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            # Fallback simple repair attempt (e.g. truncated json)
            if not text.endswith("}"):
                text += "\n}"
                try:
                    return json.loads(text)
                except:
                    pass
            raise ValueError(f"Invalid JSON format. Parse Error: {e}\nRaw output: {raw_response[:200]}")
