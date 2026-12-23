
from google import genai
from google.genai import types

from backend.config import GEMINI_API_KEY, GEMINI_MODEL


SYSTEM_INSTRUCTION = """
You are RepoPilot, an intelligent AI coding assistant.

Your responsibilities:
- Analyze software repositories.
- Understand project structure.
- Identify bugs and potential issues.
- Explain code clearly.
- Suggest improvements.
- Provide technically accurate recommendations.

Never claim to have inspected files that were not provided.
"""


class AIService:

    def __init__(self):
        self.client = genai.Client(api_key=GEMINI_API_KEY)

    async def generate_response(self, prompt: str) -> str:

        response = await self.client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2,
                max_output_tokens=4096,
            ),
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        return response.text
