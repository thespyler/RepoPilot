import asyncio
from google import genai
from backend.config import GEMINI_API_KEY, GEMINI_MODEL

async def main():
    client = genai.Client(api_key=GEMINI_API_KEY)

    response = await client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents="Say hello. You are RepoPilot."
    )

    print(response.text)

if __name__ == "__main__":
    asyncio.run(main())