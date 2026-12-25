"""Threads, repeated calls and other Unicode versions: robust.py. Needs jiwer 4.0.0 too."""
import os
import random
import resource
import sys
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import jiwer
import jiwer_blood
from jiwer_blood import _native

random.seed(5)
pairs = [(" ".join(random.choices("ab cd é日 x\0y It's [k] <u>".split(" "), k=random.choice([3, 30, 900]))),
          " ".join(random.choices("ab cd é日 xy it's [k]".split(" "), k=random.choice([3, 30, 900])))) for _ in range(120)]
want = [repr(jiwer.process_words(*p)) for p in pairs]
bad = []


def work():
    for _ in range(4):
        for p, w in zip(pairs, want):
            if repr(jiwer_blood.process_words(*p)) != w:
                bad.append(p)


threads = [threading.Thread(target=work) for _ in range(8)]
[t.start() for t in threads], [t.join() for t in threads]
print("threads:", len(bad), "wrong of", 8 * 4 * len(pairs))

def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def many(n):
    for i in range(n):
        p = pairs[i % len(pairs)]
        jiwer_blood.process_words(*p), jiwer_blood.wer(*p, jiwer_blood.wer_standardize, jiwer_blood.wer_standardize)
        t = threading.Thread(target=jiwer_blood.cer, args=("a b", "a c"))
        t.start(), t.join()


many(2000)
before = peak()
many(12000)
print(f"peak memory after 2,000 rounds {before:.1f} MB, after 14,000 {peak():.1f} MB")

# Long lists, which go to the library in parts.
wrong = 0
for n in (1999, 2000, 2001, 4000, 6003):
    for texts in (pairs[:0], pairs):
        R = [random.choice(texts)[0][:200] if texts else random.choice(["", "a b", " c", "É d"]) for _ in range(n)]
        H = [random.choice(texts)[1][:200] if texts else random.choice(["", "a b", " c", "É d"]) for _ in range(n)]
        for t in ("wer_default", "wer_standardize", "wer_contiguous"):
            a, b = getattr(jiwer, t), getattr(jiwer_blood, t)
            x, y = jiwer.process_words(R, H, a, a), jiwer_blood.process_words(R, H, b, b)
            wrong += repr(x) != repr(y) or jiwer.visualize_alignment(x) != jiwer_blood.visualize_alignment(y)
            wrong += jiwer.visualize_alignment(x, True, False, 60) != jiwer_blood.visualize_alignment(y, True, False, 60)
        x, y = jiwer.process_characters(R, H), jiwer_blood.process_characters(R, H)
        wrong += repr(x) != repr(y) or jiwer.visualize_alignment(x) != jiwer_blood.visualize_alignment(y)
print("long lists:", wrong, "wrong")
bad += [None] * wrong

# A Python with a Unicode version the library has no tables for.
_native._version = None
old, differ = jiwer.Compose([jiwer.RemovePunctuation(), jiwer.SubstituteWords({"é日": "b"}), jiwer.ReduceToListOfListOfWords()]), 0
new = jiwer_blood.Compose([jiwer_blood.RemovePunctuation(), jiwer_blood.SubstituteWords({"é日": "b"}), jiwer_blood.ReduceToListOfListOfWords()])
for a, b in pairs:
    differ += old([a, b]) != new([a, b]) or repr(jiwer.process_words(a, b, old, old)) != repr(jiwer_blood.process_words(a, b, new, new))
print("unknown Unicode version:", differ, "wrong of", len(pairs), "| punctuation:", _native.punctuation() == jiwer.transforms._get_punctuation_characters())
sys.exit(bool(bad or differ))
