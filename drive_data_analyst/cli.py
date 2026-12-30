from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import AnalystEngine
from .errors import AnalystError
from .session import AnalyticalSession, SessionStore


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="drive-data-analyst")
    parser.add_argument("--state-dir", default=".drive_data_analyst_state")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("create", help="Create a persistent local analytical session.")

    load = subparsers.add_parser("load", help="Load a local CSV into a session.")
    load.add_argument("--session-id", required=True)
    load.add_argument("--source", required=True, help="Local .csv path; Drive URLs require a connector.")

    ask = subparsers.add_parser("ask", help="Ask a supported deterministic question.")
    ask.add_argument("--session-id", required=True)
    ask.add_argument("question")

    show = subparsers.add_parser("show", help="Show persistent session metadata.")
    show.add_argument("--session-id", required=True)

    refresh = subparsers.add_parser("refresh", help="Reload the source and detect dataset changes.")
    refresh.add_argument("--session-id", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    store = SessionStore(Path(args.state_dir))
    try:
        if args.command == "create":
            session = AnalyticalSession.create(store)
            print(session.session_id)
            return 0
        session = AnalyticalSession.load(store, args.session_id)
        engine = AnalystEngine(session)
        if args.command == "load":
            result = engine.load_source(args.source)
        elif args.command == "ask":
            result = engine.ask(args.question)
        elif args.command == "show":
            result = session.public_metadata()
        elif args.command == "refresh":
            result = engine.refresh()
        else:
            raise AssertionError(args.command)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        if args.command == "ask" and not result.get("ok", False):
            return 2
        return 0
    except (AnalystError, FileNotFoundError, ValueError) as error:
        print(json.dumps({"ok": False, "error": type(error).__name__, "message": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
