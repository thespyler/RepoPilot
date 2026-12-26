
import os
import re
import subprocess
from urllib.parse import urlparse


GITHUB_REPO_PATTERN = re.compile(
    r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:\.git)?$"
)


def validate_github_url(repo_url: str) -> str:
    """Accept only public GitHub HTTPS repository URLs."""
    parsed = urlparse(repo_url.strip())

    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.port is not None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Only HTTPS GitHub repository URLs are supported")

    repository_path = parsed.path.strip("/")

    if not GITHUB_REPO_PATTERN.fullmatch(repository_path):
        raise ValueError("Invalid GitHub repository URL")

    owner, repository = repository_path.removesuffix(".git").split("/")

    if owner in {".", ".."} or repository in {".", ".."}:
        raise ValueError("Invalid GitHub repository URL")

    return f"https://github.com/{owner}/{repository}.git"


def clone_repository(repo_url: str, destination: str) -> None:
    """Clone a public GitHub repository into a managed directory."""
    safe_url = validate_github_url(repo_url)

    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",
    }

    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth",
                "1",
                "--single-branch",
                "--no-tags",
                safe_url,
                destination,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
        )

    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("Repository cloning timed out") from exc

    except subprocess.CalledProcessError as exc:
        error_output = (exc.stderr or exc.stdout or "").strip()

        print(f"Git clone failed: {error_output}")

        raise RuntimeError(
            f"Could not clone GitHub repository: {error_output[:1000]}"
        ) from exc

    except FileNotFoundError as exc:
        raise RuntimeError("Git is not installed on the server") from exc
