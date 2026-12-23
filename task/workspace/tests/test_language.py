"""Public behaviour tests for lumen (initial workspace)."""
import unittest

from lumen import execute
from lumen.errors import LumenError, LumenRuntimeError, LumenSyntaxError


class TestLanguage(unittest.TestCase):
    def test_arithmetic_and_precedence(self):
        self.assertEqual(execute("print 2 + 3 * 4 - 5"), [9])
        self.assertEqual(execute("print (2 + 3) * 4"), [20])

    def test_floor_division_and_modulo(self):
        self.assertEqual(execute("print 7 / 2\nprint -7 / 2\nprint 7 % 3\nprint -7 % 3"), [3, -4, 1, 2])

    def test_unary_and_power(self):
        self.assertEqual(execute("print -2 ** 2\nprint (-2) ** 2\nprint 2 ** 3 ** 2\nprint - -5"), [-4, 4, 512, 5])

    def test_let_and_set(self):
        self.assertEqual(execute("let x = 10\nset x = x + 5\nprint x"), [15])

    def test_comparisons_and_logic(self):
        self.assertEqual(
            execute("print 3 < 4\nprint 4 <= 4\nprint 5 == 5\nprint 2 != 2\nprint !0\nprint !3\nprint 1 && 2\nprint 0 || 7"),
            [1, 1, 1, 0, 1, 0, 1, 1],
        )

    def test_short_circuit(self):
        self.assertEqual(execute("print 0 && (1 / 0)\nprint 1 || (1 / 0)\nprint 0 && 5\nprint 3 || 0"), [0, 1, 0, 1])

    def test_repeat_sum(self):
        src = "let i = 0\nlet s = 0\nrepeat 10 {\n  set s = s + i\n  set i = i + 1\n}\nprint s"
        self.assertEqual(execute(src), [45])

    def test_if_else(self):
        src = "let x = 3\nif x > 2 { print 100 } else { print 200 }\nif x == 3 { print 7 }"
        self.assertEqual(execute(src), [100, 7])

    def test_comments_and_multiple_prints(self):
        src = "# leading comment\nprint 1 # trailing\nprint 2\n# end"
        self.assertEqual(execute(src), [1, 2])

    def test_errors_are_lumen_errors(self):
        with self.assertRaises(LumenSyntaxError):
            execute("print 1 +")
        with self.assertRaises(LumenError):
            execute("print missing")
        with self.assertRaises(LumenError):
            execute("set y = 1")
        with self.assertRaises(LumenRuntimeError):
            execute("print 1 / 0")
        with self.assertRaises(LumenRuntimeError):
            execute("repeat -1 { print 1 }")
        with self.assertRaises(LumenRuntimeError):
            execute("print 2 ** -1")


if __name__ == "__main__":
    unittest.main()
