import json
from pathlib import Path


SCHEMA_VERSION = "frontier.contracts.v1"
SCHEMA_NAMES = [
    "mission-definition.v1",
    "evidence-record.v1",
    "authority-envelope.v1",
    "trust-decision.v1",
    "recovery-proof.v1",
    "interop-envelope.v1",
    "campaign-report.v1",
]


class ContractError(ValueError):
    pass


def _matches_type(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def validate(instance, schema: dict, path: str = "$") -> None:
    expected = schema.get("type")
    if expected is not None:
        expected_types = expected if isinstance(expected, list) else [expected]
        if not any(_matches_type(instance, item) for item in expected_types):
            raise ContractError(f"{path}: expected {expected}, got {type(instance).__name__}")
    if "enum" in schema and instance not in schema["enum"]:
        raise ContractError(f"{path}: value is not in the contracted enum")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            raise ContractError(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            raise ContractError(f"{path}: above maximum {schema['maximum']}")
    if isinstance(instance, str) and "pattern" in schema:
        import re

        if re.fullmatch(schema["pattern"], instance) is None:
            raise ContractError(f"{path}: string does not match the contracted pattern")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                raise ContractError(f"{path}: missing required property {key}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(instance) - set(properties)
            if extra:
                raise ContractError(f"{path}: unexpected properties {sorted(extra)}")
        for key, value in instance.items():
            if key in properties:
                validate(value, properties[key], f"{path}.{key}")
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            raise ContractError(f"{path}: fewer than {schema['minItems']} items")
        if "items" in schema:
            for index, value in enumerate(instance):
                validate(value, schema["items"], f"{path}[{index}]")


def load_schema(name: str) -> dict:
    if name not in SCHEMA_NAMES:
        raise ContractError(f"unknown schema: {name}")
    path = Path(__file__).resolve().parents[2] / "schemas" / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def validate_contract(name: str, instance: dict) -> dict:
    validate(instance, load_schema(name))
    return {"contract": name, "valid": True}


def contract_manifest() -> dict:
    import hashlib

    root = Path(__file__).resolve().parents[2] / "schemas"
    return {
        "contract_set": SCHEMA_VERSION,
        "schemas": [
            {"name": name, "sha256": hashlib.sha256((root / f"{name}.json").read_bytes()).hexdigest()}
            for name in SCHEMA_NAMES
        ],
    }
