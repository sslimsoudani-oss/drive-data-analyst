import hashlib
import unittest
from unittest.mock import patch

from drive_data_analyst.csv_tools import (
    aggregate_by_group,
    count_rows,
    describe_columns,
    filter_rows,
    load_csv,
)
from drive_data_analyst.errors import (
    DatasetError,
    DatasetLimitError,
    InvalidColumnError,
    InvalidFilterError,
    InvalidNumericValueError,
)

from .helpers import fixture_bytes, fixture_dataset


class CsvToolTests(unittest.TestCase):
    def test_load_computes_sha256_and_row_count(self):
        dataset = fixture_dataset()
        self.assertEqual(dataset.row_count, 5)
        self.assertEqual(dataset.sha256, hashlib.sha256(fixture_bytes("sales.csv")).hexdigest())
        self.assertEqual(dataset.version, f"sha256:{dataset.sha256}")

    def test_row_limit_is_enforced(self):
        with patch("drive_data_analyst.csv_tools.MAX_CSV_ROWS", 2):
            with self.assertRaises(DatasetLimitError):
                fixture_dataset()

    def test_byte_limit_is_enforced(self):
        with patch("drive_data_analyst.csv_tools.MAX_CSV_BYTES", 10):
            with self.assertRaises(DatasetLimitError):
                fixture_dataset()

    def test_invalid_utf8_is_rejected(self):
        with self.assertRaises(DatasetError):
            load_csv(b"\xff", file_id="bad", name="bad.csv")

    def test_nul_byte_is_rejected(self):
        with self.assertRaises(DatasetError):
            load_csv(b"id,amount\nX,1\x00\n", file_id="bad", name="bad.csv")

    def test_missing_header_is_rejected(self):
        with self.assertRaises(DatasetError):
            load_csv(b"", file_id="bad", name="bad.csv")

    def test_duplicate_columns_are_rejected(self):
        with self.assertRaises(DatasetError):
            fixture_dataset("duplicate_columns.csv")

    def test_ragged_rows_are_rejected(self):
        with self.assertRaises(DatasetError):
            fixture_dataset("ragged.csv")

    def test_quoted_commas_and_newlines_are_preserved(self):
        dataset = fixture_dataset("quotes.csv")
        self.assertEqual(dataset.row_count, 2)
        self.assertEqual(dataset.rows[0]["description"], "hello, world")
        self.assertEqual(dataset.rows[1]["description"], "line one\nline two")

    def test_empty_dataset_is_supported(self):
        dataset = fixture_dataset("empty.csv")
        self.assertEqual(count_rows(dataset)["row_count"], 0)
        self.assertEqual(describe_columns(dataset)["columns"][0]["type"], "empty")

    def test_describe_columns_has_exact_profile(self):
        columns = {item["name"]: item for item in describe_columns(fixture_dataset())["columns"]}
        self.assertEqual(columns["amount"]["type"], "integer")
        self.assertEqual(columns["amount"]["non_null_count"], 4)
        self.assertEqual(columns["amount"]["distinct_count"], 4)
        self.assertEqual(columns["region"]["distinct_count"], 3)

    def test_describe_single_column(self):
        result = describe_columns(fixture_dataset(), "amount")
        self.assertEqual([item["name"] for item in result["columns"]], ["amount"])

    def test_describe_unknown_column_is_rejected(self):
        with self.assertRaises(InvalidColumnError):
            describe_columns(fixture_dataset(), "missing")

    def test_count_rows_contains_dataset_evidence(self):
        dataset = fixture_dataset()
        result = count_rows(dataset)
        self.assertEqual(result["dataset_sha256"], dataset.sha256)
        self.assertEqual(result["row_count"], 5)

    def test_filter_text_equality(self):
        result = filter_rows(fixture_dataset(), "region", "=", "east")
        self.assertEqual(result["matching_rows"], 2)
        self.assertEqual([row["order_id"] for row in result["rows"]], ["A1", "A3"])

    def test_filter_numeric_ordering_skips_missing_values(self):
        result = filter_rows(fixture_dataset(), "amount", ">=", "20")
        self.assertEqual(result["matching_rows"], 3)
        self.assertEqual([row["order_id"] for row in result["rows"]], ["A2", "A3", "A5"])

    def test_filter_not_equal(self):
        result = filter_rows(fixture_dataset(), "region", "!=", "east")
        self.assertEqual(result["matching_rows"], 3)

    def test_filter_unknown_column_is_rejected(self):
        with self.assertRaises(InvalidColumnError):
            filter_rows(fixture_dataset(), "missing", "=", "x")

    def test_filter_operator_is_allowlisted(self):
        with self.assertRaises(InvalidFilterError):
            filter_rows(fixture_dataset(), "region", "contains", "east")

    def test_filter_rejects_non_numeric_ordering_value(self):
        with self.assertRaises(InvalidFilterError):
            filter_rows(fixture_dataset(), "amount", ">", "many")

    def test_filter_output_can_be_truncated_without_losing_count(self):
        result = filter_rows(fixture_dataset(), "amount", ">=", "20", max_rows=1)
        self.assertEqual(result["matching_rows"], 3)
        self.assertEqual(len(result["rows"]), 1)
        self.assertTrue(result["truncated"])

    def test_aggregate_count_by_group(self):
        result = aggregate_by_group(fixture_dataset(), "region")
        groups = {group["group"]: group for group in result["groups"]}
        self.assertEqual(groups["east"]["aggregate"], 2)
        self.assertEqual(groups["west"]["aggregate"], 2)
        self.assertEqual(groups["north"]["aggregate"], 1)
        self.assertEqual([group["group"] for group in result["groups"]], ["east", "north", "west"])

    def test_aggregate_sum_by_group(self):
        result = aggregate_by_group(fixture_dataset(), "region", "sum", "amount")
        groups = {group["group"]: group for group in result["groups"]}
        self.assertEqual(groups["east"]["aggregate"], "40")
        self.assertEqual(groups["west"]["aggregate"], "20")
        self.assertEqual(groups["west"]["skipped_value_count"], 1)
        self.assertEqual(groups["west"]["valid_value_count"], 1)

    def test_aggregate_average_by_group(self):
        result = aggregate_by_group(fixture_dataset(), "region", "average", "amount")
        groups = {group["group"]: group for group in result["groups"]}
        self.assertEqual(groups["east"]["aggregate"], "20")
        self.assertEqual(groups["west"]["aggregate"], "20")

    def test_aggregate_min_and_max(self):
        minimum = aggregate_by_group(fixture_dataset(), "region", "min", "amount")
        maximum = aggregate_by_group(fixture_dataset(), "region", "max", "amount")
        self.assertEqual({g["group"]: g["aggregate"] for g in minimum["groups"]}["east"], "10")
        self.assertEqual({g["group"]: g["aggregate"] for g in maximum["groups"]}["east"], "30")

    def test_numeric_aggregate_requires_value_column(self):
        with self.assertRaises(InvalidFilterError):
            aggregate_by_group(fixture_dataset(), "region", "sum")

    def test_aggregate_rejects_unknown_value_column(self):
        with self.assertRaises(InvalidColumnError):
            aggregate_by_group(fixture_dataset(), "region", "sum", "missing")

    def test_aggregate_rejects_non_numeric_values(self):
        with self.assertRaises(InvalidNumericValueError):
            aggregate_by_group(fixture_dataset("non_numeric.csv"), "region", "sum", "amount")

    def test_aggregate_rejects_group_without_numeric_values(self):
        dataset = load_csv(b"id,region,amount\nX,east,\n", file_id="x", name="x.csv")
        with self.assertRaises(InvalidNumericValueError):
            aggregate_by_group(dataset, "region", "sum", "amount")

    def test_decimal_sum_is_exact(self):
        dataset = load_csv(
            b"id,region,amount\nX,east,0.1\nY,east,0.2\n",
            file_id="decimal",
            name="decimal.csv",
        )
        result = aggregate_by_group(dataset, "region", "sum", "amount")
        self.assertEqual(result["groups"][0]["aggregate"], "0.3")


if __name__ == "__main__":
    unittest.main()
