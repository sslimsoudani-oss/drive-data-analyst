import copy

from .authority import AuthorityService
from .evidence import EvidenceLedger
from .planning import MissionPlanner, RiskAdaptiveExecutionController
from .provenance import DecisionProvenanceGraph
from .recovery import RecoveryManager
from .twin import FaultError, MissionTwin


DEMO_AUTHORITY_KEY = b"PARAZOYA-APEX-AEROSPACE-PUBLIC-DEMONSTRATOR-KEY"


def nominal_definition() -> dict:
    return {
        "mission_id": "PZ-APEX-DEMO-001",
        "initial_state": {
            "power": 100.0,
            "data": 100.0,
            "thermal": 20.0,
            "communication": True,
            "mode": "NOMINAL",
            "sensor_uncertainty": 0.05,
            "agents": {"alpha": "HEALTHY", "beta": "HEALTHY", "gamma": "HEALTHY"},
            "completed_tasks": [],
        },
        "initial_evidence": [
            {"source": "twin.sensor", "subject": "sensor.status", "value": "nominal", "status": "VERIFIED", "ttl": 5, "metadata": {"uncertainty": 0.05}},
            {"source": "twin.power", "subject": "resource.power", "value": 100.0, "status": "VERIFIED", "ttl": 5},
            {"source": "twin.comm", "subject": "comm.link", "value": "up", "status": "VERIFIED", "ttl": 5},
        ],
        "tasks": [
            {
                "task_id": "sense",
                "agent": "alpha",
                "action": "observe",
                "depends_on": [],
                "power_cost": 5.0,
                "data_cost": 2.0,
                "requires_comm": False,
                "evidence_subject": "sensor.status",
            },
            {
                "task_id": "analyze",
                "agent": "beta",
                "action": "analyze",
                "depends_on": ["sense"],
                "power_cost": 10.0,
                "data_cost": 5.0,
                "requires_comm": False,
                "evidence_subject": "task.sense.result",
            },
            {
                "task_id": "report",
                "agent": "gamma",
                "action": "transmit",
                "depends_on": ["analyze"],
                "power_cost": 5.0,
                "data_cost": 10.0,
                "requires_comm": True,
                "evidence_subject": "task.analyze.result",
            },
        ],
    }


