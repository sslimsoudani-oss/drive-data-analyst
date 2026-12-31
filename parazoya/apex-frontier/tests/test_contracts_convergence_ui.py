import json
import tempfile
import unittest
from pathlib import Path

from apex_frontier.adapters import FrontierAdapter, InteropError
from apex_frontier.contracts import ContractError, contract_manifest, load_schema, validate_contract
from apex_frontier.convergence import CONVERGENCE_STEPS, run_convergence_chain, run_convergence_suite
from apex_frontier.runtime import mission_definition
from apex_frontier.ui import build_command_center, evidence_dossier, render_command_center, write_command_center


class ContractTests(unittest.TestCase):
    def test_schema_manifest_and_loading(self):
        manifest = contract_manifest()
        self.assertEqual(len(manifest["schemas"]), 7)
        for item in manifest["schemas"]:
            with self.subTest(schema=item["name"]):
                self.assertEqual(len(item["sha256"]), 64)
                self.assertEqual(load_schema(item["name"])["type"], "object")

    def test_mission_schema_rejects_missing_required_fields(self):
        validate_contract("mission-definition.v1", mission_definition())
        broken = mission_definition()
        del broken["tasks"]
        with self.assertRaises(ContractError):
            validate_contract("mission-definition.v1", broken)

    def test_interop_round_trip_and_version_rejection(self):
        adapter = FrontierAdapter()
        result = adapter.mock_round_trip()
        self.assertTrue(result["all_expected"])
        envelope = adapter.apex_plan({"mission_id": "m", "remaining_tasks": []})
        validate_contract("interop-envelope.v1", envelope)
        envelope["adapter"] = "unsupported"
        with self.assertRaises(ContractError):
            validate_contract("interop-envelope.v1", envelope)
        with self.assertRaises(InteropError):
            from apex_frontier.adapters import validate_envelope
            validate_envelope(envelope, "apex.plan.v1")


class ConvergenceTests(unittest.TestCase):
    def test_nominal_chain_and_all_injected_failures(self):
        result = run_convergence_suite()
        self.assertTrue(result["all_expected"])
        self.assertEqual(result["nominal"]["status"], "VERIFIED")
        self.assertEqual(len(result["failure_variants"]), len(CONVERGENCE_STEPS))
        for report in result["failure_variants"]:
            with self.subTest(scenario=report["scenario"]):
                self.assertEqual(report["status"], "BLOCKED")
                self.assertTrue(report["checks"]["expected_status_met"])

    def test_unknown_failure_point_is_rejected(self):
        with self.assertRaises(ValueError):
            run_convergence_chain("not-a-step")


class CommandCenterTests(unittest.TestCase):
    def test_dashboard_contains_actual_report_data_and_no_external_assets(self):
        data = build_command_center(include_suite=False)
        html = render_command_center(data)
        self.assertIn("normal_execution", html)
        self.assertIn("Hash-chained evidence provenance", html)
        self.assertIn("Exportable enterprise evidence dossier", html)
        self.assertNotIn("https://", html)
        self.assertNotIn("http://", html)

    def test_dossier_hash_and_file_generation(self):
        data = build_command_center(include_suite=False)
        dossier = evidence_dossier(data["selected"])
        self.assertEqual(len(dossier["report_sha256"]), 64)
        self.assertEqual(dossier["report"], data["selected"])
        self.assertTrue(dossier["simulated"])
        with tempfile.TemporaryDirectory() as directory:
            path = write_command_center(Path(directory) / "center.html", include_suite=False)
            self.assertTrue(path.exists())
            self.assertIn("PARAZOYA APEX Frontier", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
