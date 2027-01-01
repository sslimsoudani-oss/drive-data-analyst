from __future__ import annotations

import hashlib
import json
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PRODUCT_NAME = "RECOIL"
PRODUCT_VERSION = "1.0.0"
SCHEMA_VERSION = 1
GENESIS = "GENESIS"
ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


class RecoilError(Exception):
    def __init__(self, message: str, exit_code: int = 1, error_code: str = "RECOIL_ERROR"):
        super().__init__(message)
        self.exit_code = exit_code
        self.error_code = error_code


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    workflow TEXT NOT NULL,
    status TEXT NOT NULL,
    input_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id)
);
CREATE TABLE IF NOT EXISTS intents (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    kind TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    status TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id, seq),
    UNIQUE (tenant, task_id, idempotency_key),
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS effects (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    kind TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id, seq),
    UNIQUE (tenant, task_id, idempotency_key),
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS domain_state (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    state_json TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id),
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS evidence (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    seq INTEGER NOT NULL,
    kind TEXT NOT NULL,
    body_json TEXT NOT NULL,
    prev_hash TEXT NOT NULL,
    hash TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id, seq),
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS plans (
    token_hash TEXT PRIMARY KEY,
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    actions_json TEXT NOT NULL,
    evidence_head TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS recovery_actions (
    tenant TEXT NOT NULL,
    task_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL,
    plan_hash TEXT NOT NULL,
    action_index INTEGER NOT NULL,
    kind TEXT NOT NULL,
    target_seq INTEGER,
    status TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY (tenant, task_id, idempotency_key),
    FOREIGN KEY (tenant, task_id) REFERENCES tasks(tenant, task_id) ON DELETE CASCADE
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def connect(db_path: str, initialize: bool = False) -> sqlite3.Connection:
    path = Path(db_path)
    if not initialize and not path.exists():
        raise RecoilError(
            f"database not initialized: {db_path}", 4, "RECOIL_DB_MISSING"
        )
    try:
        conn = sqlite3.connect(path)
    except sqlite3.Error as exc:
        raise RecoilError(f"cannot open database: {exc}", 4, "RECOIL_DB_OPEN") from exc
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    if initialize:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES('schema_version', ?)",
            (str(SCHEMA_VERSION),),
        )
        conn.execute(
            "INSERT OR REPLACE INTO meta(key, value) VALUES('product', ?)",
            (f"{PRODUCT_NAME} {PRODUCT_VERSION}",),
        )
        conn.commit()
    else:
        try:
            row = conn.execute(
                "SELECT value FROM meta WHERE key = 'schema_version'"
            ).fetchone()
        except sqlite3.OperationalError as exc:
            conn.close()
            raise RecoilError(
                f"database not initialized: {db_path}", 4, "RECOIL_DB_MISSING"
            ) from exc
        if row is None or row["value"] != str(SCHEMA_VERSION):
            conn.close()
            raise RecoilError(
                "unsupported database schema", 4, "RECOIL_SCHEMA_VERSION"
            )
    return conn


def validate_id(value: str, label: str) -> None:
    if not ID_PATTERN.fullmatch(value):
        raise RecoilError(
            f"invalid {label}; use 1-64 letters, digits, dot, underscore, or hyphen",
            2,
            "RECOIL_INVALID_INPUT",
        )


def workflow_steps(amount_cents: int) -> list[dict[str, Any]]:
    return [
        {
            "seq": 1,
            "kind": "refund.requested",
            "compensation": "refund.cancelled",
            "payload": {"amount_cents": amount_cents},
        },
        {
            "seq": 2,
            "kind": "refund.approved",
            "compensation": "refund.cancelled",
            "payload": {},
        },
        {
            "seq": 3,
            "kind": "refund.paid",
            "compensation": "refund.reversed",
            "payload": {"amount_cents": amount_cents},
        },
        {
            "seq": 4,
            "kind": "customer.notified",
            "compensation": None,
            "payload": {"channel": "synthetic-outbox"},
        },
    ]


def append_evidence(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    kind: str,
    body: dict[str, Any],
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT COALESCE(MAX(seq), 0) AS max_seq FROM evidence WHERE tenant = ? AND task_id = ?",
        (tenant, task_id),
    ).fetchone()
    seq = int(row["max_seq"]) + 1
    previous = conn.execute(
        "SELECT hash FROM evidence WHERE tenant = ? AND task_id = ? ORDER BY seq DESC LIMIT 1",
        (tenant, task_id),
    ).fetchone()
    prev_hash = previous["hash"] if previous else GENESIS
    body_json = canonical_json(body)
    evidence_hash = sha256(prev_hash + canonical_json({"kind": kind, "body": body}))
    created_at = utc_now()
    conn.execute(
        "INSERT INTO evidence(tenant, task_id, seq, kind, body_json, prev_hash, hash, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (tenant, task_id, seq, kind, body_json, prev_hash, evidence_hash, created_at),
    )
    return {
        "seq": seq,
        "kind": kind,
        "body": body,
        "prev_hash": prev_hash,
        "hash": evidence_hash,
        "created_at": created_at,
    }


def verify_evidence(
    conn: sqlite3.Connection, tenant: str, task_id: str
) -> dict[str, Any]:
    rows = conn.execute(
        "SELECT * FROM evidence WHERE tenant = ? AND task_id = ? ORDER BY seq",
        (tenant, task_id),
    ).fetchall()
    previous = GENESIS
    for expected_seq, row in enumerate(rows, start=1):
        if int(row["seq"]) != expected_seq:
            raise RecoilError(
                f"evidence sequence gap at {expected_seq}", 6, "RECOIL_EVIDENCE_TAMPERED"
            )
        if row["prev_hash"] != previous:
            raise RecoilError(
                f"evidence previous-hash mismatch at {expected_seq}",
                6,
                "RECOIL_EVIDENCE_TAMPERED",
            )
        try:
            body = json.loads(row["body_json"])
        except (json.JSONDecodeError, TypeError) as exc:
            raise RecoilError(
                f"evidence body is invalid at {expected_seq}",
                6,
                "RECOIL_EVIDENCE_TAMPERED",
            ) from exc
        expected_hash = sha256(
            previous + canonical_json({"kind": row["kind"], "body": body})
        )
        if row["hash"] != expected_hash:
            raise RecoilError(
                f"evidence hash mismatch at {expected_seq}",
                6,
                "RECOIL_EVIDENCE_TAMPERED",
            )
        previous = row["hash"]
    return {"valid": True, "count": len(rows), "head": previous}


def get_task(conn: sqlite3.Connection, tenant: str, task_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM tasks WHERE tenant = ? AND task_id = ?", (tenant, task_id)
    ).fetchone()
    if row is None:
        raise RecoilError(
            "task not found or tenant denied", 5, "RECOIL_NOT_FOUND_OR_DENIED"
        )
    return row


def get_domain_state(
    conn: sqlite3.Connection, tenant: str, task_id: str
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT state_json FROM domain_state WHERE tenant = ? AND task_id = ?",
        (tenant, task_id),
    ).fetchone()
    if row is None:
        raise RecoilError("domain state missing", 4, "RECOIL_STATE_MISSING")
    return json.loads(row["state_json"])


def save_domain_state(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    state: dict[str, Any],
) -> None:
    conn.execute(
        "UPDATE domain_state SET state_json = ? WHERE tenant = ? AND task_id = ?",
        (canonical_json(state), tenant, task_id),
    )


def create_task(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    amount_cents: int,
    note: str,
) -> None:
    validate_id(tenant, "tenant")
    validate_id(task_id, "task")
    if amount_cents <= 0:
        raise RecoilError("amount-cents must be positive", 2, "RECOIL_INVALID_INPUT")
    task_input = {"workflow": "refund_v1", "amount_cents": amount_cents, "note": note}
    now = utc_now()
    try:
        conn.execute(
            "INSERT INTO tasks(tenant, task_id, workflow, status, input_json, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tenant, task_id, "refund_v1", "running", canonical_json(task_input), now, now),
        )
        state = {
            "refund_status": "new",
            "amount_cents": amount_cents,
            "ledger": [],
            "notifications": [],
        }
        conn.execute(
            "INSERT INTO domain_state(tenant, task_id, state_json) VALUES (?, ?, ?)",
            (tenant, task_id, canonical_json(state)),
        )
        append_evidence(
            conn,
            tenant,
            task_id,
            "task.created",
            {"workflow": "refund_v1", "input": task_input},
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        conn.rollback()
        raise RecoilError(
            "duplicate task", 3, "RECOIL_DUPLICATE_TASK"
        ) from exc


def _append_ledger(
    state: dict[str, Any], entry_type: str, amount_cents: int, key: str
) -> None:
    for entry in state["ledger"]:
        if entry["idempotency_key"] == key:
            return
    state["ledger"].append(
        {
            "entry_type": entry_type,
            "amount_cents": amount_cents,
            "idempotency_key": key,
        }
    )


def _apply_domain_effect(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    kind: str,
    payload: dict[str, Any],
    key: str,
) -> None:
    state = get_domain_state(conn, tenant, task_id)
    status = state["refund_status"]
    amount = int(state["amount_cents"])
    if kind == "refund.requested":
        if status not in {"new", "requested"}:
            raise RecoilError("invalid requested transition", 1, "RECOIL_TRANSITION")
        state["refund_status"] = "requested"
    elif kind == "refund.approved":
        if status not in {"requested", "approved"}:
            raise RecoilError("invalid approved transition", 1, "RECOIL_TRANSITION")
        state["refund_status"] = "approved"
    elif kind == "refund.paid":
        if status not in {"approved", "paid"}:
            raise RecoilError("invalid paid transition", 1, "RECOIL_TRANSITION")
        state["refund_status"] = "paid"
        _append_ledger(state, "payment", amount, key)
    elif kind == "customer.notified":
        if status not in {"paid", "notified"}:
            raise RecoilError("invalid notification transition", 1, "RECOIL_TRANSITION")
        if not any(n["idempotency_key"] == key for n in state["notifications"]):
            state["notifications"].append(
                {"channel": payload.get("channel", "synthetic-outbox"), "idempotency_key": key}
            )
        state["refund_status"] = "notified"
    else:
        raise RecoilError(f"unknown effect kind: {kind}", 2, "RECOIL_INVALID_INPUT")
    save_domain_state(conn, tenant, task_id, state)


def execute_step(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    step: dict[str, Any],
) -> str:
    seq = int(step["seq"])
    kind = step["kind"]
    key = f"{task_id}:{seq}:{kind}"
    try:
        conn.execute("BEGIN IMMEDIATE")
        effect = conn.execute(
            "SELECT * FROM effects WHERE tenant = ? AND task_id = ? AND seq = ?",
            (tenant, task_id, seq),
        ).fetchone()
        if effect is not None and effect["status"] == "applied":
            conn.commit()
            return "skipped"
        intent = conn.execute(
            "SELECT * FROM intents WHERE tenant = ? AND task_id = ? AND seq = ?",
            (tenant, task_id, seq),
        ).fetchone()
        if intent is None:
            conn.execute(
                "INSERT INTO intents(tenant, task_id, seq, kind, idempotency_key, payload_json, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (tenant, task_id, seq, kind, key, canonical_json(step["payload"]), "recorded"),
            )
            append_evidence(
                conn,
                tenant,
                task_id,
                "intent.recorded",
                {"seq": seq, "kind": kind, "idempotency_key": key},
            )
        _apply_domain_effect(
            conn, tenant, task_id, kind, dict(step["payload"]), key
        )
        conn.execute(
            "INSERT INTO effects(tenant, task_id, seq, kind, idempotency_key, status, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (tenant, task_id, seq, kind, key, "applied", canonical_json(step["payload"])),
        )
        conn.execute(
            "UPDATE intents SET status = 'executed' WHERE tenant = ? AND task_id = ? AND seq = ?",
            (tenant, task_id, seq),
        )
        append_evidence(
            conn,
            tenant,
            task_id,
            "effect.applied",
            {"seq": seq, "kind": kind, "idempotency_key": key},
        )
        conn.execute(
            "UPDATE tasks SET status = 'running', updated_at = ? WHERE tenant = ? AND task_id = ?",
            (utc_now(), tenant, task_id),
        )
        conn.commit()
        return "applied"
    except Exception:
        conn.rollback()
        raise


def _compensate_domain(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    source_kind: str,
    recovery_key: str,
) -> None:
    state = get_domain_state(conn, tenant, task_id)
    status = state["refund_status"]
    amount = int(state["amount_cents"])
    if source_kind == "refund.paid":
        if status == "paid":
            state["refund_status"] = "reversed"
            _append_ledger(state, "reversal", amount, recovery_key)
        elif status != "reversed":
            raise RecoilError("cannot reverse refund from current state", 1, "RECOIL_TRANSITION")
    elif source_kind in {"refund.requested", "refund.approved"}:
        if status in {"requested", "approved"}:
            state["refund_status"] = "cancelled"
        elif status not in {"cancelled", "reversed"}:
            raise RecoilError("cannot cancel refund from current state", 1, "RECOIL_TRANSITION")
    else:
        raise RecoilError(f"effect is not compensatable: {source_kind}", 5, "RECOIL_NOT_COMPENSATABLE")
    save_domain_state(conn, tenant, task_id, state)


def build_plan(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    mode: str,
    max_actions: int,
) -> dict[str, Any]:
    if max_actions <= 0:
        raise RecoilError("max-actions must be positive", 2, "RECOIL_INVALID_INPUT")
    verify_evidence(conn, tenant, task_id)
    task = get_task(conn, tenant, task_id)
    task_input = json.loads(task["input_json"])
    steps = workflow_steps(int(task_input["amount_cents"]))
    by_kind = {step["kind"]: step for step in steps}
    effects = conn.execute(
        "SELECT * FROM effects WHERE tenant = ? AND task_id = ? AND status = 'applied' ORDER BY seq DESC",
        (tenant, task_id),
    ).fetchall()
    actions: list[dict[str, Any]] = []
    blocked = False
    if mode == "rollback":
        for effect in effects:
            step = by_kind.get(effect["kind"])
            if step is None or step["compensation"] is None:
                blocked = True
                actions.append(
                    {
                        "action": "human_review",
                        "reason": "non_compensatable_effect",
                        "effect_seq": int(effect["seq"]),
                        "kind": effect["kind"],
                    }
                )
                continue
            actions.append(
                {
                    "action": "compensate",
                    "target_seq": int(effect["seq"]),
                    "source_kind": effect["kind"],
                    "kind": step["compensation"],
                    "idempotency_key": f"comp:{task_id}:{effect['seq']}",
                }
            )
    elif mode == "resume":
        applied_seqs = {int(effect["seq"]) for effect in effects}
        intents = {
            int(row["seq"]): row
            for row in conn.execute(
                "SELECT * FROM intents WHERE tenant = ? AND task_id = ?",
                (tenant, task_id),
            ).fetchall()
        }
        for step in steps:
            if int(step["seq"]) in applied_seqs:
                continue
            intent = intents.get(int(step["seq"]))
            key = (
                intent["idempotency_key"]
                if intent is not None
                else f"{task_id}:{step['seq']}:{step['kind']}"
            )
            actions.append(
                {
                    "action": "execute",
                    "seq": int(step["seq"]),
                    "kind": step["kind"],
                    "payload": step["payload"],
                    "idempotency_key": key,
                }
            )
    else:
        raise RecoilError("invalid plan mode", 2, "RECOIL_INVALID_INPUT")
    if len(actions) > max_actions:
        raise RecoilError(
            f"plan requires {len(actions)} actions, exceeding max-actions={max_actions}",
            7,
            "RECOIL_RESOURCE_LIMIT",
        )
    plan_id = secrets.token_urlsafe(24)
    token_hash = sha256(plan_id)
    status = "blocked" if blocked else "pending"
    now = utc_now()
    conn.execute(
        "INSERT INTO plans(token_hash, tenant, task_id, mode, actions_json, evidence_head, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            token_hash,
            tenant,
            task_id,
            mode,
            canonical_json(actions),
            GENESIS,
            status,
            now,
        ),
    )
    append_evidence(
        conn,
        tenant,
        task_id,
        "plan.created",
        {"mode": mode, "action_count": len(actions), "blocked": blocked},
    )
    evidence_head = verify_evidence(conn, tenant, task_id)["head"]
    conn.execute(
        "UPDATE plans SET evidence_head = ? WHERE token_hash = ?",
        (evidence_head, token_hash),
    )
    conn.commit()
    return {
        "plan_id": plan_id,
        "tenant": tenant,
        "task_id": task_id,
        "mode": mode,
        "actions": actions,
        "blocked": blocked,
        "status": status,
        "evidence_head": evidence_head,
    }


def _get_plan(
    conn: sqlite3.Connection, plan_id: str, tenant: str, task_id: str
) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM plans WHERE token_hash = ?", (sha256(plan_id),)
    ).fetchone()
    if row is None or row["tenant"] != tenant or row["task_id"] != task_id:
        raise RecoilError("plan not found or tenant denied", 5, "RECOIL_NOT_FOUND_OR_DENIED")
    return row


