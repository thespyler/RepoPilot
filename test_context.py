
from pathlib import Path

from backend.repository.context_builder import (
    build_repository_context,
    MAX_FILES,
    MAX_TOTAL_CHARS,
    MAX_FILE_CHARS,
)

from backend.repository.context_builder import build_repository_context

REPO_PATH = r"C:\Users\Lenovo\Desktop\repopilot"

context = build_repository_context(REPO_PATH)

print("Context generated successfully")
print("Actual context length:", len(context))
print("Within 60,000 limit:", len(context) <= 60000)

assert len(context) <= 60000, "Context exceeds the character budget"

def main():

    repo_path = Path(__file__).parent.resolve()

    print("=" * 60)
    print("REPOPILOT CONTEXT BUILDER TEST")
    print("=" * 60)

    print(f"\nRepository: {repo_path}")

    try:
        context = build_repository_context(str(repo_path))

    except Exception as error:
        print(f"\nERROR: {error}")
        return

    print("\nCONTEXT GENERATED SUCCESSFULLY")
    print("=" * 60)

    print(context)

    print("\n" + "=" * 60)
    print("VALIDATION")
    print("=" * 60)

    # Extract included files.
    included_files = [
        line[6:]
        for line in context.splitlines()
        if line.startswith("FILE: ")
    ]

    print(f"\nFiles included: {len(included_files)}")
    print(f"Maximum files: {MAX_FILES}")

    print(
        f"Total context characters: {len(context)}"
    )

    print(f"Maximum character budget: {MAX_TOTAL_CHARS}")

    print(
        f"Per-file character limit: {MAX_FILE_CHARS}"
    )

    # Basic assertions.
    assert len(included_files) <= MAX_FILES, (
        "File limit exceeded"
    )

    assert len(context) <= MAX_TOTAL_CHARS + 1000, (
        "Context size unexpectedly exceeds budget"
    )

    assert "REPOSITORY CONTEXT METADATA" in context, (
        "Context metadata missing"
    )

    assert "IMPORTANT:" in context, (
        "Context instructions missing"
    )

    # Verify important files appear when available.
    important_files = [
        "README.md",
        "backend/ai_service.py",
        "backend/agents/analyst.py",
        "backend/agents/reviewer.py",
    ]

    print("\nIMPORTANT FILE CHECKS")

    for file_path in important_files:

        found = any(
            included == file_path
            for included in included_files
        )

        status = "FOUND" if found else "NOT INCLUDED"

        print(f"{file_path}: {status}")

    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)


if __name__ == "__main__":
    main()
