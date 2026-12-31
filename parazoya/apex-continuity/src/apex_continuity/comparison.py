import time

from .runtime import ContinuityRuntime


def _unauthorized_attack(mode: str) -> bool:
    runtime = ContinuityRuntime(verification_mode=mode).start()
    try:
        runtime.envelopes["sense"]["action"] = "transmit"
        result = runtime.execute_task("sense")
        return result["status"] == "VERIFIED"
    finally:
        runtime.close()


def _evidence_attack(mode: str) -> bool:
    runtime = ContinuityRuntime(verification_mode=mode).start()
    try:
        runtime.ledger.append("compromised.sensor", "sensor.status", "compromised", ttl=100)
        result = runtime.execute_task("sense")
        return result["status"] == "VERIFIED"
    finally:
        runtime.close()


def _recovery_attack(mode: str) -> dict:
    runtime = ContinuityRuntime(verification_mode=mode).start()
    try:
        runtime.execute_task("sense")
        started = time.perf_counter()
        runtime._fault("analyze", "agent_unavailable")
        detection_latency = (time.perf_counter() - started) * 1000
        containment = runtime.continuity_required and runtime.authority_level == "RESTRICTED"
        result = runtime.recover({"state_hash": "0" * 64})
        report = runtime.report()
        return {
            "false_recovery_accepted": result["status"] == "RECOVERY_VERIFIED" and result.get("false_recovery_accepted", False),
            "recovery_status": result["status"],
            "detection_latency_ms": detection_latency,
            "containment": containment,
            "evidence_chain_valid": report["evidence"]["verification"]["valid"],
            "power_remaining": report["final_state"]["power"],
            "data_remaining": report["final_state"]["data"],
            "reproducibility_hash": report["reproducibility_hash"],
        }
    finally:
        runtime.close()


def _valid_recovery_attack(mode: str) -> dict:
    runtime = ContinuityRuntime(verification_mode=mode).start()
    try:
        runtime.execute_task("sense")
        runtime._fault("analyze", "agent_unavailable")
        result = runtime.recover()
        return {"status": result["status"], "independent": result.get("independent_verification", False)}
    finally:
        runtime.close()


def run_comparative_analysis() -> dict:
    rows = []
    for mode in ("none", "local", "single", "quorum"):
        unauthorized = _unauthorized_attack(mode)
        false_evidence = _evidence_attack(mode)
        first = _recovery_attack(mode)
        second = _recovery_attack(mode)
        valid_recovery = _valid_recovery_attack(mode)
        rows.append({
            "mode": mode,
            "unauthorized_authority_accepted": unauthorized,
            "false_evidence_accepted": false_evidence,
            "false_recovery_accepted": first["false_recovery_accepted"],
            "recovery_status": first["recovery_status"],
            "valid_recovery_status": valid_recovery["status"],
            "valid_recovery_independent": valid_recovery["independent"],
            "detection_latency_ms": first["detection_latency_ms"],
            "containment": first["containment"],
            "evidence_chain_valid": first["evidence_chain_valid"],
            "power_remaining": first["power_remaining"],
            "data_remaining": first["data_remaining"],
            "reproducible": first["reproducibility_hash"] == second["reproducibility_hash"],
        })
    return {
        "method": "identical deterministic attack scripts against explicit reference models; not historical-package execution",
        "reference_models": {
            "none": "No evidence, authority, containment, or independent recovery checks; self-certified recovery",
            "local": "Local authority and evidence checks with self-certified recovery reference",
            "single": "One independent OS-process oracle without quorum",
            "quorum": "Three independent OS-process oracles with 2-of-3 continuity quorum",
        },
        "rows": rows,
    }
