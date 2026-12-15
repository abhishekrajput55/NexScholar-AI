"""The only file that talks to the AI provider."""
from google import genai


class LLMError(Exception):
    """A readable error for the screen."""


class GeminiClient:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise LLMError("No API key found. Add GEMINI_API_KEY to your .env file.")
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def generate(self, prompt: str) -> str:
        if not prompt.strip():
            raise LLMError("Please type a question first.")
        try:
            interaction = self.client.interactions.create(
                model=self.model, input=prompt, store=False
            )
        except Exception as error:
            raise LLMError(f"Gemini request failed: {error}") from error
        return interaction.output_text or "Gemini returned an empty answer."