class MissionRuntime:
    def __init__(self, definition: dict | None = None, authority_key: bytes = DEMO_AUTHORITY_KEY):
        self.definition = copy.deepcopy(definition or nominal_definition())
        self.mission_id = self.definition["mission_id"]
        self.ledger = EvidenceLedger()
        self.authority = AuthorityService(authority_key)
        self.twin = MissionTwin(self.definition["initial_state"])
        self.recovery = RecoveryManager(self.ledger, self.authority)
        self.planner = MissionPlanner()
        self.risk_controller = RiskAdaptiveExecutionController()
        self.provenance = DecisionProvenanceGraph()
        self.envelopes = {}
        self.planned = []
        self.active_checkpoint = None
        self.started = False
        self._decision_counter = 0

    def start(self) -> "MissionRuntime":
        if self.started:
            return self
        for item in self.definition["initial_evidence"]:
            self.ledger.append(
                item["source"],
                item["subject"],
                item["value"],
                status=item.get("status", "VERIFIED"),
                ttl=item.get("ttl", 10),
                metadata=item.get("metadata", {}),
            )
        for task in self.definition["tasks"]:
            self.envelopes[task["task_id"]] = self.authority.issue(
                self.mission_id,
                task["agent"],
                task["action"],
                self.ledger.tick,
                100,
                task["power_cost"],
                task["data_cost"],
            )
        self.planned = self.planner.plan(self.definition["tasks"])
        self.active_checkpoint = self.recovery.create(self.mission_id, self.twin.snapshot(), self.ledger.tick)
        self._record("mission-start", "mission", "plan", "VERIFIED", {"tasks": [task["task_id"] for task in self.planned]}, {"checkpoint_id": self.active_checkpoint["checkpoint_id"]})
        self.started = True
        return self

    def _record(self, decision_id: str, agent: str, action: str, status: str, inputs: dict, output: dict) -> dict:
        self._decision_counter += 1
        return self.provenance.record(f"{decision_id}-{self._decision_counter:04d}", agent, action, status, inputs, output)

    def create_checkpoint(self, label: str = "manual") -> dict:
        self.start()
        checkpoint = self.recovery.create(self.mission_id, self.twin.snapshot(), self.ledger.tick)
        checkpoint["label"] = label
        checkpoint["checkpoint_hash"] = self.recovery._checkpoint_hash(checkpoint)
        self.active_checkpoint = checkpoint
        self.ledger.append("recovery.checkpoint", f"checkpoint.{label}", {"checkpoint_id": checkpoint["checkpoint_id"]}, status="VERIFIED", ttl=50)
        return checkpoint

    def _blocked(self, task: dict, reason: str, details: dict | None = None) -> dict:
        self.twin.safe_hold()
        self.ledger.append("assurance.gate", f"task.{task['task_id']}.gate", {"reason": reason}, status="BLOCKED", ttl=50)
        self._record(
            f"task-{task['task_id']}-blocked",
            task["agent"],
            task["action"],
            "BLOCKED",
            {"task": task["task_id"], "details": details or {}},
            {"reason": reason},
        )
        return {"status": "BLOCKED", "task_id": task["task_id"], "reason": reason, "details": details or {}}

    def _fault(self, task: dict, code: str) -> dict:
        self.twin.safe_hold()
        if self.active_checkpoint is not None:
            self.recovery.mark_pending(self.active_checkpoint["checkpoint_id"])
        self.ledger.append("twin.fault", f"task.{task['task_id']}.fault", {"code": code}, status="BLOCKED", ttl=50)
        status = "BLOCKED" if code == "resource_exhausted" else "RECOVERY_PENDING"
        diagnosis = {
            "communication_lost": "downlink_or_ground_segment_unavailable",
            "agent_unavailable": "agent_health_or_process_failure",
            "resource_exhausted": "power_or_data_budget_exceeded",
        }.get(code, "unclassified_fault")
        self._record(
            f"task-{task['task_id']}-fault",
            task["agent"],
            task["action"],
            status,
            {"task": task["task_id"], "fault": code},
            {"containment": "SAFE_HOLD", "diagnosis": diagnosis},
        )
        return {"status": status, "task_id": task["task_id"], "reason": code, "diagnosis": diagnosis}

    def execute_task(self, task_id: str) -> dict:
        self.start()
        task = next((item for item in self.planned if item["task_id"] == task_id), None)
        if task is None:
            return {"status": "BLOCKED", "task_id": task_id, "reason": "unknown_task"}
        if task_id in self.twin.state["completed_tasks"]:
            return {"status": "VERIFIED", "task_id": task_id, "reason": "already_completed"}
        missing = [dependency for dependency in task.get("depends_on", []) if dependency not in self.twin.state["completed_tasks"]]
        if missing:
            return self._blocked(task, "dependency_not_satisfied", {"missing": missing})
        evidence_subject = task.get("evidence_subject")
        assessment = self.ledger.assessment(evidence_subject) if evidence_subject else {"status": "VERIFIED", "reasons": []}
        if assessment["status"] != "VERIFIED":
            return self._blocked(task, f"evidence_{assessment['status'].lower()}", assessment)
        authority_result = self.authority.verify(
            self.envelopes[task_id],
            self.mission_id,
            task["agent"],
            task["action"],
            self.ledger.tick,
            task["power_cost"],
            task["data_cost"],
        )
        if not authority_result["allowed"]:
            return self._blocked(task, "authority_denied", authority_result)
        risk_result = self.risk_controller.evaluate(task, assessment, self.twin.state)
        if risk_result["status"] != "VERIFIED":
            return self._blocked(task, "risk_envelope_exceeded", risk_result)
        try:
            result = self.twin.execute(task)
        except FaultError as error:
            return self._fault(task, error.code)
        self.ledger.advance()
        evidence = self.ledger.append(
            "twin.execution",
            f"task.{task_id}.result",
            result,
            status="VERIFIED",
            ttl=50,
            metadata={"agent": task["agent"], "action": task["action"]},
        )
        self._record(
            f"task-{task_id}-executed",
            task["agent"],
            task["action"],
            "VERIFIED",
            {"evidence": assessment["status"], "authority": self.envelopes[task_id]["envelope_hash"], "risk_score": risk_result["risk_score"]},
            {"result": result, "evidence_hash": evidence["record_hash"]},
        )
        return {"status": "VERIFIED", "task_id": task_id, "result": result, "evidence_hash": evidence["record_hash"]}

    def replan(self) -> list[dict]:
        self.start()
        remaining = self.planner.remaining(self.planned, self.twin.state["completed_tasks"])
        self._record(
            "mission-replan",
            "mission",
            "replan",
            "VERIFIED",
            {"completed": self.twin.state["completed_tasks"]},
            {"remaining": [task["task_id"] for task in remaining]},
        )
        return remaining

    def recover(self, checkpoint_id: str | None = None) -> dict:
        self.start()
        checkpoint_id = checkpoint_id or (self.active_checkpoint or {}).get("checkpoint_id")
        result = self.recovery.restore(checkpoint_id)
        self.ledger.append(
            "recovery.orchestrator",
            "recovery.result",
            {"checkpoint_id": checkpoint_id, "status": result["status"]},
            status="VERIFIED" if result["status"] == "RECOVERY_VERIFIED" else "BLOCKED",
            ttl=50,
        )
        self._record(
            "recovery-attempt",
            "recovery",
            "restore",
            result["status"],
            {"checkpoint_id": checkpoint_id, "authority_epoch": self.authority.epoch},
            {"reasons": result.get("reasons", [])},
        )
        if result["status"] == "RECOVERY_VERIFIED":
            self.twin.restore(result["state"])
        return result

    def human_resume(self, approved: bool) -> dict:
        self.start()
        self.ledger.append(
            "human.authorizer",
            "human.authorization",
            {"approved": approved},
            status="VERIFIED" if approved else "BLOCKED",
            ttl=50,
        )
        self._record(
            "human-resume",
            "human",
            "resume",
            "VERIFIED" if approved else "BLOCKED",
            {"approved": approved},
            {"recovery_required": True},
        )
        if not approved:
            return {"status": "RECOVERY_PENDING", "reason": "human_authorization_required"}
        recovery_result = self.recover()
        if recovery_result["status"] != "RECOVERY_VERIFIED":
            return recovery_result
        results = []
        for task in self.planned:
            if task["task_id"] in self.twin.state["completed_tasks"]:
                continue
            result = self.execute_task(task["task_id"])
            results.append(result)
            if result["status"] != "VERIFIED":
                return {"status": result["status"], "resumed": False, "results": results}
        return {"status": "VERIFIED", "resumed": True, "human_authorized": True, "results": results}

    def run_nominal(self) -> dict:
        self.start()
        results = [self.execute_task(task["task_id"]) for task in self.planned]
        completed = all(result["status"] == "VERIFIED" for result in results)
        return self.report(
            "VERIFIED" if completed else "BLOCKED",
            {
                "simulated_completion": completed,
                "all_tasks_executed": completed,
                "evidence_chain_valid": self.ledger.verify_chain()["valid"],
                "decision_graph_valid": self.provenance.verify()["valid"],
            },
        )

    def report(self, status: str = "UNKNOWN", checks: dict | None = None) -> dict:
        return {
            "mission_id": self.mission_id,
            "simulated": True,
            "status": status,
            "checks": checks or {},
            "final_state": self.twin.snapshot(),
            "evidence": {
                "verification": self.ledger.verify_chain(),
                "records": self.ledger.export(),
            },
            "decisions": self.provenance.export(),
            "recovery": self.recovery.export(),
            "authority_epoch": self.authority.epoch,
        }
