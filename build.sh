#!/bin/sh
# Builds jiwer_blood/_core.dylib from src/. BLOOD is the Blood 0.0.23 compiler.
set -e
cd "$(dirname "$0")/src"
export BLOOD_DB="${BLOOD_DB:-$PWD/../db}"
"${BLOOD:-blood}" build . --emit cdylib --emit-header wer.h -o _core.dylib
mv _core.dylib ../jiwer_blood/_core.dylib
rm -f wer.h
