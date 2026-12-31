import hashlib
import hmac

from .evidence import canonical_json


class AuthorityService:
    def __init__(self, key: bytes, epoch: int = 1):
        if not isinstance(key, bytes) or len(key) < 16:
            raise ValueError("authority key must contain at least 16 bytes")
        self.key = key
        self.epoch = epoch
        self.revoked_agents = set()

    def _signature(self, payload: dict) -> str:
        return hmac.new(self.key, canonical_json(payload).encode("utf-8"), hashlib.sha256).hexdigest()

    def issue(
        self,
        mission_id: str,
        agent_id: str,
        action: str,
        issued_tick: int,
        expires_tick: int,
        max_power: float,
        max_data: float,
    ) -> dict:
        payload = {
            "mission_id": mission_id,
            "agent_id": agent_id,
            "action": action,
            "epoch": self.epoch,
            "issued_tick": issued_tick,
            "expires_tick": expires_tick,
            "max_power": max_power,
            "max_data": max_data,
        }
        envelope = dict(payload)
        envelope["envelope_hash"] = self._signature(payload)
        return envelope

    def verify(
        self,
        envelope: dict,
        mission_id: str,
        agent_id: str,
        action: str,
        tick: int,
        power_cost: float = 0,
        data_cost: float = 0,
    ) -> dict:
        reasons = []
        payload = {key: value for key, value in envelope.items() if key != "envelope_hash"}
        if not hmac.compare_digest(self._signature(payload), envelope.get("envelope_hash", "")):
            reasons.append("invalid_envelope_signature")
        if envelope.get("mission_id") != mission_id:
            reasons.append("mission_mismatch")
        if envelope.get("agent_id") != agent_id:
            reasons.append("agent_mismatch")
        if envelope.get("action") != action:
            reasons.append("action_mismatch")
        if envelope.get("epoch") != self.epoch:
            reasons.append("authority_epoch_stale")
        if agent_id in self.revoked_agents:
            reasons.append("agent_revoked")
        if tick < envelope.get("issued_tick", 0) or tick > envelope.get("expires_tick", -1):
            reasons.append("authority_expired")
        if power_cost > envelope.get("max_power", 0) or data_cost > envelope.get("max_data", 0):
            reasons.append("resource_envelope_exceeded")
        return {"allowed": not reasons, "reasons": reasons}

    def rotate(self) -> int:
        self.epoch += 1
        return self.epoch

    def revoke(self, agent_id: str) -> None:
        self.revoked_agents.add(agent_id)
