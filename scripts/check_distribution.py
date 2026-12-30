"""Check a built wheel and its source archive in a fresh offline environment."""

from __future__ import annotations

import argparse
from email.parser import BytesParser
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tomllib
from tempfile import TemporaryDirectory
import venv
from zipfile import BadZipFile, ZipFile


def check_versions(declared: str, cli: str, installed: str, archive: str) -> None:
    """Preserve the source spelling in the CLI and normalize numeric fields in package metadata."""
    parts = declared.split(".")
    if not all(part.isascii() and part.isdecimal() for part in parts):
        raise ValueError("expected a numeric software version")
    normalized = ".".join(str(int(part)) for part in parts)
    if cli != declared or installed != normalized or archive != normalized:
        raise ValueError("console, wheel, and source archive versions differ")


def check_wheel(wheel: Path, source: Path) -> None:
    package_source = source / "src"
    with ZipFile(wheel) as archive:
        paths = {path for path in archive.namelist() if not path.endswith("/")}
        roots = {path.split("/", 1)[0] for path in paths}
        metadata = roots - {"callsigner"}
        if len(metadata) != 1 or not next(iter(metadata)).endswith(".dist-info"):
            raise ValueError("wheel must contain only the callsigner package and distribution metadata")
        for name in ("registry-v1", "project-graph-v1"):
            if f"callsigner/schemas/{name}.schema.json" not in paths:
                raise ValueError(f"wheel is missing the {name} schema")
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md"):
            license_path = f"{next(iter(metadata))}/licenses/{name}"
            if archive.read(license_path) != (source / name).read_bytes():
                raise ValueError(f"wheel and source archive contain different bytes for {name}")

        source_files = {
            path.relative_to(package_source).as_posix()
            for path in (package_source / "callsigner").rglob("*") if path.is_file()
        }
        wheel_files = {path for path in paths if path.startswith("callsigner/")}
        for path in sorted(source_files | wheel_files):
            if path not in source_files or path not in wheel_files:
                raise ValueError(f"wheel and source archive disagree on whether {path} is present")
            if archive.read(path) != (package_source / path).read_bytes():
                raise ValueError(f"wheel and source archive contain different bytes for {path}")


def unpack_source(sdist: Path, directory: Path) -> Path:
    directory.mkdir()
    with tarfile.open(sdist, "r:gz") as archive:
        archive.extractall(directory, filter="data")
    entries = list(directory.iterdir())
    if len(entries) != 1 or not (entries[0] / "pyproject.toml").is_file():
        raise ValueError("source archive must contain a single project directory")
    return entries[0]


def check_distribution(wheel: Path, sdist: Path, wheelhouse: Path, work: Path) -> None:
    if not wheelhouse.is_dir():
        raise ValueError(f"runtime wheel directory does not exist: {wheelhouse}")
    source = unpack_source(sdist, work / "source")
    check_wheel(wheel, source)
    cwd = work / "run"
    cwd.mkdir()
    environment = {name: value for name, value in os.environ.items() if not name.startswith("PYTHON")}
    environment["PYTHONUTF8"] = "1"
    environment["PIP_CONFIG_FILE"] = os.devnull

    def run(*command: str | Path, capture: bool = False) -> str:
        result = subprocess.run(
            command, cwd=cwd, env=environment, check=True, timeout=60,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if capture else None, encoding="utf-8",
        )
        return result.stdout or ""

    virtualenv = work / "venv"
    venv.create(virtualenv, with_pip=True)
    bin_dir = virtualenv / ("Scripts" if os.name == "nt" else "bin")
    suffix = ".exe" if os.name == "nt" else ""
    python = bin_dir / f"python{suffix}"
    cli = bin_dir / f"callsigner{suffix}"
    run(python, "-m", "pip", "--disable-pip-version-check", "--isolated", "install",
        "--no-input", "--no-index", "--find-links", wheelhouse, wheel)

    source_metadata = BytesParser().parsebytes((source / "PKG-INFO").read_bytes())
    installed_version = run(
        python, "-I", "-c", "from importlib.metadata import version\nprint(version('callsigner'))",
        capture=True,
    ).strip()
    cli_version = run(cli, "--version", capture=True).strip()
    with (source / "pyproject.toml").open("rb") as stream:
        declared = tomllib.load(stream)["project"]["version"]
    check_versions(declared, cli_version, installed_version, source_metadata["Version"])

    for arguments, format_name in (
        (("schema",), "callsigner-registry"),
        (("project", "schema"), "callsigner-project-graph"),
    ):
        schema = json.loads(run(cli, *arguments, capture=True))
        if schema["properties"]["format"]["const"] != format_name:
            raise ValueError(f"installed CLI returned the wrong {format_name} schema")

    harbor = source / "examples/project"
    fixture = json.loads((harbor / "codes.json").read_bytes())
    project = fixture["codes"]["HARBOR"]
    result = json.loads(run(
        cli, "project", "resolve", project["surfaces"]["b"],
        "--registry", harbor / "registry.json", "--sha256", fixture["registry_sha256"],
        "--graph", harbor / "graph.json", "--graph-sha256", fixture["graph_sha256"],
        "--at", fixture["at"], capture=True,
    ))
    record = result["record"]
    if (record["canonical_id"], record["callsign"], record["kind"]) != (
        project["canonical_id"], "HARBOR", "project",
    ):
        raise ValueError("installed CLI returned the wrong Harbor project")

    run(python, "-I", source / "scripts/check_publication.py")
    run(python, "-I", source / "scripts/generate_supplement_presentations.py", "--check")
    run(python, "-I", source / "scripts/generate_manuscript.py", "--check")

    for script, arguments in (
        ("project/citation_evidence.py", ("--check",)),
        ("supplement/replay.py", ("--check",)),
        ("case_portfolios/replay.py", ("workshop", "--check")),
        ("case_portfolios/replay.py", ("archive", "--check")),
        ("case_portfolios/replay.py", ("seedbank", "--check")),
        ("heading-index/replay.py", ("check",)),
        ("heading-index/reading_demo.py", ("check",)),
    ):
        run(python, "-I", source / "examples" / script, *arguments)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("sdist", type=Path)
    parser.add_argument("--wheelhouse", type=Path, required=True, help="local runtime dependency wheels")
    options = parser.parse_args()
    try:
        with TemporaryDirectory(prefix="callsigner-distribution-") as temporary:
            check_distribution(
                options.wheel.resolve(), options.sdist.resolve(), options.wheelhouse.resolve(),
                Path(temporary),
            )
    except (BadZipFile, KeyError, OSError, ValueError, tarfile.TarError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Distribution check failed. {exc}\n")
    print("CallSigner wheel and source archive checks passed.")


if __name__ == "__main__":
    main()
