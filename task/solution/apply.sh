#!/usr/bin/env bash
# Apply the lumen performance reference solution to a workspace copy.
set -euo pipefail
target="${1:-}"
if [ -z "$target" ]; then
  echo "usage: apply.sh <workspace>" >&2
  exit 1
fi
here="$(cd "$(dirname "$0")" && pwd)"
cp -f "$here"/lumen/*.py "$target/lumen/"
mkdir -p "$target/tests"
cp -f "$here"/tests/test_performance.py "$target/tests/"
echo "reference solution applied to $target"
