import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable


def canonical_json(value) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass
class EvidenceLog:
    clock: Callable[[], str] = utc_now
    events: list[dict] = field(default_factory=list)

    def append(self, event_type: str, run_id: str, data: dict) -> dict:
        sequence = len(self.events)
        previous_hash = self.events[-1]["event_hash"] if self.events else "0" * 64
        event = {
            "event_id": "",
            "run_id": run_id,
            "sequence": sequence,
            "timestamp": self.clock(),
            "type": event_type,
            "data": data,
            "previous_hash": previous_hash,
        }
        identity = canonical_json({
            "run_id": run_id,
            "sequence": sequence,
            "type": event_type,
            "data": data,
            "previous_hash": previous_hash,
        })
        event["event_id"] = sha256_text(identity)[:24]
        event["event_hash"] = sha256_text(canonical_json(event))
        self.events.append(event)
        return event

    def verification_report(self) -> dict:
        previous_hash = "0" * 64
        for index, event in enumerate(self.events):
            if event.get("sequence") != index:
                return {"valid": False, "event_count": len(self.events), "error": f"sequence_mismatch_at_{index}"}
            if event.get("previous_hash") != previous_hash:
                return {"valid": False, "event_count": len(self.events), "error": f"previous_hash_mismatch_at_{index}"}
            supplied_hash = event.get("event_hash")
            unsigned = {key: value for key, value in event.items() if key != "event_hash"}
            if sha256_text(canonical_json(unsigned)) != supplied_hash:
                return {"valid": False, "event_count": len(self.events), "error": f"event_hash_mismatch_at_{index}"}
            previous_hash = supplied_hash
        return {"valid": True, "event_count": len(self.events), "error": None}

    def verify(self) -> bool:
        return self.verification_report()["valid"]
