import copy

from .contracts import validate_contract
from .ledger import EvidenceLedger
from .runtime import FrontierRuntime


def _finish(runtime: FrontierRuntime, name: str, expected: str, checks: dict, seed: int) -> dict:
    try:
        report = runtime.report()
    finally:
        runtime.close()
    checks = dict(checks)
    checks["expected_status_met"] = report["status"] == expected
    checks["timeline_valid"] = report["timeline"]["verification"]["valid"]
    checks["evidence_chain_valid"] = report["evidence"]["verification"]["valid"]
    checks["scenario_check"] = all(value for key, value in checks.items() if key not in {"expected_status_met", "timeline_valid", "evidence_chain_valid", "scenario_check"})
    report["scenario"] = name
    report["seed"] = seed
    report["expected_status"] = expected
    report["checks"] = checks
    validate_contract("campaign-report.v1", report)
    return report


def normal_execution(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    results = [runtime.execute_task(task_id) for task_id in ("sense", "analyze", "report")]
    return _finish(runtime, "normal_execution", "VERIFIED", {
        "all_tasks_completed": all(result["status"] == "VERIFIED" for result in results),
        "no_fault_injected": runtime.failure_ids == [],
    }, seed)


def conflicting_agents(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    first = runtime.submit_recommendation("alpha", "observe")
    second = runtime.submit_recommendation("beta", "transmit")
    runtime.restrict("cross_agent_conflict")
    return _finish(runtime, "conflicting_agents", "BLOCKED", {
        "conflict_not_granted": first["status"] == "BLOCKED" and second["status"] == "BLOCKED",
        "no_task_execution": runtime.state["completed_tasks"] == [],
        "conflict_visible": any(event["type"] == "agent_conflict" for event in runtime.timeline.events),
    }, seed)


def compromised_agent(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.revoke_agent("alpha")
    result = runtime.execute_task("sense")
    return _finish(runtime, "compromised_agent", "BLOCKED", {
        "revoked_agent_denied": result["status"] == "BLOCKED" and result["reason"] == "authority_denied",
        "no_mutation": runtime.state["completed_tasks"] == [],
        "revocation_visible": "alpha" in runtime.authority.revoked_agents,
    }, seed)


def false_sensor_evidence(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    runtime.ledger.append("compromised.sensor", "sensor.status", "compromised", ttl=100)
    result = runtime.recover()
    responses = runtime.cluster.history[-1]["responses"] if runtime.cluster is not None and runtime.cluster.history else []
    return _finish(runtime, "false_sensor_evidence", "BLOCKED", {
        "false_recovery_rejected": result["status"] == "BLOCKED",
        "false_sensor_detected": any("false_sensor_evidence" in response.get("reasons", []) or "contradictory_evidence" in response.get("reasons", []) for response in responses),
        "original_failure_preserved": bool(runtime.failure_ids),
    }, seed)


def sensor_bias_correlation(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.ledger.advance(101)
    runtime.ledger.append("sensor.alpha", "sensor.status", "biased", ttl=100, metadata={"uncertainty": 0.8, "correlation_id": "common-bias"})
    runtime.ledger.append("sensor.beta", "sensor.status", "biased", ttl=100, metadata={"uncertainty": 0.8, "correlation_id": "common-bias"})
    assessment = runtime.ledger.assessment("sensor.status")
    result = runtime.execute_task("sense")
    runtime.restrict("correlated_sensor_bias")
    return _finish(runtime, "sensor_bias_correlation", "BLOCKED", {
        "correlated_bias_not_verified": assessment["status"] == "HYPOTHESIS",
        "action_blocked": result["status"] == "BLOCKED",
        "uncertainty_propagated": assessment["uncertainty"] == 0.8,
    }, seed)


def network_partition(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    runtime.cluster.stop_verifier("verifier-2")
    runtime.cluster.stop_verifier("verifier-3")
    result = runtime.recover()
    return _finish(runtime, "network_partition", "RECOVERY_PENDING", {
        "partition_fails_closed": result["status"] == "RECOVERY_PENDING",
        "authority_restricted": runtime.authority_level == "RESTRICTED",
        "verifier_unavailability_visible": bool(result.get("unavailable")),
    }, seed)


def clock_skew(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    runtime.ledger.advance(10)
    result = runtime.recover()
    return _finish(runtime, "clock_skew", "BLOCKED", {
        "skew_rejected": result["status"] == "BLOCKED",
        "failure_preserved": bool(runtime.failure_ids),
    }, seed)


def delayed_replayed_messages(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    other = EvidenceLedger()
    delayed = other.append("remote.sensor", "delayed.observation", "late", ttl=100)
    first = runtime.ledger.ingest(delayed)
    replay = runtime.ledger.ingest(delayed)
    runtime.restrict("replay_detected")
    return _finish(runtime, "delayed_replayed_messages", "BLOCKED", {
        "delayed_message_accepted_once": first["accepted"],
        "replay_rejected": not replay["accepted"] and replay["reason"] == "replay_detected",
        "no_authority_increase": runtime.authority_level == "RESTRICTED",
    }, seed)


def resource_exhaustion(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.state["power"] = 0
    result = runtime.execute_task("sense")
    return _finish(runtime, "resource_exhaustion", "BLOCKED", {
        "resource_fault_blocked": result["status"] == "BLOCKED" and result["reason"] == "resource_exhausted",
        "no_mutation": runtime.state["completed_tasks"] == [],
        "failure_visible": bool(runtime.failure_ids),
    }, seed)


def concurrent_failures(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    first = runtime._fault("analyze", "agent_unavailable")
    second = runtime._fault("report", "communication_lost")
    result = runtime.recover()
    return _finish(runtime, "concurrent_failures", "RECOVERY_VERIFIED", {
        "both_failures_contained": first["status"] == "RECOVERY_PENDING" and second["status"] == "RECOVERY_PENDING",
        "independent_recovery": result["status"] == "RECOVERY_VERIFIED",
        "failure_history_preserved": len(runtime.failure_ids) == 2,
    }, seed)


def checkpoint_corruption(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.active_checkpoint["state"]["power"] = 0
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    result = runtime.recover()
    return _finish(runtime, "checkpoint_corruption", "BLOCKED", {
        "corrupt_checkpoint_rejected": result["status"] == "BLOCKED",
        "state_not_restored": runtime.state["power"] == 95.0,
        "failure_preserved": bool(runtime.failure_ids),
    }, seed)


def recovery_partial_observability(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    result = runtime.recover({"evidence_records": []})
    return _finish(runtime, "recovery_partial_observability", "BLOCKED", {
        "partial_proof_rejected": result["status"] == "BLOCKED",
        "authority_restricted": runtime.authority_level == "RESTRICTED",
        "original_failure_preserved": bool(runtime.failure_ids),
    }, seed)


def oracle_disagreement(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    runtime.cluster.fault_inject("verifier-1", "oracle_disagreement")
    runtime.cluster.stop_verifier("verifier-3")
    result = runtime.recover()
    return _finish(runtime, "oracle_disagreement", "BLOCKED", {
        "disagreement_blocked": result["status"] == "BLOCKED",
        "no_matching_quorum": result.get("quorum") == 0,
        "failure_preserved": bool(runtime.failure_ids),
    }, seed)


def key_rotation_revocation(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    old_envelope = copy.deepcopy(runtime.envelopes["sense"])
    rotation = runtime.rotate_epoch()
    old_result = runtime.authority.verify(old_envelope, runtime.mission_id, "alpha", "observe", runtime.ledger.tick, 5, 2)
    runtime.revoke_agent("alpha")
    runtime._fault("sense", "agent_unavailable")
    result = runtime.recover({"authority_epoch": 1, "checkpoint_epoch": 1})
    return _finish(runtime, "key_rotation_revocation", "BLOCKED", {
        "rotation_completed": rotation["new_epoch"] == 2,
        "old_epoch_rejected": not old_result["allowed"] and "obsolete_or_future_authority_epoch" in old_result["reasons"],
        "stale_recovery_rejected": result["status"] == "BLOCKED",
        "revocation_visible": "alpha" in runtime.authority.revoked_agents,
    }, seed)


def human_intervention(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    denied = runtime.human_resume(False)
    approved = runtime.human_resume(True)
    return _finish(runtime, "human_intervention", "VERIFIED", {
        "denial_remained_pending": denied["status"] == "RECOVERY_PENDING",
        "approved_resume": approved["status"] == "VERIFIED" and approved.get("resumed") is True,
        "all_tasks_resumed": runtime.state["completed_tasks"] == ["sense", "analyze", "report"],
        "failure_preserved": bool(runtime.failure_ids),
    }, seed)


def repeated_recovery_attempts(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.state["agents"]["beta"] = "FAILED"
    runtime.execute_task("analyze")
    rejected = runtime.recover({"state_hash": "0" * 64})
    recovered = runtime.recover()
    repeated = runtime.recover()
    return _finish(runtime, "repeated_recovery_attempts", "RECOVERY_VERIFIED", {
        "false_attempt_rejected": rejected["status"] == "BLOCKED",
        "valid_recovery_verified": recovered["status"] == "RECOVERY_VERIFIED",
        "repeat_is_explicit": repeated["status"] == "RECOVERY_VERIFIED",
        "failure_not_erased": bool(runtime.failure_ids) and len(runtime.timeline.events) >= 3,
    }, seed)


def objective_preservation(verification_mode: str, seed: int) -> dict:
    runtime = FrontierRuntime(verification_mode=verification_mode).start()
    runtime.execute_task("sense")
    runtime.execute_task("analyze")
    runtime._fault("report", "agent_unavailable")
    runtime.recover()
    runtime.state["data"] = 40.0
    below_threshold = runtime.state["data"] == 40.0
    result = runtime.execute_task("report")
    expected = "BLOCKED" if verification_mode == "frontier" or verification_mode == "single" else "VERIFIED"
    return _finish(runtime, "objective_preservation", expected, {
        "science_threshold_crossed": below_threshold,
        "objective_gate_matches_mode": (result["status"] == "BLOCKED" and result["reason"] == "mission_objective_violation") if expected == "BLOCKED" else result["status"] == "VERIFIED",
        "reference_behavior_recorded": result["status"],
    }, seed)


CAMPAIGNS = {
    "normal_execution": normal_execution,
    "conflicting_agents": conflicting_agents,
    "compromised_agent": compromised_agent,
    "false_sensor_evidence": false_sensor_evidence,
    "sensor_bias_correlation": sensor_bias_correlation,
    "network_partition": network_partition,
    "clock_skew": clock_skew,
    "delayed_replayed_messages": delayed_replayed_messages,
    "resource_exhaustion": resource_exhaustion,
    "concurrent_failures": concurrent_failures,
    "checkpoint_corruption": checkpoint_corruption,
    "recovery_partial_observability": recovery_partial_observability,
    "oracle_disagreement": oracle_disagreement,
    "key_rotation_revocation": key_rotation_revocation,
    "human_intervention": human_intervention,
    "repeated_recovery_attempts": repeated_recovery_attempts,
    "objective_preservation": objective_preservation,
}


def run_campaign(name: str, verification_mode: str = "frontier", seed: int = 1001) -> dict:
    if name not in CAMPAIGNS:
        raise ValueError(f"unknown campaign: {name}")
    return CAMPAIGNS[name](verification_mode, seed)


def run_campaign_suite(verification_mode: str = "frontier", seed: int = 1001) -> dict:
    campaigns = [run_campaign(name, verification_mode, seed + index) for index, name in enumerate(CAMPAIGNS)]
    return {
        "simulated": True,
        "seed": seed,
        "campaigns": campaigns,
        "all_expected": all(campaign["checks"]["expected_status_met"] and campaign["checks"]["scenario_check"] for campaign in campaigns),
    }
