"""Run the local CallSigner source gates with the selected Python interpreter."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from shlex import join
import subprocess
import sys
from tempfile import mkdtemp


ROOT = Path(__file__).resolve().parents[1]
SOURCE_CHECKS = (
    ("scripts/generate_vectors.py", "--check"),
    ("scripts/generate_project_example.py", "--check"),
    ("examples/project/citation_evidence.py", "--check"),
    ("examples/portfolios/replay.py", "--check"),
    ("examples/supplement/replay.py", "--check"),
    ("scripts/generate_cover.py", "--check"),
    ("scripts/generate_field_copy_figure.py", "--check"),
    ("scripts/generate_portfolio_figures.py", "--check"),
    ("scripts/generate_supplement_presentations.py", "--check"),
    ("examples/case_portfolios/replay.py", "workshop", "--check"),
    ("examples/case_portfolios/replay.py", "archive", "--check"),
    ("examples/case_portfolios/replay.py", "seedbank", "--check"),
    ("examples/heading-index/replay.py", "check"),
    ("examples/heading-index/reading_demo.py", "check"),
    ("scripts/generate_manuscript.py", "--check"),
    ("scripts/generate_lookup_evidence.py", "--check"),
    ("-m", "experiments.signing.vectors", "--check"),
    ("scripts/render_manuscript.py", "--check"),
    ("scripts/check_publication.py",),
    ("-m", "ruff", "check", "src", "tests", "scripts", "examples", "experiments"),
)


def main() -> int:
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        reports_root = ROOT / "build" / "checks"
        reports_root.mkdir(parents=True, exist_ok=True)
        version = f"{sys.version_info.major}.{sys.version_info.minor}"
        reports = Path(mkdtemp(prefix=f"py{version}-", dir=reports_root))
        print(f"Source check reports go to {reports}", flush=True)
        environment = dict(
            os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONUTF8="1",
            COVERAGE_FILE=str(reports / ".coverage"),
        )
        tests = (
            "-m", "pytest", "--cov", "--cov-branch", "--cov-report=term-missing",
            f"--cov-report=json:{reports / 'coverage.json'}", f"--junitxml={reports / 'junit.xml'}",
        )
        for arguments in (*SOURCE_CHECKS, tests):
            command = (sys.executable, *arguments)
            print(f"+ {join(command)}", flush=True)
            subprocess.run(command, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL, check=True)
    except subprocess.CalledProcessError as exc:
        print(f"Source check failed with status {exc.returncode}.", file=sys.stderr)
        return exc.returncode if exc.returncode > 0 else 128 - exc.returncode
    except OSError as exc:
        print(f"Cannot run source checks. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
