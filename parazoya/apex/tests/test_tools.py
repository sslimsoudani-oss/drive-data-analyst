import hashlib
import unittest

from apex.tools import ToolError, calculate, echo, hash_text


class ToolTests(unittest.TestCase):
    def test_arithmetic_precedence(self):
        self.assertEqual(calculate("2 + 3 * 4")["result"], 14)

    def test_unary_and_floor_division(self):
        self.assertEqual(calculate("-(7 // 2)")["result"], -3)

    def test_division_by_zero(self):
        with self.assertRaises(ToolError) as context:
            calculate("1 / 0")
        self.assertEqual(context.exception.code, "division_by_zero")

    def test_rejects_function_calls(self):
        with self.assertRaises(ToolError):
            calculate("__import__('os').system('true')")

    def test_rejects_complex_result(self):
        with self.assertRaises(ToolError):
            calculate("(-1) ** 0.5")

    def test_rejects_large_constant(self):
        with self.assertRaises(ToolError):
            calculate("1000001")

    def test_hash_known_value(self):
        expected = hashlib.sha256(b"apex").hexdigest()
        self.assertEqual(hash_text("apex")["digest"], expected)

    def test_echo_requires_string(self):
        with self.assertRaises(ToolError):
            echo(42)


if __name__ == "__main__":
    unittest.main()
