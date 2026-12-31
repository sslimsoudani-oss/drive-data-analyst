import io
import json
import platform
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apex import CONTRACT_VERSION, __version__
from apex.benchmark import run_benchmark
from apex.demo import run_demo
from apex.evidence import utc_now


def main() -> int:
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    test_output = stream.getvalue()
    (docs / "TEST_OUTPUT.txt").write_text(test_output, encoding="utf-8")
    demo = run_demo()
    (docs / "DEMO_OUTPUT.json").write_text(json.dumps(demo, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    performance = run_benchmark()
    (docs / "PERFORMANCE.json").write_text(json.dumps(performance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = {
        "package": "parazoya-apex",
        "version": __version__,
        "contract_version": CONTRACT_VERSION,
        "generated_at": utc_now(),
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.platform(),
        },
        "test_suite": {
            "tests_run": result.testsRun,
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "success": result.wasSuccessful(),
        },
        "demo": {
            "all_expected": demo["all_expected"],
            "checks": demo["checks"],
        },
    }
    (docs / "QUALIFICATION_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(test_output, end="")
    print(json.dumps(report["test_suite"], sort_keys=True))
    print(json.dumps(report["demo"], sort_keys=True))
    return 0 if result.wasSuccessful() and demo["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
