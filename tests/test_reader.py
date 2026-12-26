
from pathlib import Path

import pytest

from backend.repository.reader import read_file, MAX_FILE_SIZE
from unittest.mock import patch

def test_read_file_success(tmp_path):
    file_path = tmp_path / "main.py"
    file_path.write_text(
        "print('Hello World')",
        encoding="utf-8",
    )

    result = read_file(str(tmp_path), "main.py")

    assert result == "print('Hello World')"


def test_read_file_nested_path(tmp_path):
    source_dir = tmp_path / "src"
    source_dir.mkdir()

    file_path = source_dir / "main.py"
    file_path.write_text("x = 10", encoding="utf-8")

    result = read_file(str(tmp_path), "src/main.py")

    assert result == "x = 10"


def test_read_file_rejects_absolute_path(tmp_path):
    file_path = tmp_path / "main.py"
    file_path.write_text("x = 1", encoding="utf-8")

    with pytest.raises(ValueError, match="Absolute paths are not allowed"):
        read_file(str(tmp_path), str(file_path))


def test_read_file_rejects_path_traversal(tmp_path):
    outside_file = tmp_path.parent / "outside.py"
    outside_file.write_text("secret = True", encoding="utf-8")

    with pytest.raises(ValueError, match="Path traversal detected"):
        read_file(str(tmp_path), "../outside.py")


def test_read_file_rejects_missing_file(tmp_path):
    with pytest.raises(ValueError, match="File does not exist"):
        read_file(str(tmp_path), "missing.py")


def test_read_file_rejects_directory(tmp_path):
    directory = tmp_path / "src"
    directory.mkdir()

    with pytest.raises(ValueError, match="File does not exist"):
        read_file(str(tmp_path), "src")


def test_read_file_rejects_unsupported_extension(tmp_path):
    file_path = tmp_path / "notes.txt"
    file_path.write_text("Some notes", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported file type"):
        read_file(str(tmp_path), "notes.txt")


def test_read_file_rejects_large_file(tmp_path):
    file_path = tmp_path / "large.py"
    file_path.write_bytes(b"x" * (MAX_FILE_SIZE + 1))

    with pytest.raises(ValueError, match="File too large"):
        read_file(str(tmp_path), "large.py")


def test_read_file_rejects_invalid_utf8(tmp_path):
    file_path = tmp_path / "invalid.py"
    file_path.write_bytes(b"\xff\xfe\xfa")

    with pytest.raises(UnicodeDecodeError):
        read_file(str(tmp_path), "invalid.py")


def test_read_file_accepts_file_at_size_limit(tmp_path):
    file_path = tmp_path / "limit.py"
    content = b"x" * MAX_FILE_SIZE
    file_path.write_bytes(content)

    result = read_file(str(tmp_path), "limit.py")

    assert len(result) == MAX_FILE_SIZE


def test_read_file_rejects_symbolic_link(tmp_path):
    target = tmp_path / "target.py"
    target.write_text("x = 1", encoding="utf-8")

    link = tmp_path / "link.py"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symbolic links unavailable: {exc}")

    with pytest.raises(
        ValueError,
        match="Symbolic links are not allowed",
    ):
        read_file(str(tmp_path), "link.py")

def test_read_file_rejects_file_growing_after_stat(tmp_path):
    from unittest.mock import patch, mock_open

    file_path = tmp_path / "growing.py"
    file_path.write_bytes(b"x" * MAX_FILE_SIZE)

    oversized_content = b"x" * (MAX_FILE_SIZE + 1)

    with patch(
        "pathlib.Path.open",
        mock_open(read_data=oversized_content),
    ):
        with pytest.raises(ValueError, match="File too large"):
            read_file(str(tmp_path), "growing.py")


def test_read_file_rejects_symlink_detected_by_filesystem(
    tmp_path,
):
    target = tmp_path / "linked.py"
    target.write_text("x = 1", encoding="utf-8")

    original_is_symlink = Path.is_symlink

    def mock_is_symlink(path):
        if path == target:
            return True
        return original_is_symlink(path)

    with patch.object(
        Path,
        "is_symlink",
        mock_is_symlink,
    ):
        with pytest.raises(
            ValueError,
            match="Symbolic links are not allowed",
        ):
            read_file(str(tmp_path), "linked.py")
