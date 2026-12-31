import io
import io
import json
import platform
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apex_aerospace import CONTRACT_VERSION, INTEROP_VERSION, __version__
from apex_aerospace.adapters import InteropAdapter
from apex_aerospace.benchmark import run_benchmark
from apex_aerospace.contracts import validate_scenario_report
from apex_aerospace.scenarios import run_all_scenarios


def main() -> int:
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    test_output = stream.getvalue()
    (docs / "TEST_OUTPUT.txt").write_text(test_output, encoding="utf-8")
    scenarios = run_all_scenarios()
    for scenario in scenarios["scenarios"]:
        validate_scenario_report(scenario)
    (docs / "SCENARIO_OUTPUT.json").write_text(json.dumps(scenarios, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    interoperability = InteropAdapter().mock_round_trip()
    (docs / "INTEROP_OUTPUT.json").write_text(json.dumps(interoperability, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    performance = run_benchmark()
    (docs / "PERFORMANCE.json").write_text(json.dumps(performance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    from datetime import datetime, timezone
    report = {
        "package": "parazoya-apex-aerospace",
        "version": __version__,
        "contract_version": CONTRACT_VERSION,
        "interop_version": INTEROP_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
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
        "scenario_suite": {
            "scenarios_run": len(scenarios["scenarios"]),
            "all_expected": scenarios["all_expected"],
            "status_coverage": scenarios["status_coverage"],
            "contract_validation": True,
        },
        "interoperability": {
            "all_expected": interoperability["all_expected"],
            "contracts": interoperability["contracts"],
        },
    }
    (docs / "QUALIFICATION_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(test_output, end="")
    print(json.dumps(report["test_suite"], sort_keys=True))
    print(json.dumps(report["scenario_suite"], sort_keys=True))
    print(json.dumps(report["interoperability"], sort_keys=True))
    return 0 if result.wasSuccessful() and scenarios["all_expected"] and interoperability["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
