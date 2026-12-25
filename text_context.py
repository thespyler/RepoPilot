
import asyncio

from backend.graph.workflow import workflow


async def main():

    initial_state = {
        "repo_path": r"C:\Users\Lenovo\Desktop\repopilot",
        "question": "Analyze this repository",

        "repository_context": "",

        "analysis": "",
        "debugging_report": "",
        "review_report": "",

        "final_response": "",
    }

    print("Starting RepoPilot workflow...\n")

    result = await workflow.ainvoke(initial_state)

    print("=" * 60)
    print("REPOSITORY ANALYSIS")
    print("=" * 60)

    print(result["analysis"])

    print("\n" + "=" * 60)
    print("FILES INCLUDED IN CONTEXT")
    print("=" * 60)

    print(result["repository_context"][:2000])


if __name__ == "__main__":
    asyncio.run(main())
