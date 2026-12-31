#!/usr/bin/env python3
import argparse
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from apex_frontier.adapters import FrontierAdapter
from apex_frontier.benchmark import run_benchmark
from apex_frontier.comparison import run_comparative_analysis
from apex_frontier.convergence import run_convergence_suite
from apex_frontier.invariants import bounded_model_check
from apex_frontier.simulator import run_campaign_suite
from apex_frontier.ui import write_command_center


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(ROOT / "evidence" / "qualification"))
    parser.add_argument("--benchmark-iterations", type=int, default=3)
    parser.add_argument("--model-depth", type=int, default=4)
    args = parser.parse_args()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    summary = {
        "qualification_schema": "parazoya.apex.frontier.qualification.v1",
        "product": "PARAZOYA APEX Frontier",
        "version": "4.0.0",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "assurance_boundary": "Actual offline synthetic execution; not independent qualification, formal verification, certification, or flight readiness.",
        "checks": {},
    }
    test_run = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, env=env, text=True, capture_output=True)
    (output / "tests.log").write_text(test_run.stdout + test_run.stderr, encoding="utf-8")
    summary["checks"]["unit_integration_tests"] = {"returncode": test_run.returncode, "passed": test_run.returncode == 0}
    try:
        campaigns = run_campaign_suite()
        write_json(output / "campaigns.json", campaigns)
        summary["checks"]["adversarial_campaigns"] = {"passed": campaigns["all_expected"], "campaign_count": len(campaigns["campaigns"])}
    except Exception as error:
        summary["checks"]["adversarial_campaigns"] = {"passed": False, "error": str(error)}
    try:
        convergence = run_convergence_suite()
        write_json(output / "convergence.json", convergence)
        summary["checks"]["convergence"] = {"passed": convergence["all_expected"], "failure_variant_count": len(convergence["failure_variants"])}
    except Exception as error:
        summary["checks"]["convergence"] = {"passed": False, "error": str(error)}
    try:
        comparison = run_comparative_analysis()
        write_json(output / "comparison.json", comparison)
        summary["checks"]["reference_comparison"] = {"passed": True, "method": comparison["method"]}
    except Exception as error:
        summary["checks"]["reference_comparison"] = {"passed": False, "error": str(error)}
    try:
        model = bounded_model_check(args.model_depth)
        write_json(output / "model-check.json", model)
        summary["checks"]["bounded_model_check"] = {"passed": not model["violations"], "sequences_checked": model["sequences_checked"], "states_checked": model["states_checked"], "assurance_level": model["assurance_level"]}
    except Exception as error:
        summary["checks"]["bounded_model_check"] = {"passed": False, "error": str(error)}
    try:
        interop = FrontierAdapter().mock_round_trip()
        write_json(output / "interop.json", interop)
        summary["checks"]["interoperability"] = {"passed": interop["all_expected"], "contract_count": len(interop["contracts"])}
    except Exception as error:
        summary["checks"]["interoperability"] = {"passed": False, "error": str(error)}
    try:
        benchmark = run_benchmark(args.benchmark_iterations)
        write_json(output / "benchmark.json", benchmark)
        summary["checks"]["benchmark"] = {"passed": True, "iterations": args.benchmark_iterations, "scenario_count": len(benchmark["scenarios"])}
    except Exception as error:
        summary["checks"]["benchmark"] = {"passed": False, "error": str(error)}
    try:
        center = write_command_center(ROOT / "examples" / "mission-command-center.html")
        summary["checks"]["command_center"] = {"passed": center.exists(), "path": str(center.relative_to(ROOT))}
    except Exception as error:
        summary["checks"]["command_center"] = {"passed": False, "error": str(error)}
    summary["all_expected"] = all(check.get("passed", False) for check in summary["checks"].values())
    write_json(output / "summary.json", summary)
    (output / "qualify.log").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"all_expected": summary["all_expected"], "checks": summary["checks"]}, indent=2, sort_keys=True))
    return 0 if summary["all_expected"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
