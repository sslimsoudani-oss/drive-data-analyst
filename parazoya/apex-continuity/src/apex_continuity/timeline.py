import copy

from .common import canonical_json, sha256_text


class EventTimeline:
    def __init__(self):
        self.events = []
        self.authority_trace = []

    def append(self, tick: int, event_type: str, actor: str, status: str, authority_epoch: int, authority_level: str, data: dict | None = None) -> dict:
        event = {
            "sequence": len(self.events),
            "tick": tick,
            "type": event_type,
            "actor": actor,
            "status": status,
            "authority_epoch": authority_epoch,
            "authority_level": authority_level,
            "data": copy.deepcopy(data or {}),
            "previous_hash": self.events[-1]["event_hash"] if self.events else "0" * 64,
        }
        event["event_hash"] = sha256_text(canonical_json(event))
        self.events.append(event)
        self.authority_trace.append({
            "sequence": event["sequence"],
            "tick": tick,
            "authority_epoch": authority_epoch,
            "authority_level": authority_level,
            "status": status,
        })
        return event

    def verify(self) -> dict:
        previous_hash = "0" * 64
        for index, event in enumerate(self.events):
            if event.get("sequence") != index or event.get("previous_hash") != previous_hash:
                return {"valid": False, "error": f"timeline_link_mismatch_at_{index}"}
            unsigned = {key: value for key, value in event.items() if key != "event_hash"}
            if sha256_text(canonical_json(unsigned)) != event.get("event_hash"):
                return {"valid": False, "error": f"timeline_hash_mismatch_at_{index}"}
            previous_hash = event["event_hash"]
        return {"valid": True, "error": None, "event_count": len(self.events)}

    def export(self) -> dict:
        return {
            "events": copy.deepcopy(self.events),
            "authority_trace": copy.deepcopy(self.authority_trace),
            "verification": self.verify(),
        }
