import re
from dataclasses import dataclass
from typing import Callable

from . import CONTRACT_VERSION
from .contracts import validate_tool_call, validate_tool_result
from .evidence import EvidenceLog
from .memory import MemoryStore
from .policy import PolicyEngine, ToolCall
from .recovery import RecoveryError, RecoveryManager
from .tools import ToolError, ToolRegistry


class PlanError(ValueError):
    pass


@dataclass(frozen=True)
class PlannedStep:
    tool: str
    arguments: dict


def plan_goal(goal: str) -> list[PlannedStep]:
    if not isinstance(goal, str) or not goal.strip():
        raise PlanError("goal_must_be_non_empty")
    if len(goal) > 4096:
        raise PlanError("goal_too_large")
    parts = [part.strip() for part in goal.split("&&") if part.strip()]
    if not parts:
        raise PlanError("goal_has_no_steps")
    planned = []
    for part in parts:
        if part.startswith("calculate "):
            expression = part[len("calculate "):].strip()
            if not expression:
                raise PlanError("calculate_requires_expression")
            planned.append(PlannedStep("calculate", {"expression": expression}))
        elif part.startswith("hash "):
            text = part[len("hash "):].strip()
            if not text:
                raise PlanError("hash_requires_text")
            planned.append(PlannedStep("hash", {"text": text}))
        elif part.startswith("echo "):
            text = part[len("echo "):].strip()
            if not text:
                raise PlanError("echo_requires_text")
            planned.append(PlannedStep("echo", {"text": text}))
        elif part.startswith("remember "):
            match = re.fullmatch(r"remember\s+([A-Za-z0-9_.-]+)\s*=\s*(.+)", part)
            if not match:
                raise PlanError("remember_requires_key_and_value")
            planned.append(PlannedStep("memory_write", {"key": match.group(1), "value": match.group(2)}))
        elif part.startswith("recall "):
            key = part[len("recall "):].strip()
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", key):
                raise PlanError("recall_requires_valid_key")
            planned.append(PlannedStep("memory_read", {"key": key}))
        else:
            raise PlanError(f"unsupported_step: {part}")
    return planned


class ApexEngine:
    def __init__(
        self,
        memory: MemoryStore | None = None,
        allow_writes: bool = False,
        approver: Callable[[ToolCall], bool] | None = None,
        rollback_on_error: bool = True,
    ):
        self.memory = memory or MemoryStore()
        self.registry = ToolRegistry(self.memory)
        self.policy = PolicyEngine(self.registry.specs, allow_writes=allow_writes)
        self.evidence = EvidenceLog()
        self.recovery = RecoveryManager()
        self.allow_writes = allow_writes
        self.approver = approver
        self.rollback_on_error = rollback_on_error
        self._run_counter = 0

    def run(self, goal: str, max_steps: int = 8) -> dict:
        self._run_counter += 1
        run_id = f"run-{self._run_counter:04d}"
        self.evidence.append("run.started", run_id, {"goal": goal, "contract": CONTRACT_VERSION})
        checkpoint = self.recovery.create(self.memory, f"pre-run:{run_id}") if self.rollback_on_error else None
        steps = []
        status = "completed"
        failure_reason = None
        recovery_result = None
        mutation_observed = False
        try:
            planned = plan_goal(goal)
            if len(planned) > max_steps:
                raise PlanError("max_steps_exceeded")
        except PlanError as error:
            planned = []
            status = "invalid_goal"
            failure_reason = str(error)
        for index, step in enumerate(planned, start=1):
            call = ToolCall(f"{run_id}-call-{index}", run_id, step.tool, step.arguments)
            call_dict = call.to_dict()
            validate_tool_call(call_dict)
            decision = self.policy.evaluate(call)
            record = {
                "sequence": index,
                "call_id": call.call_id,
                "tool": call.tool,
                "arguments": call.arguments,
                "policy": {"allowed": decision.allowed, "requires_approval": decision.requires_approval, "reasons": decision.reasons},
                "status": "pending",
            }
            steps.append(record)
            if not decision.allowed:
                record["status"] = "blocked"
                status = "blocked"
                failure_reason = "policy_denied"
                self.evidence.append("tool.blocked", run_id, {"call": call_dict, "reasons": decision.reasons})
                break
            if decision.requires_approval:
                try:
                    approved = bool(self.approver and self.approver(call))
                except Exception:
                    approved = False
                if not approved:
                    record["status"] = "approval_required"
                    status = "approval_required"
                    failure_reason = "approval_required"
                    self.evidence.append("approval.required", run_id, {"call": call_dict})
                    break
            self.evidence.append("tool.call", run_id, call_dict)
            try:
                result = self.registry.invoke(call.tool, call.arguments)
                if call.tool == "memory_write":
                    mutation_observed = True
            except ToolError as error:
                record["status"] = "error"
                record["error"] = {"code": error.code, "message": error.message}
                status = "failed"
                failure_reason = error.code
                self.evidence.append("tool.error", run_id, {"call": call_dict, "error": record["error"]})
                break
            result_dict = {
                "call_id": call.call_id,
                "run_id": run_id,
                "tool": call.tool,
                "status": "success",
                "result": result,
            }
            validate_tool_result(result_dict)
            record["status"] = "success"
            record["result"] = result
            self.evidence.append("tool.result", run_id, result_dict)
        if checkpoint is not None and mutation_observed and status != "completed":
            try:
                recovery_result = self.recovery.restore(checkpoint.checkpoint_id, self.memory, checkpoint.memory_hash)
                self.evidence.append("recovery.restored", run_id, recovery_result)
                status = "rolled_back"
            except RecoveryError as error:
                status = "recovery_failed"
                failure_reason = str(error)
                self.evidence.append("recovery.failed", run_id, {"error": str(error)})
        self.evidence.append("run.finished", run_id, {"status": status, "step_count": len(steps)})
        return {
            "run_id": run_id,
            "goal": goal,
            "status": status,
            "failure_reason": failure_reason,
            "steps": steps,
            "memory": self.memory.snapshot(),
            "recovery": recovery_result,
            "evidence": self.evidence.verification_report(),
            "contract_version": CONTRACT_VERSION,
        }

    def evidence_events(self) -> list[dict]:
        return list(self.evidence.events)
