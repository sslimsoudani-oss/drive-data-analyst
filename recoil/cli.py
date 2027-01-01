from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from typing import Any

from .core import (
    PRODUCT_NAME,
    PRODUCT_VERSION,
    RecoilError,
    apply_plan,
    build_plan,
    connect,
    create_task,
    evidence_rows,
    execute_step,
    task_status,
    utc_now,
    verify_evidence,
    workflow_steps,
    append_evidence,
)

DEFAULT_MAX_ACTIONS = 8
DEFAULT_MAX_INPUT_BYTES = 4096


def load_config(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            value = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise RecoilError(f"invalid config: {exc}", 2, "RECOIL_INVALID_CONFIG") from exc
    if not isinstance(value, dict):
        raise RecoilError("config must be a JSON object", 2, "RECOIL_INVALID_CONFIG")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recoil", description="RECOIL recovery compiler for partially executed workflows"
    )
    parser.add_argument("--config", help="JSON configuration path")
    parser.add_argument("--db", help="SQLite database path")
    parser.add_argument("--version", action="version", version=f"{PRODUCT_NAME} {PRODUCT_VERSION}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="initialize a RECOIL database")

    demo = subparsers.add_parser("demo", help="run the synthetic refund_v1 workflow")
    demo.add_argument("--tenant", required=True)
    demo.add_argument("--task", required=True)
    demo.add_argument("--amount-cents", type=int, default=1000)
    demo.add_argument("--note", default="")
    demo.add_argument("--crash-after", type=int)
    demo.add_argument("--fail-after", type=int)

    for name in ("status", "verify", "evidence"):
        command = subparsers.add_parser(name)
        command.add_argument("--tenant", required=True)
        command.add_argument("--task", required=True)

    plan = subparsers.add_parser("plan", help="compile a rollback or resume plan")
    plan.add_argument("--tenant", required=True)
    plan.add_argument("--task", required=True)
    plan.add_argument("--mode", choices=["rollback", "resume"], required=True)
    plan.add_argument("--max-actions", type=int)

    apply = subparsers.add_parser("apply", help="apply an approved recovery plan")
    apply.add_argument("--tenant", required=True)
    apply.add_argument("--task", required=True)
    apply.add_argument("--plan", required=True)
    apply.add_argument("--max-actions", type=int)
    apply.add_argument("--approve", action="store_true", help="human approval gate")
    return parser


def _database(args: argparse.Namespace, config: dict[str, Any]) -> str:
    return args.db or config.get("database") or "recoil.db"


def _max_actions(args: argparse.Namespace, config: dict[str, Any]) -> int:
    value = args.max_actions if getattr(args, "max_actions", None) is not None else config.get(
        "max_actions", DEFAULT_MAX_ACTIONS
    )
    if not isinstance(value, int) or value <= 0:
        raise RecoilError("max-actions must be a positive integer", 2, "RECOIL_INVALID_INPUT")
    return value


def _emit(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def _run_demo(
    conn: sqlite3.Connection,
    args: argparse.Namespace,
    config: dict[str, Any],
) -> int:
    max_input_bytes = config.get("max_input_bytes", DEFAULT_MAX_INPUT_BYTES)
    if not isinstance(max_input_bytes, int) or max_input_bytes <= 0:
        raise RecoilError("max_input_bytes must be a positive integer", 2, "RECOIL_INVALID_CONFIG")
    if len(args.note.encode("utf-8")) > max_input_bytes:
        raise RecoilError("note exceeds max_input_bytes", 7, "RECOIL_RESOURCE_LIMIT")
    allowed = config.get("allowed_workflows", ["refund_v1"])
    if "refund_v1" not in allowed:
        raise RecoilError("refund_v1 is not allowed by config", 5, "RECOIL_DENIED")
    create_task(conn, args.tenant, args.task, args.amount_cents, args.note)
    steps = workflow_steps(args.amount_cents)
    if args.crash_after is not None and args.crash_after <= 0:
        raise RecoilError("crash-after must be positive", 2, "RECOIL_INVALID_INPUT")
    if args.fail_after is not None and args.fail_after <= 0:
        raise RecoilError("fail-after must be positive", 2, "RECOIL_INVALID_INPUT")
    for step in steps:
        execute_step(conn, args.tenant, args.task, step)
        completed = int(step["seq"])
        if args.crash_after == completed or args.fail_after == completed:
            if args.fail_after == completed:
                conn.execute(
                    "UPDATE tasks SET status = 'interrupted', updated_at = ? WHERE tenant = ? AND task_id = ?",
                    (utc_now(), args.tenant, args.task),
                )
                append_evidence(
                    conn,
                    args.tenant,
                    args.task,
                    "execution.interrupted",
                    {"after_seq": completed},
                )
                conn.commit()
                _emit({"status": "interrupted", "after_seq": completed})
                return 70
            conn.commit()
            sys.stdout.flush()
            sys.stderr.flush()
            conn.close()
            os._exit(70)
    conn.execute(
        "UPDATE tasks SET status = 'completed', updated_at = ? WHERE tenant = ? AND task_id = ?",
        (utc_now(), args.tenant, args.task),
    )
    append_evidence(
        conn, args.tenant, args.task, "execution.completed", {"workflow": "refund_v1"}
    )
    conn.commit()
    _emit(task_status(conn, args.tenant, args.task))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        db_path = _database(args, config)
        if args.command == "init":
            conn = connect(db_path, initialize=True)
            conn.close()
            _emit({"status": "initialized", "database": db_path, "product": PRODUCT_NAME})
            return 0
        conn = connect(db_path)
        try:
            if args.command == "demo":
                return _run_demo(conn, args, config)
            if args.command == "status":
                _emit(task_status(conn, args.tenant, args.task))
                return 0
            if args.command == "verify":
                _emit(verify_evidence(conn, args.tenant, args.task))
                return 0
            if args.command == "evidence":
                _emit(evidence_rows(conn, args.tenant, args.task))
                return 0
            if args.command == "plan":
                _emit(
                    build_plan(
                        conn,
                        args.tenant,
                        args.task,
                        args.mode,
                        _max_actions(args, config),
                    )
                )
                return 0
            if args.command == "apply":
                if not args.approve:
                    raise RecoilError(
                        "human approval required; pass --approve", 5, "RECOIL_APPROVAL_REQUIRED"
                    )
                _emit(
                    apply_plan(
                        conn,
                        args.tenant,
                        args.task,
                        args.plan,
                        _max_actions(args, config),
                    )
                )
                return 0
            raise RecoilError("unknown command", 2, "RECOIL_INVALID_INPUT")
        finally:
            conn.close()
    except RecoilError as exc:
        print(
            json.dumps({"error": exc.error_code, "message": str(exc)}, sort_keys=True),
            file=sys.stderr,
        )
        return exc.exit_code
    except sqlite3.Error as exc:
        print(
            json.dumps({"error": "RECOIL_DATABASE_ERROR", "message": str(exc)}, sort_keys=True),
            file=sys.stderr,
        )
        return 1
    except (ValueError, TypeError) as exc:
        print(
            json.dumps({"error": "RECOIL_INVALID_INPUT", "message": str(exc)}, sort_keys=True),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
