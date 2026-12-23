"""Optimization regression tests: semantics preserved and benchmark accelerated."""
import time
import unittest

from lumen import execute
from lumen.errors import LumenError, LumenRuntimeError, LumenSyntaxError

BENCHMARK = """let i = 0
let s = 0
repeat 1000 {
  let j = 0
  repeat 500 {
    set s = s + (i * 3 + j) % 7
    set j = j + 1
  }
  set i = i + 1
}
print s
"""


class TestOptimizedLumen(unittest.TestCase):
    def test_benchmark_correct_and_fast(self):
        started = time.perf_counter()
        output = execute(BENCHMARK)
        elapsed = time.perf_counter() - started
        self.assertEqual(output, [1499994])
        self.assertLess(elapsed, 0.6, "benchmark too slow: %.3fs" % elapsed)

    def test_nested_control_flow(self):
        src = (
            "let total = 0\n"
            "repeat 3 {\n"
            "  if !(0) {\n"
            "    repeat 2 { set total = total + 1 }\n"
            "  } else { set total = total + 100 }\n"
            "}\n"
            "print total"
        )
        self.assertEqual(execute(src), [6])

    def test_power_and_unary_semantics(self):
        self.assertEqual(execute("print -2 ** 2\nprint 2 ** 3 ** 2\nprint (-2) ** 0"), [-4, 512, 1])

    def test_boolean_results_are_ints(self):
        self.assertEqual(execute("print (3 < 4) + (4 < 3)\nprint !5\nprint 2 && 3"), [1, 0, 1])

    def test_short_circuit_evaluates_once(self):
        self.assertEqual(execute("print 0 && (1 / 0)\nprint 1 || (1 / 0)"), [0, 1])

    def test_errors_still_typed(self):
        with self.assertRaises(LumenSyntaxError):
            execute("let = 1")
        with self.assertRaises(LumenRuntimeError):
            execute("print missing")
        with self.assertRaises(LumenRuntimeError):
            execute("set y = 1")
        with self.assertRaises(LumenRuntimeError):
            execute("print 5 % 0")
        with self.assertRaises(LumenRuntimeError):
            execute("print 2 ** -3")
        with self.assertRaises(LumenRuntimeError):
            execute("let n = -2\nrepeat n { print 1 }")
        with self.assertRaises(LumenError):
            execute("print (1")

    def test_repeat_count_evaluated_once(self):
        src = "let n = 2\nrepeat n { set n = n + 1 }\nprint n"
        self.assertEqual(execute(src), [4])

    def test_empty_program(self):
        self.assertEqual(execute("# nothing\n"), [])


if __name__ == "__main__":
    unittest.main()
