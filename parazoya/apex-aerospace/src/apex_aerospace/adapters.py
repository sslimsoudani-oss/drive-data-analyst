import copy

from . import INTEROP_VERSION
from .evidence import EvidenceLedger, sha256_text, canonical_json
from .provenance import DecisionProvenanceGraph


class InteropError(ValueError):
    pass


def _require(value: dict, keys: set[str]) -> None:
    missing = keys - set(value)
    if missing:
        raise InteropError(f"missing fields: {sorted(missing)}")


def _envelope(contract: str, data: dict) -> dict:
    return {"contract": contract, "adapter": INTEROP_VERSION, "data": copy.deepcopy(data)}


def validate_envelope(envelope: dict, expected_contract: str) -> None:
    if envelope.get("adapter") != INTEROP_VERSION:
        raise InteropError("unsupported adapter version")
    if envelope.get("contract") != expected_contract:
        raise InteropError("unsupported contract version")
    if not isinstance(envelope.get("data"), dict):
        raise InteropError("missing envelope data")


class InteropAdapter:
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

    def aion_shield_decision(self, decision: dict) -> dict:
        _require(decision, {"decision_id", "status", "node_hash"})
        trust_decision = {
            "decision_id": decision["decision_id"],
            "trust_status": decision["status"],
            "evidence_hash": decision["node_hash"],
            "policy": "least_authority_and_evidence_obligation",
        }
        return _envelope("aionshield.trust_decision.v1", trust_decision)

    def genesis_event(self, decision: dict) -> dict:
        _require(decision, {"decision_id", "sequence", "node_hash"})
        return {
            "specversion": "1.0",
            "type": "parazoya.apex.aerospace.decision.v1",
            "source": "parazoya/apex-aerospace",
            "id": decision["decision_id"],
            "datacontenttype": "application/json",
            "data": {
                "adapter": INTEROP_VERSION,
                "contract": "apex.aerospace.decision.v1",
                "decision": copy.deepcopy(decision),
            },
        }

    def mock_round_trip(self) -> dict:
        ledger = EvidenceLedger()
        record = ledger.append("mock.nova", "sensor.status", "nominal", ttl=10, metadata={"uncertainty": 0.05})
        graph = DecisionProvenanceGraph()
        decision = graph.record("mock-decision", "alpha", "observe", "VERIFIED", {"evidence": record["record_hash"]}, {"result": "nominal"})
        adapter = InteropAdapter()
        observation = adapter.nova_observation({
            "mission_id": "PZ-APEX-DEMO-001",
            "subject": "sensor.status",
            "value": "nominal",
            "observed_tick": 0,
            "uncertainty": 0.05,
        })
        obligation = adapter.diamond_obligation(record)
        trust = adapter.aion_shield_decision(decision)
        event = adapter.genesis_event(decision)
        validate_envelope(observation, "nova.observation.v1")
        validate_envelope(obligation, "diamond.evidence_obligation.v1")
        validate_envelope(trust, "aionshield.trust_decision.v1")
        if event["data"]["adapter"] != INTEROP_VERSION or event["data"]["decision"] != decision:
            raise InteropError("GENESIS mock round trip failed")
        return {
            "all_expected": True,
            "contracts": [
                "nova.observation.v1",
                "diamond.evidence_obligation.v1",
                "aionshield.trust_decision.v1",
                "apex.aerospace.decision.v1",
            ],
            "envelopes": {
                "nova": observation,
                "diamond": obligation,
                "aion_shield": trust,
                "genesis": event,
            },
        }
