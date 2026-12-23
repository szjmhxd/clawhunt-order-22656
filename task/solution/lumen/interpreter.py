"""Compiled interpreter for lumen: AST is translated to Python code once."""
from .errors import LumenRuntimeError
from .parser import parse


def _pow(left, right):
    """Integer power with a non-negative exponent check."""
    if right < 0:
        raise LumenRuntimeError("negative exponent")
    return left ** right


class Program:
    """A compiled lumen program wrapping its executable function."""

    __slots__ = ("ast", "func")

    def __init__(self, ast, func):
        """Store the parsed AST and the compiled runner function."""
        self.ast = ast
        self.func = func


def _expr(node):
    """Translate an expression AST node into a Python expression string."""
    kind = node[0]
    if kind == "num":
        return str(node[1])
    if kind == "var":
        return "env[%r]" % (node[1],)
    if kind == "un":
        operand = _expr(node[2])
        if node[1] == "-":
            return "(-(%s))" % operand
        return "(1 if not (%s) else 0)" % operand
    if kind == "bin":
        op = node[1]
        left = _expr(node[2])
        right = _expr(node[3])
        if op in ("+", "-", "*"):
            return "((%s) %s (%s))" % (left, op, right)
        if op == "/":
            return "((%s) // (%s))" % (left, right)
        if op == "%":
            return "((%s) %% (%s))" % (left, right)
        if op == "**":
            return "_pow(%s, %s)" % (left, right)
        if op in ("<", "<=", ">", ">=", "==", "!="):
            return "(1 if (%s) %s (%s) else 0)" % (left, op, right)
        if op == "&&":
            return "(0 if not (%s) else (1 if (%s) else 0))" % (left, right)
        if op == "||":
            return "(1 if (%s) else (1 if (%s) else 0))" % (left, right)
    raise LumenRuntimeError("unknown expression %r" % (kind,))


def _stmts(stmts, indent, lines, counter):
    """Emit Python lines for a list of statements at *indent* levels."""
    pad = "    " * indent
    if not stmts:
        lines.append(pad + "pass")
        return
    for stmt in stmts:
        kind = stmt[0]
        if kind == "let":
            lines.append("%senv[%r] = %s" % (pad, stmt[1], _expr(stmt[2])))
        elif kind == "set":
            lines.append("%sif %r not in env:" % (pad, stmt[1]))
            lines.append("%s    raise LumenRuntimeError('undefined variable: %s')" % (pad, stmt[1]))
            lines.append("%senv[%r] = %s" % (pad, stmt[1], _expr(stmt[2])))
        elif kind == "print":
            lines.append("%sout.append(%s)" % (pad, _expr(stmt[1])))
        elif kind == "repeat":
            counter[0] += 1
            var = "_n%d" % counter[0]
            lines.append("%s%s = %s" % (pad, var, _expr(stmt[1])))
            lines.append("%sif not isinstance(%s, int) or isinstance(%s, bool) or %s < 0:" % (pad, var, var, var))
            lines.append("%s    raise LumenRuntimeError('repeat count must be a non-negative integer')" % pad)
            lines.append("%sfor _ in range(%s):" % (pad, var))
            _stmts(stmt[2], indent + 1, lines, counter)
        elif kind == "if":
            lines.append("%sif %s:" % (pad, _expr(stmt[1])))
            _stmts(stmt[2], indent + 1, lines, counter)
            if stmt[3]:
                lines.append("%selse:" % pad)
                _stmts(stmt[3], indent + 1, lines, counter)
        else:
            raise LumenRuntimeError("unknown statement %r" % (kind,))


def _compile_ast(ast):
    """Compile a parsed AST into a Python function ``(env, out) -> None``."""
    lines = ["def _run(env, out):"]
    _stmts(ast, 1, lines, [0])
    namespace = {"_pow": _pow, "LumenRuntimeError": LumenRuntimeError}
    exec(compile("\n".join(lines), "<lumen>", "exec"), namespace)
    return namespace["_run"]


def compile_source(source):
    """Parse lumen source text into a compiled Program."""
    if not isinstance(source, str):
        raise LumenRuntimeError("source must be a string")
    ast = parse(source)
    return Program(ast, _compile_ast(ast))


def run(program):
    """Execute a compiled program and return the list of printed values."""
    if isinstance(program, Program):
        func = program.func
    elif isinstance(program, (list, tuple)):
        func = _compile_ast(program)
    else:
        raise LumenRuntimeError("program must come from compile_source")
    env = {}
    out = []
    try:
        func(env, out)
    except LumenRuntimeError:
        raise
    except ZeroDivisionError:
        raise LumenRuntimeError("division by zero")
    except KeyError as exc:
        raise LumenRuntimeError("undefined variable: %s" % (exc.args[0] if exc.args else "?"))
    except TypeError as exc:
        raise LumenRuntimeError(str(exc))
    except RecursionError:
        raise LumenRuntimeError("recursion limit exceeded")
    return out
