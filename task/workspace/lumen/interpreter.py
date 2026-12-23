"""Tree-walking interpreter for lumen (reference-correct but slow)."""
from .errors import LumenRuntimeError
from .parser import parse


class Interpreter:
    """Executes a parsed lumen program statement by statement."""

    def __init__(self):
        """Create an interpreter with an empty environment and output buffer."""
        self.env = {}
        self.output = []

    def exec_stmt(self, stmt):
        """Execute a single statement tuple."""
        kind = stmt[0]
        if kind == "let":
            self.env[stmt[1]] = self.eval_expr(stmt[2])
            return
        if kind == "set":
            if stmt[1] not in self.env:
                raise LumenRuntimeError("undefined variable: %s" % stmt[1])
            self.env[stmt[1]] = self.eval_expr(stmt[2])
            return
        if kind == "print":
            self.output.append(self.eval_expr(stmt[1]))
            return
        if kind == "repeat":
            count = self.eval_expr(stmt[1])
            if not isinstance(count, int) or isinstance(count, bool) or count < 0:
                raise LumenRuntimeError("repeat count must be a non-negative integer")
            for _ in range(count):
                for inner in stmt[2]:
                    self.exec_stmt(inner)
            return
        if kind == "if":
            branch = stmt[2] if self.eval_expr(stmt[1]) else stmt[3]
            for inner in branch:
                self.exec_stmt(inner)
            return
        raise LumenRuntimeError("unknown statement %r" % (kind,))

    def eval_expr(self, node):
        """Evaluate an expression node and return its integer value."""
        kind = node[0]
        if kind == "num":
            return node[1]
        if kind == "var":
            name = node[1]
            if name not in self.env:
                raise LumenRuntimeError("undefined variable: %s" % name)
            return self.env[name]
        if kind == "un":
            value = self.eval_expr(node[2])
            if node[1] == "-":
                return -value
            return 1 if not value else 0
        if kind == "bin":
            op = node[1]
            if op == "&&":
                if not self.eval_expr(node[2]):
                    return 0
                return 1 if self.eval_expr(node[3]) else 0
            if op == "||":
                if self.eval_expr(node[2]):
                    return 1
                return 1 if self.eval_expr(node[3]) else 0
            left = self.eval_expr(node[2])
            right = self.eval_expr(node[3])
            if op == "+":
                return left + right
            if op == "-":
                return left - right
            if op == "*":
                return left * right
            if op == "/":
                if right == 0:
                    raise LumenRuntimeError("division by zero")
                return left // right
            if op == "%":
                if right == 0:
                    raise LumenRuntimeError("division by zero")
                return left % right
            if op == "**":
                if right < 0:
                    raise LumenRuntimeError("negative exponent")
                return left ** right
            if op == "<":
                return 1 if left < right else 0
            if op == "<=":
                return 1 if left <= right else 0
            if op == ">":
                return 1 if left > right else 0
            if op == ">=":
                return 1 if left >= right else 0
            if op == "==":
                return 1 if left == right else 0
            if op == "!=":
                return 1 if left != right else 0
            raise LumenRuntimeError("unknown operator %r" % (op,))
        raise LumenRuntimeError("unknown expression %r" % (kind,))


def compile_source(source):
    """Parse lumen source text into a program."""
    if not isinstance(source, str):
        raise LumenRuntimeError("source must be a string")
    return parse(source)


def run(program):
    """Execute a parsed program and return the list of printed values."""
    interp = Interpreter()
    for stmt in program:
        interp.exec_stmt(stmt)
    return interp.output
