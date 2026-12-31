import io
import json
import unittest
from contextlib import redirect_stdout

from apex_aerospace.cli import main


class CliTests(unittest.TestCase):
    def invoke(self, arguments):
        output = io.StringIO()
        with redirect_stdout(output):
            code = main(arguments)
        return code, output.getvalue()

    def test_version(self):
        code, output = self.invoke(["version"])
        self.assertEqual(code, 0)
        self.assertEqual(output.strip(), "2.0.0")

    def test_nominal_scenario(self):
        code, output = self.invoke(["scenario", "nominal_multi_agent_mission"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output)["status"], "VERIFIED")

    def test_full_demo(self):
        code, output = self.invoke(["demo"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output)["all_expected"])

    def test_interoperability(self):
        code, output = self.invoke(["interoperability"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(output)["all_expected"])


if __name__ == "__main__":
    unittest.main()
