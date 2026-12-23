"""Recursive-descent parser for lumen producing tuple AST nodes."""
from .errors import LumenSyntaxError
from .lexer import tokenize


class Parser:
    """Parses a token list into a list of statement tuples."""

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def peek(self):
        """Return the current token."""
        return self.tokens[self.pos]

    def advance(self):
        """Consume and return the current token."""
        token = self.tokens[self.pos]
        self.pos += 1
        return token

    def expect_op(self, value):
        """Consume an operator token equal to *value* or raise."""
        kind, val = self.peek()
        if kind != "op" or val != value:
            raise LumenSyntaxError("expected %r but found %r" % (value, val))
        return self.advance()

    def expect_kw(self, value):
        """Consume a keyword token equal to *value* or raise."""
        kind, val = self.peek()
        if kind != "kw" or val != value:
            raise LumenSyntaxError("expected %r but found %r" % (value, val))
        return self.advance()

    def expect_name(self):
        """Consume a name token and return its text."""
        kind, val = self.peek()
        if kind != "name":
            raise LumenSyntaxError("expected a name but found %r" % (val,))
        return self.advance()[1]

    def parse_program(self):
        """Parse statements until EOF and return the program list."""
        stmts = []
        while self.peek()[0] != "eof":
            stmts.append(self.parse_statement())
        return stmts

    def parse_block(self):
        """Parse ``{ statements }`` and return the statement list."""
        self.expect_op("{")
        stmts = []
        while True:
            kind, val = self.peek()
            if kind == "op" and val == "}":
                self.advance()
                return stmts
            if kind == "eof":
                raise LumenSyntaxError("unterminated block")
            stmts.append(self.parse_statement())

    def parse_statement(self):
        """Parse one statement."""
        kind, val = self.peek()
        if kind != "kw":
            raise LumenSyntaxError("expected a statement keyword but found %r" % (val,))
        if val in ("let", "set"):
            self.advance()
            name = self.expect_name()
            self.expect_op("=")
            expr = self.parse_expr()
            return (val, name, expr)
        if val == "print":
            self.advance()
            return ("print", self.parse_expr())
        if val == "repeat":
            self.advance()
            count = self.parse_expr()
            body = self.parse_block()
            return ("repeat", count, body)
        if val == "if":
            self.advance()
            cond = self.parse_expr()
            then_body = self.parse_block()
            else_body = []
            if self.peek() == ("kw", "else"):
                self.advance()
                else_body = self.parse_block()
            return ("if", cond, then_body, else_body)
        raise LumenSyntaxError("unexpected keyword %r" % (val,))

    def parse_expr(self):
        """Parse a full expression."""
        return self.parse_or()

    def parse_or(self):
        """Parse ``||`` expressions (lowest precedence)."""
        node = self.parse_and()
        while self.peek() == ("op", "||"):
            self.advance()
            node = ("bin", "||", node, self.parse_and())
        return node

    def parse_and(self):
        """Parse ``&&`` expressions."""
        node = self.parse_compare()
        while self.peek() == ("op", "&&"):
            self.advance()
            node = ("bin", "&&", node, self.parse_compare())
        return node

    def parse_compare(self):
        """Parse a single comparison (non-associative)."""
        node = self.parse_add()
        kind, val = self.peek()
        if kind == "op" and val in ("<", "<=", ">", ">=", "==", "!="):
            self.advance()
            return ("bin", val, node, self.parse_add())
        return node

    def parse_add(self):
        """Parse ``+``/``-`` expressions."""
        node = self.parse_mul()
        while self.peek()[0] == "op" and self.peek()[1] in ("+", "-"):
            op = self.advance()[1]
            node = ("bin", op, node, self.parse_mul())
        return node

    def parse_mul(self):
        """Parse ``*``/``/``/``%`` expressions."""
        node = self.parse_unary()
        while self.peek()[0] == "op" and self.peek()[1] in ("*", "/", "%"):
            op = self.advance()[1]
            node = ("bin", op, node, self.parse_unary())
        return node

    def parse_unary(self):
        """Parse unary ``-`` and ``!`` expressions."""
        kind, val = self.peek()
        if kind == "op" and val in ("-", "!"):
            self.advance()
            return ("un", val, self.parse_unary())
        return self.parse_power()

    def parse_power(self):
        """Parse right-associative ``**`` expressions."""
        node = self.parse_primary()
        if self.peek() == ("op", "**"):
            self.advance()
            return ("bin", "**", node, self.parse_unary())
        return node

    def parse_primary(self):
        """Parse a literal, variable reference or parenthesised expression."""
        kind, val = self.peek()
        if kind == "num":
            self.advance()
            return ("num", val)
        if kind == "name":
            self.advance()
            return ("var", val)
        if kind == "op" and val == "(":
            self.advance()
            node = self.parse_expr()
            self.expect_op(")")
            return node
        raise LumenSyntaxError("unexpected token %r" % (val,))


def parse(source):
    """Parse lumen source text into a program (list of statements)."""
    return Parser(tokenize(source)).parse_program()
