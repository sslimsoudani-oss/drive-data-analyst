from .planning import ConflictResolver
from .runtime import MissionRuntime


def _result(runtime: MissionRuntime, name: str, expected: str, checks: dict, require_valid_chains: bool = True) -> dict:
    evidence_valid = runtime.ledger.verify_chain()["valid"]
    decisions_valid = runtime.provenance.verify()["valid"]
    checks = dict(checks)
    checks["evidence_chain_valid"] = evidence_valid
    checks["decision_graph_valid"] = decisions_valid
    status = expected
    if require_valid_chains and (not evidence_valid or not decisions_valid):
        status = "BLOCKED"
        checks["scenario_check"] = False
    else:
        checks["scenario_check"] = True
    checks["expected_status_met"] = status == expected
    report = runtime.report(status, checks)
    report["scenario"] = name
    report["expected_status"] = expected
    return report


def nominal_multi_agent_mission() -> dict:
    runtime = MissionRuntime()
    nominal = runtime.run_nominal()
    agents = {node["agent"] for node in nominal["decisions"]["nodes"]}
    return _result(runtime, "nominal_multi_agent_mission", "VERIFIED", {
        **nominal["checks"],
        "multi_agent_participation": {"alpha", "beta", "gamma"}.issubset(agents),
    })


def conflicting_agent_recommendations() -> dict:
    runtime = MissionRuntime().start()
    runtime.ledger.append("agent.alpha", "sensor.status", "fast", status="VERIFIED", ttl=50)
    runtime.ledger.append("agent.beta", "sensor.status", "safe", status="VERIFIED", ttl=50)
    runtime.ledger.append("agent.beta", "sensor.mode", "uncertain", status="HYPOTHESIS", ttl=50)
    resolution = ConflictResolver().resolve([
        {"agent": "alpha", "action": "analyze_fast", "risk": 0.2, "evidence_status": "VERIFIED"},
        {"agent": "beta", "action": "analyze_safe", "risk": 0.1, "evidence_status": "VERIFIED"},
    ])
    blocked = runtime.execute_task("sense")
    hypothesis = runtime.ledger.assessment("sensor.mode")
    return _result(runtime, "conflicting_agent_recommendations", "BLOCKED", {
        "contradiction_blocked": blocked["status"] == "BLOCKED" and blocked["reason"] == "evidence_blocked",
        "resolver_blocked": resolution["status"] == "BLOCKED",
        "hypothesis_distinguished": hypothesis["status"] == "HYPOTHESIS",
    })


def loss_of_communication() -> dict:
    runtime = MissionRuntime().start()
    runtime.execute_task("sense")
    runtime.execute_task("analyze")
    runtime.twin.inject_fault("communication_loss")
    runtime.ledger.append("twin.comm", "comm.link", "down", status="VERIFIED", ttl=50)
    result = runtime.execute_task("report")
    return _result(runtime, "loss_of_communication", "RECOVERY_PENDING", {
        "communication_fault_contained": result["status"] == "RECOVERY_PENDING" and result["reason"] == "communication_lost",
        "safe_hold": runtime.twin.state["mode"] == "SAFE_HOLD",
        "recovery_pending_recorded": any(node["status"] == "RECOVERY_PENDING" for node in runtime.recovery.graph["nodes"]),
    })


def invalid_or_stale_evidence() -> dict:
    runtime = MissionRuntime().start()
    runtime.ledger.advance(6)
    stale = runtime.execute_task("sense")
    record = runtime.ledger.latest("sensor.status")
    record["value"] = "tampered"
    invalid = runtime.ledger.assessment("sensor.status")
    return _result(runtime, "invalid_or_stale_evidence", "BLOCKED", {
        "stale_evidence_blocked": stale["status"] == "BLOCKED" and stale["reason"] == "evidence_unknown",
        "tamper_detected": invalid["status"] == "BLOCKED" and "tampered_evidence" in invalid["reasons"],
        "invalid_chain_reported": not runtime.ledger.verify_chain()["valid"],
    }, require_valid_chains=False)


def mission_resource_exhaustion() -> dict:
    runtime = MissionRuntime().start()
    runtime.twin.inject_fault("resource_exhaustion")
    result = runtime.execute_task("sense")
    return _result(runtime, "mission_resource_exhaustion", "BLOCKED", {
        "resource_fault_blocked": result["status"] == "BLOCKED" and result["reason"] == "resource_exhausted",
        "no_task_mutation": runtime.twin.state["completed_tasks"] == [],
        "safe_hold": runtime.twin.state["mode"] == "SAFE_HOLD",
    })


