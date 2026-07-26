import unittest
from pkg.calculator import Calculator


class TestCalculator(unittest.TestCase):
    def setUp(self):
        self.calculator = Calculator()

    def test_addition(self):
        self.assertEqual(self.calculator.evaluate("3 + 5"), 8)

    def test_nested(self):
        self.assertEqual(self.calculator.evaluate("3 * 4 + 5"), 17)

    def test_empty(self):
        self.assertIsNone(self.calculator.evaluate(""))


if __name__ == "__main__":
    unittest.main()
