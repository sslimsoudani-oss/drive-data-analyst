from __future__ import annotations

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import io
import re
from typing import Iterable

from .constants import MAX_CSV_BYTES, MAX_CSV_ROWS
from .errors import (
    DatasetError,
    DatasetLimitError,
    InvalidColumnError,
    InvalidFilterError,
    InvalidNumericValueError,
)


@dataclass
class Dataset:
    file_id: str
    name: str
    source_uri: str
    content: bytes
    sha256: str
    columns: tuple[str, ...]
    rows: list[dict[str, str]]

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def version(self) -> str:
        return f"sha256:{self.sha256}"

    def metadata(self) -> dict[str, object]:
        return {
            "file_id": self.file_id,
            "name": self.name,
            "source_uri": self.source_uri,
            "sha256": self.sha256,
            "version": self.version,
            "size_bytes": len(self.content),
            "row_count": self.row_count,
            "columns": list(self.columns),
        }


def load_csv(
    content: bytes,
    *,
    file_id: str,
    name: str,
    source_uri: str = "",
) -> Dataset:
    """Load a CSV through the fixed parser; no code or formulas are evaluated."""
    if len(content) > MAX_CSV_BYTES:
        raise DatasetLimitError("CSV exceeds the 5 MB limit.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise DatasetError("CSV must be UTF-8 encoded.") from error
    if "\x00" in text:
        raise DatasetError("CSV contains a NUL byte.")

    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader, None)
    except csv.Error as error:
        raise DatasetError(f"Invalid CSV header: {error}") from error
    if not header:
        raise DatasetError("CSV must contain a header row.")
    columns = tuple(column.strip() for column in header)
    if any(not column for column in columns):
        raise DatasetError("CSV column names cannot be empty.")
    if len(set(columns)) != len(columns):
        raise DatasetError("CSV column names must be unique.")

    rows: list[dict[str, str]] = []
    try:
        for line_number, values in enumerate(reader, start=2):
            if not values:
                continue
            if len(values) != len(columns):
                raise DatasetError(
                    f"CSV row {line_number} has {len(values)} values; expected {len(columns)}."
                )
            if len(rows) >= MAX_CSV_ROWS:
                raise DatasetLimitError("CSV exceeds the 100000-row limit.")
            rows.append(dict(zip(columns, values)))
    except csv.Error as error:
        raise DatasetError(f"Invalid CSV row: {error}") from error

    import hashlib

    return Dataset(
        file_id=file_id,
        name=name,
        source_uri=source_uri,
        content=content,
        sha256=hashlib.sha256(content).hexdigest(),
        columns=columns,
        rows=rows,
    )


def count_rows(dataset: Dataset) -> dict[str, object]:
    return {
        "tool": "count_rows",
        "dataset_sha256": dataset.sha256,
        "dataset_version": dataset.version,
        "row_count": dataset.row_count,
    }


def _values(dataset: Dataset, column: str) -> list[str]:
    _require_column(dataset, column)
    return [row[column] for row in dataset.rows]


def _require_column(dataset: Dataset, column: str) -> None:
    if column not in dataset.columns:
        raise InvalidColumnError(f"Unknown column: {column}")


def _decimal(value: str) -> Decimal:
    try:
        number = Decimal(value.strip())
    except (InvalidOperation, AttributeError) as error:
        raise ValueError(value) from error
    if not number.is_finite():
        raise ValueError(value)
    return number


def _is_number(value: str) -> bool:
    try:
        _decimal(value)
    except ValueError:
        return False
    return True


def _is_integer(value: str) -> bool:
    return re.fullmatch(r"[+-]?\d+", value.strip()) is not None


def _is_date(value: str) -> bool:
    return re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()) is not None


def _column_type(values: Iterable[str]) -> str:
    non_empty = [value.strip() for value in values if value.strip()]
    if not non_empty:
        return "empty"
    if all(_is_integer(value) for value in non_empty):
        return "integer"
    if all(_is_number(value) for value in non_empty):
        return "number"
    if all(_is_date(value) for value in non_empty):
        return "date"
    return "text"


def describe_columns(dataset: Dataset, column: str | None = None) -> dict[str, object]:
    if column is not None:
        _require_column(dataset, column)
    descriptions = []
    for selected_column in dataset.columns if column is None else (column,):
        values = _values(dataset, selected_column)
        non_empty = [value for value in values if value.strip()]
        descriptions.append(
            {
                "name": selected_column,
                "type": _column_type(values),
                "non_null_count": len(non_empty),
                "distinct_count": len(set(non_empty)),
                "example": non_empty[0] if non_empty else None,
            }
        )
    return {
        "tool": "describe_columns",
        "dataset_sha256": dataset.sha256,
        "dataset_version": dataset.version,
        "row_count": dataset.row_count,
        "columns": descriptions,
    }


