import copy

from .authority import AuthorityService
from .evidence import EvidenceLedger, canonical_json, sha256_text


class RecoveryManager:
    def __init__(self, ledger: EvidenceLedger, authority: AuthorityService):
        self.ledger = ledger
        self.authority = authority
        self.checkpoints = {}
        self.graph = {"nodes": [], "edges": []}
        self._counter = 0

    def _checkpoint_hash(self, checkpoint: dict) -> str:
        unsigned = {key: value for key, value in checkpoint.items() if key != "checkpoint_hash"}
        return sha256_text(canonical_json(unsigned))

    def create(self, mission_id: str, state: dict, tick: int) -> dict:
        self._counter += 1
        checkpoint = {
            "checkpoint_id": f"cp-{self._counter:04d}",
            "mission_id": mission_id,
            "state": copy.deepcopy(state),
            "state_hash": sha256_text(canonical_json(state)),
            "evidence_head": self.ledger.head(),
            "authority_epoch": self.authority.epoch,
            "created_tick": tick,
        }
        checkpoint["checkpoint_hash"] = self._checkpoint_hash(checkpoint)
        self.checkpoints[checkpoint["checkpoint_id"]] = checkpoint
        self.graph["nodes"].append({
            "checkpoint_id": checkpoint["checkpoint_id"],
            "status": "VERIFIED",
            "authority_epoch": checkpoint["authority_epoch"],
        })
        return checkpoint

    def verify_checkpoint(self, checkpoint: dict) -> bool:
        state_hash = sha256_text(canonical_json(checkpoint.get("state")))
        if state_hash != checkpoint.get("state_hash"):
            return False
        return checkpoint.get("checkpoint_hash") == self._checkpoint_hash(checkpoint)

    def _set_node_status(self, checkpoint_id: str, status: str) -> None:
        for node in self.graph["nodes"]:
            if node["checkpoint_id"] == checkpoint_id:
                node["status"] = status

    def mark_pending(self, checkpoint_id: str) -> None:
        if checkpoint_id not in self.checkpoints:
            return
        self._set_node_status(checkpoint_id, "RECOVERY_PENDING")
        self.graph["edges"].append({
            "from": checkpoint_id,
            "to": checkpoint_id,
            "kind": "containment",
            "status": "RECOVERY_PENDING",
        })

    def restore(self, checkpoint_id: str) -> dict:
        checkpoint = self.checkpoints.get(checkpoint_id)
        if checkpoint is None:
            return {"status": "BLOCKED", "reasons": ["checkpoint_not_found"]}
        self._set_node_status(checkpoint_id, "RECOVERY_PENDING")
        self.graph["edges"].append({
            "from": checkpoint_id,
            "to": checkpoint_id,
            "kind": "recovery_attempt",
            "status": "RECOVERY_PENDING",
        })
        if not self.verify_checkpoint(checkpoint):
            self._set_node_status(checkpoint_id, "BLOCKED")
            self.graph["edges"].append({
                "from": checkpoint_id,
                "to": checkpoint_id,
                "kind": "recovery_rejected",
                "status": "BLOCKED",
            })
            return {"status": "BLOCKED", "reasons": ["checkpoint_integrity_failure"]}
        if checkpoint["authority_epoch"] != self.authority.epoch:
            self._set_node_status(checkpoint_id, "BLOCKED")
            return {"status": "BLOCKED", "reasons": ["authority_epoch_mismatch"]}
        if not self.ledger.contains_hash(checkpoint["evidence_head"]) or not self.ledger.verify_chain()["valid"]:
            self._set_node_status(checkpoint_id, "BLOCKED")
            return {"status": "BLOCKED", "reasons": ["evidence_chain_invalid"]}
        self._set_node_status(checkpoint_id, "RECOVERY_VERIFIED")
        self.graph["edges"].append({
            "from": checkpoint_id,
            "to": checkpoint_id,
            "kind": "recovery_verified",
            "status": "RECOVERY_VERIFIED",
        })
        return {
            "status": "RECOVERY_VERIFIED",
            "state": copy.deepcopy(checkpoint["state"]),
            "checkpoint_id": checkpoint_id,
            "state_hash": checkpoint["state_hash"],
            "authority_epoch": checkpoint["authority_epoch"],
        }

    def export(self) -> dict:
        return copy.deepcopy(self.graph)
