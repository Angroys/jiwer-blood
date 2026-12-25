"""Ordinary code for jiwer. tests/drop_in.sh runs it, unchanged, with jiwer and with jiwer-blood: same output."""
import dataclasses
import inspect
import pickle
import subprocess
import sys

import jiwer
import jiwer.process
import jiwer.transformations as ready
from jiwer import AlignmentChunk, Compose, WordOutput, cer, process_words, wer
from jiwer.alignment import collect_error_counts
from jiwer.transforms import AbstractTransform, ReduceToListOfListOfWords, Strip

R = ["short one here", "quite a bit of longer sentence", "it's OK, <unk> won't you?"]
H = ["shoe order one", "quite bit of an even longest sentence here", "It is ok will not you"]
print(wer(R, H), jiwer.mer(R, H), jiwer.wil(R, H), jiwer.wip(R, H), cer(R, H))
out = process_words(R, H)
print(out)
print(jiwer.visualize_alignment(out), jiwer.visualize_error_counts(out, top_k=2), list(map(dict, collect_error_counts(out))))
print(jiwer.visualize_alignment(jiwer.process_characters(R, H), line_width=40))
print(wer(R, H, ready.wer_standardize, jiwer.wer_standardize), wer(R, H + ["x"], jiwer.wer_contiguous, jiwer.wer_contiguous))


class Dashes(AbstractTransform):
    def process_string(self, s):
        return s.replace("-", " ")


own = Compose([Dashes(), jiwer.ToLowerCase(), jiwer.RemovePunctuation(), jiwer.SubstituteWords({"ok": "okay"}), Strip(), ReduceToListOfListOfWords()])
print(own(["Mother-in-law: OK!"]), jiwer.process_words("a-b", "A c", own, own))
print(type(out), type(own), repr(AlignmentChunk), AlignmentChunk("replace", 0, 1, 0, 1), WordOutput.__module__, wer.__module__)
print(isinstance(out, jiwer.process.WordOutput), jiwer.process.process_words is process_words, sys.modules["jiwer.process"].WordOutput is WordOutput)
print(isinstance(jiwer.Strip(), AbstractTransform), [c.__name__ for c in jiwer.RemoveSpecificWords.__mro__], jiwer.name)
print(pickle.loads(pickle.dumps(out)) == out, pickle.loads(pickle.dumps(ready.wer_default))(["a  b"]), dataclasses.asdict(out)["alignments"][0][0])
print(b"jiwer_blood" in pickle.dumps(out), sorted(n for n in dir(jiwer) if n[0] != "_"), jiwer.process.__all__)
print([str(inspect.signature(getattr(jiwer, n))).split("=")[0] for n in ("wer", "process_words", "visualize_alignment", "visualize_error_counts", "WordOutput", "Compose")])
for bad in (lambda: wer(None, "a"), lambda: wer(["a"], ["a", "b"]), lambda: wer(["a", 5], ["a", "b"]), lambda: wer("a", "a", Strip(), Strip()),
            lambda: AlignmentChunk("x", 0, 1, 0, 1), lambda: AlignmentChunk("equal", 2, 1, 0, 1)):
    try:
        print(bad())
    except Exception as e:
        print(type(e).__name__, e)
with open("r.txt", "w") as f:
    f.write("\n".join(R))
with open("h.txt", "w") as f:
    f.write("\n".join(H))
for args in (["-r", "r.txt", "-h", "h.txt"], ["-r", "r.txt", "-h", "h.txt", "-c", "-g", "-a"], ["--help"], ["-r", "r.txt"]):
    for command in ([sys.executable, "-m", "jiwer.cli"], [sys.prefix + "/bin/jiwer"]):
        p = subprocess.run(command + args, capture_output=True, text=True)
        print(p.returncode, p.stdout, p.stderr)
