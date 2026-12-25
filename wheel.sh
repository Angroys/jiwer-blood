#!/bin/sh
# Builds the wheel that needs no compiler: wheel.sh MKWHEEL.PY
set -e
cd "$(dirname "$0")"
python3 "$1" . --dist jiwer-blood --version 4.0.0 --package jiwer_blood --replaces jiwer \
  --summary "jiwer 4.0.0 rebuilt in Blood: word and character error rates, alignments and transformations" \
  --license Apache-2.0 --python ">=3.8" --license-file LICENSE --license-file licenses/LICENSE.rapidfuzz \
  --license-file licenses/LICENSE.unicode --readme README.md --out dist --requires "click>=8.1.8" \
  --script "jiwer-blood=jiwer_blood.cli:cli"
