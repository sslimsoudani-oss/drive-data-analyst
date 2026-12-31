import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify_manifest(root: Path) -> int:
    count = 0
    for line in (root / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        expected, relative = line.split("  ", 1)
        path = root / relative
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != expected:
            raise RuntimeError(f"manifest mismatch: {relative}")
        count += 1
    return count


def run(command: list[str], cwd: Path, env: dict) -> str:
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(command)}\n{result.stdout}\n{result.stderr}")
    return result.stdout + result.stderr


def main() -> int:
    archive = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "parazoya-apex-continuity-3.0.0.zip"
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        with zipfile.ZipFile(archive) as bundle:
            bad = bundle.testzip()
            if bad is not None:
                raise RuntimeError(f"corrupt archive member: {bad}")
            bundle.extractall(root)
        manifest_count = verify_manifest(root)
        env = dict(os.environ)
        env["PYTHONPATH"] = "src"
        test_output = run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], root, env)
        run([sys.executable, "-m", "apex_continuity", "demo"], root, env)
        run([sys.executable, "-m", "apex_continuity", "converge"], root, env)
        run([sys.executable, "scripts/qualify.py"], root, env)
        print(json.dumps({"archive": str(archive), "extracted_files": len(zipfile.ZipFile(archive).namelist()), "manifest_entries_verified": manifest_count, "tests": "passed", "campaigns": "passed", "convergence": "passed", "qualification": "passed", "test_tail": test_output.strip().splitlines()[-1]}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
