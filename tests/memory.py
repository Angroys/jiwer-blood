"""Peak memory of fresh processes, in MB: memory.py [part of a case's name]. Needs jiwer 4.0.0 too. Medians of 3 runs."""
import os
import statistics
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
START = """
import random, resource, sys
sys.path.insert(0, sys.argv[1])
import {m} as m
random.seed(3)
V = ["".join(random.choices("etaoinshrdlu", k=random.randint(2, 9))) for _ in range(8000)]
def pair(n):
    r = random.choices(V, k=n)
    return " ".join(r), " ".join(random.choice(V) if random.random() < .1 else w for w in r)
{code}
print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6)
"""
MANY = "R, H = map(list, zip(*[pair(20) for _ in range(20000)]))\n"
CASES = {
    "import only": "",
    "inputs only, 20,000 sentences": MANY,
    "wer, 20,000 sentences": MANY + "m.wer(R, H)",
    "cer, 20,000 sentences": MANY + "m.cer(R, H)",
    "process_words, 20,000 sentences": MANY + "o = m.process_words(R, H)",
    "process_characters, 20,000 sentences": MANY + "o = m.process_characters(R, H)",
    "process_words + visualize_alignment, 20,000": MANY + "o = m.visualize_alignment(m.process_words(R, H))",
    "wer, one 40,000-word text": "m.wer(*pair(40000))",
    "process_words, one 40,000-word text": "o = m.process_words(*pair(40000))",
}
for name, code in CASES.items():
    if len(sys.argv) > 1 and sys.argv[1] not in name:
        continue
    row = []
    for m in ("jiwer", "jiwer_blood"):
        got = [float(subprocess.run([sys.executable, "-c", START.format(m=m, code=code), ROOT], capture_output=True, text=True, check=True).stdout)
               for _ in range(3)]
        row.append(statistics.median(got))
    print(f"{name:46} jiwer {row[0]:7.1f}   blood {row[1]:7.1f}", flush=True)
