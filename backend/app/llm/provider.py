
from typing import Protocol

from google import genai
from google.genai import types

from app.core.config import settings


class LLMProvider(Protocol):
    def generate(self, prompt: str) -> str:
        ...


class GeminiProvider:
    def __init__(self):
        if not settings.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is missing")

        self.client = genai.Client(
            api_key=settings.gemini_api_key
        )

    def generate(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                response_mime_type="application/json",
                max_output_tokens=3000,
            ),
        )

        if not response.text:
            raise RuntimeError("AI returned an empty response")

        return response.text


def get_llm_provider() -> LLMProvider:
    return GeminiProvider()
