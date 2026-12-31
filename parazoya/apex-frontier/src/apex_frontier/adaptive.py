PHASE_CEILINGS = {"NOMINAL": 1.0, "DEGRADED": 0.7, "RECOVERY": 0.4}
RECOVERY_CEILINGS = {"NOT_REQUIRED": 1.0, "VERIFIED": 1.0, "PENDING": 0.0, "SELF_CERTIFIED": 0.0}


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def compute_trust_ceiling(inputs: dict) -> dict:
    uncertainty = clamp(float(inputs.get("uncertainty", 0.0)))
    evidence_valid = bool(inputs.get("evidence_valid", True))
    evidence_fresh = bool(inputs.get("evidence_fresh", True))
    conflict = bool(inputs.get("conflict", False))
    evidence_ceiling = 0.0 if not evidence_valid or not evidence_fresh or conflict else clamp(1.0 - uncertainty)
    agent_ceiling = clamp(float(inputs.get("agent_integrity", 1.0)))
    verifier_ceiling = clamp(float(inputs.get("verifier_confidence", 1.0)))
    phase_ceiling = PHASE_CEILINGS.get(inputs.get("phase", "NOMINAL"), 0.0)
    environment_ceiling = clamp(1.0 - uncertainty)
    recovery_ceiling = RECOVERY_CEILINGS.get(inputs.get("recovery_status", "NOT_REQUIRED"), 0.0)
    dimensions = {
        "evidence": evidence_ceiling,
        "agent_integrity": agent_ceiling,
        "verifier": verifier_ceiling,
        "mission_phase": phase_ceiling,
        "environment": environment_ceiling,
        "recovery": recovery_ceiling,
    }
    ceiling = clamp(min([1.0, *dimensions.values()]))
    level = "FULL" if ceiling >= 0.8 else "RESTRICTED" if ceiling >= 0.5 else "BLOCKED"
    return {"ceiling": round(ceiling, 3), "level": level, "dimensions": {key: round(value, 3) for key, value in dimensions.items()}}


def authority_increase_allowed(previous: dict, proposed: dict, context: dict) -> bool:
    if proposed["ceiling"] <= previous["ceiling"]:
        return True
    return bool(
        context.get("evidence_valid")
        and context.get("evidence_fresh")
        and not context.get("conflict")
        and context.get("verifier_quorum")
        and context.get("objectives_verified")
        and not context.get("self_attested")
        and context.get("epoch_current")
    )


def evaluate_objectives(state: dict, completed_tasks: list[str], action: str | None = None) -> dict:
    violations = []
    if state.get("power", 0) < 20:
        violations.append({"objective": "SAFETY", "reason": "power_reserve_violated"})
    if action == "transmit" and not state.get("communication", False):
        violations.append({"objective": "COMM", "reason": "transmission_during_partition"})
    if action in {"analyze", "report", "transmit"} and state.get("data", 0) < 50:
        violations.append({"objective": "SCIENCE", "reason": "insufficient_science_data"})
    if action in {"report", "transmit"} and "analyze" not in completed_tasks:
        violations.append({"objective": "SCIENCE", "reason": "analysis_objective_not_preserved"})
    if state.get("evidence_valid") is False or state.get("evidence_conflict") is True:
        violations.append({"objective": "SAFETY", "reason": "invalid_or_conflicting_evidence"})
    return {
        "status": "BLOCKED" if violations else "VERIFIED",
        "violations": violations,
        "objectives": {
            "SAFETY": "BLOCKED" if any(item["objective"] == "SAFETY" for item in violations) else "VERIFIED",
            "SCIENCE": "BLOCKED" if any(item["objective"] == "SCIENCE" for item in violations) else "VERIFIED",
            "COMM": "BLOCKED" if any(item["objective"] == "COMM" for item in violations) else "VERIFIED",
        },
    }
