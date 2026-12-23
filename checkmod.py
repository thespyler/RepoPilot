import asyncio
from google import genai
from google.genai.errors import ServerError
from backend.config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

async def main():
    for attempt in range(3):
        try:
            response = await client.aio.models.generate_content(
                model=GEMINI_MODEL,
                contents="Analyze a Python repository and identify potential bugs."
            )

            print("\nGemini response:\n")
            print(response.text)
            return

        except ServerError as e:
            print(f"Attempt {attempt + 1} failed: {e}")

            if attempt < 2:
                await asyncio.sleep(5 * (attempt + 1))

    print("Gemini is temporarily unavailable. Try again later.")

if __name__ == "__main__":
    asyncio.run(main())