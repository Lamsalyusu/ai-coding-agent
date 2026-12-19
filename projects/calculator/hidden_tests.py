# Grading-only tests. The benchmark removes this file before the agent runs,
# then uses it to check that the fix is correct beyond the visible tests.
import unittest

from pkg.calculator import Calculator


class HiddenTestCalculator(unittest.TestCase):
    def setUp(self):
        self.calculator = Calculator()

    def test_left_to_right(self):
        self.assertEqual(self.calculator.evaluate("10 - 4 - 3"), 3)
        self.assertEqual(self.calculator.evaluate("8 / 2 / 2"), 2)

    def test_mixed_precedence(self):
        self.assertEqual(self.calculator.evaluate("2 * 3 + 4 * 5"), 26)

    def test_divide_by_zero(self):
        with self.assertRaises(ZeroDivisionError):
            self.calculator.evaluate("5 / 0")

    def test_invalid_token(self):
        with self.assertRaises(ValueError):
            self.calculator.evaluate("3 $ 5")

    def test_not_enough_operands(self):
        with self.assertRaises(ValueError):
            self.calculator.evaluate("+ 3")

    def test_empty_expression(self):
        self.assertIsNone(self.calculator.evaluate(""))
        self.assertIsNone(self.calculator.evaluate("   "))

    def test_history(self):
        self.calculator.evaluate("1 + 1")
        self.calculator.evaluate("2 * 3")
        self.assertEqual(self.calculator.history, [("1 + 1", 2), ("2 * 3", 6)])


if __name__ == "__main__":
    unittest.main()
