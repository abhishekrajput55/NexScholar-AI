"""The only file that talks to the AI provider."""
import re

from google import genai

from modules.sanitizer import clean_output


class LLMError(Exception):
    """A readable error for the screen."""


class GeminiClient:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise LLMError("No API key found. Add GEMINI_API_KEY to your .env file.")
        self.api_key = api_key
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def _hide_key(self, message: str) -> str:
        """Never let the API key appear in an error message."""
        if self.api_key:
            message = message.replace(self.api_key, "[hidden]")
        return re.sub(r"AIza[0-9A-Za-z_-]{35}", "[hidden]", message)

    def generate(self, prompt: str) -> str:
        if not prompt.strip():
            raise LLMError("Please type a question first.")
        try:
            interaction = self.client.interactions.create(
                model=self.model, input=prompt, store=False
            )
        except Exception as error:
            raise LLMError(f"Gemini request failed: {self._hide_key(str(error))}") from error
        return clean_output(interaction.output_text or "Gemini returned an empty answer.")