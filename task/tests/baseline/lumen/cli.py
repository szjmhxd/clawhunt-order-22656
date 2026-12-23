"""Command line entry point for lumen."""
import argparse
import sys

from .errors import LumenError
from .interpreter import compile_source, run


def main(argv=None):
    """Run a lumen source file and print each printed value on its own line."""
    parser = argparse.ArgumentParser(prog="lumen")
    sub = parser.add_subparsers(dest="command", required=True)
    run_p = sub.add_parser("run", help="run a lumen source file")
    run_p.add_argument("file")
    args = parser.parse_args(argv)
    try:
        with open(args.file, encoding="utf-8") as fh:
            source = fh.read()
        values = run(compile_source(source))
    except (OSError, LumenError) as exc:
        print("lumen: error: %s" % exc, file=sys.stderr)
        return 2
    for value in values:
        print(value)
    return 0


if __name__ == "__main__":
    sys.exit(main())
