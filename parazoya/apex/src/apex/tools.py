import ast
import math
from dataclasses import dataclass
from typing import Callable

from .evidence import canonical_json, sha256_text
from .memory import MemoryStore


class ToolError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _require_keys(arguments: dict, keys: set[str]) -> None:
    missing = keys - set(arguments)
    if missing:
        raise ToolError("invalid_arguments", f"missing arguments: {sorted(missing)}")


def echo(text: str) -> dict:
    if not isinstance(text, str):
        raise ToolError("invalid_arguments", "text must be a string")
    return {"text": text}


def hash_text(text: str) -> dict:
    if not isinstance(text, str):
        raise ToolError("invalid_arguments", "text must be a string")
    return {"algorithm": "sha256", "digest": sha256_text(text)}


def _evaluate_node(node, depth: int):
    if depth > 16:
        raise ToolError("expression_too_complex", "expression depth exceeds 16")
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body, depth + 1)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ToolError("invalid_expression", "only numeric constants are allowed")
        if abs(node.value) > 1000000:
            raise ToolError("invalid_expression", "numeric constant exceeds limit")
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate_node(node.operand, depth + 1)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left = _evaluate_node(node.left, depth + 1)
        right = _evaluate_node(node.right, depth + 1)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ToolError("division_by_zero", "division by zero")
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            if right == 0:
                raise ToolError("division_by_zero", "division by zero")
            return left // right
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise ToolError("division_by_zero", "division by zero")
            return left % right
        if isinstance(node.op, ast.Pow):
            if abs(left) > 1000 or abs(right) > 16:
                raise ToolError("expression_too_complex", "exponent exceeds limit")
            return left ** right
    raise ToolError("invalid_expression", "unsupported expression element")


def calculate(expression: str) -> dict:
    if not isinstance(expression, str) or not expression.strip():
        raise ToolError("invalid_arguments", "expression must be a non-empty string")
    if len(expression) > 512:
        raise ToolError("invalid_arguments", "expression exceeds 512 characters")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as error:
        raise ToolError("invalid_expression", "invalid arithmetic expression") from error
    nodes = list(ast.walk(tree))
    if len(nodes) > 128:
        raise ToolError("expression_too_complex", "expression contains too many nodes")
    result = _evaluate_node(tree, 0)
    if isinstance(result, bool) or not isinstance(result, (int, float)):
        raise ToolError("invalid_expression", "result is not real numeric")
    if isinstance(result, float) and not math.isfinite(result):
        raise ToolError("invalid_expression", "result is not finite")
    if abs(result) > 1e100:
        raise ToolError("invalid_expression", "result exceeds limit")
    return {"expression": expression, "result": result}


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    read_only: bool
    handler: Callable


class ToolRegistry:
    def __init__(self, memory: MemoryStore):
        self.memory = memory
        self._specs = {
            "echo": ToolSpec("echo", "Return supplied text", True, lambda args: echo(args.get("text"))),
            "hash": ToolSpec("hash", "Compute SHA-256 for text", True, lambda args: hash_text(args.get("text"))),
            "calculate": ToolSpec("calculate", "Evaluate bounded arithmetic", True, lambda args: calculate(args.get("expression"))),
            "memory_read": ToolSpec("memory_read", "Read a memory key", True, lambda args: self._memory_read(args)),
            "memory_write": ToolSpec("memory_write", "Write a memory key", False, lambda args: self._memory_write(args)),
        }

    @property
    def specs(self) -> dict[str, ToolSpec]:
        return dict(self._specs)

    def _memory_read(self, arguments: dict) -> dict:
        _require_keys(arguments, {"key"})
        key = arguments["key"]
        return {"key": key, "value": self.memory.get(key)}

    def _memory_write(self, arguments: dict) -> dict:
        _require_keys(arguments, {"key", "value"})
        key = arguments["key"]
        self.memory.set(key, arguments["value"])
        return {"key": key, "written": True}

    def invoke(self, name: str, arguments: dict) -> dict:
        spec = self._specs.get(name)
        if spec is None:
            raise ToolError("unknown_tool", f"unknown tool: {name}")
        if not isinstance(arguments, dict):
            raise ToolError("invalid_arguments", "arguments must be an object")
        if len(canonical_json(arguments).encode("utf-8")) > 16384:
            raise ToolError("arguments_too_large", "arguments exceed 16384 bytes")
        try:
            return spec.handler(arguments)
        except ToolError:
            raise
        except Exception as error:
            raise ToolError("tool_failure", str(error)) from error
