from .adaptive import compute_trust_ceiling, evaluate_objectives
from .common import canonical_json, hmac_text, sha256_text
from .contracts import validate_contract
from .ledger import verify_evidence_chain


class FrontierOracle:
    def __init__(self, verifier_id: str, key: bytes, config: dict | None = None):
        self.verifier_id = verifier_id
        self.key = key
        self.config = config or {}
        self.current_epoch = int(self.config.get("current_epoch", 1))
        self.revoked_agents = set(self.config.get("revoked_agents", []))
        self.expected_sensor_values = set(self.config.get("expected_sensor_values", ["nominal", "degraded"]))
        self.max_clock_skew = int(self.config.get("max_clock_skew", 5))
        self.last_tick = 0
        self.history = []
        self.fault_mode = None

    def _decision(self, request_id: str, allowed: bool, reasons: list[str], tick: int, epoch: int, trust: dict, objectives: dict) -> dict:
        shared = {
            "request_id": request_id,
            "allowed": allowed,
            "reasons": reasons,
            "authority_epoch": epoch,
            "tick": tick,
            "trust_ceiling": trust["ceiling"],
            "authority_level": trust["level"],
            "objective_status": objectives["status"],
        }
        decision_hash = sha256_text(canonical_json(shared))
        attestation_payload = {**shared, "decision_hash": decision_hash, "verifier_id": self.verifier_id}
        payload = {
            "type": "decision",
            **shared,
            "verifier_id": self.verifier_id,
            "decision_hash": decision_hash,
            "attestation": hmac_text(self.key, canonical_json(attestation_payload)),
            "trust_dimensions": trust["dimensions"],
        }
        validate_contract("trust-decision.v1", payload)
        self.history.append({"request_id": request_id, "verifier_id": self.verifier_id, "allowed": allowed, "reasons": reasons, "trust_ceiling": trust["ceiling"], "objective_status": objectives["status"]})
        return payload

    def evaluate(self, request: dict) -> dict:
        request_id = str(request.get("request_id", "missing"))
        tick = int(request.get("tick", 0))
        epoch = int(request.get("authority_epoch", 0))
        if self.fault_mode == "oracle_disagreement":
            trust = compute_trust_ceiling({"recovery_status": "VERIFIED"})
            return self._decision(request_id, True, ["injected_oracle_disagreement"], tick, epoch, trust, {"status": "VERIFIED", "violations": [], "objectives": {}})
        reasons = []
        records = request.get("evidence_records", [])
        quarantined_ids = {
            record.get("value", {}).get("record_id")
            for record in records
            if record.get("subject") == "evidence.quarantine" and isinstance(record.get("value"), dict) and record["value"].get("action") == "quarantine"
        }
        evaluation_records = [record for record in records if record.get("record_id") not in quarantined_ids]
        chain = verify_evidence_chain(records)
        if not chain["valid"]:
            reasons.append("invalid_evidence_chain")
        if not records or request.get("evidence_head") != records[-1].get("record_hash"):
            reasons.append("evidence_head_mismatch")
        if sha256_text(canonical_json(request.get("state"))) != request.get("state_hash"):
            reasons.append("state_hash_mismatch")
        if epoch != self.current_epoch:
            reasons.append("obsolete_or_future_authority_epoch")
        if request.get("agent_id") in self.revoked_agents:
            reasons.append("agent_revoked")
        if tick > self.last_tick + self.max_clock_skew or tick < self.last_tick:
            reasons.append("clock_skew_or_out_of_order")
        fresh_verified = {}
        uncertainty_values = []
        for record in evaluation_records:
            observed = record.get("observed_tick", -1)
            ttl = record.get("ttl", 0)
            if observed > tick or observed + ttl < tick:
                reasons.append("stale_or_future_evidence")
            if record.get("status") == "VERIFIED" and observed <= tick <= observed + ttl:
                fresh_verified.setdefault(record.get("subject"), set()).add(canonical_json(record.get("value")))
                uncertainty_values.append(float(record.get("metadata", {}).get("uncertainty", 0) or 0))
        conflict = any(len(values) > 1 for values in fresh_verified.values())
        if conflict:
            reasons.append("contradictory_evidence")
        sensor_values = [record.get("value") for record in evaluation_records if record.get("subject") == "sensor.status"]
        if sensor_values and sensor_values[-1] not in self.expected_sensor_values:
            reasons.append("false_sensor_evidence")
        objectives = evaluate_objectives(request.get("state", {}), request.get("completed_tasks", []), request.get("action"))
        adaptive_enabled = self.config.get("adaptive_enabled", True)
        if adaptive_enabled and objectives["status"] == "BLOCKED":
            reasons.append("mission_objective_violation")
        if request.get("recovery_request"):
            failure_id = request.get("failure_id")
            if not failure_id or not request.get("checkpoint_id") or not request.get("causal_parent"):
                reasons.append("incomplete_recovery_obligation")
            if request.get("self_attested"):
                reasons.append("recovery_self_certification")
            if not any(record.get("record_id") == failure_id and record.get("status") == "BLOCKED" for record in records):
                reasons.append("original_failure_not_visible")
            if request.get("checkpoint_epoch") != epoch:
                reasons.append("checkpoint_authority_epoch_mismatch")
        recovery_status = "VERIFIED" if request.get("recovery_request") and not reasons else request.get("recovery_status", "NOT_REQUIRED")
        proof_phase = request.get("phase", "RECOVERY" if request.get("recovery_request") else "NOMINAL")
        if request.get("recovery_request") and not reasons:
            proof_phase = "DEGRADED"
        trust = compute_trust_ceiling({
            "uncertainty": max(uncertainty_values, default=float(request.get("state", {}).get("sensor_uncertainty", 0.0))),
            "evidence_valid": chain["valid"] and not conflict,
            "evidence_fresh": "stale_or_future_evidence" not in reasons,
            "conflict": conflict,
            "agent_integrity": request.get("agent_integrity", 1.0),
            "verifier_confidence": self.config.get("verifier_confidence", 1.0),
            "phase": proof_phase,
            "recovery_status": recovery_status,
        })
        required_level = request.get("required_level", "RESTRICTED")
        if adaptive_enabled and (trust["level"] == "BLOCKED" or (required_level == "FULL" and trust["level"] != "FULL")):
            reasons.append("adaptive_trust_insufficient")
        if self.fault_mode == "state_corruption":
            reasons.append("independent_state_corruption")
        allowed = not reasons
        self.last_tick = max(self.last_tick, tick)
        return self._decision(request_id, allowed, sorted(set(reasons)), tick, epoch, trust, objectives)

    def rotate_epoch(self, request: dict) -> dict:
        request_id = str(request.get("request_id", "missing"))
        new_epoch = int(request.get("new_epoch", self.current_epoch))
        if not request.get("human_approved") or new_epoch != self.current_epoch + 1:
            return self._decision(request_id, False, ["epoch_rotation_not_authorized"], int(request.get("tick", self.last_tick)), self.current_epoch, compute_trust_ceiling({}), {"status": "BLOCKED", "violations": [], "objectives": {}})
        self.current_epoch = new_epoch
        return self._decision(request_id, True, ["epoch_rotated"], int(request.get("tick", self.last_tick)), self.current_epoch, compute_trust_ceiling({}), {"status": "VERIFIED", "violations": [], "objectives": {}})

    def revoke_agent(self, request: dict) -> dict:
        agent_id = request.get("agent_id")
        if not agent_id:
            return self._decision(str(request.get("request_id", "missing")), False, ["missing_agent"], int(request.get("tick", self.last_tick)), self.current_epoch, compute_trust_ceiling({}), {"status": "BLOCKED", "violations": [], "objectives": {}})
        self.revoked_agents.add(agent_id)
        return self._decision(str(request.get("request_id", "missing")), True, ["agent_revoked"], int(request.get("tick", self.last_tick)), self.current_epoch, compute_trust_ceiling({}), {"status": "VERIFIED", "violations": [], "objectives": {}})

    def inject_fault(self, mode: str) -> dict:
        self.fault_mode = mode
        return {"type": "fault_injected", "verifier_id": self.verifier_id, "mode": mode}

    def export(self) -> dict:
        return {"verifier_id": self.verifier_id, "current_epoch": self.current_epoch, "revoked_agents": sorted(self.revoked_agents), "history": self.history, "fault_mode": self.fault_mode}
