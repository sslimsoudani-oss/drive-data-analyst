from dataclasses import dataclass

from .evidence import canonical_json
from .tools import ToolSpec


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    run_id: str
    tool: str
    arguments: dict

    def to_dict(self) -> dict:
        return {
            "call_id": self.call_id,
            "run_id": self.run_id,
            "tool": self.tool,
            "arguments": self.arguments,
        }


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    requires_approval: bool
    reasons: list[str]


class PolicyEngine:
    def __init__(
        self,
        specs: dict[str, ToolSpec],
        allow_writes: bool = False,
        allowed_tools: set[str] | None = None,
        max_argument_bytes: int = 16384,
    ):
        self.specs = specs
        self.allow_writes = allow_writes
        self.allowed_tools = allowed_tools
        self.max_argument_bytes = max_argument_bytes

    def evaluate(self, call: ToolCall) -> PolicyDecision:
        spec = self.specs.get(call.tool)
        if spec is None:
            return PolicyDecision(False, False, ["unknown_tool"])
        if self.allowed_tools is not None and call.tool not in self.allowed_tools:
            return PolicyDecision(False, False, ["tool_not_allowlisted"])
        try:
            argument_size = len(canonical_json(call.arguments).encode("utf-8"))
        except (TypeError, ValueError):
            return PolicyDecision(False, False, ["arguments_not_json"])
        if argument_size > self.max_argument_bytes:
            return PolicyDecision(False, False, ["arguments_too_large"])
        if not spec.read_only:
            if not self.allow_writes:
                return PolicyDecision(False, False, ["write_tools_disabled"])
            return PolicyDecision(True, True, ["write_requires_approval"])
        return PolicyDecision(True, False, [])
