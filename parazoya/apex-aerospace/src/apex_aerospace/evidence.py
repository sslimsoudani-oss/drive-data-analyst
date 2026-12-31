import copy
import hashlib
import hmac
import json


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class EvidenceLedger:
    def __init__(self):
        self.tick = 0
        self.records = []

    def advance(self, ticks: int = 1) -> int:
        if ticks < 0:
            raise ValueError("ticks must be non-negative")
        self.tick += ticks
        return self.tick

    def append(self, source: str, subject: str, value, status: str = "VERIFIED", ttl: int = 10, metadata: dict | None = None) -> dict:
        if ttl < 0:
            raise ValueError("ttl must be non-negative")
        identity = {
            "sequence": len(self.records),
            "source": source,
            "subject": subject,
            "value": value,
            "observed_tick": self.tick,
        }
        record_id = sha256_text(canonical_json(identity))[:24]
        core = {
            "record_id": record_id,
            "source": source,
            "subject": subject,
            "value": value,
            "observed_tick": self.tick,
            "ttl": ttl,
            "status": status,
            "metadata": metadata or {},
        }
        payload_hash = sha256_text(canonical_json(core))
        previous_hash = self.records[-1]["record_hash"] if self.records else "0" * 64
        record = dict(core)
        record["payload_hash"] = payload_hash
        record["previous_hash"] = previous_hash
        record["record_hash"] = sha256_text(canonical_json(record))
        self.records.append(record)
        return record

    def verify_record(self, record: dict) -> bool:
        core_keys = ["record_id", "source", "subject", "value", "observed_tick", "ttl", "status", "metadata"]
        core = {key: record.get(key) for key in core_keys}
        if sha256_text(canonical_json(core)) != record.get("payload_hash"):
            return False
        unsigned = {key: value for key, value in record.items() if key != "record_hash"}
        return hmac.compare_digest(sha256_text(canonical_json(unsigned)), record.get("record_hash", ""))

    def verify_chain(self) -> dict:
        previous_hash = "0" * 64
        for index, record in enumerate(self.records):
            if not self.verify_record(record):
                return {"valid": False, "error": f"record_hash_mismatch_at_{index}"}
            if record.get("previous_hash") != previous_hash:
                return {"valid": False, "error": f"previous_hash_mismatch_at_{index}"}
            previous_hash = record["record_hash"]
        return {"valid": True, "error": None, "record_count": len(self.records)}

    def head(self) -> str:
        return self.records[-1]["record_hash"] if self.records else "0" * 64

    def contains_hash(self, record_hash: str) -> bool:
        if record_hash == "0" * 64:
            return True
        return any(record.get("record_hash") == record_hash for record in self.records)

    def latest(self, subject: str) -> dict | None:
        for record in reversed(self.records):
            if record["subject"] == subject:
                return record
        return None

    def assessment(self, subject: str, now: int | None = None) -> dict:
        now = self.tick if now is None else now
        records = [record for record in self.records if record["subject"] == subject]

        def result(status: str, reasons: list[str], selected: list[dict]) -> dict:
            uncertainties = [
                float(record.get("metadata", {}).get("uncertainty", 0))
                for record in selected
                if isinstance(record.get("metadata", {}).get("uncertainty", 0), (int, float))
                and not isinstance(record.get("metadata", {}).get("uncertainty", 0), bool)
            ]
            return {
                "status": status,
                "reasons": reasons,
                "records": selected,
                "uncertainty": max(uncertainties, default=0.0),
            }

        if not records:
            return result("UNKNOWN", ["no_evidence"], [])
        for record in records:
            if not self.verify_record(record):
                return result("BLOCKED", ["tampered_evidence"], records)
        fresh_verified = [
            record for record in records
            if record["status"] == "VERIFIED" and record["observed_tick"] + record["ttl"] >= now
        ]
        if any(record["status"] == "BLOCKED" for record in records):
            return result("BLOCKED", ["blocked_evidence"], records)
        distinct_values = {canonical_json(record["value"]) for record in fresh_verified}
        if len(distinct_values) > 1:
            return result("BLOCKED", ["contradictory_evidence"], fresh_verified)
        if fresh_verified:
            uncertainty = max(
                [
                    float(record.get("metadata", {}).get("uncertainty", 0))
                    for record in fresh_verified
                    if isinstance(record.get("metadata", {}).get("uncertainty", 0), (int, float))
                    and not isinstance(record.get("metadata", {}).get("uncertainty", 0), bool)
                ],
                default=0.0,
            )
            if uncertainty > 0.5:
                return result("HYPOTHESIS", ["uncertainty_exceeded"], fresh_verified)
            return result("VERIFIED", [], fresh_verified)
        fresh_hypothesis = [
            record for record in records
            if record["status"] == "HYPOTHESIS" and record["observed_tick"] + record["ttl"] >= now
        ]
        if fresh_hypothesis:
            return result("HYPOTHESIS", ["hypothesis_only"], fresh_hypothesis)
        return result("UNKNOWN", ["stale_or_unknown_evidence"], records)

    def export(self) -> list[dict]:
        return copy.deepcopy(self.records)
