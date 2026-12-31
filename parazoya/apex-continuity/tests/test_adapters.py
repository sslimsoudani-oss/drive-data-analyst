import unittest

from apex_continuity.adapters import ContinuityAdapter, InteropError, validate_envelope
from apex_continuity.contracts import validate_interoperability_envelope


class AdapterTests(unittest.TestCase):
    def test_mock_round_trip(self):
        result = ContinuityAdapter().mock_round_trip()
        self.assertTrue(result["all_expected"])
        self.assertEqual(len(result["contracts"]), 5)

    def test_schema_and_version_rejection(self):
        adapter = ContinuityAdapter()
        envelope = adapter.nova_observation({"mission_id": "mission", "subject": "sensor.status", "value": "nominal", "observed_tick": 0, "uncertainty": 0.1})
        validate_interoperability_envelope(envelope)
        validate_envelope(envelope, "nova.observation.v1")
        with self.assertRaises(InteropError):
            validate_envelope(envelope, "diamond.evidence_obligation.v1")
        envelope["adapter"] = "parazoya.continuity.interop.v0"
        with self.assertRaises(InteropError):
            validate_envelope(envelope, "nova.observation.v1")


if __name__ == "__main__":
    unittest.main()