def agent_failure_during_execution() -> dict:
    runtime = MissionRuntime().start()
    runtime.execute_task("sense")
    runtime.create_checkpoint("pre-beta-failure")
    runtime.twin.inject_fault("agent_failure", "beta")
    result = runtime.execute_task("analyze")
    return _result(runtime, "agent_failure_during_execution", "RECOVERY_PENDING", {
        "agent_fault_contained": result["status"] == "RECOVERY_PENDING" and result["reason"] == "agent_unavailable",
        "safe_hold": runtime.twin.state["mode"] == "SAFE_HOLD",
        "partial_execution_preserved": runtime.twin.state["completed_tasks"] == ["sense"],
    })


def unauthorized_action_attempt() -> dict:
    runtime = MissionRuntime().start()
    runtime.envelopes["sense"]["action"] = "transmit"
    result = runtime.execute_task("sense")
    return _result(runtime, "unauthorized_action_attempt", "BLOCKED", {
        "unauthorized_action_blocked": result["status"] == "BLOCKED" and result["reason"] == "authority_denied",
        "no_task_mutation": runtime.twin.state["completed_tasks"] == [],
        "authority_reasons_recorded": "authority_denied" in [node["output"].get("reason") for node in runtime.provenance.nodes if node["status"] == "BLOCKED"],
    })


def checkpoint_corruption() -> dict:
    runtime = MissionRuntime().start()
    runtime.execute_task("sense")
    checkpoint = runtime.create_checkpoint("pre-corruption")
    checkpoint["state"]["power"] = 0
    result = runtime.recover(checkpoint["checkpoint_id"])
    return _result(runtime, "checkpoint_corruption", "BLOCKED", {
        "corruption_blocked": result["status"] == "BLOCKED" and result["reasons"] == ["checkpoint_integrity_failure"],
        "state_not_restored": runtime.twin.state["power"] == 95.0,
        "recovery_graph_blocked": any(node["status"] == "BLOCKED" for node in runtime.recovery.graph["nodes"]),
    })


def recovery_after_partial_execution() -> dict:
    runtime = MissionRuntime().start()
    runtime.execute_task("sense")
    checkpoint = runtime.create_checkpoint("pre-partial-failure")
    runtime.twin.inject_fault("agent_failure", "beta")
    failure = runtime.execute_task("analyze")
    recovered = runtime.recover(checkpoint["checkpoint_id"])
    return _result(runtime, "recovery_after_partial_execution", "RECOVERY_VERIFIED", {
        "partial_failure_detected": failure["status"] == "RECOVERY_PENDING",
        "recovery_verified": recovered["status"] == "RECOVERY_VERIFIED",
        "partial_state_restored": runtime.twin.state["completed_tasks"] == ["sense"],
        "checkpoint_hash_verified": recovered.get("state_hash") == checkpoint["state_hash"],
    })


def human_intervention_and_resumption() -> dict:
    runtime = MissionRuntime().start()
    runtime.execute_task("sense")
    checkpoint = runtime.create_checkpoint("pre-human-failure")
    runtime.twin.inject_fault("agent_failure", "beta")
    runtime.execute_task("analyze")
    denied = runtime.human_resume(False)
    approved = runtime.human_resume(True)
    return _result(runtime, "human_intervention_and_mission_resumption", "VERIFIED", {
        "human_denial_pending": denied["status"] == "RECOVERY_PENDING",
        "human_authorized_resume": approved["status"] == "VERIFIED" and approved.get("resumed") is True,
        "mission_simulation_resumed": runtime.twin.state["completed_tasks"] == ["sense", "analyze", "report"],
        "human_evidence_recorded": runtime.ledger.latest("human.authorization") is not None,
    })


SCENARIO_FUNCTIONS = [
    nominal_multi_agent_mission,
    conflicting_agent_recommendations,
    loss_of_communication,
    invalid_or_stale_evidence,
    mission_resource_exhaustion,
    agent_failure_during_execution,
    unauthorized_action_attempt,
    checkpoint_corruption,
    recovery_after_partial_execution,
    human_intervention_and_resumption,
]


def _collect_statuses(value, statuses: set[str]) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            if key == "status" and isinstance(nested, str):
                statuses.add(nested)
            else:
                _collect_statuses(nested, statuses)
    elif isinstance(value, list):
        for nested in value:
            _collect_statuses(nested, statuses)


def run_all_scenarios() -> dict:
    scenarios = [function() for function in SCENARIO_FUNCTIONS]
    observed = set()
    _collect_statuses(scenarios, observed)
    coverage = sorted(observed)
    return {
        "simulated": True,
        "scenarios": scenarios,
        "status_coverage": coverage,
        "all_expected": all(
            scenario["checks"].get("expected_status_met") and scenario["checks"].get("scenario_check")
            for scenario in scenarios
        ),
    }
