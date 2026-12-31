import unittest

from apex_aerospace.adapters import InteropAdapter, InteropError, validate_envelope
from apex_aerospace.contracts import validate_interoperability_envelope


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = InteropAdapter()

    def test_mock_round_trip(self):
        result = self.adapter.mock_round_trip()
        self.assertTrue(result["all_expected"])
        self.assertEqual(len(result["contracts"]), 4)

    def test_nova_envelope_schema(self):
        envelope = self.adapter.nova_observation({
            "mission_id": "mission",
            "subject": "sensor.status",
            "value": "nominal",
            "observed_tick": 0,
            "uncertainty": 0.1,
        })
        validate_envelope(envelope, "nova.observation.v1")
        validate_interoperability_envelope(envelope)

    def test_wrong_contract_rejected(self):
        envelope = self.adapter.nova_observation({
            "mission_id": "mission",
            "subject": "sensor.status",
            "value": "nominal",
            "observed_tick": 0,
            "uncertainty": 0.1,
        })
        with self.assertRaises(InteropError):
            validate_envelope(envelope, "diamond.evidence_obligation.v1")

    def test_wrong_adapter_rejected(self):
        envelope = self.adapter.nova_observation({
            "mission_id": "mission",
            "subject": "sensor.status",
            "value": "nominal",
            "observed_tick": 0,
            "uncertainty": 0.1,
        })
        envelope["adapter"] = "parazoya.interop.v0"
        with self.assertRaises(InteropError):
            validate_envelope(envelope, "nova.observation.v1")

    def test_missing_observation_field_rejected(self):
        with self.assertRaises(InteropError):
            self.adapter.nova_observation({"mission_id": "mission"})


if __name__ == "__main__":
    unittest.main()
