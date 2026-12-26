
from pathlib import Path

from backend.repository.scanner import SUPPORTED_EXTENSIONS


MAX_FILE_SIZE = 100_000


def read_file(repo_path: str, relative_path: str) -> str:

    root = Path(repo_path).resolve()

    requested_path = Path(relative_path)

    if requested_path.is_absolute():
        raise ValueError("Absolute paths are not allowed")

    target = root / requested_path

    # Reject symlinks in any path component.
    current = root

    for part in requested_path.parts:
        current = current / part

        if current.is_symlink():
            raise ValueError("Symbolic links are not allowed")

    target = target.resolve()

    if not target.is_relative_to(root):
        raise ValueError("Path traversal detected")

    if not target.is_relative_to(root):
        raise ValueError("Path traversal detected")

    if not target.is_file():
        raise ValueError("File does not exist")

    if target.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    if target.stat().st_size > MAX_FILE_SIZE:
        raise ValueError("File too large")

    # Read a bounded amount of data.
    with target.open("rb") as file:
        content = file.read(MAX_FILE_SIZE + 1)

    if len(content) > MAX_FILE_SIZE:
        raise ValueError("File too large")

    return content.decode("utf-8")
