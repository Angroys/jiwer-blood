# jiwer-blood: a JiWER alternative in Blood for word and character error rate

jiwer-blood is an independent rebuild of [JiWER](https://github.com/jitsi/jiwer) 4.0.0 in [Blood](https://github.com/anomalyco/blood) for calculating word error rate, match error rate, word information lost and preserved, and character error rate. It gives Python users the same functions, results, and `import jiwer` interface while running the core work in a compiled Blood library. Prebuilt wheels require a Mac with Apple silicon and macOS 15 or later, and this project is not made or endorsed by the authors of JiWER.

Part of [Mac on Blood](https://github.com/Angroys/mac-on-blood), a collection of open source tools and Python libraries rebuilt in Blood.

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

## Questions

### Can jiwer-blood replace JiWER in existing Python code?

It passes all 82 of JiWER 4.0.0's own tests and supports the public API with unchanged import jiwer statements, though it is an independent rebuild not endorsed by the JiWER authors. Private helpers starting with an underscore do not exist, mocking jiwer.measures.process_words does not affect wer, and importlib.metadata.version('jiwer') only works if the original is also installed. Regex-based transformations and non-ASCII case changes still call Python's re or str, and prebuilt wheels require macOS 15 or later on Apple silicon.

### How fast is jiwer-blood compared to JiWER?

In measurements by this project on an Apple silicon Mac with Python 3.15 (medians of 15 runs against jiwer 4.0.0 with RapidFuzz 4.0.1), wer on 2,000 sentences took 3.1 ms versus 33.0 ms and cer took 5.0 ms versus 52.1 ms. Peak memory for wer on 20,000 sentences was 49 MB versus 111 MB. One transformation alone on one short sentence takes the same time in both because both call Python's re or str.

### Does jiwer-blood return the same alignments as JiWER?

Yes, its alignments match RapidFuzz 4.0.1, which JiWER 4.0.0 uses, including on long texts. You can switch back to the original for one run with BLOOD_OFF=jiwer when both are installed, or run pip uninstall jiwer-blood.
