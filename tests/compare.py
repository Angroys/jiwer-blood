"""Compares jiwer-blood with jiwer 4.0.0 on generated and hostile input: compare.py [seed] [rounds]

Needs both packages. A case agrees if results, their types, or the exceptions and their messages are the same."""
import copy
import os
import pickle
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import jiwer as J
import jiwer_blood as B

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 1500
random.seed(seed)
R, C = random.random, random.choice
cases, bad = Counter(), []


def outcome(f, *a, **k):
    try:
        got = f(*a, **k)
        return repr(got), type(got).__name__
    except Exception as e:
        return "raised", type(e).__name__, str(e).replace("jiwer_blood", "jiwer")


def same(group, f, *a, **k):
    """`f(module, ...)` for both modules."""
    x, y = outcome(f, J, *a, **k), outcome(f, B, *a, **k)
    cases[group] += 1
    if x != y:
        bad.append((group, a, k, x, y))
        if len(bad) <= 12:
            print("DIFFERS", group, repr(a)[:300], k, "\n   jiwer", str(x)[:300], "\n   blood", str(y)[:300])


SPACE = [" "] * 12 + ["  ", "\t", "\n ", "\u00a0", "\u2003\u2003", "\u3000", "\x1c", "\x85", "\u1680", "\u2028", "   ", "\r\n", "\0"]
LETTERS = ["abcdefghij", "ab", "aé߯日本😀\u200b\u2060ΣςİıŉǅΑ", "abc\ud800\udfff", "won't canlet'srdlvem'", "ab.,!?’“”-_1٣²", "a<[>]b ", "AbCıI\u0307'"]


def vocabulary():
    letters = C(LETTERS)
    return ["".join(C(letters) for _ in range(random.randint(1, 9))) for _ in range(C([2, 5, 50, 500]))] + ["*", "**"] * (R() < .1)


def sentence(v, n):
    return C(["", "", " ", "\t "]) + "".join(C(v) + (C(SPACE) if R() < .2 else " ") for _ in range(n))


def changed(s, v, p):
    out = []
    for w in s.split(" "):
        x = R()
        if x < p / 3:
            continue
        if x < 2 * p / 3:
            w = C(v)
        elif x < p:
            out.append(C(v))
        out.append(w)
    return " ".join(out)


def texts(most=4):
    v = vocabulary()
    m = C([0, 1, 3, 10, 30, 70, 200])
    refs = [sentence(v, random.randint(0, m)) for _ in range(random.randint(1, most))]
    return v, refs, [changed(s, v, C([0, .1, .3, .9])) if R() < .8 else sentence(v, random.randint(0, m)) for s in refs]


def steps(m, v, plan):
    make = [
        lambda: m.RemoveMultipleSpaces(), lambda: m.Strip(), lambda: m.ToLowerCase(), lambda: m.ToUpperCase(),
        lambda: m.RemovePunctuation(), lambda: m.RemoveWhiteSpace(), lambda: m.RemoveWhiteSpace(True),
        lambda: m.ExpandCommonEnglishContractions(), lambda: m.RemoveKaldiNonWords(), lambda: m.RemoveEmptyStrings(),
        lambda: m.ReduceToSingleSentence(), lambda: m.ReduceToSingleSentence("| é"),
        lambda: m.RemoveSpecificWords(v[:3]), lambda: m.SubstituteWords({v[0]: v[-1], v[1]: "", "a": "b çß"}),
        lambda: m.SubstituteWords({v[0]: r"<\g<0>>", "'": "x", "a'": "q"}), lambda: m.SubstituteRegexes({"[ab]+": "z", r"(\w)$": r"\1\1"}),
        lambda: m.transforms.BaseRemoveTransform(["ab", "a"], "b"),
    ]
    return [make[i]() for i in plan]


def ends(m, i):
    return [m.ReduceToListOfListOfWords(), m.ReduceToListOfListOfChars(), m.ReduceToListOfListOfWords("a"), None][i]


def pipeline(m, v, plan, end):
    e = ends(m, end)
    return m.Compose(steps(m, v, plan) + ([e] if e else []))


def everything(m, out, width, k, skip):
    return (m.visualize_alignment(out, line_width=width, skip_correct=skip), m.visualize_alignment(out, False, skip),
            [dict(d) for d in m.collect_error_counts(out)], m.visualize_error_counts(out, top_k=k),
            m.visualize_error_counts(out, C2[0], C2[1], C2[2]))


