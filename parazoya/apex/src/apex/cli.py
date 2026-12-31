import argparse
import json

from .demo import run_demo
from .engine import ApexEngine
from .memory import MemoryStore


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="apex", description="PARAZOYA APEX local agentic runtime")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run", help="run a deterministic goal")
    run_parser.add_argument("goal")
    run_parser.add_argument("--memory", help="optional JSON memory file")
    run_parser.add_argument("--allow-writes", action="store_true")
    run_parser.add_argument("--approve-writes", action="store_true")
    demo_parser = subparsers.add_parser("demo", help="run reproducible demonstration scenarios")
    subparsers.add_parser("version", help="show package version")
    args = parser.parse_args(argv)
    if args.command == "version":
        from . import __version__
        print(__version__)
        return 0
    if args.command == "demo":
        result = run_demo()
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["all_expected"] else 1
    memory = MemoryStore(args.memory) if args.memory else None
    approver = (lambda call: True) if args.approve_writes else None
    engine = ApexEngine(memory=memory, allow_writes=args.allow_writes, approver=approver)
    result = engine.run(args.goal)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "completed" else 1
