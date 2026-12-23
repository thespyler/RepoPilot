
import asyncio

from backend.agents.analyst import AnalystAgent
from backend.repository.context_builder import build_repository_context


async def main():

    repo_path = "."

    print("Building repository context...")

    context = build_repository_context(repo_path)

    print("Context generated.")
    print("Context length:", len(context))

    print("\nRunning Analyst Agent...\n")

    analyst = AnalystAgent()

    result = await analyst.analyze(context)

    print("\n========== ANALYSIS ==========\n")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
