import time
import unittest

from lumen import execute
from lumen.errors import LumenError, LumenRuntimeError, LumenSyntaxError


class SemanticRegressionTests(unittest.TestCase):
    """Semantic and error-behaviour regression assertions."""

    def test_loop_branch(self):
        src = """
        let i = 0
        let sum = 0
        repeat 10 {
            set i = i + 1
            if i % 2 == 0 {
                set sum = sum + i
            } else {
                set sum = sum - 1
            }
        }
        print sum
        """
        self.assertEqual(execute(src), [30])

    def test_power(self):
        self.assertEqual(execute("print 2 ** 10"), [1024])
        self.assertEqual(execute("print 2 ** 3 ** 2"), [512])
        self.assertEqual(execute("print 0 ** 0"), [1])

    def test_short_circuit(self):
        src = """
        let a = 0
        let b = 1
        print a && (1 / a)
        print b || (1 / a)
        print 0 || 7
        """
        self.assertEqual(execute(src), [0, 1, 1])

    def test_comparison_and_logic_results(self):
        self.assertEqual(execute("print 1 < 2"), [1])
        self.assertEqual(execute("print 2 < 1"), [0])
        self.assertEqual(execute("print 1 && 0"), [0])
        self.assertEqual(execute("print 1 || 0"), [1])

    def test_division_floor_and_mod(self):
        self.assertEqual(execute("print 7 / 2"), [3])
        self.assertEqual(execute("print -7 / 2"), [-4])
        self.assertEqual(execute("print 7 % 2"), [1])
        self.assertEqual(execute("print -7 % 2"), [1])

    def test_undefined_variable_error(self):
        with self.assertRaises(LumenRuntimeError):
            execute("print x")

    def test_set_undefined_error(self):
        with self.assertRaises(LumenRuntimeError):
            execute("set y = 1")

    def test_division_by_zero_error(self):
        with self.assertRaises(LumenRuntimeError):
            execute("print 1 / 0")
        with self.assertRaises(LumenRuntimeError):
            execute("print 1 % 0")

    def test_negative_exponent_error(self):
        with self.assertRaises(LumenRuntimeError):
            execute("print 2 ** -1")

    def test_repeat_count_error(self):
        with self.assertRaises(LumenRuntimeError):
            execute("repeat -1 { print 1 }")
        with self.assertRaises(LumenRuntimeError):
            execute("repeat 1 / 0 { print 1 }")

    def test_syntax_error_type(self):
        with self.assertRaises(LumenSyntaxError):
            execute("let = 1")
        with self.assertRaises(LumenSyntaxError):
            execute("print 1 +")

    def test_errors_are_lumen_errors(self):
        self.assertTrue(issubclass(LumenRuntimeError, LumenError))
        self.assertTrue(issubclass(LumenSyntaxError, LumenError))


class PerformanceBenchmarkTests(unittest.TestCase):
    """Timing assertions that fail on the slow tree-walking baseline."""

    #: Source of the medium-sized loop benchmark.
    MEDIUM_SRC = """
    let i = 0
    let acc = 0
    repeat 200000 {
        set i = i + 1
        set acc = acc + i % 7
    }
    print acc
    """

    #: Source of the larger loop benchmark.
    LARGE_SRC = """
    let i = 0
    let acc = 0
    repeat 400000 {
        set i = i + 1
        if i % 3 == 0 {
            set acc = acc + i
        } else {
            set acc = acc - 1
        }
    }
    print acc
    """

    def _time(self, src, threshold):
        start = time.perf_counter()
        result = execute(src)
        elapsed = time.perf_counter() - start
        self.assertEqual(len(result), 1)
        self.assertLess(elapsed, threshold)
        return elapsed

    def test_medium_loop_fast_enough(self):
        self._time(self.MEDIUM_SRC, 1.5)

    def test_large_loop_fast_enough(self):
        self._time(self.LARGE_SRC, 3.0)


if __name__ == "__main__":
    unittest.main()
