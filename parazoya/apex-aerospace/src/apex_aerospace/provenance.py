import copy

from .evidence import canonical_json, sha256_text


class DecisionProvenanceGraph:
    def __init__(self):
        self.nodes = []

    def record(self, decision_id: str, agent: str, action: str, status: str, inputs: dict, output: dict) -> dict:
        previous_hash = self.nodes[-1]["node_hash"] if self.nodes else "0" * 64
        node = {
            "decision_id": decision_id,
            "sequence": len(self.nodes),
            "agent": agent,
            "action": action,
            "status": status,
            "inputs": inputs,
            "output": output,
            "previous_hash": previous_hash,
        }
        node["node_hash"] = sha256_text(canonical_json(node))
        self.nodes.append(node)
        return node

    def verify(self) -> dict:
        previous_hash = "0" * 64
        for index, node in enumerate(self.nodes):
            if node.get("sequence") != index or node.get("previous_hash") != previous_hash:
                return {"valid": False, "error": f"provenance_link_mismatch_at_{index}"}
            unsigned = {key: value for key, value in node.items() if key != "node_hash"}
            if sha256_text(canonical_json(unsigned)) != node.get("node_hash"):
                return {"valid": False, "error": f"provenance_hash_mismatch_at_{index}"}
            previous_hash = node["node_hash"]
        return {"valid": True, "error": None, "decision_count": len(self.nodes)}

    def export(self) -> dict:
        return {"nodes": copy.deepcopy(self.nodes), "verification": self.verify()}
