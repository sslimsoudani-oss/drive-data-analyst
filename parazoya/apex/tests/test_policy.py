import unittest

from apex.memory import MemoryStore
from apex.policy import PolicyEngine, ToolCall
from apex.tools import ToolRegistry


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.registry = ToolRegistry(MemoryStore())
        self.specs = self.registry.specs

    def call(self, tool="calculate", arguments=None):
        return ToolCall("run-0001-call-1", "run-0001", tool, arguments or {"expression": "1+1"})

    def test_read_tool_allowed_by_default(self):
        decision = PolicyEngine(self.specs).evaluate(self.call())
        self.assertTrue(decision.allowed)
        self.assertFalse(decision.requires_approval)

    def test_write_disabled_by_default(self):
        decision = PolicyEngine(self.specs).evaluate(self.call("memory_write", {"key": "a", "value": "b"}))
        self.assertFalse(decision.allowed)
        self.assertIn("write_tools_disabled", decision.reasons)

    def test_write_requires_approval_when_enabled(self):
        decision = PolicyEngine(self.specs, allow_writes=True).evaluate(self.call("memory_write", {"key": "a", "value": "b"}))
        self.assertTrue(decision.allowed)
        self.assertTrue(decision.requires_approval)

    def test_unknown_tool_denied(self):
        decision = PolicyEngine(self.specs).evaluate(self.call("shell", {}))
        self.assertFalse(decision.allowed)
        self.assertIn("unknown_tool", decision.reasons)

    def test_oversized_arguments_denied(self):
        decision = PolicyEngine(self.specs, max_argument_bytes=10).evaluate(self.call())
        self.assertFalse(decision.allowed)
        self.assertIn("arguments_too_large", decision.reasons)

    def test_allowlist_enforced(self):
        decision = PolicyEngine(self.specs, allowed_tools={"echo"}).evaluate(self.call())
        self.assertFalse(decision.allowed)
        self.assertIn("tool_not_allowlisted", decision.reasons)


if __name__ == "__main__":
    unittest.main()