for t in range(rounds):
    v, refs, hyps = texts()
    for name in ("wer", "mer", "wil", "wip", "cer", "process_words", "process_characters"):
        same(name, lambda m, r, h: getattr(m, name)(r, h), refs, hyps)
        same(name, lambda m, r, h: getattr(m, name)(r, h), refs[0], hyps[0])
    if R() < .3:
        same("uneven", lambda m, r, h: m.wer(r, h), refs + ["a"], hyps)
    plan, end = [random.randrange(17) for _ in range(random.randint(0, 7))], C([0, 0, 0, 1, 1, 2, 3])
    plan2, end2 = (plan, end) if R() < .7 else ([random.randrange(17) for _ in range(3)], C([0, 1]))
    same("pipeline", lambda m, x: pipeline(m, v, plan, end)(x), refs)
    same("pipeline", lambda m, x: pipeline(m, v, plan, end)(x), refs[0])
    same("process with pipelines", lambda m, r, h: m.process_words(r, h, pipeline(m, v, plan, end), pipeline(m, v, plan2, end2)), refs, hyps)
    same("measure with pipelines", lambda m, r, h: m.cer(r, h, pipeline(m, v, plan, end), pipeline(m, v, plan2, end2)), refs, hyps)
    for i in range(17):
        same("transform", lambda m, x: steps(m, v, [i])[0](x), refs)
        same("transform", lambda m, x: steps(m, v, [i])[0](x), refs[0])
    for name in ("wer_default", "wer_contiguous", "wer_standardize", "wer_standardize_contiguous", "cer_default", "cer_contiguous"):
        same("ready pipelines", lambda m, x: getattr(m, name)(x), refs)
        same("ready pipelines", lambda m, r, h: m.process_words(r, h, getattr(m, name), getattr(m, name)), refs, hyps + ["x"] * ("cont" in name))
    C2 = [R() < .5 for _ in range(3)]
    width, k, skip = C([None, 0, 1, 20, 80, 33.5, float("inf"), -4]), C([None, None, 1, 2, 5, 0, -1, True]), R() < .5
    for name in ("process_words", "process_characters"):
        same("visualize", lambda m, r, h: everything(m, getattr(m, name)(r, h), width, k, skip), refs, hyps)

# Contractions: all short texts over the letters that matter.
for t in range(rounds * 20):
    s = "".join(C("''''wonctalesdrvm ") for _ in range(random.randint(1, 14)))
    if R() < .6:
        s += C(["won't", "can't", "let's", "n't", "'ll", "'l", "'le"]) + C(["", "t", "'t", "'s", "let's", "et's"])
    same("contractions", lambda m, x: m.ExpandCommonEnglishContractions()(x), s)

