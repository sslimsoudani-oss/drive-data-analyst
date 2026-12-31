import json
import re
from pathlib import Path
from typing import Any


class ContractError(ValueError):
    pass


_SCHEMA_FILES = {
    "evidence_record": "evidence-record.v1.schema.json",
    "authority_envelope": "authority-envelope.v1.schema.json",
    "checkpoint": "checkpoint.v1.schema.json",
    "timeline_event": "timeline-event.v1.schema.json",
    "verifier_decision": "verifier-decision.v1.schema.json",
    "campaign_report": "campaign-report.v1.schema.json",
    "interop": "interoperability-envelope.v1.schema.json",
    "run_manifest": "run-manifest.v1.schema.json",
}


def _matches_type(value: Any, expected) -> bool:
    if isinstance(expected, list):
        return any(_matches_type(value, item) for item in expected)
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
    return True


def validate(instance: Any, schema: dict, path: str = "$") -> None:
    expected = schema.get("type")
    if expected and not _matches_type(instance, expected):
        raise ContractError(f"{path}: expected {expected}")
    if "enum" in schema and instance not in schema["enum"]:
        raise ContractError(f"{path}: value is not in enum")
    if isinstance(instance, str) and "pattern" in schema and not re.search(schema["pattern"], instance):
        raise ContractError(f"{path}: string does not match pattern")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool) and "minimum" in schema and instance < schema["minimum"]:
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
    path = Path(__file__).resolve().parents[2] / "schemas" / _SCHEMA_FILES[name]
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_evidence_record(record: dict) -> None:
    validate(record, load_schema("evidence_record"))


def validate_authority_envelope(envelope: dict) -> None:
    validate(envelope, load_schema("authority_envelope"))


def validate_checkpoint(checkpoint: dict) -> None:
    validate(checkpoint, load_schema("checkpoint"))


def validate_timeline_event(event: dict) -> None:
    validate(event, load_schema("timeline_event"))


def validate_verifier_decision(decision: dict) -> None:
    validate(decision, load_schema("verifier_decision"))


def validate_campaign_report(report: dict) -> None:
    validate(report, load_schema("campaign_report"))


def validate_interoperability_envelope(envelope: dict) -> None:
    validate(envelope, load_schema("interop"))


def validate_run_manifest(manifest: dict) -> None:
    validate(manifest, load_schema("run_manifest"))
