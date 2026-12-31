import argparse
import json

from . import __version__
from .adapters import InteropAdapter
from .scenarios import SCENARIO_FUNCTIONS, run_all_scenarios


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="apex-aerospace", description="PARAZOYA APEX Aerospace offline demonstrator")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version", help="show package version")
    subparsers.add_parser("demo", help="run all ten deterministic scenarios")
    subparsers.add_parser("interoperability", help="run isolated interoperability mocks")
    scenario_parser = subparsers.add_parser("scenario", help="run one deterministic scenario")
    scenario_parser.add_argument("name", choices=[function.__name__ for function in SCENARIO_FUNCTIONS])
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "interoperability":
        result = InteropAdapter().mock_round_trip()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["all_expected"] else 1
    if args.command == "scenario":
        function = next(function for function in SCENARIO_FUNCTIONS if function.__name__ == args.name)
        result = function()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["checks"]["expected_status_met"] and result["checks"]["scenario_check"] else 1
    result = run_all_scenarios()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["all_expected"] else 1
