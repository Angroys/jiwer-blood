# jiwer-blood

[JiWER](https://github.com/jitsi/jiwer) 4.0.0 (word error rate, match error rate, word information lost and
preserved, character error rate) rebuilt in the Blood language. Same functions, same results, same `import jiwer`.

## Install

Needs a Mac with Apple silicon, macOS 15 or later. No compiler, no Blood and no setup. Download the `.whl` file from the
[latest release](../../releases/latest), then:

```sh
pip install jiwer_blood-4.0.0-py3-none-macosx_15_0_arm64.whl
```

Your code stays the same: `import jiwer` now uses this version, whether or not the original is installed.

- `BLOOD_OFF=jiwer` in the environment uses the original for one run, if it is installed.
- `pip uninstall jiwer-blood` brings the original back.

The original's own tests, run on the installed package with `import jiwer` unchanged: 82 of 82 pass.
In one mixed task with equal results it took 0.775 ms, the original 12.5 ms, with a peak memory of 26 MB against 29 MB
(fastest runs, Python 3.13, M4 Mac). More cases, also slower ones, are under the measurements below.

## What works

Everything public in JiWER 4.0.0: `wer`, `mer`, `wil`, `wip`, `cer`, `process_words`, `process_characters`, `WordOutput`,
`CharacterOutput`, `AlignmentChunk`, `visualize_alignment`, `visualize_error_counts`, `collect_error_counts`, all
transformations, the ready-made pipelines, your own `AbstractTransform` classes, and the command line.
Alignments are the same as those of RapidFuzz 4.0.1, which JiWER uses, also for long texts.

## Limits

- `SubstituteRegexes` runs on Python's `re`, because its patterns are Python's. So do replacements in `SubstituteWords`
  that hold a backslash, and a single short text given to one `re`-based transformation, where a library call gains nothing.
- Upper and lower case of text that is not ASCII comes from Python's `str`, so that it fits its Unicode version.
- Private helpers of the original (names that begin with `_`, such as `jiwer.process._word2int`) do not exist.
- Replacing `jiwer.measures.process_words` with a mock does not change `wer`, which does not call it. Replacing
  `__call__` of a built-in transformation class is not noticed either.
- The wheel's command is named `jiwer-blood`. The original's `jiwer` command uses Blood while both are installed;
  `python -m jiwer.cli` always works.
- `importlib.metadata.version("jiwer")` only works if the original is installed too.
- The module object's `__name__` is `jiwer_blood...`; classes and functions say `jiwer...`.

## Measurements

Apple silicon Mac, Python 3.15, jiwer 4.0.0 with RapidFuzz 4.0.1. Medians of 15 runs in processor time, Python objects
included; the Mac was busy with other work. `python bench.py` prints all 47 cases.

| Case | jiwer | jiwer-blood | |
|---|---:|---:|---:|
| `wer`, one sentence of 12 words, 300 calls | 2.52 ms | 1.75 ms | 1.4x |
| `cer`, one sentence of 12 words, 300 calls | 4.21 ms | 1.64 ms | 2.6x |
| `process_words`, one sentence, 300 calls | 3.21 ms | 2.71 ms | 1.2x |
| `wer`, 2,000 sentences | 33.0 ms | 3.1 ms | 10.6x |
| `cer`, 2,000 sentences | 52.1 ms | 5.0 ms | 10.5x |
| `process_words`, 2,000 sentences | 30.8 ms | 9.3 ms | 3.3x |
| `process_characters`, 2,000 sentences | 53.1 ms | 12.4 ms | 4.3x |
| `wer` with `wer_standardize`, 2,000 sentences | 76.4 ms | 6.7 ms | 11.5x |
| `wer`, one text of 10,000 words | 11.9 ms | 4.5 ms | 2.6x |
| `wer`, one text of 40,000 words | 134.8 ms | 80.4 ms | 1.7x |
| `visualize_alignment`, 2,000 sentences | 37.6 ms | 11.2 ms | 3.4x |
| `collect_error_counts`, 2,000 sentences | 2.18 ms | 1.96 ms | 1.1x |

One transformation alone on one short sentence takes the same time in both, because both then run Python's `re` or `str`.

Peak memory of a fresh process (`python tests/memory.py`), of which about 35 MB are Python and the input:

| Case | jiwer | jiwer-blood |
|---|---:|---:|
| `wer`, 20,000 sentences | 111 MB | 49 MB |
| `cer`, 20,000 sentences | 164 MB | 49 MB |
| `process_words`, 20,000 sentences | 111 MB | 102 MB |
| `process_characters`, 20,000 sentences | 160 MB | 112 MB |
| `process_words` and `visualize_alignment`, 20,000 sentences | 121 MB | 118 MB |
| `wer`, one text of 40,000 words | 46 MB | 32 MB |

## Tests

    tests/original_suite.sh dist/*.whl JIWER_SOURCE/tests    # JiWER's own tests, on the wheel
    tests/drop_in.sh dist/*.whl                              # the same user code before and after the wheel
    python tests/compare.py 1 200                            # random and odd input against jiwer 4.0.0
    python tests/robust.py                                   # threads, leaks, long lists, unknown Unicode versions

The scripts use `uv`; the Python tests need `jiwer==4.0.0`.

## Build

`BLOOD=/path/to/blood ./build.sh` (Blood 0.0.23) makes `jiwer_blood/_core.dylib`, and `./wheel.sh MKWHEEL.PY` the wheel.
`tools/gen.py` makes the Unicode tables from the `unicodedata` of the Pythons given to it.

## Credit and licence

JiWER is by Nik Vaessen and contributors, copyright 2018 - present 8x8, Inc., under the Apache License 2.0. This
rebuild has the same licence (`LICENSE`); its code is new, and it is not made or endorsed by the authors of JiWER.
The choice among equally good alignments follows RapidFuzz by Max Bachmann (MIT, `licenses/LICENSE.rapidfuzz`). The
Unicode tables are derived from the Unicode Character Database (`licenses/LICENSE.unicode`).
