import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from apex_frontier.cli import main


class CliTests(unittest.TestCase):
    def test_demo_command(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["demo"]), 0)
        result = json.loads(output.getvalue())
        self.assertEqual(result["status"], "VERIFIED")
        self.assertTrue(result["checks"]["all_tasks_verified"])

    def test_schema_and_model_commands(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main(["schemas"])
            main(["model-check", "--depth", "1"])
        self.assertIn("contract_set", output.getvalue())
        self.assertIn("bounded model checking; not a formal proof", output.getvalue())

    def test_single_report_dashboard_command(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "center.html"
            output = io.StringIO()
            with redirect_stdout(output):
                main(["command-center", "--single", "--output", str(destination)])
            self.assertTrue(destination.exists())
            self.assertEqual(json.loads(output.getvalue())["simulated"], True)


if __name__ == "__main__":
    unittest.main()
