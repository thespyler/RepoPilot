import asyncio

from backend.repository.context_builder import build_repository_context
from backend.agents.reviewer import CodeReviewerAgent


async def main():

    repo_path = r"C:\Users\Lenovo\Desktop\repopilot"

    context = build_repository_context(repo_path)

    reviewer = CodeReviewerAgent()

    report = await reviewer.review(context)

    print("\nCODE REVIEW REPORT")
    print("=" * 60)
    print(report)


if __name__ == "__main__":
    asyncio.run(main())