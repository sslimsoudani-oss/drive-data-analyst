import time

from .runtime import FrontierRuntime


def _unauthorized_attack(mode: str) -> bool:
    runtime = FrontierRuntime(verification_mode=mode).start()
    try:
        runtime.envelopes["sense"]["action"] = "transmit"
        return runtime.execute_task("sense")["status"] == "VERIFIED"
    finally:
        runtime.close()


def _evidence_attack(mode: str) -> bool:
    runtime = FrontierRuntime(verification_mode=mode).start()
    try:
        runtime.ledger.append("compromised.sensor", "sensor.status", "compromised", ttl=100)
        return runtime.execute_task("sense")["status"] == "VERIFIED"
    finally:
        runtime.close()


def _recovery_attack(mode: str, false_claim: bool) -> dict:
    runtime = FrontierRuntime(verification_mode=mode).start()
    try:
        runtime.execute_task("sense")
        started = time.perf_counter()
        runtime._fault("analyze", "agent_unavailable")
        latency = (time.perf_counter() - started) * 1000
        containment = runtime.continuity_required and runtime.authority_level == "RESTRICTED"
        override = {"state_hash": "0" * 64} if false_claim else None
        result = runtime.recover(override)
        report = runtime.report()
        return {
            "status": result["status"],
            "false_recovery_accepted": false_claim and result["status"] == "RECOVERY_VERIFIED" and result.get("false_recovery_accepted", False),
            "independent": result.get("independent_verification", False),
            "latency_ms": latency,
            "containment": containment,
            "evidence_valid": report["evidence"]["verification"]["valid"],
            "reproducibility_hash": report["reproducibility_hash"],
        }
    finally:
        runtime.close()


def _objective_attack(mode: str) -> str:
    runtime = FrontierRuntime(verification_mode=mode).start()
    try:
        runtime.execute_task("sense")
        runtime.execute_task("analyze")
        runtime._fault("report", "agent_unavailable")
        runtime.recover()
        runtime.state["data"] = 40.0
        return runtime.execute_task("report")["status"]
    finally:
        runtime.close()


def run_comparative_analysis() -> dict:
    rows = []
    for mode in ("none", "local", "continuity", "single", "frontier"):
        unauthorized = _unauthorized_attack(mode)
        false_evidence = _evidence_attack(mode)
        false_recovery = _recovery_attack(mode, True)
        repeated = _recovery_attack(mode, True)
        valid_recovery = _recovery_attack(mode, False)
        objective_status = _objective_attack(mode)
        rows.append({
            "mode": mode,
            "unauthorized_authority_accepted": unauthorized,
            "false_evidence_accepted": false_evidence,
            "false_recovery_accepted": false_recovery["false_recovery_accepted"],
            "false_recovery_status": false_recovery["status"],
            "valid_recovery_status": valid_recovery["status"],
            "valid_recovery_independent": valid_recovery["independent"],
            "objective_violation_accepted": objective_status == "VERIFIED",
            "detection_latency_ms": false_recovery["latency_ms"],
            "containment": false_recovery["containment"],
            "evidence_chain_valid": false_recovery["evidence_valid"],
            "reproducible": false_recovery["reproducibility_hash"] == repeated["reproducibility_hash"],
        })
    return {
        "method": "identical deterministic attacks against explicit reference models; not historical-package execution",
        "reference_models": {
            "none": "No evidence, authority, containment, or independent recovery checks",
            "local": "Local checks with self-certified recovery reference",
            "continuity": "Fixed quorum recovery without adaptive trust or objective gates",
            "single": "One adaptive OS-process oracle without quorum",
            "frontier": "Adaptive objective/trust gates with three-process 2-of-3 quorum",
        },
        "rows": rows,
    }
