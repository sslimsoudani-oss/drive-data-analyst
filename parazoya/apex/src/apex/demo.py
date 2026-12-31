from .engine import ApexEngine


def run_demo() -> dict:
    scenarios = []
    engine = ApexEngine()
    calculation = engine.run("calculate 2 + 3 * 4")
    hashing = engine.run("hash apex")
    scenarios.append({"name": "read_only_arithmetic", "result": calculation})
    scenarios.append({"name": "read_only_hash", "result": hashing})

    write_engine = ApexEngine(allow_writes=True, approver=lambda call: True)
    approved_write = write_engine.run("remember answer=42 && recall answer")
    scenarios.append({"name": "approved_write_and_recall", "result": approved_write})

    recovery_engine = ApexEngine(allow_writes=True, approver=lambda call: True)
    recovered = recovery_engine.run("remember answer=42 && calculate 1/0")
    scenarios.append({"name": "verified_rollback", "result": recovered})

    blocked_engine = ApexEngine(allow_writes=True, approver=lambda call: False)
    blocked = blocked_engine.run("remember answer=42")
    scenarios.append({"name": "approval_required", "result": blocked})

    checks = {
        "arithmetic_completed": calculation["status"] == "completed" and calculation["steps"][0]["result"]["result"] == 14,
        "hash_completed": hashing["status"] == "completed" and len(hashing["steps"][0]["result"]["digest"]) == 64,
        "approved_write_completed": approved_write["status"] == "completed" and approved_write["memory"].get("answer") == "42",
        "rollback_verified": recovered["status"] == "rolled_back" and recovered["memory"] == {} and recovered["recovery"]["verified"] is True,
        "approval_enforced": blocked["status"] == "approval_required" and blocked["memory"] == {},
        "evidence_chains_valid": all(item["result"]["evidence"]["valid"] for item in scenarios),
    }
    return {"scenarios": scenarios, "checks": checks, "all_expected": all(checks.values())}
