#!/bin/sh
# Runs the test suite of jiwer 4.0.0 on the wheel, in a new environment without jiwer.
# original_suite.sh WHEEL TESTS_FOLDER [PYTHON]
set -e
wheel=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
tests=$(cd "$2" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
uv venv -q --python "${3:-3.15}" env
export VIRTUAL_ENV="$work/env"
uv pip install -q "$wheel" pytest pytest-benchmark
cp -R "$tests" tests
env/bin/python -c "import sys, jiwer.process as p; print(sys.version.split()[0], p.process_words.__code__.co_filename.split('site-packages/')[1])"
env/bin/python -m pytest -q -p no:cacheprovider --benchmark-disable tests 2>&1 | tail -8
