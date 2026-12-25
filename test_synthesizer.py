
import asyncio

from backend.agents.synthesizer import SynthesizerAgent


async def main():

    synthesizer = SynthesizerAgent()

    analysis = """
    RepoPilot is a FastAPI application using LangGraph
    and Gemini. It has AnalystAgent and CodeReviewerAgent.
    """

    review_report = """
    The API does not currently implement authentication.
    Root-level test scripts contain hardcoded paths.
    Repository context is limited to 60000 characters.
    """

    result = await synthesizer.synthesize(
        analysis=analysis,
        review_report=review_report
    )

    print("\nCONSOLIDATED ENGINEERING REPORT")
    print("=" * 60)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
