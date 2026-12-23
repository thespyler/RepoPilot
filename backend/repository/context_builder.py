
from backend.repository.scanner import scan_repository
from backend.repository.reader import read_file


MAX_FILES = 40
MAX_TOTAL_CHARS = 60000


def build_repository_context(repo_path: str) -> str:

    files = scan_repository(repo_path)

    context = []
    total_chars = 0

    for file_path in files:

        if len(context) >= MAX_FILES:
            break

        try:
            content = read_file(repo_path, file_path)

            remaining = MAX_TOTAL_CHARS - total_chars

            if remaining <= 0:
                break

            content = content[:remaining]

            context.append(
                f"\n\n{'=' * 60}\n"
                f"FILE: {file_path}\n"
                f"{'=' * 60}\n"
                f"{content}"
            )

            total_chars += len(content)

        except (ValueError, UnicodeDecodeError, OSError):
            continue

    return "\n".join(context)
