import hashlib
import json
import platform
import subprocess
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apex_aerospace import CONTRACT_VERSION, __version__
from apex_aerospace.contracts import validate_run_manifest


def source_commit() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT.parent.parent,
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unavailable"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def package_files() -> list[Path]:
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[0] == "dist" or "__pycache__" in relative.parts or path.suffix == ".pyc":
            continue
        files.append(path)
    return sorted(files, key=lambda path: path.relative_to(ROOT).as_posix())


def main() -> int:
    manifest = {
        "package": "parazoya-apex-aerospace",
        "version": __version__,
        "contract_version": CONTRACT_VERSION,
        "source_commit": source_commit(),
        "build_timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "entrypoint": "PYTHONPATH=src python -m apex_aerospace",
    }
    validate_run_manifest(manifest)
    (ROOT / "BUILD_PROVENANCE.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    files = [path for path in package_files() if path.name != "MANIFEST.sha256"]
    manifest_lines = [f"{sha256_file(path)}  {path.relative_to(ROOT).as_posix()}" for path in files]
    (ROOT / "MANIFEST.sha256").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    archive_path = ROOT / "dist" / f"parazoya-apex-aerospace-{__version__}.zip"
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in package_files():
            archive.write(path, path.relative_to(ROOT).as_posix())
    archive_hash = sha256_file(archive_path)
    hash_path = archive_path.with_suffix(archive_path.suffix + ".sha256")
    hash_path.write_text(f"{archive_hash}  {archive_path.name}\n", encoding="utf-8")
    print(json.dumps({
        "source_commit": manifest["source_commit"],
        "archive": str(archive_path),
        "archive_sha256": archive_hash,
        "files_in_archive": len(package_files()),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
