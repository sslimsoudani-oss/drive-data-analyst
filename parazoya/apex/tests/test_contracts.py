import unittest

from apex.contracts import (
    ContractError,
    load_schema,
    validate_event,
    validate_memory_record,
    validate_run_manifest,
    validate_tool_call,
    validate_tool_result,
)
from apex.evidence import EvidenceLog


class ContractTests(unittest.TestCase):
    def test_all_schemas_load(self):
        for name in ("event", "tool_call", "tool_result", "memory_record", "run_manifest"):
            self.assertEqual(load_schema(name)["type"], "object")

    def test_tool_call_validation(self):
        call = {"call_id": "run-0001-call-1", "run_id": "run-0001", "tool": "calculate", "arguments": {"expression": "1+1"}}
        validate_tool_call(call)
        with self.assertRaises(ContractError):
            validate_tool_call({"call_id": "bad"})

    def test_tool_result_validation(self):
        result = {"call_id": "run-0001-call-1", "run_id": "run-0001", "tool": "calculate", "status": "success", "result": {"result": 2}}
        validate_tool_result(result)
        with self.assertRaises(ContractError):
            validate_tool_result({"call_id": "run-0001-call-1", "run_id": "run-0001", "tool": "calculate", "status": "unknown"})

    def test_memory_record_validation(self):
        validate_memory_record({"key": "answer", "value": "42"})
        with self.assertRaises(ContractError):
            validate_memory_record({"key": "../bad", "value": "42"})

    def test_run_manifest_validation(self):
        manifest = {
            "package": "parazoya-apex",
            "version": "1.0.0",
            "contract_version": "1.0.0",
            "source_commit": "a" * 40,
            "build_timestamp": "2026-01-01T00:00:00Z",
            "python_version": "3.12.0",
            "platform": "test",
        }
        validate_run_manifest(manifest)
        with self.assertRaises(ContractError):
            validate_run_manifest({"package": "other"})

    def test_event_validation_rejects_extra_property(self):
        event = EvidenceLog(clock=lambda: "2026-01-01T00:00:00Z").append("run.started", "run-0001", {})
        event["unexpected"] = True
        with self.assertRaises(ContractError):
            validate_event(event)


if __name__ == "__main__":
    unittest.main()
