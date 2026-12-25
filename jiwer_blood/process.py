# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""Compares reference and hypothesis sentences: the alignment of their words or characters, and all measures."""
from array import array
from dataclasses import dataclass
from itertools import chain
from typing import Any, List, Union

from . import _native
from . import transforms as tr
from ._names import settle
from .transformations import cer_default, wer_default

__all__ = [
    "AlignmentChunk",
    "WordOutput",
    "CharacterOutput",
    "process_words",
    "process_characters",
]


@dataclass
class AlignmentChunk:
    """
    A part of the reference and the part of the hypothesis that it is aligned with.

    Attributes:
        type: `equal`, `substitute`, `insert` or `delete`
        ref_start_idx: index of the first reference word or character
        ref_end_idx: index after the last one
        hyp_start_idx: index of the first hypothesis word or character
        hyp_end_idx: index after the last one
    """

    type: str

    ref_start_idx: int
    ref_end_idx: int

    hyp_start_idx: int
    hyp_end_idx: int

    def __post_init__(self):
        if self.type == "replace":
            self.type = "substitute"
        elif self.type not in ("equal", "substitute", "insert", "delete"):
            raise ValueError("")
        for side in ("ref", "hyp"):
            start, end = getattr(self, side + "_start_idx"), getattr(self, side + "_end_idx")
            if start > end:
                raise ValueError(f"{side}_start_idx={start} is larger than {side}_end_idx={end}")


@dataclass
class WordOutput:
    """
    What `process_words` finds.

    Attributes:
        references: the words of each reference sentence
        hypotheses: the words of each hypothesis sentence
        alignments: the alignment of each pair of sentences
        wer: word error rate
        mer: match error rate
        wil: word information lost
        wip: word information preserved
        hits: number of correct words
        substitutions: number of substituted words
        insertions: number of inserted words
        deletions: number of deleted words
    """

    references: List[List[str]]
    hypotheses: List[List[str]]

    alignments: List[List[AlignmentChunk]]

    wer: float
    mer: float
    wil: float
    wip: float

    hits: int
    substitutions: int
    insertions: int
    deletions: int


@dataclass
class CharacterOutput:
    """
    What `process_characters` finds.

    Attributes:
        references: the characters of each reference sentence
        hypotheses: the characters of each hypothesis sentence
        alignments: the alignment of each pair of sentences
        cer: character error rate
        hits: number of correct characters
        substitutions: number of substituted characters
        insertions: number of inserted characters
        deletions: number of deleted characters
    """

    references: List[List[str]]
    hypotheses: List[List[str]]

    alignments: List[List[AlignmentChunk]]

    cer: float

    hits: int
    substitutions: int
    insertions: int
    deletions: int


def process_words(
    reference: Union[str, List[str]],
    hypothesis: Union[str, List[str]],
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
) -> WordOutput:
    """
    Aligns the words of one or more pairs of sentences and computes all measures.

    Args:
        reference: The reference sentence(s)
        hypothesis: The hypothesis sentence(s)
        reference_transform: The transformation(s) to apply to the reference string(s)
        hypothesis_transform: The transformation(s) to apply to the hypothesis string(s)

    Raises:
        ValueError: If the transformations do not give a list of lists of strings, or the numbers of
            reference and hypothesis sentences differ after them
    """
    stats, refs, hyps, alignments = _compare(reference, hypothesis, reference_transform, hypothesis_transform, True)
    hits, substitutions, deletions, insertions = stats[:4]
    return WordOutput(refs, hyps, alignments, *_rates(stats), hits, substitutions, insertions, deletions)


def process_characters(
    reference: Union[str, List[str]],
    hypothesis: Union[str, List[str]],
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = cer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = cer_default,
) -> CharacterOutput:
    """
    Aligns the characters of one or more pairs of sentences and computes the character error rate. Spaces count
    as characters, unless the transformations remove them.

    Args:
        reference: The reference sentence(s)
        hypothesis: The hypothesis sentence(s)
        reference_transform: The transformation(s) to apply to the reference string(s)
        hypothesis_transform: The transformation(s) to apply to the hypothesis string(s)
    """
    stats, refs, hyps, alignments = _compare(reference, hypothesis, reference_transform, hypothesis_transform, True)
    hits, substitutions, deletions, insertions = stats[:4]
    return CharacterOutput(refs, hyps, alignments, _rates(stats)[0], hits, substitutions, insertions, deletions)


def _plain(sentences):
    """The sentences as a list of str that the library can take, or None."""
    if type(sentences) is str:
        return [sentences]
    if type(sentences) is list:
        if not sentences:
            return [""]
        if set(map(type, sentences)) == {str}:
            return sentences
    return None


