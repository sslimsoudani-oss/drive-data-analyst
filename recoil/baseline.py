from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS manual_state (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    status TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    ledger_json TEXT NOT NULL,
    notifications_json TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id)
);
"""


def emit(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def get_state(conn: sqlite3.Connection, tenant: str, task_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM manual_state WHERE tenant = ? AND task_id = ?", (tenant, task_id)
    ).fetchone()
    if row is None:
        raise ValueError("manual task not found or tenant denied")
    return row


def save_state(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    status: str,
    ledger: list[dict[str, Any]],
    notifications: list[dict[str, Any]],
) -> None:
    conn.execute(
        "UPDATE manual_state SET status = ?, ledger_json = ?, notifications_json = ? WHERE tenant = ? AND task_id = ?",
        (status, json.dumps(ledger, sort_keys=True), json.dumps(notifications, sort_keys=True), tenant, task_id),
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="recoil-manual-baseline")
    parser.add_argument("--db", required=True)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init")
    run = subparsers.add_parser("run")
    run.add_argument("--tenant", required=True)
    run.add_argument("--task", required=True)
    run.add_argument("--amount-cents", type=int, default=1000)
    run.add_argument("--crash-after", type=int)
    rollback = subparsers.add_parser("rollback")
    rollback.add_argument("--tenant", required=True)
    rollback.add_argument("--task", required=True)
    status = subparsers.add_parser("status")
    status.add_argument("--tenant", required=True)
    status.add_argument("--task", required=True)
    subparsers.add_parser("verify")
    args = parser.parse_args(argv)
    try:
        conn = sqlite3.connect(args.db)
        conn.row_factory = sqlite3.Row
        if args.command == "init":
            conn.executescript(SCHEMA)
            conn.commit()
            emit({"status": "initialized", "comparator": "manual_sql_rollback"})
            return 0
        if args.command == "verify":
            emit({"valid": False, "reason": "manual runbook has no tamper-evident evidence chain"})
            return 4
        if args.command == "run":
            if args.amount_cents <= 0:
                raise ValueError("amount-cents must be positive")
            if conn.execute(
                "SELECT 1 FROM manual_state WHERE tenant = ? AND task_id = ?",
                (args.tenant, args.task),
            ).fetchone():
                emit({"error": "duplicate task"})
                return 3
            conn.execute(
                "INSERT INTO manual_state(tenant, task_id, status, amount_cents, ledger_json, notifications_json) VALUES (?, ?, ?, ?, ?, ?)",
                (args.tenant, args.task, "new", args.amount_cents, "[]", "[]"),
            )
            conn.commit()
            row = get_state(conn, args.tenant, args.task)
            ledger = json.loads(row["ledger_json"])
            notifications = json.loads(row["notifications_json"])
            transitions = ["requested", "approved", "paid", "notified"]
            for seq, next_status in enumerate(transitions, start=1):
                if next_status == "paid":
                    ledger.append(
                        {
                            "entry_type": "payment",
                            "amount_cents": args.amount_cents,
                            "idempotency_key": f"manual:{args.task}:3",
                        }
                    )
                if next_status == "notified":
                    notifications.append(
                        {
                            "channel": "synthetic-outbox",
                            "idempotency_key": f"manual:{args.task}:4",
                        }
                    )
                save_state(conn, args.tenant, args.task, next_status, ledger, notifications)
                conn.commit()
                if args.crash_after == seq:
                    conn.close()
                    sys.stdout.flush()
                    sys.stderr.flush()
                    os._exit(70)
            emit({"status": "notified", "comparator": "manual_sql_rollback"})
            return 0
        if args.command == "rollback":
            row = get_state(conn, args.tenant, args.task)
            ledger = json.loads(row["ledger_json"])
            notifications = json.loads(row["notifications_json"])
            ledger.append(
                {
                    "entry_type": "reversal",
                    "amount_cents": int(row["amount_cents"]),
                    "idempotency_key": "manual-rollback",
                }
            )
            next_status = "reversed" if row["status"] in {"paid", "notified", "reversed"} else "cancelled"
            save_state(conn, args.tenant, args.task, next_status, ledger, notifications)
            conn.commit()
            emit({"status": next_status, "reversal_count": len(ledger)})
            return 0
        if args.command == "status":
            row = get_state(conn, args.tenant, args.task)
            emit(
                {
                    "tenant": args.tenant,
                    "task_id": args.task,
                    "status": row["status"],
                    "domain_state": {
                        "refund_status": row["status"],
                        "amount_cents": int(row["amount_cents"]),
                        "ledger": json.loads(row["ledger_json"]),
                        "notifications": json.loads(row["notifications_json"]),
                    },
                }
            )
            return 0
        raise ValueError("unknown command")
    except (ValueError, sqlite3.Error) as exc:
        print(json.dumps({"error": "BASELINE_ERROR", "message": str(exc)}), file=sys.stderr)
        return 5
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main())
