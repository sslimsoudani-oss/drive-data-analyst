import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout

from drive_data_analyst.cli import main

from .helpers import FIXTURES


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temporary.cleanup()

    def run_cli(self, *arguments):
        output = io.StringIO()
        with redirect_stdout(output):
            status = main(["--state-dir", self.temporary.name, *arguments])
        return status, output.getvalue()

    def create_and_load(self):
        status, output = self.run_cli("create")
        self.assertEqual(status, 0)
        session_id = output.strip()
        status, _ = self.run_cli("load", "--session-id", session_id, "--source", str(FIXTURES / "sales.csv"))
        self.assertEqual(status, 0)
        return session_id

    def test_create_load_and_ask(self):
        session_id = self.create_and_load()
        status, output = self.run_cli("ask", "--session-id", session_id, "how many rows are there?")
        self.assertEqual(status, 0)
        result = json.loads(output)
        self.assertTrue(result["ok"])
        self.assertIn("5 rows", result["answer"])

    def test_show_recovers_persistent_metadata(self):
        session_id = self.create_and_load()
        self.run_cli("ask", "--session-id", session_id, "describe columns")
        status, output = self.run_cli("show", "--session-id", session_id)
        self.assertEqual(status, 0)
        metadata = json.loads(output)
        self.assertEqual(metadata["session_id"], session_id)
        self.assertIsNotNone(metadata["active_dataset"]["sha256"])
        self.assertGreaterEqual(metadata["message_count"], 3)

    def test_invalid_question_returns_nonzero_and_no_answer(self):
        session_id = self.create_and_load()
        status, output = self.run_cli("ask", "--session-id", session_id, "predict revenue")
        self.assertEqual(status, 2)
        result = json.loads(output)
        self.assertFalse(result["ok"])
        self.assertNotIn("answer", result)

    def test_non_csv_source_is_rejected(self):
        status, output = self.run_cli("create")
        session_id = output.strip()
        status, output = self.run_cli(
            "load", "--session-id", session_id, "--source", str(FIXTURES / "not_csv.txt")
        )
        self.assertEqual(status, 2)
        self.assertFalse(json.loads(output)["ok"])


if __name__ == "__main__":
    unittest.main()
