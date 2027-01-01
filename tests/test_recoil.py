from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from recoil.core import (
    RecoilError,
    apply_plan,
    build_plan,
    connect,
    create_task,
    execute_step,
    get_domain_state,
    get_task,
    task_status,
    verify_evidence,
    workflow_steps,
)


class RecoilRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.db = str(Path(self.tempdir.name) / "test.db")
        self.conn = connect(self.db, initialize=True)

    def tearDown(self) -> None:
        self.conn.close()
        self.tempdir.cleanup()

    def create(self, task: str = "task") -> None:
        create_task(self.conn, "acme", task, 1000, "unit test")

    def run_steps(self, task: str, count: int) -> None:
        for step in workflow_steps(1000)[:count]:
            execute_step(self.conn, "acme", task, step)

    def test_happy_path_has_complete_evidence(self) -> None:
        self.create()
        self.run_steps("task", 4)
        state = task_status(self.conn, "acme", "task")
        self.assertEqual(state["domain_state"]["refund_status"], "notified")
        self.assertTrue(verify_evidence(self.conn, "acme", "task")["valid"])

    def test_resume_is_idempotent(self) -> None:
        self.create()
        self.run_steps("task", 2)
        plan = build_plan(self.conn, "acme", "task", "resume", 8)
        apply_plan(self.conn, "acme", "task", plan["plan_id"], 8)
        apply_plan(self.conn, "acme", "task", plan["plan_id"], 8)
        state = get_domain_state(self.conn, "acme", "task")
        self.assertEqual(state["refund_status"], "notified")
        self.assertEqual(len(state["ledger"]), 1)
        self.assertEqual(len(state["notifications"]), 1)

    def test_rollback_is_reverse_ordered_and_idempotent(self) -> None:
        self.create()
        self.run_steps("task", 3)
        plan = build_plan(self.conn, "acme", "task", "rollback", 8)
        self.assertEqual(
            [action["kind"] for action in plan["actions"]],
            ["refund.reversed", "refund.cancelled", "refund.cancelled"],
        )
        apply_plan(self.conn, "acme", "task", plan["plan_id"], 8)
        apply_plan(self.conn, "acme", "task", plan["plan_id"], 8)
        state = get_domain_state(self.conn, "acme", "task")
        reversals = [entry for entry in state["ledger"] if entry["entry_type"] == "reversal"]
        self.assertEqual(len(reversals), 1)
        self.assertEqual(task_status(self.conn, "acme", "task")["status"], "rolled_back")

    def test_tampered_evidence_is_detected(self) -> None:
        self.create()
        self.run_steps("task", 2)
        self.conn.execute(
            "UPDATE evidence SET body_json = ? WHERE tenant = ? AND task_id = ? AND seq = 2",
            (json.dumps({"tampered": True}), "acme", "task"),
        )
        self.conn.commit()
        with self.assertRaises(RecoilError) as context:
            verify_evidence(self.conn, "acme", "task")
        self.assertEqual(context.exception.exit_code, 6)

    def test_cross_tenant_access_is_denied(self) -> None:
        self.create()
        with self.assertRaises(RecoilError) as context:
            get_task(self.conn, "other", "task")
        self.assertEqual(context.exception.exit_code, 5)

    def test_notification_rollback_requires_human_review(self) -> None:
        self.create()
        self.run_steps("task", 4)
        plan = build_plan(self.conn, "acme", "task", "rollback", 8)
        self.assertTrue(plan["blocked"])
        with self.assertRaises(RecoilError) as context:
            apply_plan(self.conn, "acme", "task", plan["plan_id"], 8)
        self.assertEqual(context.exception.exit_code, 5)

    def test_invalid_amount_is_rejected(self) -> None:
        with self.assertRaises(RecoilError) as context:
            create_task(self.conn, "acme", "invalid", 0, "")
        self.assertEqual(context.exception.exit_code, 2)


if __name__ == "__main__":
    unittest.main()
