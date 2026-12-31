import copy
import hmac

from .common import canonical_json, sha256_text
from .contracts import validate_contract


def verify_record(record: dict) -> bool:
    core_keys = ["record_id", "sequence", "source", "subject", "value", "observed_tick", "ttl", "status", "metadata", "causal_parent"]
    core = {key: record.get(key) for key in core_keys}
    if sha256_text(canonical_json(core)) != record.get("payload_hash"):
        return False
    unsigned = {key: value for key, value in record.items() if key != "record_hash"}
    return hmac.compare_digest(sha256_text(canonical_json(unsigned)), record.get("record_hash", ""))


def verify_evidence_chain(records: list[dict]) -> dict:
    previous_hash = "0" * 64
    for index, record in enumerate(records):
        if record.get("sequence") != index or record.get("previous_hash") != previous_hash:
            return {"valid": False, "error": f"chain_link_mismatch_at_{index}"}
        if not verify_record(record):
            return {"valid": False, "error": f"record_hash_mismatch_at_{index}"}
        previous_hash = record["record_hash"]
    return {"valid": True, "error": None, "record_count": len(records)}


class EvidenceLedger:
    def __init__(self):
        self.tick = 0
        self.records = []

    def advance(self, ticks: int = 1) -> int:
        if ticks < 0:
            raise ValueError("ticks must be non-negative")
        self.tick += ticks
        return self.tick

    def append(self, source: str, subject: str, value, status: str = "VERIFIED", ttl: int = 10, metadata: dict | None = None, causal_parent: str | None = None) -> dict:
        sequence = len(self.records)
        identity = {"sequence": sequence, "source": source, "subject": subject, "value": value, "observed_tick": self.tick}
        record_id = sha256_text(canonical_json(identity))[:24]
        core = {
            "record_id": record_id,
            "sequence": sequence,
            "source": source,
            "subject": subject,
            "value": value,
            "observed_tick": self.tick,
            "ttl": ttl,
            "status": status,
            "metadata": metadata or {},
            "causal_parent": causal_parent,
        }
        record = dict(core)
        record["payload_hash"] = sha256_text(canonical_json(core))
        record["previous_hash"] = self.records[-1]["record_hash"] if self.records else "0" * 64
        record["record_hash"] = sha256_text(canonical_json(record))
        validate_contract("evidence-record.v1", record)
        self.records.append(record)
        return record

    def ingest(self, record: dict) -> dict:
        if any(item["record_id"] == record.get("record_id") for item in self.records):
            return {"accepted": False, "reason": "replay_detected"}
        if not verify_record(record):
            return {"accepted": False, "reason": "invalid_record_hash"}
        if record.get("causal_parent") is not None and not self.contains_hash(record["causal_parent"]):
            return {"accepted": False, "reason": "causal_parent_missing"}
        core_keys = ["record_id", "source", "subject", "value", "observed_tick", "ttl", "status", "metadata", "causal_parent"]
        core = {key: record.get(key) for key in core_keys}
        core["sequence"] = len(self.records)
        candidate = dict(core)
        candidate["payload_hash"] = sha256_text(canonical_json(core))
        candidate["previous_hash"] = self.records[-1]["record_hash"] if self.records else "0" * 64
        candidate["record_hash"] = sha256_text(canonical_json(candidate))
        validate_contract("evidence-record.v1", candidate)
        self.records.append(candidate)
        return {"accepted": True, "record": candidate}

    def verify_chain(self) -> dict:
        return verify_evidence_chain(self.records)

    def head(self) -> str:
        return self.records[-1]["record_hash"] if self.records else "0" * 64

    def contains_hash(self, record_hash: str) -> bool:
        return record_hash == "0" * 64 or any(record.get("record_hash") == record_hash for record in self.records)

    def latest(self, subject: str) -> dict | None:
        for record in reversed(self.records):
            if record["subject"] == subject:
                return record
        return None

    def assessment(self, subject: str, now: int | None = None) -> dict:
        now = self.tick if now is None else now
        quarantined_ids = {
            record.get("value", {}).get("record_id")
            for record in self.records
            if record["subject"] == "evidence.quarantine" and record.get("value", {}).get("action") == "quarantine"
        }
        records = [record for record in self.records if record["subject"] == subject and record["record_id"] not in quarantined_ids]

        def result(status: str, reasons: list[str], selected: list[dict]) -> dict:
            uncertainty = max(
                [
                    float(record.get("metadata", {}).get("uncertainty", 0))
                    for record in selected
                    if isinstance(record.get("metadata", {}).get("uncertainty", 0), (int, float))
                    and not isinstance(record.get("metadata", {}).get("uncertainty", 0), bool)
                ],
                default=0.0,
            )
            return {"status": status, "reasons": reasons, "records": selected, "uncertainty": uncertainty}

        if not records:
            return result("UNKNOWN", ["no_evidence"], [])
        if not all(verify_record(record) for record in records):
            return result("BLOCKED", ["tampered_evidence"], records)
        fresh_verified = [record for record in records if record["status"] == "VERIFIED" and record["observed_tick"] <= now <= record["observed_tick"] + record["ttl"]]
        if any(record["status"] == "BLOCKED" for record in records):
            return result("BLOCKED", ["blocked_evidence"], records)
        if len({canonical_json(record["value"]) for record in fresh_verified}) > 1:
            return result("BLOCKED", ["contradictory_evidence"], fresh_verified)
        if fresh_verified:
            uncertainty = max(float(record.get("metadata", {}).get("uncertainty", 0) or 0) for record in fresh_verified)
            if uncertainty > 0.5:
                return result("HYPOTHESIS", ["uncertainty_exceeded"], fresh_verified)
            return result("VERIFIED", [], fresh_verified)
        fresh_hypothesis = [record for record in records if record["status"] == "HYPOTHESIS" and record["observed_tick"] <= now <= record["observed_tick"] + record["ttl"]]
        if fresh_hypothesis:
            return result("HYPOTHESIS", ["hypothesis_only"], fresh_hypothesis)
        return result("UNKNOWN", ["stale_future_or_unknown_evidence"], records)

    def export(self) -> list[dict]:
        return copy.deepcopy(self.records)
