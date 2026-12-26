
import os
from pathlib import Path


SUPPORTED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".cpp", ".c", ".h", ".hpp",
    ".java", ".go", ".rs", ".sql",
    ".html", ".css", ".json", ".md",
    ".yaml", ".yml", ".toml",
}

SUPPORTED_EXTENSIONS.update({
    ".vue",
    ".svelte",
    ".php",
    ".rb",
    ".sh",
    ".bat",
    ".ps1",
    ".xml",
    ".gradle",
    ".graphql",
    ".proto",
    ".tf",
})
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
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".next",
    "coverage",
    "target",
}

IGNORED_FILES = {
    ".DS_Store",
}


def scan_repository(repo_path: str) -> list[str]:

    root = Path(repo_path).resolve()

    if not root.exists() or not root.is_dir():
        raise ValueError("Invalid repository directory")

    files = []

    for current_root, directories, filenames in os.walk(
        root,
        followlinks=False
    ):

        current_path = Path(current_root)

        # Prune ignored directories before traversing them.
        directories[:] = [
            directory
            for directory in directories
            if directory not in IGNORED_DIRECTORIES
            and not (current_path / directory).is_symlink()
        ]

        for filename in filenames:

            file_path = current_path / filename

            if file_path.is_symlink():
                continue

            if filename in IGNORED_FILES:
                continue

            # Exclude environment files.
            if filename == ".env" or filename.startswith(".env."):
                continue

            if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue

            relative_path = file_path.relative_to(root)

            files.append(relative_path.as_posix())

    return sorted(files)
