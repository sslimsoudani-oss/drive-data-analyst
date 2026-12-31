import argparse
import json
import sys
from pathlib import Path

from . import CONTRACT_VERSION, INTEROP_VERSION, __version__
from .adapters import FrontierAdapter
from .comparison import run_comparative_analysis
from .contracts import contract_manifest
from .convergence import CONVERGENCE_STEPS, run_convergence_chain, run_convergence_suite
from .invariants import bounded_model_check
from .runtime import FrontierRuntime
from .simulator import CAMPAIGNS, run_campaign, run_campaign_suite
from .ui import write_command_center


def _emit(value, output: str | None = None, summary: bool = False) -> None:
    if summary and isinstance(value, dict):
        value = {
            "product": "PARAZOYA APEX Frontier",
            "version": __version__,
            "status": value.get("status"),
            "all_expected": value.get("all_expected"),
            "scenario": value.get("scenario"),
            "checks": value.get("checks"),
            "campaign_count": len(value.get("campaigns", [])) or None,
            "failure_variant_count": len(value.get("failure_variants", [])) or None,
        }
        value = {key: item for key, item in value.items() if item is not None}
    text = json.dumps(value, indent=2, sort_keys=True) + "\n"
    if output:
        destination = Path(output)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        sys.stderr.write(f"wrote {destination}\n")
    else:
        sys.stdout.write(text)


def _demo() -> dict:
    runtime = FrontierRuntime(verification_mode="frontier").start()
    try:
        results = [runtime.execute_task(task_id) for task_id in ("sense", "analyze", "report")]
        report = runtime.report()
        report["task_results"] = results
        report["checks"] = {"all_tasks_verified": all(result["status"] == "VERIFIED" for result in results)}
        return report
    finally:
        runtime.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="apex-frontier", description="PARAZOYA APEX Frontier offline mission assurance demonstrator")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="execute the nominal three-task synthetic mission")
    campaign = sub.add_parser("campaign", help="execute one adversarial campaign")
    campaign.add_argument("name", choices=sorted(CAMPAIGNS))
    campaign.add_argument("--mode", default="frontier", choices=["none", "local", "continuity", "single", "frontier"])
    campaign.add_argument("--seed", type=int, default=1001)
    campaign.add_argument("--output")
    suite = sub.add_parser("campaign-suite", help="execute all deterministic adversarial campaigns")
    suite.add_argument("--mode", default="frontier", choices=["none", "local", "continuity", "single", "frontier"])
    suite.add_argument("--seed", type=int, default=1001)
    suite.add_argument("--output")
    convergence = sub.add_parser("convergence", help="execute the cross-product recovery chain")
    convergence.add_argument("--fail-at", choices=CONVERGENCE_STEPS)
    convergence.add_argument("--mode", default="frontier", choices=["none", "local", "continuity", "single", "frontier"])
    convergence.add_argument("--output")
    convergence_suite = sub.add_parser("convergence-suite", help="execute nominal and seven failure-injected convergence chains")
    convergence_suite.add_argument("--mode", default="frontier", choices=["none", "local", "continuity", "single", "frontier"])
    convergence_suite.add_argument("--output")
    compare = sub.add_parser("compare", help="run explicit reference-model comparison")
    compare.add_argument("--output")
    model = sub.add_parser("model-check", help="run bounded state-space model checking")
    model.add_argument("--depth", type=int, default=4)
    model.add_argument("--output")
    interop = sub.add_parser("interop", help="validate versioned interoperability mocks")
    interop.add_argument("--output")
    schemas = sub.add_parser("schemas", help="show versioned schema manifest")
    schemas.add_argument("--output")
    center = sub.add_parser("command-center", help="generate the offline Mission Command Center")
    center.add_argument("--output", default="dist/mission-command-center.html")
    center.add_argument("--campaign", choices=sorted(CAMPAIGNS))
    center.add_argument("--mode", default="frontier", choices=["none", "local", "continuity", "single", "frontier"])
    center.add_argument("--seed", type=int, default=1001)
    center.add_argument("--single", action="store_true", help="embed only the selected report instead of the full campaign suite")
    bench = sub.add_parser("benchmark", help="run reproducible CPU-first benchmarks")
    bench.add_argument("--iterations", type=int, default=5)
    bench.add_argument("--output")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "demo":
        _emit(_demo(), summary=True)
    elif args.command == "campaign":
        _emit(run_campaign(args.name, args.mode, args.seed), args.output, summary=True)
    elif args.command == "campaign-suite":
        _emit(run_campaign_suite(args.mode, args.seed), args.output, summary=True)
    elif args.command == "convergence":
        _emit(run_convergence_chain(args.fail_at, args.mode), args.output, summary=True)
    elif args.command == "convergence-suite":
        _emit(run_convergence_suite(args.mode), args.output, summary=True)
    elif args.command == "compare":
        _emit(run_comparative_analysis(), args.output)
    elif args.command == "model-check":
        _emit(bounded_model_check(args.depth), args.output)
    elif args.command == "interop":
        _emit(FrontierAdapter().mock_round_trip(), args.output)
    elif args.command == "schemas":
        _emit(contract_manifest(), args.output)
    elif args.command == "command-center":
        destination = write_command_center(args.output, args.campaign, args.mode, args.seed, not args.single)
        _emit({"command_center": str(destination), "version": __version__, "architecture_contract": CONTRACT_VERSION, "interop_contract": INTEROP_VERSION, "simulated": True})
    elif args.command == "benchmark":
        from .benchmark import run_benchmark

        _emit(run_benchmark(args.iterations), args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
