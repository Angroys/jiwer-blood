# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""
One function for each measure: word error rate, match error rate, word information lost, word information preserved
and character error rate. To get several measures of the same sentences, call `process_words` or
`process_characters` once instead.

All functions take the reference sentence(s), the hypothesis sentence(s), and the transformations to apply to each.
"""
from typing import List, Union

from . import transforms as tr
from ._names import settle
from .process import _compare, _rates
from .transformations import cer_default, wer_default

__all__ = [
    "wer",
    "mer",
    "wil",
    "wip",
    "cer",
]


def wer(
    reference: Union[str, List[str]] = None,
    hypothesis: Union[str, List[str]] = None,
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
) -> float:
    """The word error rate (WER) of one or more hypothesis sentences."""
    return _rates(_compare(reference, hypothesis, reference_transform, hypothesis_transform, False)[0])[0]


def mer(
    reference: Union[str, List[str]] = None,
    hypothesis: Union[str, List[str]] = None,
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
) -> float:
    """The match error rate (MER) of one or more hypothesis sentences."""
    return _rates(_compare(reference, hypothesis, reference_transform, hypothesis_transform, False)[0])[1]


def wip(
    reference: Union[str, List[str]] = None,
    hypothesis: Union[str, List[str]] = None,
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
) -> float:
    """The word information preserved (WIP) by one or more hypothesis sentences."""
    return _rates(_compare(reference, hypothesis, reference_transform, hypothesis_transform, False)[0])[3]


def wil(
    reference: Union[str, List[str]] = None,
    hypothesis: Union[str, List[str]] = None,
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = wer_default,
) -> float:
    """The word information lost (WIL) by one or more hypothesis sentences."""
    return _rates(_compare(reference, hypothesis, reference_transform, hypothesis_transform, False)[0])[2]


def cer(
    reference: Union[str, List[str]] = None,
    hypothesis: Union[str, List[str]] = None,
    reference_transform: Union[tr.Compose, tr.AbstractTransform] = cer_default,
    hypothesis_transform: Union[tr.Compose, tr.AbstractTransform] = cer_default,
) -> float:
    """The character error rate (CER) of one or more hypothesis sentences."""
    return _rates(_compare(reference, hypothesis, reference_transform, hypothesis_transform, False)[0])[0]


settle(globals())
