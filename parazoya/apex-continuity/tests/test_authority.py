import unittest

from apex_continuity.authority import AuthorityService
from apex_continuity.contracts import validate_authority_envelope


class AuthorityTests(unittest.TestCase):
    def setUp(self):
        self.service = AuthorityService(b"test-continuity-authority-key")
        self.envelope = self.service.issue("mission", "alpha", "observe", 0, 10, 5, 2)

    def test_valid_and_schema(self):
        validate_authority_envelope(self.envelope)
        self.assertTrue(self.service.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)["allowed"])

    def test_tamper_mismatch_expiry_and_resources(self):
        self.envelope["max_power"] = 100
        tampered = self.service.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        fresh = self.service.issue("mission", "alpha", "observe", 0, 10, 5, 2)
        expired = self.service.verify(fresh, "mission", "alpha", "observe", 11, 5, 2)
        excess = self.service.verify(fresh, "mission", "alpha", "observe", 0, 6, 2)
        self.assertIn("invalid_envelope_signature", tampered["reasons"])
        self.assertIn("authority_expired", expired["reasons"])
        self.assertIn("resource_envelope_exceeded", excess["reasons"])

    def test_rotation_and_revocation(self):
        self.service.rotate()
        rotated = self.service.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.service.revoke("alpha")
        revoked = self.service.verify(self.envelope, "mission", "alpha", "observe", 0, 5, 2)
        self.assertIn("obsolete_or_future_authority_epoch", rotated["reasons"])
        self.assertIn("agent_revoked", revoked["reasons"])


if __name__ == "__main__":
    unittest.main()
