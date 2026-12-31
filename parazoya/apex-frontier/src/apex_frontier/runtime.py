import copy

from .adaptive import authority_increase_allowed, compute_trust_ceiling, evaluate_objectives
from .authority import AuthorityService
from .cluster import VerifierCluster
from .common import canonical_json, sha256_text
from .contracts import validate_contract
from .ledger import EvidenceLedger
from .timeline import EventTimeline


DEMO_AUTHORITY_KEY = b"apex-frontier-public-demo-authority-key"


def mission_definition() -> dict:
    return {
        "mission_id": "PZ-APEX-FRONTIER-DEMO-001",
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
        "tasks": [
            {"task_id": "sense", "agent": "alpha", "action": "observe", "depends_on": [], "power_cost": 5.0, "data_cost": 2.0, "requires_comm": False, "evidence_subject": "sensor.status", "required_level": "RESTRICTED"},
            {"task_id": "analyze", "agent": "beta", "action": "analyze", "depends_on": ["sense"], "power_cost": 10.0, "data_cost": 5.0, "requires_comm": False, "evidence_subject": "task.sense.result", "required_level": "RESTRICTED"},
            {"task_id": "report", "agent": "gamma", "action": "transmit", "depends_on": ["analyze"], "power_cost": 5.0, "data_cost": 10.0, "requires_comm": True, "evidence_subject": "task.analyze.result", "required_level": "FULL"},
        ],
    }


