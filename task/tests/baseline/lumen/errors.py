"""Exception hierarchy for lumen."""


class LumenError(Exception):
    """Base class for all lumen errors."""


class LumenSyntaxError(LumenError):
    """Raised when source code has a lexical or syntax error."""


class LumenRuntimeError(LumenError):
    """Raised when a program fails at runtime."""
