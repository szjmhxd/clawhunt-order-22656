"""Tokenizer for the lumen language."""
from .errors import LumenSyntaxError

KEYWORDS = ("let", "set", "print", "repeat", "if", "else")
TWO_CHAR_OPS = ("**", "//", "<=", ">=", "==", "!=", "&&", "||")
ONE_CHAR_OPS = "+-*/%<>!=(){}"


def tokenize(source):
    """Return a list of ``(kind, value)`` tokens for *source*."""
    tokens = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == "#":
            while i < n and source[i] != "\n":
                i += 1
            continue
        if ch.isdigit():
            j = i
            while j < n and source[j].isdigit():
                j += 1
            tokens.append(("num", int(source[i:j])))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i
            while j < n and (source[j].isalnum() or source[j] == "_"):
                j += 1
            word = source[i:j]
            if word in KEYWORDS:
                tokens.append(("kw", word))
            else:
                tokens.append(("name", word))
            i = j
            continue
        two = source[i:i + 2]
        if two in TWO_CHAR_OPS:
            tokens.append(("op", two))
            i += 2
            continue
        if ch in ONE_CHAR_OPS:
            tokens.append(("op", ch))
            i += 1
            continue
        raise LumenSyntaxError("unexpected character %r at offset %d" % (ch, i))
    tokens.append(("eof", None))
    return tokens
