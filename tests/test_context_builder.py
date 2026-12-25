
from pathlib import Path

import pytest

from backend.repository.context_builder import (
    build_repository_context,
    MAX_FILES,
    MAX_TOTAL_CHARS,
)


@pytest.fixture
def sample_repo(tmp_path):
    """Create a temporary repository for testing."""

    (tmp_path / "README.md").write_text(
        "# Sample Project\nA test repository.",
        encoding="utf-8",
    )

    (tmp_path / "main.py").write_text(
        "def main():\n    print('Hello World')\n",
        encoding="utf-8",
    )

    return tmp_path


def test_context_generation(sample_repo):
    context = build_repository_context(str(sample_repo))

    assert context
    assert "REPOSITORY CONTEXT METADATA" in context
    assert "README.md" in context
    assert "main.py" in context


def test_context_contains_metadata(sample_repo):
    context = build_repository_context(str(sample_repo))

    assert "Files discovered:" in context
    assert "Files included:" in context
    assert "Files skipped:" in context


def test_file_limit(sample_repo):
    context = build_repository_context(str(sample_repo))

    included_files = [
        line[6:]
        for line in context.splitlines()
        if line.startswith("FILE: ")
    ]

    assert len(included_files) <= MAX_FILES


def test_character_budget(sample_repo):
    context = build_repository_context(str(sample_repo))

    # Metadata is added separately from the file-content budget.
    assert len(context) <= MAX_TOTAL_CHARS + 1000


def test_empty_repository(tmp_path):
    context = build_repository_context(str(tmp_path))

    assert context == ""