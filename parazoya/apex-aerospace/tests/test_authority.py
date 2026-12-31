import unittest

from apex_aerospace.authority import AuthorityService
from apex_aerospace.contracts import validate_authority_envelope


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.authority = AuthorityService(b"test-authority-key-1234")
        self.envelope = self.authority.issue("mission", "alpha", "observe", 0, 10, 5, 2)

    def test_valid_envelope(self):
        result = self.authority.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.assertTrue(result["allowed"])
        validate_authority_envelope(self.envelope)

    def test_agent_and_action_mismatch(self):
        result = self.authority.verify(self.envelope, "mission", "beta", "transmit", 0, 5, 2)
        self.assertFalse(result["allowed"])
        self.assertIn("agent_mismatch", result["reasons"])
        self.assertIn("action_mismatch", result["reasons"])

    def test_tampered_envelope_rejected(self):
        self.envelope["max_power"] = 1000
        result = self.authority.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.assertFalse(result["allowed"])
        self.assertIn("invalid_envelope_signature", result["reasons"])

    def test_expiry_and_resource_limits(self):
        expired = self.authority.verify(self.envelope, "mission", "alpha", "observe", 11, 5, 2)
        excessive = self.authority.verify(self.envelope, "mission", "alpha", "observe", 0, 6, 2)
        self.assertIn("authority_expired", expired["reasons"])
        self.assertIn("resource_envelope_exceeded", excessive["reasons"])

    def test_epoch_rotation_invalidates_old_authority(self):
        self.authority.rotate()
        result = self.authority.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.assertIn("authority_epoch_stale", result["reasons"])

    def test_revocation(self):
        self.authority.revoke("alpha")
        result = self.authority.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.assertIn("agent_revoked", result["reasons"])


if __name__ == "__main__":
    unittest.main()
