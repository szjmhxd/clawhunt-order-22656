"""lumen - a tiny integer scripting language interpreter."""
from .errors import LumenError, LumenRuntimeError, LumenSyntaxError
from .interpreter import compile_source, run

__all__ = ["LumenError", "LumenRuntimeError", "LumenSyntaxError", "compile_source", "run"]


def execute(source):
    """Compile and run *source*, returning the list of printed values."""
    return run(compile_source(source))