def _compare(reference, hypothesis, reference_transform, hypothesis_transform, want):
    """(stats, references, hypotheses, alignments); only stats matter without `want`."""
    # The library does as much of the end of both pipelines as it can, together with the comparison. What it
    # cannot do is done here first, the reference before the hypothesis.
    tail = tr._tail(reference_transform)
    refs, ref_program, ref_rest = _begin(reference, tail)
    if ref_program is None:
        refs = _checked(tr._apply(ref_rest, refs), "reference")
    if hypothesis_transform is not reference_transform or tail[1]:
        tail = tr._tail(hypothesis_transform)
    hyps, hyp_program, hyp_rest = _begin(hypothesis, tail)
    if ref_program and hyp_program and ref_program[2] == hyp_program[2]:
        if (want and len(refs) == len(hyps) > _BATCH
                and not (ref_program[0] + hyp_program[0]).translate(None, _KEEP_COUNT)):
            got = _batches(refs, hyps, ref_program, hyp_program)
        else:
            got = _native.compare(refs or [""], hyps or [""], ref_program, hyp_program, want)
            if got and len(got) == 2:
                raise _uneven(*got)
            if got and want:
                got = _objects(got, ref_program[2])
        if got:
            return got if want else (got, None, None, None)
    if ref_program:
        refs = _checked(tr._apply(ref_rest, refs), "reference")
    hyps = _checked(tr._apply(hyp_rest, hyps), "hypothesis")

    if len(refs) != len(hyps):
        raise _uneven(len(refs), len(hyps))
    words = list(chain.from_iterable(refs))
    words += chain.from_iterable(hyps)
    number = {word: i for i, word in enumerate(dict.fromkeys(words))}
    ids = array("I", [len(s) for s in refs] + [len(s) for s in hyps] + [number[w] for w in words])
    stats, ops, counts = _native.compare_ids(ids, len(refs), len(number), want)
    return stats, refs, hyps, _chunks(ops, counts) if want else None


# So many sentences go to the library at once, which keeps the memory for the texts in between small.
_BATCH = 2000
# The steps (see src/text.blood) that give one sentence for each sentence and have no arguments.
_KEEP_COUNT = bytes([1, 2, 4, 5, 6, 7, 8])


def _batches(refs, hyps, ref_program, hyp_program):
    total, all_refs, all_hyps, alignments = [0] * 9, [], [], []
    for at in range(0, len(refs), _BATCH):
        got = _native.compare(refs[at:at + _BATCH], hyps[at:at + _BATCH], ref_program, hyp_program, True)
        if got is None:
            return None
        stats, some_refs, some_hyps, some = _objects(got, ref_program[2])
        total = [a + b for a, b in zip(total, stats)]
        all_refs += some_refs
        all_hyps += some_hyps
        alignments += some
    return total, all_refs, all_hyps, alignments


def _objects(got, kind):
    """What the library gave for `want`, as lists of words or characters and chunks."""
    stats, refs, hyps, ops, counts = got
    if kind == _native.CHARS:
        refs, hyps = list(map(list, refs)), list(map(list, hyps))
    else:
        refs = [s.split(" ") if s else [] for s in refs]
        hyps = [s.split(" ") if s else [] for s in hyps]
    return stats, refs, hyps, _chunks(ops, counts)


def _begin(sentences, tail):
    """Applies the transformations that only Python can do: (sentences, program for the rest, the rest).

    The program is None if the library cannot do the rest, also because the sentences are not plain text."""
    transforms, start, program = tail
    if isinstance(sentences, str):
        sentences = [sentences]
    if start:
        sentences = tr._apply(transforms[:start], sentences)
        transforms = transforms[start:]
    if program and (type(sentences) is not list or sentences and set(map(type, sentences)) != _STR):
        program = None
    return sentences, program, transforms


_STR = {str}


def _uneven(refs, hyps):
    return ValueError(
        "After applying the transforms on the reference and hypothesis sentences, their lengths must match. "
        f"Instead got {refs} reference and {hyps} hypothesis sentences."
    )


def _checked(got, side):
    if not _is_list_of_list_of_strings(got):
        raise ValueError(
            f"After applying the transformation, each {side} should be a list of strings, with each string being a "
            "single word or character.Please ensure the given transformation reduces the input to a list of list "
            "strings."
        )
    return got


def _is_list_of_list_of_strings(x: Any):
    if not isinstance(x, list) or not all(isinstance(e, list) for e in x):
        return False
    return set(map(type, chain.from_iterable(x))) <= {str} or all(isinstance(s, str) for e in x for s in e)


_TYPES = ("equal", "substitute", "delete", "insert")


def _chunks(ops, counts, new=object.__new__):
    """The alignment of each pair. The library's numbers need none of the checks of AlignmentChunk()."""
    chunks = []
    add = chunks.append
    it = iter(ops)
    for kind, i1, i2, j1, j2 in zip(it, it, it, it, it):
        chunk = new(AlignmentChunk)
        chunk.type = _TYPES[kind]
        chunk.ref_start_idx = i1
        chunk.ref_end_idx = i2
        chunk.hyp_start_idx = j1
        chunk.hyp_end_idx = j2
        add(chunk)
    if len(counts) == 1:
        return [chunks]
    alignments = []
    at = 0
    for n in counts:
        alignments.append(chunks[at:at + n])
        at += n
    return alignments


def _rates(stats):
    """wer, mer, wil, wip"""
    hits, substitutions, deletions, insertions, refs, hyps = stats[:6]
    if refs == 0:
        # Silence: any word of the hypothesis is an error, and none at all is a perfect result.
        wer = insertions
        mer, wip = (1, 0) if hyps else (0, 1)
    else:
        wrong = float(substitutions + deletions + insertions)
        wer = wrong / refs
        mer = wrong / (refs + insertions)
        wip = (hits / refs) * (hits / hyps) if hyps else 0
    return wer, mer, 1 - wip, wip


settle(globals())