def apply_plan(
    conn: sqlite3.Connection,
    tenant: str,
    task_id: str,
    plan_id: str,
    max_actions: int,
) -> dict[str, Any]:
    verify_evidence(conn, tenant, task_id)
    get_task(conn, tenant, task_id)
    plan = _get_plan(conn, plan_id, tenant, task_id)
    if plan["status"] == "blocked":
        raise RecoilError(
            "plan contains a non-compensatable effect; external human runbook required",
            5,
            "RECOIL_HUMAN_REVIEW_REQUIRED",
        )
    if plan["status"] == "applied":
        return {"status": "already_applied", "plan_id": plan_id, "actions": 0}
    if plan["evidence_head"] != verify_evidence(conn, tenant, task_id)["head"]:
        raise RecoilError(
            "evidence changed after plan creation", 6, "RECOIL_EVIDENCE_TAMPERED"
        )
    actions = json.loads(plan["actions_json"])
    if len(actions) > max_actions:
        raise RecoilError(
            f"plan requires {len(actions)} actions, exceeding max-actions={max_actions}",
            7,
            "RECOIL_RESOURCE_LIMIT",
        )
    token_hash = plan["token_hash"]
    task_input = json.loads(get_task(conn, tenant, task_id)["input_json"])
    steps = {int(step["seq"]): step for step in workflow_steps(int(task_input["amount_cents"]))}
    for index, action in enumerate(actions):
        key = action.get("idempotency_key")
        if not key:
            raise RecoilError("plan action missing idempotency key", 1, "RECOIL_INVALID_PLAN")
        existing = conn.execute(
            "SELECT * FROM recovery_actions WHERE tenant = ? AND task_id = ? AND idempotency_key = ?",
            (tenant, task_id, key),
        ).fetchone()
        if existing is not None and existing["status"] == "done":
            continue
        if action["action"] == "compensate":
            try:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute(
                    "INSERT OR REPLACE INTO recovery_actions(tenant, task_id, idempotency_key, plan_hash, action_index, kind, target_seq, status, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        tenant,
                        task_id,
                        key,
                        token_hash,
                        index,
                        action["kind"],
                        action.get("target_seq"),
                        "running",
                        canonical_json(action),
                    ),
                )
                _compensate_domain(
                    conn, tenant, task_id, action["source_kind"], key
                )
                conn.execute(
                    "UPDATE effects SET status = 'compensated' WHERE tenant = ? AND task_id = ? AND seq = ?",
                    (tenant, task_id, action.get("target_seq")),
                )
                conn.execute(
                    "UPDATE recovery_actions SET status = 'done' WHERE tenant = ? AND task_id = ? AND idempotency_key = ?",
                    (tenant, task_id, key),
                )
                append_evidence(
                    conn,
                    tenant,
                    task_id,
                    "recovery.compensated",
                    {"target_seq": action.get("target_seq"), "kind": action["kind"], "idempotency_key": key},
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise
        elif action["action"] == "execute":
            conn.execute(
                "INSERT OR REPLACE INTO recovery_actions(tenant, task_id, idempotency_key, plan_hash, action_index, kind, target_seq, status, payload_json) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    tenant,
                    task_id,
                    key,
                    token_hash,
                    index,
                    action["kind"],
                    action.get("seq"),
                    "running",
                    canonical_json(action),
                ),
            )
            conn.commit()
            step = steps.get(int(action["seq"]))
            if step is None or step["kind"] != action["kind"]:
                raise RecoilError("plan action does not match workflow", 1, "RECOIL_INVALID_PLAN")
            execute_step(conn, tenant, task_id, step)
            conn.execute(
                "UPDATE recovery_actions SET status = 'done' WHERE tenant = ? AND task_id = ? AND idempotency_key = ?",
                (tenant, task_id, key),
            )
            append_evidence(
                conn,
                tenant,
                task_id,
                "recovery.resumed",
                {"seq": action.get("seq"), "kind": action["kind"], "idempotency_key": key},
            )
            conn.commit()
        else:
            raise RecoilError("unsupported plan action", 1, "RECOIL_INVALID_PLAN")
    new_status = "rolled_back" if plan["mode"] == "rollback" else "completed"
    conn.execute(
        "UPDATE tasks SET status = ?, updated_at = ? WHERE tenant = ? AND task_id = ?",
        (new_status, utc_now(), tenant, task_id),
    )
    conn.execute(
        "UPDATE plans SET status = 'applied' WHERE token_hash = ?", (token_hash,)
    )
    append_evidence(
        conn,
        tenant,
        task_id,
        "plan.applied",
        {"mode": plan["mode"], "action_count": len(actions)},
    )
    conn.commit()
    return {
        "status": "applied",
        "plan_id": plan_id,
        "task_status": new_status,
        "actions": len(actions),
    }


