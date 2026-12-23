
import asyncio

from backend.repository.context_builder import build_repository_context
from backend.ai_service import AIService


async def main():

    repo_path = "."

    print("Scanning repository...")

    context = build_repository_context(repo_path)

    print(f"Repository context generated: {len(context)} characters")

    ai_service = AIService()

    prompt = f"""
    You are RepoPilot, an AI software engineer.

    Analyze the following repository context.

    REPOSITORY CONTEXT:
    {context}

    USER QUESTION:
    Explain the architecture of this project.
    Identify its main components and explain how they interact.
    """

    print("\nAsking Gemini to analyze the repository...\n")

    answer = await ai_service.generate_response(prompt)

    print("=" * 60)
    print("REP​​OPILOT ANALYSIS")
    print("=" * 60)

    print(answer)


if __name__ == "__main__":
    asyncio.run(main())
