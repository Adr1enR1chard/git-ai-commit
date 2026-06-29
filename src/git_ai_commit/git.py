"""Git interaction helpers."""

import subprocess
import sys


def _run(args: list[str]) -> str:
    result = subprocess.run(args, capture_output=True,
                            text=True, encoding="utf-8")
    if result.returncode != 0:
        print(f"Git error: {result.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return result.stdout or ""


def get_staged_files() -> list[str]:
    """Return the list of staged file paths."""
    output = _run(["git", "diff", "--cached", "--name-only"])
    return [f for f in output.strip().splitlines() if f]


def get_staged_diff() -> str:
    """Return the full unified diff of staged changes."""
    return _run(["git", "diff", "--cached"])


def commit(message: str) -> None:
    """Run git commit with the given message."""
    _run(["git", "commit", "-m", message])
