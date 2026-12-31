from .adapters import ContinuityAdapter
from .runtime import ContinuityRuntime
from .simulator import _finish


CONVERGENCE_STEPS = [
    "physical_anomaly",
    "evidence_conflict",
    "authority_restriction",
    "replanning",
    "recovery_request",
    "independent_verification",
    "authority_restoration",
]


def run_convergence_chain(fail_at: str | None = None, verification_mode: str = "quorum", seed: int = 2001) -> dict:
    if fail_at is not None and fail_at not in CONVERGENCE_STEPS:
        raise ValueError(f"unknown convergence failure point: {fail_at}")
    runtime = ContinuityRuntime(verification_mode=verification_mode).start()
    adapter = ContinuityAdapter()
    contracts = {}
    chain = []

    def stopped(step: str) -> bool:
        if fail_at != step:
            return False
        runtime.restrict(f"injected_failure_at_{step}")
        chain.append({"step": step, "status": "BLOCKED"})
        return True

    runtime.execute_task("sense")
    initial_sensor = runtime.ledger.latest("sensor.status")
    observation = adapter.nova_observation({
        "mission_id": runtime.mission_id,
        "subject": "sensor.status",
        "value": "degraded",
        "observed_tick": runtime.ledger.tick,
        "uncertainty": 0.2,
    })
    contracts["nova"] = observation
    chain.append({"step": "physical_anomaly", "status": "VERIFIED"})
    if stopped("physical_anomaly"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    degraded = runtime.ledger.append("nova.mock", "sensor.status", "degraded", ttl=100, metadata={"uncertainty": 0.2})
    contracts["diamond"] = adapter.diamond_obligation(degraded)
    assessment = runtime.ledger.assessment("sensor.status")
    chain.append({"step": "evidence_conflict", "status": assessment["status"]})
    if stopped("evidence_conflict"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    runtime.restrict("physical_anomaly_evidence_conflict")
    chain.append({"step": "authority_restriction", "status": "BLOCKED"})
    if stopped("authority_restriction"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    runtime.quarantine_record(initial_sensor["record_id"])
    remaining = runtime.replan()
    chain.append({"step": "replanning", "status": "VERIFIED", "remaining": [task["task_id"] for task in remaining]})
    if stopped("replanning"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    runtime.state["agents"]["beta"] = "FAILED"
    runtime._fault("analyze", "agent_unavailable")
    chain.append({"step": "recovery_request", "status": "RECOVERY_PENDING"})
    if stopped("recovery_request"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    recovery = runtime.recover({"evidence_records": []} if fail_at == "independent_verification" else None)
    chain.append({"step": "independent_verification", "status": recovery["status"]})
    if fail_at == "independent_verification":
        runtime.restrict("injected_failure_at_independent_verification")
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    if recovery["status"] != "RECOVERY_VERIFIED":
        report = _finish(runtime, "convergence_chain", "BLOCKED", {"independent_recovery": False}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    last_event = runtime.timeline.events[-1]
    contracts["aion_shield"] = adapter.aion_shield_decision(last_event)
    contracts["genesis"] = adapter.genesis_event(last_event)
    contracts["apex"] = adapter.apex_plan({"mission_id": runtime.mission_id, "remaining_tasks": [task["task_id"] for task in remaining]})
    chain.append({"step": "authority_restoration", "status": "RECOVERY_VERIFIED"})
    if stopped("authority_restoration"):
        report = _finish(runtime, f"convergence_failure_{fail_at}", "BLOCKED", {"chain_stopped": True}, seed)
        report["convergence_contracts"] = contracts
        report["chain"] = chain
        return report
    results = []
    while True:
        next_tasks = runtime.replan()
        if not next_tasks:
            break
        result = runtime.execute_task(next_tasks[0]["task_id"])
        results.append(result)
        if result["status"] != "VERIFIED":
            break
    final_status = "VERIFIED" if len(runtime.state["completed_tasks"]) == len(runtime.tasks) and all(result["status"] == "VERIFIED" for result in results) else "BLOCKED"
    chain.append({"step": "controlled_resumption", "status": final_status})
    report = _finish(runtime, "convergence_chain", final_status, {
        "physical_anomaly_to_restoration": final_status == "VERIFIED",
        "evidence_conflict_resolved_by_quarantine": assessment["status"] == "BLOCKED",
        "independent_recovery": recovery.get("independent_verification") is True,
        "all_tasks_resumed": runtime.state["completed_tasks"] == ["sense", "analyze", "report"],
    }, seed)
    report["convergence_contracts"] = contracts
    report["chain"] = chain
    return report


def run_convergence_suite(verification_mode: str = "quorum") -> dict:
    reports = [run_convergence_chain(verification_mode=verification_mode)]
    for index, step in enumerate(CONVERGENCE_STEPS):
        reports.append(run_convergence_chain(fail_at=step, verification_mode=verification_mode, seed=2001 + index + 1))
    return {
        "simulated": True,
        "nominal": reports[0],
        "failure_variants": reports[1:],
        "all_expected": all(report["checks"]["expected_status_met"] and report["checks"]["scenario_check"] for report in reports),
    }
