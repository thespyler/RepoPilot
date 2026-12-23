
from pathlib import Path

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
    ".vscode",
    "dist",
    "build",
}

IGNORED_FILES = {
    ".env",
    ".DS_Store",
}

def scan_repository(repo_path: str) -> list[str]:

    root = Path(repo_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Invalid repository directory")

    files = []

    for path in root.rglob("*"):

        if not path.is_file():
            continue

        relative_path = path.relative_to(root)

        if any(part in IGNORED_DIRECTORIES
               for part in relative_path.parts):
            continue

        if path.name in IGNORED_FILES:
            continue

        files.append(str(relative_path))

    return sorted(files)