# Long pairs, where jiwer's aligner halves the problem.
for t in range(max(6, rounds // 25)):
    v = [str(i) for i in range(C([2, 30, 3000]))]
    k = C([300, 700, 1500, 2600, 4000])
    a = random.choices(v, k=k)
    p = C([.01, .1, .5, .95])
    b = changed(" ".join(a), v, p).split(" ")
    if R() < .3:
        b = b[:k // 2]
    if R() < .3:
        b = b[k // 3:] + b[:k // 3]
    if R() < .2:
        a, b = b, a
    same("long", lambda m, r, h: m.process_words(r, h), " ".join(a), " ".join(b))


# Hostile and odd input.
class Text(str):
    pass


class Loud(str):
    def strip(self, *a):
        return "loud"

    def __eq__(self, other):
        return True

    def __hash__(self):
        return 1


class Many(list):
    pass


ODD = [None, 5, 1.5, b"a b", ("a", "b"), {"a"}, [], [[]], [["a"]], [None], ["a", None], ["a", 5], [b"a"], "", [""], ["", ""], "\0",
       ["a\0b", "\0"], ["\ud800"], "\udc80 \ud800", [Text("a  b")], Text("a  b "), [Loud("a")], Many(["a b", "c"]), ["a", Text("b")],
       iter(["a"]), object, "a" * 5000, ["a b c"] * 300, [bytearray(b"a")], True, "\uffff\ufffe", "İ", "ΑΣ", ["ΑΣ", "Σ"], "\xad", "ŉ"]
again = [x for x in ODD if not hasattr(x, "__next__")]
for x in again:
    for y in again:
        for name in ("wer", "cer", "process_words", "process_characters"):
            same("odd input", lambda m, r, h: getattr(m, name)(r, h), x, y)
    for i in range(17):
        same("odd transform", lambda m, r: steps(m, ["a", "b", "c"], [i])[0](r), x)
    for plan in ([0, 1], [2, 4, 0], [10, 0], [9, 11], [3, 15, 1]):
        for end in range(4):
            same("odd pipeline", lambda m, r: pipeline(m, ["a", "b", "c"], plan, end)(r), x)


def patched(m, what):
    t = m.Strip()
    if what == 0:
        t.process_string = lambda s: "x " + s
    if what == 1:
        class T(m.RemoveMultipleSpaces):
            def process_string(self, s):
                return s[::-1]
        t = T()
    if what == 2:
        t = m.RemovePunctuation()
        t.tokens_to_remove = t.tokens_to_remove - {"'"}
    if what == 3:
        t = m.SubstituteWords({"a": lambda match: match.group().upper(), 5: "x"})
    if what == 4:
        t = m.SubstituteWords({"a": r"\1"})
    if what == 5:
        t = m.SubstituteWords({"": "-"})
    if what == 6:
        t = m.SubstituteRegexes({"(": "-"})
    if what == 7:
        t = m.Compose([m.Compose([m.Strip()]), m.ToLowerCase()])
    if what == 8:
        t = m.RemoveSpecificWords("abc")
    if what == 9:
        t = m.ReduceToSingleSentence(5)
    if what == 10:
        t = m.SubstituteWords({"a\0": "b", "it": "\0"})
    chain = m.Compose([m.ToUpperCase(), m.ToLowerCase(), t, m.ReduceToListOfListOfWords()])
    text = ["it's  a (test) ", "a\0 it'S A.B"]
    return outcome(t, text), outcome(chain, text), outcome(m.wer, text, text[::-1], chain, chain), outcome(pickle.loads(pickle.dumps(m.wer_default)), text)


for what in range(11):
    same("patched", patched, what)
for d in (None, "", "ab", b" ", 5, " ", "\0"):
    same("delimiter", lambda m, x: outcome(m.ReduceToListOfListOfWords(d), ["a b ab c\0d", ""]), 0)
    same("delimiter", lambda m, x: m.wer(["a b ab c", "x"], "a b c", m.Compose([m.ReduceToSingleSentence(d), m.ReduceToListOfListOfWords()])), 0)


def made(m, refs, hyps, chunks, how, cls="WordOutput"):
    chunks = [[m.AlignmentChunk(*c) for c in s] for s in chunks]
    if how == 1:
        chunks[0][0].type = "odd"
    if how == 2:
        chunks[0][0].ref_start_idx = None
    if how == 3:
        chunks[0][0].ref_end_idx = "x"
    rates = (.1, .2, .3, .4) if cls == "WordOutput" else (.1,)
    out = getattr(m, cls)(refs, hyps, chunks, *rates, 1, 2, 3, 4)
    return [outcome(f, out) for f in (m.visualize_alignment, lambda o: list(map(dict, m.collect_error_counts(o))), m.visualize_error_counts)], outcome(copy.deepcopy, out)


W = ["a", "*", "bb", "a\0b", "日本", "c d", ""]
for t in range(rounds):
    n, k = random.randint(1, 3), random.randint(0, 5)
    refs = [[C(W) for _ in range(random.randint(0, 6))] for _ in range(n)]
    hyps = [[C(W) for _ in range(random.randint(0, 6))] for _ in range(n)]
    chunks = [[(C(["equal", "replace", "insert", "delete", "substitute"]), *sorted(random.choices(range(-3, 9), k=2)), *sorted(random.choices(range(-3, 9), k=2)))
               for _ in range(k)] for _ in range(n)]
    same("hand-made output", made, refs, hyps, chunks, C([0, 0, 0, 0, 1, 2, 3]) if k else 0, C(["WordOutput", "CharacterOutput"]))
for a in (("equal", 0, 1, 0, 1), ("x", 0, 1, 0, 1), ("replace", 0, 1, 0, 1), ("equal", 2, 1, 0, 1), ("equal", 0, 1, 2, 1), ("equal", None, 1, 0, 1), ([], 0, 1, 0, 1), ("equal",)):
    same("AlignmentChunk", lambda m, x: m.AlignmentChunk(*x), a)
for a in ("x", 1.5, None, [], 10**30, -10**30, float("nan")):
    same("odd width", lambda m, x: m.visualize_alignment(m.process_words("a b", "b c"), line_width=x), a)
    same("odd top_k", lambda m, x: m.visualize_error_counts(m.process_words("a b", "b c"), top_k=x), a)

print(f"seed {seed}: {sum(cases.values())} cases, {len(bad)} differ", dict(Counter(b[0] for b in bad)))
print(dict(cases))
sys.exit(bool(bad))
