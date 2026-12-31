import io
import json
import unittest
from contextlib import redirect_stdout

from apex.cli import main


class CliTests(unittest.TestCase):
    def invoke(self, arguments):
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(arguments)
        return code, output.getvalue()

    def test_version(self):
        code, output = self.invoke(["version"])
        self.assertEqual(code, 0)
        self.assertEqual(output.strip(), "1.0.0")

    def test_run_success(self):
        code, output = self.invoke(["run", "calculate 1 + 2"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["status"], "completed")

    def test_run_blocked(self):
        code, output = self.invoke(["run", "remember answer=42"])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)["status"], "blocked")

    def test_demo(self):
        code, output = self.invoke(["demo"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output)["all_expected"])


if __name__ == "__main__":
    unittest.main()
