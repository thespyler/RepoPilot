
from pathlib import Path

from backend.repository.scanner import scan_repository
from backend.repository.reader import read_file


MAX_FILES = 40
MAX_TOTAL_CHARS = 60000
MAX_FILE_CHARS = 10000


# Files that provide useful project-level context.
ROOT_PRIORITY_FILES = {
    "readme.md": 1,
    "pyproject.toml": 2,
    "requirements.txt": 2,
    "pipfile": 2,
    "package.json": 2,
    "cargo.toml": 2,
    "go.mod": 2,
    "pom.xml": 2,
    "dockerfile": 2,
    "docker-compose.yml": 2,
    "docker-compose.yaml": 2,
}
# Directory-based priorities.
DIRECTORY_PRIORITIES = {
    "api": 3,
    "agents": 3,
    "graph": 3,
    "services": 3,
    "repository": 3,
    "database": 4,
    "models": 4,
    "tests": 5,
}


def get_file_priority(file_path: str) -> int:
    """
    Lower numbers indicate higher priority.
    """

    path = Path(file_path)
    name = path.name.lower()

    # Project configuration and documentation.
    if name in ROOT_PRIORITY_FILES:
        return ROOT_PRIORITY_FILES[name]

    # Application entry points.
    if name in {
        "main.py",
        "app.py",
        "manage.py",
        "server.py",
    }:
        return 2

    # Important configuration files.
    if name in {
        "config.py",
        "settings.py",
        ".env.example",
    }:
        return 3

    # Directory-based priority.
    for part in path.parts[:-1]:
        if part.lower() in DIRECTORY_PRIORITIES:
            return DIRECTORY_PRIORITIES[part.lower()]

    # Other source files.
    return 6


def build_repository_context(repo_path: str) -> str:

    files = scan_repository(repo_path)
    if not files:
        return ""
    # Process important files first.
    files.sort(
        key=lambda file: (
            get_file_priority(file),
            file.lower()
        )
    )

    context = []
    total_chars = 0

    included_files = 0
    skipped_files = 0
    truncated_files = 0

    for file_path in files:

        if included_files >= MAX_FILES:
            break

        try:
            content = read_file(repo_path, file_path)

        except (ValueError, UnicodeDecodeError, OSError):
            skipped_files += 1
            continue

        remaining = MAX_TOTAL_CHARS - total_chars

        if remaining <= 0:
            break

        # Reserve space for file headers and metadata.
        header = (
            f"\n\n{'=' * 60}\n"
            f"FILE: {file_path}\n"
            f"{'=' * 60}\n"
        )

        header_budget = remaining - len(header)

        if header_budget <= 0:
            break

        file_budget = min(MAX_FILE_CHARS, header_budget)

        warning = "\n\n[WARNING: FILE CONTENT TRUNCATED]"

        original_length = len(content)

        if original_length > file_budget:
            if file_budget <= len(warning):
                break

            content_limit = file_budget - len(warning)

            content = content[:content_limit] + warning
            truncated_files += 1

        entry = header + content

        if len(entry) > remaining:
            break

        context.append(entry)

        total_chars += len(entry)
        included_files += 1

    # Context metadata helps agents understand coverage.
    metadata = f"""
{'=' * 60}
REPOSITORY CONTEXT METADATA
{'=' * 60}

Files discovered: {len(files)}
Files included: {included_files}
Files skipped: {skipped_files}
Files truncated: {truncated_files}
Character budget: {MAX_TOTAL_CHARS}
Characters used: {total_chars}

IMPORTANT:
This context may not contain every file in the repository.
Some files may have been excluded or truncated.
Do not assume that missing functionality does not exist.
Do not claim to have inspected files that are not included.
{'=' * 60}
"""

    return metadata + "\n".join(context)
