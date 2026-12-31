import json
import re
from pathlib import Path
from typing import Any

from . import ADAPTER_VERSION


class ContractError(ValueError):
    pass


_SCHEMA_FILES = {
    "event": "event.v1.schema.json",
    "tool_call": "tool-call.v1.schema.json",
    "tool_result": "tool-result.v1.schema.json",
    "memory_record": "memory-record.v1.schema.json",
    "run_manifest": "run-manifest.v1.schema.json",
}


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def validate(instance: Any, schema: dict, path: str = "$") -> None:
    expected = schema.get("type")
    if expected and not _matches_type(instance, expected):
        raise ContractError(f"{path}: expected {expected}")
    if "enum" in schema and instance not in schema["enum"]:
        raise ContractError(f"{path}: value is not in enum")
    if isinstance(instance, str) and "pattern" in schema:
        if not re.search(schema["pattern"], instance):
            raise ContractError(f"{path}: string does not match pattern")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            raise ContractError(f"{path}: value is below minimum")
    if isinstance(instance, dict):
        for key in schema.get("required", []):
            if key not in instance:
                raise ContractError(f"{path}: missing required property {key}")
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(instance) - set(properties)
            if extra:
                raise ContractError(f"{path}: unexpected properties {sorted(extra)}")
        for key, subschema in properties.items():
            if key in instance:
                validate(instance[key], subschema, f"{path}.{key}")
    if isinstance(instance, list) and "items" in schema:
        for index, item in enumerate(instance):
            validate(item, schema["items"], f"{path}[{index}]")


def load_schema(name: str) -> dict:
    if name not in _SCHEMA_FILES:
        raise ContractError(f"unknown schema: {name}")
    schema_path = Path(__file__).resolve().parents[2] / "schemas" / _SCHEMA_FILES[name]
    with schema_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_event(event: dict) -> None:
    validate(event, load_schema("event"))


def validate_tool_call(call: dict) -> None:
    validate(call, load_schema("tool_call"))


def validate_tool_result(result: dict) -> None:
    validate(result, load_schema("tool_result"))


def validate_memory_record(record: dict) -> None:
    validate(record, load_schema("memory_record"))


def validate_run_manifest(manifest: dict) -> None:
    validate(manifest, load_schema("run_manifest"))


class GenesisAdapter:
    def to_envelope(self, event: dict) -> dict:
        validate_event(event)
        return {
            "specversion": "1.0",
            "type": "parazoya.apex.event.v1",
            "source": "parazoya/apex",
            "id": event["event_id"],
            "time": event["timestamp"],
            "datacontenttype": "application/json",
            "data": {
                "adapter": ADAPTER_VERSION,
                "contract": "apex.event.v1",
                "event": event,
            },
        }

    def from_envelope(self, envelope: dict) -> dict:
        if envelope.get("specversion") != "1.0":
            raise ContractError("unsupported envelope specversion")
        if envelope.get("type") != "parazoya.apex.event.v1":
            raise ContractError("unsupported envelope type")
        data = envelope.get("data")
        if not isinstance(data, dict) or data.get("adapter") != ADAPTER_VERSION:
            raise ContractError("unsupported adapter version")
        event = data.get("event")
        if not isinstance(event, dict):
            raise ContractError("missing event payload")
        validate_event(event)
        return event
