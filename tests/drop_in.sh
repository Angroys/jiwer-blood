#!/bin/sh
# Installs jiwer 4.0.0 in a new environment, runs user_code.py, installs the wheel over it and runs it again.
# drop_in.sh WHEEL [PYTHON]
set -e
wheel=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd "$work"
uv venv -q --python "${2:-3.15}" env
export VIRTUAL_ENV="$work/env"
cp "$here/user_code.py" .
which="import jiwer.process as p; print(p.process_words.__code__.co_filename.split('site-packages/')[1])"
uv pip install -q jiwer==4.0.0
env/bin/python user_code.py > original.txt 2>&1
uv pip install -q "$wheel"
env/bin/python -c "$which"
env/bin/python user_code.py > blood.txt 2>&1
diff original.txt blood.txt && echo "same output: $(wc -l < blood.txt) lines"
env/bin/python -c "import jiwer, pickle; pickle.dump(jiwer.process_words('a b', 'a c'), open('p', 'wb'))"
BLOOD_OFF=jiwer env/bin/python -c "$which"
BLOOD_OFF=jiwer env/bin/python -c "import pickle; print('the original reads the pickle:', pickle.load(open('p', 'rb')).wer)"
BLOOD_OFF=jiwer env/bin/python user_code.py > off.txt 2>&1
cmp original.txt off.txt && echo "BLOOD_OFF: same as the original"
uv pip uninstall -q jiwer-blood
env/bin/python -c "$which"
env/bin/python user_code.py > gone.txt 2>&1
cmp original.txt gone.txt && echo "uninstalled: same as the original"
uv pip uninstall -q jiwer rapidfuzz
uv pip install -q "$wheel"
env/bin/python -c "$which"
