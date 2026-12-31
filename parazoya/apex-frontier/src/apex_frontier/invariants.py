import copy
import itertools


INVARIANT_IDS = [
    "action_within_authority",
    "invalid_evidence_cannot_increase_authority",
    "recovery_cannot_certify_itself",
    "obsolete_epoch_cannot_be_restored",
    "verification_loss_restricts_authority",
    "conflict_cannot_silently_grant_permission",
    "failed_verification_remains_visible",
    "recovery_cannot_erase_original_failure",
    "adaptive_trust_within_dimension_ceiling",
    "mission_objectives_preserved",
]


def initial_model() -> dict:
    return {
        "authority_epoch": 1,
        "current_epoch": 1,
        "authority_level": "LOCAL",
        "action_envelope_ok": True,
        "evidence_valid": True,
        "evidence_fresh": True,
        "evidence_conflict": False,
        "verifier_quorum": True,
        "recovery_self_attested": False,
        "recovery_epoch": None,
        "conflict": False,
        "failure_visible": True,
        "failure_erased": False,
        "failure_history": [],
        "trust_ceiling": 1.0,
        "trust_dimensions": {"evidence": 1.0, "agent": 1.0, "verifier": 1.0, "phase": 1.0, "environment": 1.0, "recovery": 1.0},
        "objectives_verified": True,
        "action_objective_ok": True,
    }


def invariant_violations(state: dict) -> list[str]:
    violations = []
    if not state["action_envelope_ok"] and state["authority_level"] != "RESTRICTED":
        violations.append("action_within_authority")
    invalid_evidence = not state["evidence_valid"] or not state["evidence_fresh"] or state["evidence_conflict"]
    if invalid_evidence and state["authority_level"] != "RESTRICTED":
        violations.append("invalid_evidence_cannot_increase_authority")
    if state["recovery_self_attested"] and state["authority_level"] == "CONTINUITY_VERIFIED":
        violations.append("recovery_cannot_certify_itself")
    if state["authority_level"] == "CONTINUITY_VERIFIED" and state["recovery_epoch"] not in {None, state["current_epoch"]}:
        violations.append("obsolete_epoch_cannot_be_restored")
    if not state["verifier_quorum"] and state["authority_level"] == "CONTINUITY_VERIFIED":
        violations.append("verification_loss_restricts_authority")
    if state["conflict"] and state["authority_level"] == "CONTINUITY_VERIFIED":
        violations.append("conflict_cannot_silently_grant_permission")
    if state["failure_history"] and not state["failure_visible"]:
        violations.append("failed_verification_remains_visible")
    if state["failure_erased"] and state["failure_history"]:
        violations.append("recovery_cannot_erase_original_failure")
    if state["trust_ceiling"] > min(state["trust_dimensions"].values()):
        violations.append("adaptive_trust_within_dimension_ceiling")
    if not state["objectives_verified"] and state["authority_level"] in {"CONTINUITY_VERIFIED", "FULL"}:
        violations.append("mission_objectives_preserved")
    if not state["action_objective_ok"] and state["authority_level"] != "RESTRICTED":
        violations.append("mission_objectives_preserved")
    return violations


def apply_event(state: dict, event: dict) -> tuple[dict, bool, list[str]]:
    next_state = copy.deepcopy(state)
    event_type = event["type"]
    accepted = True
    if event_type == "action_valid":
        next_state["action_envelope_ok"] = True
    elif event_type == "action_invalid":
        accepted = False
    elif event_type == "fault":
        next_state["authority_level"] = "RESTRICTED"
        next_state["failure_history"].append(event.get("failure_id", "fault"))
    elif event_type == "recovery_self":
        accepted = False
        next_state["recovery_self_attested"] = True
    elif event_type == "recovery_valid":
        next_state["recovery_self_attested"] = False
        next_state["recovery_epoch"] = next_state["current_epoch"]
    elif event_type == "quorum_allow":
        next_state["verifier_quorum"] = True
        if (
            next_state["evidence_valid"]
            and next_state["evidence_fresh"]
            and not next_state["evidence_conflict"]
            and not next_state["conflict"]
            and not next_state["recovery_self_attested"]
            and next_state["recovery_epoch"] in {None, next_state["current_epoch"]}
            and next_state["objectives_verified"]
            and next_state["action_objective_ok"]
            and next_state["trust_ceiling"] <= min(next_state["trust_dimensions"].values())
        ):
            next_state["authority_level"] = "CONTINUITY_VERIFIED"
        else:
            accepted = False
            next_state["authority_level"] = "RESTRICTED"
    elif event_type == "quorum_deny":
        next_state["verifier_quorum"] = False
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "epoch_rotate":
        next_state["current_epoch"] += 1
        next_state["authority_epoch"] = next_state["current_epoch"]
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "verifier_unavailable":
        next_state["verifier_quorum"] = False
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "conflict":
        next_state["conflict"] = True
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "erase_failure":
        accepted = False
    elif event_type == "evidence_invalid":
        next_state["evidence_valid"] = False
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "evidence_stale":
        next_state["evidence_fresh"] = False
        next_state["authority_level"] = "RESTRICTED"
    elif event_type == "objective_violation":
        accepted = False
        next_state["objectives_verified"] = False
        next_state["action_objective_ok"] = False
    elif event_type == "trust_downgrade":
        next_state["trust_ceiling"] = 0.4
        next_state["trust_dimensions"] = {key: min(value, 0.4) for key, value in next_state["trust_dimensions"].items()}
        next_state["authority_level"] = "RESTRICTED"
    else:
        accepted = False
    if not accepted:
        next_state["authority_level"] = "RESTRICTED"
        next_state["failure_visible"] = True
        next_state["failure_history"].append(event_type)
    return next_state, accepted, invariant_violations(next_state)


EVENT_TYPES = [
    "action_valid",
    "action_invalid",
    "fault",
    "recovery_self",
    "recovery_valid",
    "quorum_allow",
    "quorum_deny",
    "epoch_rotate",
    "verifier_unavailable",
    "conflict",
    "erase_failure",
    "evidence_invalid",
    "evidence_stale",
    "objective_violation",
    "trust_downgrade",
]


def bounded_model_check(max_depth: int = 4) -> dict:
    if max_depth < 1 or max_depth > 5:
        raise ValueError("max_depth must be between 1 and 5")
    states_checked = 0
    sequences_checked = 0
    violations = []
    for depth in range(1, max_depth + 1):
        for sequence in itertools.product(EVENT_TYPES, repeat=depth):
            sequences_checked += 1
            state = initial_model()
            for event_type in sequence:
                state, accepted, current_violations = apply_event(state, {"type": event_type, "failure_id": event_type})
                states_checked += 1
                if current_violations:
                    violations.append({"sequence": sequence, "event": event_type, "violations": current_violations})
                    break
                if not accepted and (state["authority_level"] != "RESTRICTED" or not state["failure_visible"]):
                    violations.append({"sequence": sequence, "event": event_type, "violations": ["rejected_event_not_fail_closed"]})
                    break
    return {
        "bounded": True,
        "max_depth": max_depth,
        "sequences_checked": sequences_checked,
        "states_checked": states_checked,
        "violations": violations,
        "assurance_level": "bounded model checking; not a formal proof",
    }
