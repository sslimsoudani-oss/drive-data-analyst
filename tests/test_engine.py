import tempfile
import unittest

from drive_data_analyst.engine import AnalystEngine
from drive_data_analyst.errors import SourceError
from drive_data_analyst.session import AnalyticalSession, SessionStore

from .helpers import FIXTURES


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.store = SessionStore(self.temporary.name)
        self.session = AnalyticalSession.create(self.store, "engine-session")
        self.engine = AnalystEngine(self.session)
        self.engine.load_source(str(FIXTURES / "sales.csv"))

    def tearDown(self):
        self.temporary.cleanup()

    def test_row_count_answer_has_evidence(self):
        result = self.engine.ask("how many rows are there?")
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], "The current dataset contains 5 rows.")
        self.assertEqual(result["evidence"]["row_count"], 5)
        self.assertEqual(result["evidence"]["dataset_sha256"], self.session.active_dataset["sha256"])

    def test_describe_columns_answer(self):
        result = self.engine.ask("describe columns")
        self.assertTrue(result["ok"])
        self.assertIn("amount (integer)", result["answer"])
        self.assertEqual(len(result["evidence"]["columns"]), 4)

    def test_describe_one_column(self):
        result = self.engine.ask("describe column amount")
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], "Columns: amount (integer).")

    def test_filter_answer(self):
        result = self.engine.ask("filter rows where region = east")
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], "2 rows match region = east.")
        self.assertEqual(result["evidence"]["matching_rows"], 2)

    def test_numeric_filter_answer(self):
        result = self.engine.ask("show rows where amount >= 20")
        self.assertTrue(result["ok"])
        self.assertEqual(result["evidence"]["matching_rows"], 3)

    def test_sum_aggregate_answer(self):
        result = self.engine.ask("sum amount by region")
        self.assertTrue(result["ok"])
        self.assertIn("east=40", result["answer"])
        self.assertIn("west=20", result["answer"])
        self.assertEqual(result["evidence"]["operation"], "sum")

    def test_count_aggregate_answer(self):
        result = self.engine.ask("count rows by region")
        self.assertTrue(result["ok"])
        self.assertIn("east=2", result["answer"])

    def test_follow_up_reuses_aggregate_operation(self):
        first = self.engine.ask("sum amount by region")
        self.assertTrue(first["ok"])
        follow_up = self.engine.ask("and by category")
        self.assertTrue(follow_up["ok"])
        self.assertIn("books=30", follow_up["answer"])
        self.assertIn("games=70", follow_up["answer"])
        self.assertEqual(follow_up["evidence"]["value_column"], "amount")

    def test_follow_up_survives_session_recovery(self):
        self.engine.ask("sum amount by region")
        recovered = AnalyticalSession.load(SessionStore(self.temporary.name), "engine-session")
        result = AnalystEngine(recovered).ask("and by category")
        self.assertTrue(result["ok"])
        self.assertIn("games=70", result["answer"])

    def test_changed_dataset_is_used_for_new_answer_and_old_result_is_stale(self):
        self.engine.ask("how many rows are there?")
        self.engine.load_source(str(FIXTURES / "sales_changed.csv"))
        result = self.engine.ask("how many rows are there?")
        self.assertTrue(result["ok"])
        self.assertIn("6 rows", result["answer"])
        self.assertEqual(len(self.session.stale_results()), 1)

    def test_stale_intent_is_not_reused_after_dataset_change(self):
        self.engine.ask("sum amount by region")
        self.engine.load_source(str(FIXTURES / "sales_changed.csv"))
        result = self.engine.ask("and by category")
        self.assertFalse(result["ok"])
        self.assertNotIn("answer", result)

    def test_unsupported_question_does_not_fabricate_numbers(self):
        result = self.engine.ask("predict next quarter revenue")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "UnsupportedQuestionError")
        self.assertNotIn("answer", result)

    def test_code_execution_request_is_not_supported(self):
        result = self.engine.ask("run python to calculate everything")
        self.assertFalse(result["ok"])
        self.assertNotIn("answer", result)

    def test_missing_dataset_returns_error(self):
        session = AnalyticalSession.create(self.store, "empty-session")
        result = AnalystEngine(session).ask("how many rows are there?")
        self.assertFalse(result["ok"])
        self.assertNotIn("answer", result)

    def test_invalid_column_returns_error_without_answer(self):
        result = self.engine.ask("filter rows where missing = value")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "InvalidColumnError")
        self.assertNotIn("answer", result)

    def test_invalid_numeric_aggregate_returns_error(self):
        self.engine.load_source(str(FIXTURES / "non_numeric.csv"))
        result = self.engine.ask("sum amount by region")
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "InvalidNumericValueError")

    def test_drive_source_requires_read_only_connector(self):
        session = AnalyticalSession.create(self.store, "drive-session")
        with self.assertRaises(SourceError):
            AnalystEngine(session).load_source("sales")


if __name__ == "__main__":
    unittest.main()