def task_status(
    conn: sqlite3.Connection, tenant: str, task_id: str
) -> dict[str, Any]:
    task = get_task(conn, tenant, task_id)
    intents = conn.execute(
        "SELECT seq, kind, idempotency_key, status FROM intents WHERE tenant = ? AND task_id = ? ORDER BY seq",
        (tenant, task_id),
    ).fetchall()
    effects = conn.execute(
        "SELECT seq, kind, idempotency_key, status FROM effects WHERE tenant = ? AND task_id = ? ORDER BY seq",
        (tenant, task_id),
    ).fetchall()
    evidence_count = conn.execute(
        "SELECT COUNT(*) AS count FROM evidence WHERE tenant = ? AND task_id = ?",
        (tenant, task_id),
    ).fetchone()["count"]
    return {
        "tenant": tenant,
        "task_id": task_id,
        "workflow": task["workflow"],
        "status": task["status"],
        "input": json.loads(task["input_json"]),
        "domain_state": get_domain_state(conn, tenant, task_id),
        "intents": [dict(row) for row in intents],
        "effects": [dict(row) for row in effects],
        "evidence_count": int(evidence_count),
    }


def evidence_rows(
    conn: sqlite3.Connection, tenant: str, task_id: str
) -> list[dict[str, Any]]:
    get_task(conn, tenant, task_id)
    rows = conn.execute(
        "SELECT * FROM evidence WHERE tenant = ? AND task_id = ? ORDER BY seq",
        (tenant, task_id),
    ).fetchall()
    return [
        {
            "seq": int(row["seq"]),
            "kind": row["kind"],
            "body": json.loads(row["body_json"]),
            "prev_hash": row["prev_hash"],
            "hash": row["hash"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
