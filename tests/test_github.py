
import subprocess
from unittest.mock import Mock

import pytest

from backend.repository.github import (
    validate_github_url,
    clone_repository,
)


# --------------------------------------------------
# GITHUB URL VALIDATION
# --------------------------------------------------

def test_valid_github_url():
    result = validate_github_url(
        "https://github.com/owner/repository"
    )

    assert result == (
        "https://github.com/owner/repository.git"
    )


def test_valid_github_url_with_git_suffix():
    result = validate_github_url(
        "https://github.com/owner/repository.git"
    )

    assert result == (
        "https://github.com/owner/repository.git"
    )


def test_github_url_with_whitespace():
    result = validate_github_url(
        "  https://github.com/owner/repository  "
    )

    assert result == (
        "https://github.com/owner/repository.git"
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/owner/repository",
        "https://gitlab.com/owner/repository",
        "https://github.com:8080/owner/repository",
        "https://user:password@github.com/owner/repository",
        "https://github.com/owner/repository?token=123",
        "https://github.com/owner/repository#section",
        "https://github.com/owner/repository/tree/main",
        "git@github.com:owner/repository.git",
        "https://github.com/../repository",
        "https://github.com/owner/..",
    ],
)
def test_invalid_github_urls(url):
    with pytest.raises(ValueError):
        validate_github_url(url)


def test_empty_github_url():
    with pytest.raises(ValueError):
        validate_github_url("")


def test_github_url_missing_owner():
    with pytest.raises(ValueError):
        validate_github_url(
            "https://github.com/repository"
        )


# --------------------------------------------------
# REPOSITORY CLONING
# --------------------------------------------------

def test_successful_repository_clone(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock()

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    destination = str(tmp_path / "repository")

    clone_repository(
        "https://github.com/owner/repository",
        destination,
    )

    mock_run.assert_called_once()

    args = mock_run.call_args.args[0]
    kwargs = mock_run.call_args.kwargs

    assert args == [
        "git",
        "clone",
        "--depth",
        "1",
        "--single-branch",
        "--no-tags",
        "https://github.com/owner/repository.git",
        destination,
    ]

    assert kwargs["check"] is True
    assert kwargs["capture_output"] is True
    assert kwargs["text"] is True
    assert kwargs["timeout"] == 120
    assert kwargs["env"]["GIT_TERMINAL_PROMPT"] == "0"


def test_clone_rejects_invalid_url(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock()

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    with pytest.raises(ValueError):
        clone_repository(
            "https://example.com/owner/repository",
            str(tmp_path / "repository"),
        )

    mock_run.assert_not_called()


def test_clone_timeout(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock(
        side_effect=subprocess.TimeoutExpired(
            cmd="git clone",
            timeout=120,
        )
    )

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    with pytest.raises(
        TimeoutError,
        match="Repository cloning timed out",
    ):
        clone_repository(
            "https://github.com/owner/repository",
            str(tmp_path / "repository"),
        )


def test_clone_called_process_error_stderr(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock(
        side_effect=subprocess.CalledProcessError(
            returncode=128,
            cmd="git clone",
            stderr="fatal: repository not found",
        )
    )

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    with pytest.raises(
        RuntimeError,
        match="Could not clone GitHub repository",
    ) as exc_info:
        clone_repository(
            "https://github.com/owner/repository",
            str(tmp_path / "repository"),
        )

    assert "repository not found" in str(exc_info.value)



def test_clone_called_process_error_stdout_fallback(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock(
        side_effect=subprocess.CalledProcessError(
            returncode=128,
            cmd="git clone",
            output="Git clone failed",
            stderr=None,
        )
    )

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    with pytest.raises(RuntimeError) as exc_info:
        clone_repository(
            "https://github.com/owner/repository",
            str(tmp_path / "repository"),
        )

    assert "Git clone failed" in str(exc_info.value)

def test_git_not_installed(
    monkeypatch,
    tmp_path,
):
    mock_run = Mock(
        side_effect=FileNotFoundError(
            "git executable not found"
        )
    )

    monkeypatch.setattr(
        "backend.repository.github.subprocess.run",
        mock_run,
    )

    with pytest.raises(
        RuntimeError,
        match="Git is not installed on the server",
    ):
        clone_repository(
            "https://github.com/owner/repository",
            str(tmp_path / "repository"),
        )
