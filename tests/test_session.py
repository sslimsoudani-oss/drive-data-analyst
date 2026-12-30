import tempfile
import unittest
from pathlib import Path

from drive_data_analyst.engine import AnalystEngine
from drive_data_analyst.errors import SessionNotFoundError, StaleResultError
from drive_data_analyst.session import AnalyticalSession, SessionStore

from .helpers import FIXTURES, fixture_bytes


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.store = SessionStore(self.temporary.name)
        self.session = AnalyticalSession.create(self.store, "session-1")
        self.engine = AnalystEngine(self.session)
        self.engine.load_source(str(FIXTURES / "sales.csv"))

    def tearDown(self):
        self.temporary.cleanup()

    def test_session_recovers_after_restart(self):
        recovered = AnalyticalSession.load(SessionStore(self.temporary.name), "session-1")
        result = AnalystEngine(recovered).ask("how many rows are there?")
        self.assertTrue(result["ok"])
        self.assertIn("5 rows", result["answer"])

    def test_dataset_is_content_addressed(self):
        active = self.session.active_dataset
        path = self.store.dataset_path(active["sha256"])
        self.assertTrue(path.is_file())
        self.assertEqual(path.read_bytes(), fixture_bytes("sales.csv"))

    def test_changed_dataset_marks_previous_results_stale(self):
        self.engine.ask("how many rows are there?")
        self.engine.load_source(str(FIXTURES / "sales_changed.csv"))
        self.assertEqual(len(self.session.stale_results()), 1)
        self.assertIsNone(self.session.data["last_intent"])

    def test_unchanged_dataset_does_not_mark_results_stale(self):
        self.engine.ask("how many rows are there?")
        self.engine.load_source(str(FIXTURES / "sales.csv"))
        self.assertEqual(len(self.session.stale_results()), 0)

    def test_refresh_detects_changed_dataset(self):
        source = Path(self.temporary.name) / "changing.csv"
        source.write_bytes(fixture_bytes("sales.csv"))
        engine = AnalystEngine(self.session)
        engine.load_source(str(source))
        engine.ask("how many rows are there?")
        source.write_bytes(fixture_bytes("sales_changed.csv"))
        result = engine.refresh()
        self.assertTrue(result["changed"])
        self.assertNotEqual(result["previous_sha256"], result["dataset"]["sha256"])
        self.assertEqual(result["stale_result_count"], 1)

    def test_refresh_with_same_hash_is_not_a_change(self):
        result = self.engine.refresh()
        self.assertFalse(result["changed"])
        self.assertEqual(result["previous_sha256"], result["dataset"]["sha256"])

    def test_messages_persist(self):
        self.engine.ask("describe columns")
        recovered = AnalyticalSession.load(SessionStore(self.temporary.name), "session-1")
        self.assertGreaterEqual(recovered.public_metadata()["message_count"], 3)

    def test_invalid_session_id_is_rejected(self):
        with self.assertRaises(ValueError):
            self.store.session_path("../outside")

    def test_missing_session_is_rejected(self):
        with self.assertRaises(SessionNotFoundError):
            AnalyticalSession.load(self.store, "missing")

    def test_tampered_dataset_content_is_detected(self):
        active = self.session.active_dataset
        self.store.dataset_path(active["sha256"]).write_bytes(fixture_bytes("sales_changed.csv"))
        with self.assertRaises(StaleResultError):
            self.session.dataset()

    def test_result_records_dataset_hash(self):
        result = self.engine.ask("how many rows are there?")
        self.assertEqual(result["evidence"]["dataset_sha256"], self.session.active_dataset["sha256"])
        self.assertFalse(result["stale"])


if __name__ == "__main__":
    unittest.main()
