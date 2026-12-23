
from pathlib import Path

SUPPORTED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".java",
    ".go",
    ".rs",
    ".sql",
    ".html",
    ".css",
    ".json",
    ".md",
    ".yaml",
    ".yml",
    ".toml",
}

MAX_FILE_SIZE = 100_000


def read_file(repo_path: str, relative_path: str) -> str:

    root = Path(repo_path).resolve()
    target = (root / relative_path).resolve()

    if not target.is_relative_to(root):
        raise ValueError("Path traversal detected")

    if not target.is_file():
        raise ValueError("File does not exist")

    if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    if target.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File too large")

    return target.read_text(encoding="utf-8")
