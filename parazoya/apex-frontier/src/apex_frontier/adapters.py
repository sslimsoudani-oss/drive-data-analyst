import copy

from . import INTEROP_VERSION
from .common import canonical_json, sha256_text
from .contracts import validate_contract


class InteropError(ValueError):
    pass


def _require(value: dict, keys: set[str]) -> None:
    missing = keys - set(value)
    if missing:
        raise InteropError(f"missing fields: {sorted(missing)}")


def _envelope(contract: str, data: dict) -> dict:
    envelope = {"contract": contract, "adapter": INTEROP_VERSION, "data": copy.deepcopy(data)}
    validate_contract("interop-envelope.v1", envelope)
    return envelope


def validate_envelope(envelope: dict, expected_contract: str) -> None:
    if envelope.get("adapter") != INTEROP_VERSION or envelope.get("contract") != expected_contract:
        raise InteropError("unsupported interoperability version")
    if not isinstance(envelope.get("data"), dict):
        raise InteropError("missing envelope data")


class FrontierAdapter:
    def apex_plan(self, plan: dict) -> dict:
        _require(plan, {"mission_id", "remaining_tasks"})
        return _envelope("apex.plan.v1", plan)

    def nova_observation(self, observation: dict) -> dict:
        _require(observation, {"mission_id", "subject", "value", "observed_tick", "uncertainty"})
        return _envelope("nova.observation.v1", observation)

    def diamond_obligation(self, record: dict) -> dict:
        _require(record, {"record_id", "subject", "status", "record_hash"})
        obligation = {
            "obligation_id": sha256_text(canonical_json({"record_id": record["record_id"], "subject": record["subject"]})),
            "record_id": record["record_id"],
            "subject": record["subject"],
            "required_status": "VERIFIED",
            "record_hash": record["record_hash"],
            "recovery_required": True,
        }
        return _envelope("diamond.evidence_obligation.v1", obligation)

    def aion_shield_decision(self, event: dict) -> dict:
        _require(event, {"sequence", "status", "event_hash"})
        decision = {
            "decision_id": f"event-{event['sequence']:04d}",
            "trust_status": event["status"],
            "evidence_hash": event["event_hash"],
            "policy": "least_authority_and_independent_verification",
        }
        return _envelope("aionshield.trust_decision.v1", decision)

    def genesis_event(self, event: dict) -> dict:
        _require(event, {"sequence", "event_hash"})
        return {
            "specversion": "1.0",
            "type": "parazoya.apex.continuity.event.v1",
            "source": "parazoya/apex-continuity",
            "id": f"event-{event['sequence']:04d}",
            "datacontenttype": "application/json",
            "data": {
                "adapter": INTEROP_VERSION,
                "contract": "apex.continuity.event.v1",
                "event": copy.deepcopy(event),
            },
        }

    def mock_round_trip(self) -> dict:
        from .ledger import EvidenceLedger
        from .timeline import EventTimeline

        ledger = EvidenceLedger()
        record = ledger.append("mock.nova", "sensor.status", "nominal", metadata={"uncertainty": 0.05})
        timeline = EventTimeline()
        event = timeline.append(0, "mock", "alpha", "VERIFIED", 1, "LOCAL", {})
        adapter = FrontierAdapter()
        envelopes = {
            "apex": adapter.apex_plan({"mission_id": "mock", "remaining_tasks": ["sense"]}),
            "nova": adapter.nova_observation({"mission_id": "mock", "subject": "sensor.status", "value": "nominal", "observed_tick": 0, "uncertainty": 0.05}),
            "diamond": adapter.diamond_obligation(record),
            "aion_shield": adapter.aion_shield_decision(event),
            "genesis": adapter.genesis_event(event),
        }
        for key, contract in (("apex", "apex.plan.v1"), ("nova", "nova.observation.v1"), ("diamond", "diamond.evidence_obligation.v1"), ("aion_shield", "aionshield.trust_decision.v1")):
            validate_envelope(envelopes[key], contract)
        if envelopes["genesis"]["data"]["event"] != event:
            raise InteropError("GENESIS mock round trip failed")
        return {"all_expected": True, "contracts": ["apex.plan.v1", "nova.observation.v1", "diamond.evidence_obligation.v1", "aionshield.trust_decision.v1", "apex.continuity.event.v1"], "envelopes": envelopes}
