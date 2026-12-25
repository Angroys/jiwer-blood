# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""Shows alignments and errors as text."""
from array import array
from collections import defaultdict
from math import floor, isfinite
from operator import itemgetter
from typing import Optional, Union

from . import _native
from ._names import settle
from .process import AlignmentChunk, CharacterOutput, WordOutput

__all__ = ["visualize_alignment", "collect_error_counts", "visualize_error_counts"]

_CODES = {"equal": 0, "substitute": 1, "delete": 2, "insert": 3}


def _sentence(nums, words, number, ref, hyp, chunks):
    """Adds one pair of sentences to the arguments of the library."""
    nums += number, len(ref), len(hyp), len(chunks)
    words += ref
    words += hyp
    for c in chunks:
        code = _CODES.get(c.type)
        if code is None:
            raise ValueError(f"unparseable op name={c.type}")
        nums += code, c.ref_start_idx, c.ref_end_idx, c.hyp_start_idx, c.hyp_end_idx


def _draw(nums, words, count, by_char, line_width):
    """Calls the library. Indexes that only Python's slices understand are made plain first."""
    if not words:
        line_width = None
    if line_width is not None:
        0 > line_width  # Fails here for anything that has no order with numbers.
        if not isfinite(line_width):
            line_width = None if line_width != line_width or line_width > 0 else -1
        else:
            line_width = max(-1, min(floor(line_width), 1 << 40))
    _check_words(words)
    rest = words, count, by_char, line_width
    try:
        got = _native.draw(array("q", nums), *rest)
    except (TypeError, OverflowError):
        got = None
    if got is None:
        plain, at = [], 0
        while at < len(nums):
            head = nums[at:at + 4]
            plain += head
            at += 4
            for _ in range(head[3]):
                code, i1, i2, j1, j2 = nums[at:at + 5]
                at += 5
                plain.append(code)
                for start, end, size, used in ((i1, i2, head[1], code != 3), (j1, j2, head[2], code != 2)):
                    if used:
                        [][start:end]  # Fails here for anything that is not an index.
                    plain += slice(start, end).indices(size)[:2] if used else (0, 0)
        got = _native.draw(array("q", plain), *rest)
    return got


def _check_words(words):
    for word in words:
        if not isinstance(word, str):
            raise TypeError(f"every word must be a str, not {type(word).__name__}")


def visualize_alignment(
    output: Union[WordOutput, CharacterOutput],
    show_measures: bool = True,
    skip_correct: bool = True,
    line_width: Optional[int] = None,
) -> str:
    """
    Shows each reference sentence above its hypothesis, with `S`, `D` and `I` below substitutions, deletions and
    insertions, and then a summary of the measures.

        === SENTENCE 1 ===

        REF:    # short one here
        HYP: shoe order one    *
                I     S        D

    Args:
        output: The result of `process_words` or `process_characters`.
        show_measures: Add the summary.
        skip_correct: Leave out sentences without an error.
        line_width: Start new lines when a line would be longer than this, if possible.
    """
    by_char = isinstance(output, CharacterOutput)
    text, nums, words, count = "", [], [], 0
    for i, (ref, hyp, chunks) in enumerate(zip(output.references, output.hypotheses, output.alignments), 1):
        if skip_correct and (not chunks or len(chunks) == 1 and chunks[0].type == "equal"):
            continue
        _sentence(nums, words, i, ref, hyp, chunks)
        count += 1
        if len(words) > 1000:
            text += _draw(nums, words, count, by_char, line_width)
            nums, words, count = [], [], 0
    if count:
        text += _draw(nums, words, count, by_char, line_width)
    if not show_measures:
        return text[:-1]
    text += (
        f"=== SUMMARY ===\nnumber of sentences: {len(output.alignments)}\n"
        f"substitutions={output.substitutions} deletions={output.deletions} "
        f"insertions={output.insertions} hits={output.hits}\n"
    )
    if by_char:
        text += f"\ncer={output.cer * 100:.2f}%\n"
    else:
        text += (f"\nmer={output.mer * 100:.2f}%\nwil={output.wil * 100:.2f}%"
                 f"\nwip={output.wip * 100:.2f}%\nwer={output.wer * 100:.2f}%\n")
    return text


def collect_error_counts(output: Union[WordOutput, CharacterOutput]):
    """
    Counts how often each word or character, or run of them, was substituted, inserted and deleted.

    Returns:
        Three dictionaries: substitutions, with `(from, to)` as keys, insertions and deletions.
    """
    substitutions, insertions, deletions = defaultdict(int), defaultdict(int), defaultdict(int)
    refs, hyps = output.references, output.hypotheses
    join = (" " if isinstance(output, WordOutput) else "").join
    for i, chunks in enumerate(output.alignments):
        ref, hyp = refs[i], hyps[i]
        for c in chunks:
            kind = c.type
            if kind == "equal":
                continue
            if kind == "substitute":
                substitutions[join(ref[c.ref_start_idx:c.ref_end_idx]), join(hyp[c.hyp_start_idx:c.hyp_end_idx])] += 1
            elif kind == "insert":
                insertions[join(hyp[c.hyp_start_idx:c.hyp_end_idx])] += 1
            elif kind == "delete":
                deletions[join(ref[c.ref_start_idx:c.ref_end_idx])] += 1
    return substitutions, insertions, deletions


def _ranking(errors, top_k):
    """The lines for one kind of errors."""
    if not errors:
        return "none"
    ranking = sorted(errors.items(), key=itemgetter(1), reverse=True)[:top_k]
    if type(ranking[0][0] if ranking else "") is tuple:
        size = max(max(map(len, pair)) for pair, _ in ranking)
        lines = [f"{old:<{size}} --> {new:<{size}} = {n}x\n" for (old, new), n in ranking]
    else:
        size = max([len(text) for text, _ in ranking])
        lines = [f"{text:<{size}} = {n}x\n" for text, n in ranking]
    return "" if top_k is not None and top_k < 1 else "".join(lines)


def visualize_error_counts(
    output: Union[WordOutput, CharacterOutput],
    show_substitutions: bool = True,
    show_insertions: bool = True,
    show_deletions: bool = True,
    top_k: Optional[int] = None,
):
    """
    Lists the substitutions, insertions and deletions, the most frequent first.

        === SUBSTITUTIONS ===
        short   --> order   = 1x
        longer  --> longest = 1x

    Args:
        output: The result of `process_words` or `process_characters`.
        show_substitutions: Include substitutions.
        show_insertions: Include insertions.
        show_deletions: Include deletions.
        top_k: Include only this many errors of each kind.
    """
    kinds = zip(("SUBSTITUTIONS", "INSERTIONS", "DELETIONS"), (show_substitutions, show_insertions, show_deletions),
                collect_error_counts(output))
    text = "\n".join([f"=== {title} ===\n{_ranking(errors, top_k)}" for title, show, errors in kinds if show])
    return text[:-1] if text[-1:] == "\n" else text


settle(globals())
