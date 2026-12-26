
from pathlib import Path
from unittest.mock import patch
import pytest

from backend.repository.context_builder import (
    build_repository_context,
    MAX_FILES,
    MAX_TOTAL_CHARS,
)
from backend.repository.context_builder import get_file_priority


@pytest.mark.parametrize(
    "file_path, expected_priority",
    [
        ("README.md", 1),
        ("requirements.txt", 2),
        ("main.py", 2),
        ("config.py", 3),
        ("services/api.py", 3),
        ("models/user.py", 4),
        ("tests/test_main.py", 5),
        ("utils/helper.py", 6),
    ],
)
def test_file_priority(file_path, expected_priority):
    assert get_file_priority(file_path) == expected_priority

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

def test_context_respects_max_files(sample_repo, monkeypatch):
    import backend.repository.context_builder as builder

    monkeypatch.setattr(builder, "MAX_FILES", 1)

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=["README.md", "main.py", "utils.py"],
    ), patch(
        "backend.repository.context_builder.read_file",
        side_effect=lambda repo, path: f"Content of {path}",
    ) as mock_read:
        context = builder.build_repository_context(str(sample_repo))

    assert "Files discovered: 3" in context
    assert "Files included: 1" in context
    assert "FILE: README.md" in context
    assert "FILE: main.py" not in context
    assert mock_read.call_count == 1


def test_context_stops_when_character_budget_is_exhausted(
    sample_repo, monkeypatch
):
    import backend.repository.context_builder as builder

    monkeypatch.setattr(builder, "MAX_TOTAL_CHARS", 0)

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=["main.py"],
    ), patch(
        "backend.repository.context_builder.read_file",
        return_value="Some content",
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files included: 0" in context
    assert "Characters used: 0" in context
    assert "FILE: main.py" not in context


def test_context_skips_unreadable_files(sample_repo, monkeypatch):
    import backend.repository.context_builder as builder

    monkeypatch.setattr(
        builder,
        "scan_repository",
        lambda repo: ["bad.py", "good.py"],
    )

    def mock_read(repo, path):
        if path == "bad.py":
            raise OSError("Cannot read file")
        return "Valid content"

    with patch(
        "backend.repository.context_builder.read_file",
        side_effect=mock_read,
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files skipped: 1" in context
    assert "Files included: 1" in context
    assert "FILE: good.py" in context


@pytest.mark.parametrize(
    "error",
    [
        ValueError("Invalid file"),
        UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid"),
        OSError("File unavailable"),
    ],
)
def test_context_handles_read_errors(sample_repo, monkeypatch, error):
    import backend.repository.context_builder as builder

    monkeypatch.setattr(
        builder,
        "scan_repository",
        lambda repo: ["main.py"],
    )

    with patch(
        "backend.repository.context_builder.read_file",
        side_effect=error,
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files skipped: 1" in context
    assert "Files included: 0" in context


def test_context_truncates_large_files(sample_repo, monkeypatch):
    import backend.repository.context_builder as builder

    monkeypatch.setattr(builder, "MAX_FILE_CHARS", 100)

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=["main.py"],
    ), patch(
        "backend.repository.context_builder.read_file",
        return_value="A" * 200,
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files truncated: 1" in context
    assert "[WARNING: FILE CONTENT TRUNCATED]" in context


def test_context_stops_when_header_exhausts_budget(sample_repo, monkeypatch):
    import backend.repository.context_builder as builder

    file_path = "main.py"

    header = (
        f"\n\n{'=' * 60}\n"
        f"FILE: {file_path}\n"
        f"{'=' * 60}\n"
    )

    monkeypatch.setattr(
        builder,
        "MAX_TOTAL_CHARS",
        len(header),
    )

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=[file_path],
    ), patch(
        "backend.repository.context_builder.read_file",
        return_value="Some content",
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files included: 0" in context
    assert "Characters used: 0" in context
    assert "FILE: main.py" not in context

def test_truncation_respects_character_budget(sample_repo, monkeypatch):
    import backend.repository.context_builder as builder

    file_path = "main.py"

    header = (
        f"\n\n{'=' * 60}\n"
        f"FILE: {file_path}\n"
        f"{'=' * 60}\n"
    )

    warning = "\n\n[WARNING: FILE CONTENT TRUNCATED]"

    budget = len(header) + len(warning) + 10

    monkeypatch.setattr(builder, "MAX_TOTAL_CHARS", budget)
    monkeypatch.setattr(builder, "MAX_FILE_CHARS", 1000)

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=[file_path],
    ), patch(
        "backend.repository.context_builder.read_file",
        return_value="A" * 1000,
    ):
        context = builder.build_repository_context(str(sample_repo))

    assert "Files included: 1" in context
    assert "Files truncated: 1" in context
    assert warning in context
    assert f"Characters used: {budget}" in context


def test_context_stops_when_truncation_warning_cannot_fit(
    sample_repo, monkeypatch
):
    import backend.repository.context_builder as builder

    file_path = "main.py"

    header = (
        f"\n\n{'=' * 60}\n"
        f"FILE: {file_path}\n"
        f"{'=' * 60}\n"
    )

    warning = "\n\n[WARNING: FILE CONTENT TRUNCATED]"

    monkeypatch.setattr(
        builder,
        "MAX_TOTAL_CHARS",
        len(header) + len(warning),
    )

    monkeypatch.setattr(builder, "MAX_FILE_CHARS", 1000)

    with patch(
        "backend.repository.context_builder.scan_repository",
        return_value=[file_path],
    ), patch(
        "backend.repository.context_builder.read_file",
        return_value="A" * 1000,
    ):
        context = builder.build_repository_context(
            str(sample_repo)
        )

    assert "Files included: 0" in context
    assert "Files truncated: 0" in context
    assert "Characters used: 0" in context
