"""Run integration tests against live services."""
import subprocess
import sys
from pathlib import Path


def main():
    """Run pytest with integration markers."""
    repo = Path(__file__).resolve().parent.parent
    cmd = [
        sys.executable, "-m", "pytest",
        str(repo / "tests"),
        "-v",
        "--tb=short",
        "--color=yes",
    ]

    if "--integration" in sys.argv:
        cmd.extend(["-m", "integration"])
    if "--all" in sys.argv:
        pass  # all tests

    # Add parallel flag if requested
    if "-n" not in sys.argv and "--no-parallel" not in sys.argv:
        try:
            import xdist  # noqa
            cmd.extend(["-n", "auto"])
        except ImportError:
            pass

    result = subprocess.run(cmd, cwd=repo)
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
