from pathlib import Path

import pytest

from backend.repository.scanner import scan_repository


@pytest.fixture
def repository(tmp_path):

    (tmp_path / "main.py").write_text(
        "print('hello')", encoding="utf-8"
    )

    (tmp_path / "app.js").write_text(
        "console.log('hello')", encoding="utf-8"
    )

    (tmp_path / "README.md").write_text(
        "# Test project", encoding="utf-8"
    )

    return tmp_path


def test_scan_valid_repository(repository):

    files = scan_repository(str(repository))

    assert files == [
        "README.md",
        "app.js",
        "main.py"
    ]


def test_invalid_repository():

    with pytest.raises(
        ValueError,
        match="Invalid repository directory"
    ):
        scan_repository("nonexistent_repository_path")


def test_file_in_ignored_directory(repository):

    venv = repository / "venv"
    venv.mkdir()

    (venv / "ignored.py").write_text(
        "print('ignored')", encoding="utf-8"
    )

    files = scan_repository(str(repository))

    assert "venv/ignored.py" not in files


def test_nested_ignored_directory(repository):

    nested = repository / "src" / "node_modules"
    nested.mkdir(parents=True)

    (nested / "ignored.js").write_text(
        "ignored", encoding="utf-8"
    )

    files = scan_repository(str(repository))

    assert "src/node_modules/ignored.js" not in files


def test_unsupported_extension(repository):

    (repository / "image.png").write_bytes(b"image")

    files = scan_repository(str(repository))

    assert "image.png" not in files


def test_environment_files_are_ignored(repository):

    for filename in [".env", ".env.local", ".env.production"]:
        (repository / filename).write_text(
            "SECRET=value", encoding="utf-8"
        )

    files = scan_repository(str(repository))

    assert not any(
        filename.startswith(".env")
        for filename in files
    )


def test_ignored_files(repository):

    (repository / ".DS_Store").write_text(
        "ignored", encoding="utf-8"
    )

    files = scan_repository(str(repository))

    assert ".DS_Store" not in files


def test_extension_case_insensitive(repository):

    (repository / "SCRIPT.PY").write_text(
        "print('hello')", encoding="utf-8"
    )

    files = scan_repository(str(repository))

    assert "SCRIPT.PY" in files


def test_empty_repository(tmp_path):

    files = scan_repository(str(tmp_path))

    assert files == []


def test_results_are_sorted(repository):

    files = scan_repository(str(repository))

    assert files == sorted(files)


def test_symlink_file_is_ignored(repository, tmp_path):

    original = repository / "main.py"
    link = repository / "linked.py"

    try:
        link.symlink_to(original)
    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation unavailable")

    files = scan_repository(str(repository))

    assert "linked.py" not in files


def test_symlink_directory_is_not_traversed(repository, tmp_path):

    external = tmp_path / "external"
    external.mkdir()

    (external / "secret.py").write_text(
        "secret", encoding="utf-8"
    )

    link = repository / "linked_directory"

    try:
        link.symlink_to(external, target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("Directory symlink creation unavailable")

    files = scan_repository(str(repository))

    assert not any(
        path.startswith("linked_directory/")
        for path in files
    )


def test_scanner_skips_symlinks(tmp_path):
    target = tmp_path / "target.py"
    target.write_text("print('target')")

    link = tmp_path / "linked.py"

    try:
        link.symlink_to(target)
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are not supported")

    # Call your


from unittest.mock import patch


def test_scanner_skips_file_detected_as_symlink(tmp_path):
    file_path = tmp_path / "linked.py"
    file_path.write_text("print('test')", encoding="utf-8")

    original_is_symlink = Path.is_symlink

    def mock_is_symlink(path):
        if path.name == "linked.py":
            return True
        return original_is_symlink(path)

    with patch.object(Path, "is_symlink", mock_is_symlink):
        files = scan_repository(str(tmp_path))

    assert "linked.py" not in files
