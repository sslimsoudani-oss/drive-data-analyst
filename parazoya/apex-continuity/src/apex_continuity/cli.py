import argparse
import json

from . import __version__
from .adapters import ContinuityAdapter
from .comparison import run_comparative_analysis
from .convergence import run_convergence_suite
from .invariants import bounded_model_check
from .simulator import CAMPAIGNS, run_campaign, run_campaign_suite


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="apex-continuity", description="PARAZOYA APEX Mission Continuity offline demonstrator")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version")
    subparsers.add_parser("demo")
    subparsers.add_parser("converge")
    subparsers.add_parser("compare")
    subparsers.add_parser("interoperability")
    subparsers.add_parser("invariants")
    campaign_parser = subparsers.add_parser("campaign")
    campaign_parser.add_argument("name", choices=list(CAMPAIGNS))
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "interoperability":
        result = ContinuityAdapter().mock_round_trip()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["all_expected"] else 1
    if args.command == "invariants":
        result = bounded_model_check(4)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if not result["violations"] else 1
    if args.command == "campaign":
        result = run_campaign(args.name)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["checks"]["expected_status_met"] and result["checks"]["scenario_check"] else 1
    if args.command == "converge":
        result = run_convergence_suite()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["all_expected"] else 1
    if args.command == "compare":
        result = run_comparative_analysis()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    result = run_campaign_suite()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["all_expected"] else 1
