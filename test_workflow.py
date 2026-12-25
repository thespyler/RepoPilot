
import asyncio

from backend.graph.workflow import workflow


async def main():

    initial_state = {
        "repo_path": r"C:\Users\Lenovo\Desktop\repopilot",
        "question": "Analyze this repository",
    }

    print("Starting RepoPilot workflow...\n")

    result = await workflow.ainvoke(initial_state)

    print("=" * 60)
    print("TECHNICAL ANALYSIS")
    print("=" * 60)
    print(result["analysis"])

    print("\n" + "=" * 60)
    print("CODE REVIEW")
    print("=" * 60)
    print(result["review_report"])

    print("\n" + "=" * 60)
    print("CONSOLIDATED ENGINEERING REPORT")
    print("=" * 60)
    print(result["final_response"])

    print("\n" + "=" * 60)
    print("FILES INCLUDED IN CONTEXT")
    print("=" * 60)
    print(result["repository_context"][:2000])


if __name__ == "__main__":
    asyncio.run(main())
    