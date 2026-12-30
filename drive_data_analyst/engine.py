from __future__ import annotations

import re

from .csv_tools import (
    Dataset,
    aggregate_by_group,
    count_rows,
    describe_columns,
    filter_rows,
    load_csv,
)
from .drive import ReadOnlyDriveConnector, read_source
from .errors import AnalystError, SourceError, UnsupportedQuestionError
from .session import AnalyticalSession


class AnalystEngine:
    """Deterministic local-first conversational facade over fixed CSV tools."""

    def __init__(self, session: AnalyticalSession, connector: ReadOnlyDriveConnector | None = None):
        self.session = session
        self.connector = connector

    def _dataset_from_source(self, source: str) -> Dataset:
        content = read_source(source, self.connector)
        return load_csv(
            content.content,
            file_id=content.file_id,
            name=content.name,
            source_uri=content.source_uri,
        )

    def load_source(self, source: str) -> dict[str, object]:
        dataset = self._dataset_from_source(source)
        result = self.session.activate_dataset(dataset)
        self.session.add_message("system", f"Loaded dataset {dataset.version}.")
        return result

    def refresh(self) -> dict[str, object]:
        active = self.session.active_dataset
        if active is None:
            raise SourceError("No dataset is loaded in this session.")
        previous_hash = str(active["sha256"])
        dataset = self._dataset_from_source(str(active.get("source_uri", "")))
        result = self.session.activate_dataset(dataset)
        result["previous_sha256"] = previous_hash
        result["stale_result_count"] = len(self.session.stale_results())
        self.session.add_message(
            "system",
            f"Dataset refresh detected a change: {result['changed']}.",
        )
        return result

    def ask(self, question: str) -> dict[str, object]:
        self.session.add_message("user", question)
        try:
            dataset = self.session.dataset()
            intent = self._parse_intent(question, self.session.data.get("last_intent"))
            result = self._execute(dataset, intent)
            answer = self._format_answer(intent, result)
            evidence = dict(result)
            evidence.pop("intent", None)
            record = self.session.record_result({**result, "intent": intent})
            self.session.add_message("assistant", answer)
            return {
                "ok": True,
                "answer": answer,
                "evidence": evidence,
                "result_id": record["id"],
                "session_id": self.session.session_id,
                "dataset_sha256": dataset.sha256,
                "stale": False,
            }
        except AnalystError as error:
            message = f"I cannot answer that from the current dataset: {error}"
            self.session.add_message("assistant", message)
            return {
                "ok": False,
                "error": type(error).__name__,
                "message": message,
                "session_id": self.session.session_id,
            }
        except (FileNotFoundError, ValueError) as error:
            message = f"I cannot answer that from the current dataset: {error}"
            self.session.add_message("assistant", message)
            return {"ok": False, "error": type(error).__name__, "message": message}

    def _execute(self, dataset: Dataset, intent: dict[str, object]) -> dict[str, object]:
        tool = intent["tool"]
        arguments = intent.get("arguments", {})
        assert isinstance(arguments, dict)
        if tool == "count_rows":
            result = count_rows(dataset)
        elif tool == "describe_columns":
            result = describe_columns(dataset)
        elif tool == "filter_rows":
            result = filter_rows(dataset, **arguments)
        elif tool == "aggregate_by_group":
            result = aggregate_by_group(dataset, **arguments)
        else:
            raise UnsupportedQuestionError(f"Unsupported tool: {tool}")
        result["intent"] = intent
        return result

    def _parse_intent(self, question: str, last_intent: object) -> dict[str, object]:
        text = question.strip().rstrip("?").strip()
        lower = text.lower()
        if re.search(r"\b(how many rows|row count|number of rows|nombre de lignes)\b", lower):
            return {"tool": "count_rows", "arguments": {}}
        if re.search(r"\b(describe columns|what are the columns|décrire les colonnes)\b", lower):
            return {"tool": "describe_columns", "arguments": {}}
        describe_one = re.fullmatch(r"describe column\s+(.+)", text, flags=re.IGNORECASE)
        if describe_one:
            return {"tool": "describe_columns", "arguments": {"column": describe_one.group(1).strip()}}

        if isinstance(last_intent, dict) and last_intent.get("tool") == "aggregate_by_group":
            follow_up = re.fullmatch(r"(?:and\s+)?by\s+(.+)", text, flags=re.IGNORECASE)
            if follow_up:
                arguments = dict(last_intent.get("arguments", {}))
                arguments["group_column"] = follow_up.group(1).strip()
                return {"tool": "aggregate_by_group", "arguments": arguments}

        count_group = re.fullmatch(r"count rows by\s+(.+)", text, flags=re.IGNORECASE)
        if count_group:
            return {
                "tool": "aggregate_by_group",
                "arguments": {"group_column": count_group.group(1).strip(), "operation": "count"},
            }
        aggregate = re.fullmatch(
            r"(sum|average|avg|min|max|aggregate)\s+(?:of\s+)?(.+?)\s+by\s+(.+)",
            text,
            flags=re.IGNORECASE,
        )
        if aggregate:
            operation = aggregate.group(1).lower()
            if operation == "aggregate":
                operation = "sum"
            return {
                "tool": "aggregate_by_group",
                "arguments": {
                    "value_column": aggregate.group(2).strip(),
                    "group_column": aggregate.group(3).strip(),
                    "operation": operation,
                },
            }

        filter_match = re.fullmatch(
            r"(?:filter|show)\s+(?:rows\s+)?(?:where\s+)?(.+?)\s*(=|!=|>=|<=|>|<)\s*(.+)",
            text,
            flags=re.IGNORECASE,
        )
        if filter_match:
            return {
                "tool": "filter_rows",
                "arguments": {
                    "column": filter_match.group(1).strip(),
                    "operator": filter_match.group(2),
                    "value": filter_match.group(3).strip(),
                },
            }
        raise UnsupportedQuestionError(
            "Unsupported question. Try row count, describe columns, filter rows where ..., "
            "sum/average/min/max <column> by <group>, or count rows by <group>."
        )

    @staticmethod
    def _format_answer(intent: dict[str, object], result: dict[str, object]) -> str:
        tool = intent["tool"]
        if tool == "count_rows":
            return f"The current dataset contains {result['row_count']} rows."
        if tool == "describe_columns":
            columns = result["columns"]
            assert isinstance(columns, list)
            if intent.get("arguments", {}).get("column"):
                selected = [c for c in columns if c["name"] == intent["arguments"]["column"]]
                if not selected:
                    raise UnsupportedQuestionError("The requested column is not available.")
                columns = selected
            rendered = ", ".join(f"{column['name']} ({column['type']})" for column in columns)
            return f"Columns: {rendered}."
        if tool == "filter_rows":
            return (
                f"{result['matching_rows']} rows match {result['column']} "
                f"{result['operator']} {result['value']}."
            )
        if tool == "aggregate_by_group":
            groups = result["groups"]
            assert isinstance(groups, list)
            rendered = ", ".join(f"{group['group']}={group['aggregate']}" for group in groups)
            value = result.get("value_column") or "rows"
            return f"{str(result['operation']).capitalize()} of {value} by {result['group_column']}: {rendered}."
        raise UnsupportedQuestionError(f"Unsupported tool: {tool}")
