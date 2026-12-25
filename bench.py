"""Times jiwer 4.0.0 and jiwer-blood in turn, in one process: bench.py [part of a case's name, or 1/3 for the first third of the cases]

Medians of 15 runs in processor time, which other programs disturb less than the clock. Python objects included."""
import gc
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import jiwer
import jiwer_blood

random.seed(7)
V = ["".join(random.choice("etaoinshrdlucmfwyp") for _ in range(random.choice([2, 3, 3, 4, 4, 5, 6, 7, 8, 10]))) for _ in range(8000)]
FREQUENT = [1 / (i + 1) for i in range(len(V))]


def words(n):
    return random.choices(V, FREQUENT, k=n)


def heard(ref, p=.12):
    out = []
    for w in ref:
        r = random.random()
        if r < p * .2:
            continue
        if r < p * .8:
            i = random.randrange(len(w))
            w = w[:i] + random.choice("aeiou") + w[i + 1:]
        elif r < p:
            out.append(random.choice(V))
        out.append(w)
    return " ".join(out)


def pair(n):
    ref = words(n)
    return " ".join(ref), heard(ref)


pairs = [pair(random.randint(5, 40)) for _ in range(2000)]
R, H = [a for a, _ in pairs], [b for _, b in pairs]
RM, HM = [s.replace("e", "'s, E") for s in R], [s.replace("e", "é. ") for s in H]
SR, SH = pair(12)


def own(m):
    return m.Compose([m.ToLowerCase(), m.RemovePunctuation(), m.RemoveMultipleSpaces(), m.Strip(), m.ReduceToListOfListOfWords()])


def mixed(m):
    return m.Compose([m.SubstituteRegexes({r"\d+": "0"}), m.ToLowerCase(), m.RemoveMultipleSpaces(), m.Strip(), m.ReduceToListOfListOfWords()])


T = {m: (own(m), mixed(m), m.process_words(R, H), m.process_words(SR, SH), m.process_characters(R, H),
         [m.RemoveMultipleSpaces(), m.Strip(), m.RemovePunctuation(), m.ToLowerCase(), m.ExpandCommonEnglishContractions(),
          m.RemoveKaldiNonWords(), m.RemoveWhiteSpace(True), m.RemoveSpecificWords(["the", "a"]), m.RemoveEmptyStrings(),
          m.ReduceToSingleSentence(), m.ReduceToListOfListOfWords(), m.ReduceToListOfListOfChars()]) for m in (jiwer, jiwer_blood)}
long10, long100 = pair(10000), pair(40000)
chars = pair(2000)


def times(n, f):
    def run(m):
        for _ in range(n):
            f(m)
    return run


def each(name):
    return lambda m: [getattr(m, name)(a, b) for a, b in zip(R, H)]


def std(m):
    return m.wer_standardize


cases = {
    "wer, one 12-word sentence (x300)": times(300, lambda m: m.wer(SR, SH)),
    "cer, one 12-word sentence (x300)": times(300, lambda m: m.cer(SR, SH)),
    "process_words, one 12-word sentence (x300)": times(300, lambda m: m.process_words(SR, SH)),
    "process_characters, one 12-word sentence (x300)": times(300, lambda m: m.process_characters(SR, SH)),
    "wer, own pipeline, one sentence (x300)": times(300, lambda m: m.wer(SR, SH, T[m][0], T[m][0])),
    "visualize_alignment, one sentence (x300)": times(300, lambda m: m.visualize_alignment(T[m][3])),
    "visualize_error_counts, one sentence (x300)": times(300, lambda m: m.visualize_error_counts(T[m][3])),
    "collect_error_counts, one sentence (x300)": times(300, lambda m: m.collect_error_counts(T[m][3])),
    "wer, 2,000 sentences": lambda m: m.wer(R, H),
    "cer, 2,000 sentences": lambda m: m.cer(R, H),
    "process_words, 2,000 sentences": lambda m: m.process_words(R, H),
    "process_characters, 2,000 sentences": lambda m: m.process_characters(R, H),
    "wer, wer_standardize, 2,000 accented sentences": lambda m: m.wer(RM, HM, std(m), std(m)),
    "wer, own pipeline, 200 accented sentences": lambda m: m.wer(RM[:200], HM[:200], T[m][0], T[m][0]),
    "wer, pipeline with a regex, 2,000 sentences": lambda m: m.wer(R, H, T[m][1], T[m][1]),
    "wer, one 10,000-word text": lambda m: m.wer(*long10),
    "wer, one 40,000-word text": lambda m: m.wer(*long100),
    "process_words, one 10,000-word text": lambda m: m.process_words(*long10),
    "cer, one 2,000-word text": lambda m: m.cer(*chars),
    "visualize_alignment, 2,000 sentences": lambda m: m.visualize_alignment(T[m][2]),
    "visualize_alignment, characters": lambda m: m.visualize_alignment(T[m][4], line_width=100),
    "visualize_error_counts, 2,000 sentences": lambda m: m.visualize_error_counts(T[m][2]),
    "collect_error_counts, 2,000 sentences": lambda m: m.collect_error_counts(T[m][2]),
    "RemovePunctuation() (x300)": times(300, lambda m: m.RemovePunctuation()),
}
for i, t in enumerate(T[jiwer][5]):
    n = type(t).__name__
    calls, size = (10, 100) if i == 2 else (300, 2000)
    cases[f"{n}, one sentence (x{calls})"] = times(calls, lambda m, i=i: T[m][5][i](SR))
    cases[f"{n}, list of {size:,}"] = lambda m, i=i, size=size: T[m][5][i](RM[:size])
wanted = sys.argv[1] if len(sys.argv) > 1 else ""
part, _, parts = wanted.partition("/")
for number, (name, f) in enumerate(cases.items()):
    if number * int(parts) // len(cases) != int(part) - 1 if parts.isdigit() else wanted not in name:
        continue
    t = {jiwer: [], jiwer_blood: []}
    f(jiwer), f(jiwer_blood)
    for _ in range(15):
        for m in t:
            gc.collect()
            start = time.thread_time()
            got = f(m)
            t[m].append((time.thread_time() - start) * 1e3)
            del got
    a, b = statistics.median(t[jiwer]), statistics.median(t[jiwer_blood])
    print(f"{name:52} jiwer {a:9.3f} ms   blood {b:9.3f} ms   x{a / b:.1f}", flush=True)
