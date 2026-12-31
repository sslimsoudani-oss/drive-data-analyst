import io
import json
import platform
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apex_continuity import CONTRACT_VERSION, INTEROP_VERSION, __version__
from apex_continuity.adapters import ContinuityAdapter
from apex_continuity.benchmark import run_benchmark
from apex_continuity.comparison import run_comparative_analysis
from apex_continuity.convergence import run_convergence_suite
from apex_continuity.contracts import validate_campaign_report
from apex_continuity.invariants import bounded_model_check
from apex_continuity.simulator import run_campaign_suite


def main() -> int:
    docs = ROOT / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    test_output = stream.getvalue()
    (docs / "TEST_OUTPUT.txt").write_text(test_output, encoding="utf-8")
    campaigns = run_campaign_suite()
    for campaign in campaigns["campaigns"]:
        validate_campaign_report(campaign)
    (docs / "CAMPAIGN_OUTPUT.json").write_text(json.dumps(campaigns, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    convergence = run_convergence_suite()
    (docs / "CONVERGENCE_OUTPUT.json").write_text(json.dumps(convergence, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    comparison = run_comparative_analysis()
    (docs / "COMPARATIVE_OUTPUT.json").write_text(json.dumps(comparison, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    invariants = bounded_model_check(4)
    (docs / "INVARIANT_OUTPUT.json").write_text(json.dumps(invariants, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    interoperability = ContinuityAdapter().mock_round_trip()
    (docs / "INTEROP_OUTPUT.json").write_text(json.dumps(interoperability, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    performance = run_benchmark()
    (docs / "PERFORMANCE.json").write_text(json.dumps(performance, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report = {
        "package": "parazoya-apex-continuity",
        "version": __version__,
        "contract_version": CONTRACT_VERSION,
        "interop_version": INTEROP_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "environment": {"python_version": platform.python_version(), "platform": platform.platform()},
        "test_suite": {
            "tests_run": result.testsRun,
            "failures": len(result.failures),
            "errors": len(result.errors),
            "skipped": len(result.skipped),
            "success": result.wasSuccessful(),
        },
        "campaign_suite": {
            "campaigns_run": len(campaigns["campaigns"]),
            "all_expected": campaigns["all_expected"],
            "contract_validation": True,
        },
        "convergence_suite": {
            "nominal_status": convergence["nominal"]["status"],
            "failure_variants": len(convergence["failure_variants"]),
            "all_expected": convergence["all_expected"],
        },
        "invariants": {
            "bounded": invariants["bounded"],
            "max_depth": invariants["max_depth"],
            "sequences_checked": invariants["sequences_checked"],
            "states_checked": invariants["states_checked"],
            "violations": len(invariants["violations"]),
            "assurance_level": invariants["assurance_level"],
        },
        "comparison": {"reference_models": len(comparison["rows"]), "rows": comparison["rows"]},
        "interoperability": {"all_expected": interoperability["all_expected"], "contracts": interoperability["contracts"]},
    }
    (docs / "QUALIFICATION_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(test_output, end="")
    print(json.dumps(report["test_suite"], sort_keys=True))
    print(json.dumps(report["campaign_suite"], sort_keys=True))
    print(json.dumps(report["convergence_suite"], sort_keys=True))
    print(json.dumps(report["invariants"], sort_keys=True))
    return 0 if result.wasSuccessful() and campaigns["all_expected"] and convergence["all_expected"] and not invariants["violations"] and interoperability["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