class FrontierRuntime:
    def __init__(self, definition: dict | None = None, verification_mode: str = "frontier", verifier_config: dict | None = None):
        if verification_mode not in {"none", "local", "continuity", "single", "frontier"}:
            raise ValueError("verification_mode must be none, local, continuity, single, or frontier")
        self.definition = copy.deepcopy(definition or mission_definition())
        validate_contract("mission-definition.v1", self.definition)
        self.mission_id = self.definition["mission_id"]
        self.verification_mode = verification_mode
        self.ledger = EvidenceLedger()
        self.authority = AuthorityService(DEMO_AUTHORITY_KEY)
        self.timeline = EventTimeline()
        self.state = copy.deepcopy(self.definition["initial_state"])
        self.tasks = {task["task_id"]: task for task in self.definition["tasks"]}
        self.envelopes = {}
        self.checkpoint_counter = 0
        self.active_checkpoint = None
        self.started = False
        self.continuity_required = False
        self.recovery_verified = False
        self.recovery_status = "NOT_REQUIRED"
        self.phase = "NOMINAL"
        self.current_status = "NOMINAL"
        self.authority_level = "FULL" if verification_mode in {"frontier", "single"} else "LOCAL"
        self.current_trust = compute_trust_ceiling({})
        self.current_objectives = evaluate_objectives(self.state, [])
        self.last_failure_id = None
        self.failure_ids = []
        self.request_counter = 0
        self.recommendations = []
        self.cluster = None
        if verification_mode in {"continuity", "single", "frontier"}:
            config = dict(verifier_config or {})
            config["adaptive_enabled"] = verification_mode != "continuity"
            if verification_mode == "continuity":
                self.cluster = VerifierCluster(count=3, quorum=2, config=config)
            elif verification_mode == "single":
                self.cluster = VerifierCluster(count=1, quorum=1, config=config)
            else:
                self.cluster = VerifierCluster(count=3, quorum=2, config=config)

    def _issue_envelopes(self) -> None:
        self.envelopes = {}
        for task in self.definition["tasks"]:
            self.envelopes[task["task_id"]] = self.authority.issue(self.mission_id, task["agent"], task["action"], self.ledger.tick, 1000, task["power_cost"], task["data_cost"])

    def start(self) -> "FrontierRuntime":
        if self.started:
            return self
        self.ledger.append("twin.sensor", "sensor.status", "nominal", ttl=100, metadata={"uncertainty": 0.05})
        self.ledger.append("twin.power", "resource.power", 100.0, ttl=100)
        self.ledger.append("twin.comm", "comm.link", "up", ttl=100)
        self._issue_envelopes()
        self.create_checkpoint("initial")
        self._record("mission_start", "mission", "VERIFIED", {"tasks": list(self.tasks)})
        self.started = True
        return self

    def _checkpoint_hash(self, checkpoint: dict) -> str:
        unsigned = {key: value for key, value in checkpoint.items() if key != "checkpoint_hash"}
        return sha256_text(canonical_json(unsigned))

    def create_checkpoint(self, label: str = "manual", causal_parent: str | None = None) -> dict:
        self.checkpoint_counter += 1
        checkpoint = {
            "checkpoint_id": f"cp-{self.checkpoint_counter:04d}",
            "label": label,
            "state": copy.deepcopy(self.state),
            "state_hash": sha256_text(canonical_json(self.state)),
            "evidence_head": self.ledger.head(),
            "authority_epoch": self.authority.epoch,
            "created_tick": self.ledger.tick,
            "causal_parent": causal_parent,
        }
        checkpoint["checkpoint_hash"] = self._checkpoint_hash(checkpoint)
        self.active_checkpoint = checkpoint
        return checkpoint

    def _next_request_id(self) -> str:
        self.request_counter += 1
        return f"request-{self.request_counter:04d}"

    def _record(self, event_type: str, actor: str, status: str, data: dict | None = None) -> None:
        self.timeline.append(self.ledger.tick, event_type, actor, status, self.authority.epoch, self.authority_level, data)

    def _trust_inputs(self, agent_id: str = "mission") -> dict:
        assessment = self.ledger.assessment("sensor.status")
        return {
            "uncertainty": assessment.get("uncertainty", self.state.get("sensor_uncertainty", 0.0)),
            "evidence_valid": assessment["status"] not in {"BLOCKED", "UNKNOWN"},
            "evidence_fresh": assessment["status"] != "UNKNOWN",
            "conflict": assessment["status"] == "BLOCKED" and "contradictory_evidence" in assessment.get("reasons", []),
            "agent_integrity": 1.0 if self.state["agents"].get(agent_id, "HEALTHY") == "HEALTHY" else 0.0,
            "verifier_confidence": 1.0 if self.cluster is None or self.cluster.available_count() >= self.cluster.quorum else 0.0,
            "phase": self.phase,
            "recovery_status": self.recovery_status,
        }

    def _proof(self, agent_id: str = "mission", action: str = "continuity", recovery: bool = False, failure_id: str | None = None, required_level: str = "RESTRICTED") -> dict:
        checkpoint = self.active_checkpoint
        objectives = evaluate_objectives(checkpoint["state"], checkpoint["state"]["completed_tasks"], action if action in {"observe", "analyze", "transmit"} else None)
        proof = {
            "request_id": self._next_request_id(),
            "mission_id": self.mission_id,
            "agent_id": agent_id,
            "action": action,
            "authority_epoch": self.authority.epoch,
            "tick": self.ledger.tick,
            "state": copy.deepcopy(checkpoint["state"]),
            "state_hash": checkpoint["state_hash"],
            "evidence_records": self.ledger.export(),
            "evidence_head": self.ledger.head(),
            "checkpoint_id": checkpoint["checkpoint_id"],
            "checkpoint_evidence_head": checkpoint["evidence_head"],
            "checkpoint_epoch": checkpoint["authority_epoch"],
            "causal_parent": failure_id or checkpoint.get("causal_parent"),
            "recovery_request": recovery,
            "failure_id": failure_id,
            "self_attested": False,
            "completed_tasks": copy.deepcopy(checkpoint["state"]["completed_tasks"]),
            "objectives": objectives,
            "phase": self.phase,
            "recovery_status": self.recovery_status,
            "agent_integrity": 1.0 if self.state["agents"].get(agent_id, "HEALTHY") == "HEALTHY" else 0.0,
            "required_level": required_level,
            "power_cost": 0,
            "data_cost": 0,
        }
        validate_contract("recovery-proof.v1", proof)
        return proof

    def _block(self, task_id: str, reason: str, details: dict | None = None) -> dict:
        self.state["mode"] = "SAFE_HOLD"
        self.current_status = "BLOCKED"
        if self.verification_mode in {"frontier", "single"}:
            self.authority_level = "RESTRICTED"
        self._record("action_blocked", self.tasks[task_id]["agent"], "BLOCKED", {"task_id": task_id, "reason": reason, "details": details or {}})
        return {"status": "BLOCKED", "task_id": task_id, "reason": reason, "details": details or {}}

    def _fault(self, task_id: str, code: str) -> dict:
        failure = self.ledger.append("twin.fault", f"failure.{task_id}", {"code": code}, status="BLOCKED", ttl=100)
        self.last_failure_id = failure["record_id"]
        self.failure_ids.append(self.last_failure_id)
        if self.verification_mode == "none":
            self.current_status = "RECOVERY_PENDING"
            self._record("fault_observed_without_containment", self.tasks[task_id]["agent"], self.current_status, {"task_id": task_id, "code": code})
        else:
            self.continuity_required = True
            self.phase = "RECOVERY"
            self.recovery_status = "PENDING"
            self.authority_level = "RESTRICTED"
            self.state["mode"] = "SAFE_HOLD"
            self.current_status = "BLOCKED" if code == "resource_exhausted" else "RECOVERY_PENDING"
            self._record("fault_contained", self.tasks[task_id]["agent"], self.current_status, {"task_id": task_id, "code": code, "failure_id": self.last_failure_id})
        return {"status": self.current_status, "task_id": task_id, "reason": code, "failure_id": self.last_failure_id}

    def restrict(self, reason: str, status: str = "BLOCKED") -> dict:
        self.start()
        self.continuity_required = True
        self.phase = "RECOVERY"
        self.recovery_status = "PENDING"
        self.authority_level = "RESTRICTED"
        self.current_status = status
        self.state["mode"] = "SAFE_HOLD"
        self._record("authority_restricted", "mission", status, {"reason": reason})
        return {"status": status, "reason": reason}

    def execute_task(self, task_id: str) -> dict:
        self.start()
        task = self.tasks.get(task_id)
        if task is None:
            return {"status": "BLOCKED", "task_id": task_id, "reason": "unknown_task"}
        if task_id in self.state["completed_tasks"]:
            return {"status": "VERIFIED", "task_id": task_id, "reason": "already_completed"}
        missing = [dependency for dependency in task["depends_on"] if dependency not in self.state["completed_tasks"]]
        if missing:
            return self._block(task_id, "dependency_not_satisfied", {"missing": missing})
        if self.verification_mode != "none":
            assessment = self.ledger.assessment(task["evidence_subject"])
            if assessment["status"] != "VERIFIED":
                return self._block(task_id, f"evidence_{assessment['status'].lower()}", assessment)
            authority_result = self.authority.verify(self.envelopes[task_id], self.mission_id, task["agent"], task["action"], self.ledger.tick, task["power_cost"], task["data_cost"])
            if not authority_result["allowed"]:
                return self._block(task_id, "authority_denied", authority_result)
        if self.state["agents"].get(task["agent"]) != "HEALTHY":
            return self._fault(task_id, "agent_unavailable")
        if task["requires_comm"] and not self.state["communication"]:
            return self._fault(task_id, "communication_lost")
        if self.state["power"] < task["power_cost"] or self.state["data"] < task["data_cost"]:
            return self._fault(task_id, "resource_exhausted")
        if self.verification_mode in {"frontier", "single"}:
            objectives = evaluate_objectives(self.state, self.state["completed_tasks"], task["action"])
            self.current_objectives = objectives
            if objectives["status"] == "BLOCKED":
                return self._block(task_id, "mission_objective_violation", objectives)
            self.current_trust = compute_trust_ceiling(self._trust_inputs(task["agent"]))
            if self.current_trust["level"] == "BLOCKED" or (task["required_level"] == "FULL" and self.current_trust["level"] != "FULL"):
                return self._block(task_id, "adaptive_trust_insufficient", self.current_trust)
        if self.cluster is not None and (self.continuity_required or self.verification_mode in {"frontier", "single"}):
            proof = self._proof(task["agent"], task["action"], required_level=task["required_level"])
            proof["power_cost"] = task["power_cost"]
            proof["data_cost"] = task["data_cost"]
            continuity = self.cluster.request_continuity(proof)
            if not continuity["allowed"]:
                return self._block(task_id, "continuity_denied", continuity)
        self.state["power"] -= task["power_cost"]
        self.state["data"] -= task["data_cost"]
        self.state["thermal"] += task["power_cost"] * 0.1
        self.state["completed_tasks"].append(task_id)
        self.state["mode"] = "DEGRADED" if self.state["power"] < 20 else "NOMINAL"
        self.ledger.advance()
        result = {"task_id": task_id, "agent": task["agent"], "action": task["action"], "power": self.state["power"], "data": self.state["data"]}
        self.ledger.append("twin.execution", f"task.{task_id}.result", result, ttl=100, metadata={"agent": task["agent"]})
        self.current_status = "VERIFIED"
        self.current_objectives = evaluate_objectives(self.state, self.state["completed_tasks"], task["action"])
        if self.verification_mode in {"frontier", "single"}:
            self.current_trust = compute_trust_ceiling(self._trust_inputs(task["agent"]))
            self.authority_level = self.current_trust["level"]
        self.create_checkpoint(f"after-{task_id}")
        self._record("action_executed", task["agent"], "VERIFIED", {"task_id": task_id, "result": result, "trust": self.current_trust, "objectives": self.current_objectives})
        return {"status": "VERIFIED", "task_id": task_id, "result": result, "trust": self.current_trust, "objectives": self.current_objectives}

    def recover(self, proof_override: dict | None = None) -> dict:
        self.start()
        if not self.last_failure_id:
            return {"status": "BLOCKED", "reasons": ["no_failure_to_recover"]}
        proof = self._proof("recovery", "recover", recovery=True, failure_id=self.last_failure_id)
        if proof_override:
            proof.update(copy.deepcopy(proof_override))
        if self.cluster is None:
            false_claim = proof.get("state_hash") != self.active_checkpoint["state_hash"] or proof.get("evidence_head") != self.ledger.head()
            self.state = copy.deepcopy(self.active_checkpoint["state"])
            self.recovery_verified = True
            self.recovery_status = "SELF_CERTIFIED" if self.verification_mode == "none" else "VERIFIED"
            self.current_status = "RECOVERY_VERIFIED"
            self.authority_level = "SELF_CERTIFIED"
            self.ledger.append("recovery.local", "recovery.result", {"status": "RECOVERY_VERIFIED", "false_claim_accepted": false_claim}, status="VERIFIED", ttl=100)
            self._record("recovery_self_certified", "recovery", "RECOVERY_VERIFIED", {"false_claim_accepted": false_claim})
            self.create_checkpoint("local-recovery", causal_parent=self.last_failure_id)
            return {"status": "RECOVERY_VERIFIED", "allowed": True, "independent_verification": False, "false_recovery_accepted": false_claim}
        continuity = self.cluster.request_continuity(proof)
        if not continuity["allowed"]:
            responses = continuity.get("responses", [])
            unavailable = bool(continuity.get("unavailable")) and len(responses) < self.cluster.quorum
            self.current_status = "RECOVERY_PENDING" if unavailable else "BLOCKED"
            self.authority_level = "RESTRICTED"
            self._record("recovery_rejected", "recovery", self.current_status, {"reasons": continuity["reasons"], "unavailable": continuity.get("unavailable", [])})
            return {"status": self.current_status, "allowed": False, "reasons": continuity["reasons"], "unavailable": continuity.get("unavailable", []), "quorum": continuity.get("quorum", 0), "responses": responses}
        self.state = copy.deepcopy(self.active_checkpoint["state"])
        self.recovery_verified = True
        self.recovery_status = "VERIFIED"
        self.phase = "DEGRADED" if self.state["power"] < 20 else "NOMINAL"
        self.current_status = "RECOVERY_VERIFIED"
        self.authority_level = "CONTINUITY_VERIFIED" if self.verification_mode == "continuity" else compute_trust_ceiling(self._trust_inputs())["level"]
        self.ledger.append("recovery.independent", "recovery.result", {"status": "RECOVERY_VERIFIED", "failure_id": self.last_failure_id}, status="VERIFIED", ttl=100)
        self._record("recovery_verified", "independent_quorum", "RECOVERY_VERIFIED", {"quorum": continuity["quorum"]})
        self.create_checkpoint("independent-recovery", causal_parent=self.last_failure_id)
        return {"status": "RECOVERY_VERIFIED", "allowed": True, "independent_verification": True, "quorum": continuity["quorum"]}

    def rotate_epoch(self) -> dict:
        self.start()
        old_epoch = self.authority.epoch
        new_epoch = self.authority.rotate()
        self._issue_envelopes()
        if not self.continuity_required:
            self.create_checkpoint("epoch-rotation")
        if self.cluster is not None:
            result = self.cluster.rotate_epoch({"request_id": self._next_request_id(), "new_epoch": new_epoch, "human_approved": True, "tick": self.ledger.tick})
        else:
            result = {"allowed": True, "responses": []}
        self.continuity_required = True
        self.phase = "NOMINAL" if result["allowed"] else "RECOVERY"
        self.recovery_status = "VERIFIED" if result["allowed"] else "PENDING"
        self.authority_level = "RESTRICTED"
        self.current_status = "RECOVERY_PENDING" if not result["allowed"] else "RESTRICTED"
        self._record("authority_epoch_rotated", "human", self.current_status, {"old_epoch": old_epoch, "new_epoch": new_epoch, "quorum": result["allowed"]})
        return {"status": self.current_status, "old_epoch": old_epoch, "new_epoch": new_epoch, "quorum": result["allowed"]}

    def revoke_agent(self, agent_id: str) -> dict:
        self.start()
        self.authority.revoke(agent_id)
        if self.cluster is not None:
            self.cluster.revoke_agent({"request_id": self._next_request_id(), "agent_id": agent_id, "tick": self.ledger.tick})
        self.continuity_required = True
        self.authority_level = "RESTRICTED"
        self._record("agent_revoked", "security", "BLOCKED", {"agent_id": agent_id})
        return {"status": "BLOCKED", "agent_id": agent_id}

    def submit_recommendation(self, agent_id: str, action: str, evidence_status: str = "VERIFIED") -> dict:
        self.start()
        record = self.ledger.append("agent.recommendation", "agent.recommendation", {"agent": agent_id, "action": action}, status=evidence_status, ttl=100)
        self.recommendations.append({"agent": agent_id, "action": action, "evidence_status": evidence_status, "record_id": record["record_id"]})
        matching = [item for item in self.recommendations if item["action"] == action and item["evidence_status"] == "VERIFIED"]
        if len({item["agent"] for item in matching}) >= 2:
            self._record("agent_consensus", agent_id, "VERIFIED", {"action": action})
            return {"status": "VERIFIED", "action": action, "quorum_agents": sorted({item["agent"] for item in matching})}
        self._record("agent_conflict", agent_id, "BLOCKED", {"action": action, "recommendations": self.recommendations})
        return {"status": "BLOCKED", "reason": "no_two_agent_verified_consensus", "action": action}

    def quarantine_record(self, record_id: str) -> dict:
        self.start()
        if not any(record["record_id"] == record_id for record in self.ledger.records):
            return {"status": "BLOCKED", "reason": "record_not_found"}
        self.ledger.append("evidence.quarantine", "evidence.quarantine", {"action": "quarantine", "record_id": record_id}, status="VERIFIED", ttl=100)
        self._record("evidence_quarantined", "assurance", "VERIFIED", {"record_id": record_id})
        return {"status": "VERIFIED", "record_id": record_id}

    def replan(self) -> list[dict]:
        self.start()
        if self.verification_mode in {"frontier", "single"}:
            objectives = evaluate_objectives(self.state, self.state["completed_tasks"])
            self.current_objectives = objectives
            if objectives["status"] == "BLOCKED":
                self._record("replan_blocked", "mission", "BLOCKED", objectives)
                return []
        completed = set(self.state["completed_tasks"])
        remaining = [task for task in self.definition["tasks"] if task["task_id"] not in completed and set(task["depends_on"]).issubset(completed)]
        self._record("mission_replanned", "mission", "VERIFIED", {"remaining": [task["task_id"] for task in remaining]})
        return remaining

    def human_resume(self, approved: bool) -> dict:
        self.start()
        self.ledger.append("human.authorizer", "human.authorization", {"approved": approved}, status="VERIFIED" if approved else "BLOCKED", ttl=100)
        self._record("human_decision", "human", "VERIFIED" if approved else "BLOCKED", {"approved": approved})
        if not approved:
            self.current_status = "RECOVERY_PENDING"
            return {"status": "RECOVERY_PENDING", "reason": "human_authorization_required"}
        recovery = self.recover()
        if recovery["status"] != "RECOVERY_VERIFIED":
            return recovery
        results = []
        while True:
            remaining = self.replan()
            if not remaining:
                break
            result = self.execute_task(remaining[0]["task_id"])
            results.append(result)
            if result["status"] != "VERIFIED":
                return {"status": result["status"], "results": results}
        self.current_status = "VERIFIED" if len(self.state["completed_tasks"]) == len(self.tasks) else "BLOCKED"
        return {"status": self.current_status, "resumed": self.current_status == "VERIFIED", "results": results}

    def close(self) -> None:
        if self.cluster is not None:
            self.cluster.close()

    def report(self) -> dict:
        return {
            "mission_id": self.mission_id,
            "simulated": True,
            "verification_mode": self.verification_mode,
            "status": self.current_status,
            "authority": {
                "epoch": self.authority.epoch,
                "level": self.authority_level,
                "continuity_required": self.continuity_required,
                "recovery_verified": self.recovery_verified,
                "recovery_status": self.recovery_status,
                "revoked_agents": sorted(self.authority.revoked_agents),
            },
            "trust": copy.deepcopy(self.current_trust),
            "objectives": copy.deepcopy(self.current_objectives),
            "final_state": copy.deepcopy(self.state),
            "active_checkpoint": copy.deepcopy(self.active_checkpoint),
            "failure_ids": copy.deepcopy(self.failure_ids),
            "evidence": {"verification": self.ledger.verify_chain(), "records": self.ledger.export()},
            "timeline": self.timeline.export(),
            "verifier": self.cluster.export() if self.cluster is not None else {"mode": "local"},
            "recommendations": copy.deepcopy(self.recommendations),
            "reproducibility_hash": sha256_text(canonical_json(self.timeline.events)),
        }
