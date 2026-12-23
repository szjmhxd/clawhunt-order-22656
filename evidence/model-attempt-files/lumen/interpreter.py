"""Tree-walking interpreter for lumen with an AST-to-Python fast path.

The module exposes the same public API as before: ``compile_source`` parses
source text into a program, and ``run`` executes a program returning the list
of printed values.  Internally, statements are compiled into Python functions
(closures) which are then executed; the original tree-walking evaluator is
kept as a reference implementation and fallback.
"""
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


# ---------------------------------------------------------------------------
# Fast path: compile AST nodes into Python source and execute as closures.
# ---------------------------------------------------------------------------

_BIN_OPS = {
    "+": "({0} + {1})",
    "-": "({0} - {1})",
    "*": "({0} * {1})",
    "/": "({0} // {1})",
    "%": "({0} % {1})",
    "**": "({0} ** {1})",
    "<": "({0} < {1})",
    "<=": "({0} <= {1})",
    ">": "({0} > {1})",
    ">=": "({0} >= {1})",
    "==": "({0} == {1})",
    "!=": "({0} != {1})",
}

_CMP_OPS = {"<", "<=", ">", ">=", "==", "!="}


def _compile_expr(node, names):
    """Return Python source for an expression node.

    ``names`` is the set of variable names bound so far; unknown names are
    treated as runtime lookups in the environment dict.
    """
    kind = node[0]
    if kind == "num":
        return repr(node[1])
    if kind == "var":
        name = node[1]
        if name in names:
            return name
        return "_env[%r]" % (name,)
    if kind == "un":
        inner = _compile_expr(node[2], names)
        if node[1] == "-":
            return "(-%s)" % (inner,)
        return "(0 if %s else 1)" % (inner,)
    if kind == "bin":
        op = node[1]
        if op == "&&":
            left = _compile_expr(node[2], names)
            right = _compile_expr(node[3], names)
            return "(0 if not %s else (0 if not %s else 1))" % (left, right)
        if op == "||":
            left = _compile_expr(node[2], names)
            right = _compile_expr(node[3], names)
            return "(1 if %s else (0 if not %s else 1))" % (left, right)
        left = _compile_expr(node[2], names)
        right = _compile_expr(node[3], names)
        if op in ("/", "%"):
            return "(_div(%s, %s))" % (left, right)
        if op == "**":
            return "(_pow(%s, %s))" % (left, right)
        if op in _CMP_OPS:
            return "(1 if %s else 0)" % (_BIN_OPS[op].format(left, right),)
        if op in _BIN_OPS:
            return _BIN_OPS[op].format(left, right)
        raise LumenRuntimeError("unknown operator %r" % (op,))
    raise LumenRuntimeError("unknown expression %r" % (kind,))


def _div(left, right):
    """Integer division with lumen's error semantics."""
    if right == 0:
        raise LumenRuntimeError("division by zero")
    return left // right


def _mod(left, right):
    """Integer modulo with lumen's error semantics."""
    if right == 0:
        raise LumenRuntimeError("division by zero")
    return left % right


def _pow(left, right):
    """Exponentiation with lumen's error semantics."""
    if right < 0:
        raise LumenRuntimeError("negative exponent")
    return left ** right


def _compile_stmts(stmts, names, lines, depth):
    """Compile a list of statements into Python source lines.

    ``names`` tracks variables bound so far so that reads of bound names can
    use local variables instead of dict lookups.
    """
    indent = "    " * depth
    for stmt in stmts:
        kind = stmt[0]
        if kind == "let":
            expr = _compile_expr(stmt[2], names)
            lines.append("%s%s = %s" % (indent, stmt[1], expr))
            names.add(stmt[1])
        elif kind == "set":
            if stmt[1] not in names:
                raise LumenRuntimeError("undefined variable: %s" % stmt[1])
            expr = _compile_expr(stmt[2], names)
            lines.append("%s%s = %s" % (indent, stmt[1], expr))
        elif kind == "print":
            expr = _compile_expr(stmt[1], names)
            lines.append("%s_out.append(%s)" % (indent, expr))
        elif kind == "repeat":
            count = _compile_expr(stmt[1], names)
            lines.append("%s_c = %s" % (indent, count))
            lines.append(
                "%sif not isinstance(_c, int) or isinstance(_c, bool) or _c < 0:"
                % (indent,)
            )
            lines.append(
                '%s    raise LumenRuntimeError("repeat count must be a non-negative integer")'
                % (indent,)
            )
            lines.append("%sfor _ in range(_c):" % (indent,))
            _compile_stmts(stmt[2], names, lines, depth + 1)
        elif kind == "if":
            cond = _compile_expr(stmt[1], names)
            lines.append("%sif %s:" % (indent, cond))
            if stmt[2]:
                _compile_stmts(stmt[2], names, lines, depth + 1)
            else:
                lines.append("%s    pass" % (indent,))
            lines.append("%selse:" % (indent,))
            if stmt[3]:
                _compile_stmts(stmt[3], names, lines, depth + 1)
            else:
                lines.append("%s    pass" % (indent,))
        else:
            raise LumenRuntimeError("unknown statement %r" % (kind,))


def _compile_program(program):
    """Compile a program into a Python function taking (env, out)."""
    lines = ["def _prog(_env, _out):"]
    names = set()
    _compile_stmts(program, names, lines, 1)
    if len(lines) == 1:
        lines.append("    pass")
    source = "\n".join(lines)
    namespace = {
        "LumenRuntimeError": LumenRuntimeError,
        "_div": _div,
        "_mod": _mod,
        "_pow": _pow,
    }
    exec(compile(source, "<lumen>", "exec"), namespace)
    return namespace["_prog"]


def compile_source(source):
    """Parse lumen source text into a program."""
    if not isinstance(source, str):
        raise LumenRuntimeError("source must be a string")
    return parse(source)


def run(program):
    """Execute a parsed program and return the list of printed values."""
    try:
        prog = _compile_program(program)
    except LumenRuntimeError:
        raise
    except Exception:
        # Fall back to the reference tree-walker on unexpected compile issues.
        interp = Interpreter()
        for stmt in program:
            interp.exec_stmt(stmt)
        return interp.output
    env = {}
    out = []
    prog(env, out)
    return out
