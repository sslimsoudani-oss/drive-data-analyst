import unittest

from apex_aerospace.contracts import validate_decision
from apex_aerospace.provenance import DecisionProvenanceGraph


class ProvenanceTests(unittest.TestCase):
    def test_decision_chain_and_schema(self):
        graph = DecisionProvenanceGraph()
        node = graph.record("decision", "alpha", "observe", "VERIFIED", {"evidence": "hash"}, {"result": "ok"})
        validate_decision(node)
        self.assertTrue(graph.verify()["valid"])

    def test_tamper_detected(self):
        graph = DecisionProvenanceGraph()
        node = graph.record("decision", "alpha", "observe", "VERIFIED", {}, {})
        node["output"]["result"] = "tampered"
        self.assertFalse(graph.verify()["valid"])

    def test_broken_link_detected(self):
        graph = DecisionProvenanceGraph()
        graph.record("one", "alpha", "observe", "VERIFIED", {}, {})
        graph.record("two", "beta", "analyze", "VERIFIED", {}, {})
        graph.nodes[1]["previous_hash"] = "0" * 64
        self.assertFalse(graph.verify()["valid"])


if __name__ == "__main__":
    unittest.main()
