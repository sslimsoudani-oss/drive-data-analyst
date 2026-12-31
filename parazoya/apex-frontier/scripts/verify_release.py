#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.0.0"
DEFAULT_ARCHIVE = ROOT / "dist" / f"parazoya-apex-frontier-{VERSION}.zip"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_command(root: Path, args: list[str], env: dict) -> dict:
    completed = subprocess.run([sys.executable, "-m", "apex_frontier", *args], cwd=root, env=env, text=True, capture_output=True)
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        payload = {"raw_stdout": completed.stdout, "raw_stderr": completed.stderr}
    passed = completed.returncode == 0
    if args[0] in {"campaign-suite", "convergence-suite", "interop"} and payload.get("all_expected") is not True:
        passed = False
    if args[0] == "model-check" and payload.get("violations"):
        passed = False
    return {"args": args, "returncode": completed.returncode, "passed": passed, "payload": payload, "stderr": completed.stderr}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", default=str(DEFAULT_ARCHIVE))
    parser.add_argument("--output", default=str(ROOT / "dist" / "isolated-verification.json"))
    args = parser.parse_args()
    archive = Path(args.archive).resolve()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "verification_schema": "parazoya.apex.frontier.isolated-verification.v1",
        "archive": str(archive),
        "archive_sha256": sha256(archive),
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "checks": {},
        "assurance_boundary": "Isolated extraction and offline execution only; not independent qualification, formal verification, certification, or flight readiness.",
    }
    with tempfile.TemporaryDirectory(prefix="apex-frontier-release-") as directory:
        extraction = Path(directory)
        with zipfile.ZipFile(archive) as bundle:
            for member in bundle.namelist():
                target = (extraction / member).resolve()
                if extraction.resolve() not in target.parents:
                    raise RuntimeError(f"unsafe archive member: {member}")
            bundle.extractall(extraction)
        roots = [path for path in extraction.iterdir() if path.is_dir()]
        if len(roots) != 1:
            raise RuntimeError("archive must contain exactly one root directory")
        root = roots[0]
        manifest = root / "SHA256SUMS.txt"
        expected = {}
        for line in manifest.read_text(encoding="utf-8").splitlines():
            digest, relative = line.split("  ", 1)
            expected[relative] = digest
        actual_files = sorted(path for path in root.rglob("*") if path.is_file() and path.name != "SHA256SUMS.txt" and "__pycache__" not in path.parts)
        actual = {path.relative_to(root).as_posix(): sha256(path) for path in actual_files}
        result["checks"]["manifest"] = {"passed": actual == expected, "manifest_entries": len(expected), "extracted_files": len(actual_files), "missing": sorted(set(expected) - set(actual)), "unexpected": sorted(set(actual) - set(expected)), "hash_mismatches": sorted(key for key in set(actual) & set(expected) if actual[key] != expected[key])}
        env = dict(os.environ)
        env["PYTHONPATH"] = str(root / "src")
        test_run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=root, env=env, text=True, capture_output=True)
        (output.parent / "isolated-tests.log").write_text(test_run.stdout + test_run.stderr, encoding="utf-8")
        result["checks"]["tests"] = {"passed": test_run.returncode == 0, "returncode": test_run.returncode}
        commands = [
            ["campaign-suite"],
            ["convergence-suite"],
            ["interop"],
            ["model-check", "--depth", "4"],
            ["benchmark", "--iterations", "1"],
            ["command-center", "--single", "--output", str(output.parent / "isolated-command-center.html")],
        ]
        command_results = [run_command(root, command, env) for command in commands]
        result["checks"]["commands"] = {"passed": all(item["passed"] for item in command_results), "results": command_results}
        result["checks"]["archive_unchanged"] = {"passed": sha256(archive) == result["archive_sha256"]}
    result["all_expected"] = all(check.get("passed", False) for check in result["checks"].values())
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"all_expected": result["all_expected"], "archive_sha256": result["archive_sha256"], "checks": {key: value["passed"] for key, value in result["checks"].items()}}, indent=2, sort_keys=True))
    return 0 if result["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
