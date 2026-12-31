#!/usr/bin/env python3
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = "4.0.0"
ARCHIVE_NAME = f"parazoya-apex-frontier-{VERSION}.zip"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(*args: str) -> str:
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True).strip()


def included_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[0] in {"dist", ".git", "__pycache__"}:
            continue
        if path.suffix in {".pyc", ".pyo"} or path.name == "SHA256SUMS.txt":
            continue
        files.append(path)
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(ROOT / "dist"))
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    source_commit = git("rev-parse", "HEAD")
    commit_time = git("show", "-s", "--format=%cI", source_commit)
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH", str(int(datetime.fromisoformat(commit_time).timestamp()))))
    build_time = datetime.fromtimestamp(epoch, timezone.utc).isoformat()
    provenance = {
        "provenance_schema": "parazoya.apex.frontier.build-provenance.v1",
        "product": "PARAZOYA APEX Frontier",
        "version": VERSION,
        "architecture_contract": "frontier.v1",
        "interop_contract": "parazoya.frontier.interop.v1",
        "source_commit": source_commit,
        "source_commit_timestamp": commit_time,
        "packaging_commit": None,
        "packaging_commit_note": "The packaging commit is created after this archive is built; inspect Git log and the pull request for its SHA.",
        "build_timestamp_basis": "SOURCE_DATE_EPOCH when supplied, otherwise source commit timestamp; no wall-clock nondeterminism",
        "build_timestamp_utc": build_time,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "dependencies": [],
        "dependency_note": "Python standard library only; run with PYTHONPATH=src; no install or network access required",
        "build_command": "python scripts/package_release.py",
        "archive": ARCHIVE_NAME,
        "assurance_boundary": "Offline synthetic demonstrator; process isolation only; no hardware isolation, formal proof, certification, independent qualification, or flight readiness.",
        "commercial_readiness": "WTP_UNVERIFIED",
    }
    (ROOT / "BUILD_PROVENANCE.json").write_text(json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    files = included_files()
    manifest_lines = [f"{sha256(path)}  {path.relative_to(ROOT).as_posix()}" for path in files]
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    files = included_files() + [ROOT / "SHA256SUMS.txt"]
    files = sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())
    archive = output / ARCHIVE_NAME
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for path in files:
            relative = path.relative_to(ROOT).as_posix()
            info = zipfile.ZipInfo(f"parazoya-apex-frontier-{VERSION}/{relative}", date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            bundle.writestr(info, path.read_bytes())
    archive_hash = sha256(archive)
    (output / f"{ARCHIVE_NAME}.sha256").write_text(f"{archive_hash}  {ARCHIVE_NAME}\n", encoding="utf-8")
    (output / "SHA256SUMS.txt").write_text((ROOT / "SHA256SUMS.txt").read_text(encoding="utf-8"), encoding="utf-8")
    build_report = {
        "archive": str(archive),
        "archive_sha256": archive_hash,
        "source_commit": source_commit,
        "packaging_commit": None,
        "archive_file_count": len(files),
        "manifest_entry_count": len(manifest_lines),
        "reproducibility": "Sorted entries, fixed timestamps and permissions; identical input files produce identical ZIP bytes",
    }
    (output / "build-report.json").write_text(json.dumps(build_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(build_report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