def filter_rows(
    dataset: Dataset,
    column: str,
    operator: str,
    value: str,
    *,
    max_rows: int = 100,
) -> dict[str, object]:
    _require_column(dataset, column)
    if operator not in {"=", "!=", ">", ">=", "<", "<="}:
        raise InvalidFilterError(f"Unsupported filter operator: {operator}")
    if max_rows < 1:
        raise InvalidFilterError("max_rows must be positive.")
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        value = value[1:-1]
    numeric = _column_type(_values(dataset, column)) in {"integer", "number"} or operator not in {"=", "!="}
    expected = None
    if numeric:
        try:
            expected = _decimal(value)
        except ValueError as error:
            raise InvalidFilterError(f"Filter value is not numeric: {value}") from error

    matches: list[dict[str, str]] = []
    for row in dataset.rows:
        actual_text = row[column]
        if numeric:
            try:
                actual = _decimal(actual_text)
            except ValueError:
                continue
            matched = {
                "=": actual == expected,
                "!=": actual != expected,
                ">": actual > expected,
                ">=": actual >= expected,
                "<": actual < expected,
                "<=": actual <= expected,
            }[operator]
        else:
            matched = {
                "=": actual_text == value,
                "!=": actual_text != value,
            }.get(operator, False)
        if matched:
            matches.append(row)
    return {
        "tool": "filter_rows",
        "dataset_sha256": dataset.sha256,
        "dataset_version": dataset.version,
        "row_count": dataset.row_count,
        "column": column,
        "operator": operator,
        "value": value,
        "matching_rows": len(matches),
        "rows": matches[:max_rows],
        "truncated": len(matches) > max_rows,
    }


def _decimal_text(value: Decimal) -> str:
    if value == value.to_integral():
        return str(value.quantize(Decimal(1)))
    return format(value.normalize(), "f")


def aggregate_by_group(
    dataset: Dataset,
    group_column: str,
    operation: str = "count",
    value_column: str | None = None,
) -> dict[str, object]:
    _require_column(dataset, group_column)
    operation = operation.lower()
    if operation == "avg":
        operation = "average"
    if operation not in {"count", "sum", "average", "min", "max"}:
        raise InvalidFilterError(f"Unsupported aggregate operation: {operation}")
    if operation != "count":
        if not value_column:
            raise InvalidFilterError("value_column is required for numeric aggregates.")
        _require_column(dataset, value_column)
        assert value_column is not None

    grouped: dict[str, list[dict[str, str]]] = {}
    for row in dataset.rows:
        grouped.setdefault(row[group_column], []).append(row)

    groups: list[dict[str, object]] = []
    for group in sorted(grouped):
        rows = grouped[group]
        result: dict[str, object] = {"group": group, "row_count": len(rows)}
        if operation == "count":
            result.update({"aggregate": len(rows), "valid_value_count": len(rows), "skipped_value_count": 0})
        else:
            numbers: list[Decimal] = []
            skipped = 0
            for index, row in enumerate(rows, start=1):
                raw = row[value_column]
                if not raw.strip():
                    skipped += 1
                    continue
                try:
                    numbers.append(_decimal(raw))
                except ValueError as error:
                    raise InvalidNumericValueError(
                        f"Non-numeric value in {value_column} for group {group}, row {index}: {raw}"
                    ) from error
            if not numbers:
                raise InvalidNumericValueError(f"No numeric values in {value_column} for group {group}.")
            if operation == "sum":
                aggregate = sum(numbers, Decimal(0))
            elif operation == "average":
                aggregate = sum(numbers, Decimal(0)) / len(numbers)
            elif operation == "min":
                aggregate = min(numbers)
            else:
                aggregate = max(numbers)
            result.update(
                {
                    "aggregate": _decimal_text(aggregate),
                    "valid_value_count": len(numbers),
                    "skipped_value_count": skipped,
                }
            )
        groups.append(result)
    return {
        "tool": "aggregate_by_group",
        "dataset_sha256": dataset.sha256,
        "dataset_version": dataset.version,
        "row_count": dataset.row_count,
        "group_column": group_column,
        "value_column": value_column,
        "operation": operation,
        "group_count": len(groups),
        "groups": groups,
    }
