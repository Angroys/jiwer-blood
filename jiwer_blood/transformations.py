# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""Ready pipelines. Those with `contiguous` in their name join all sentences first, for inputs whose numbers of
reference and hypothesis sentences differ. Those with `standardize` also make text lower case, write contractions out
and remove non-words such as `<unk>`."""
from . import transforms as tr

__all__ = [
    "wer_default",
    "wer_contiguous",
    "wer_standardize",
    "wer_standardize_contiguous",
    "cer_default",
    "cer_contiguous",
]


def _words(*first, contiguous=False):
    joined = [tr.ReduceToSingleSentence()] if contiguous else []
    return tr.Compose([*first, tr.RemoveMultipleSpaces(), tr.Strip(), *joined, tr.ReduceToListOfListOfWords()])


def _standard():
    return (tr.ToLowerCase(), tr.ExpandCommonEnglishContractions(), tr.RemoveKaldiNonWords(),
            tr.RemoveWhiteSpace(replace_by_space=True))


wer_default = _words()
wer_contiguous = _words(contiguous=True)
wer_standardize = _words(*_standard())
wer_standardize_contiguous = _words(*_standard(), contiguous=True)
cer_default = tr.Compose([tr.Strip(), tr.ReduceToListOfListOfChars()])
cer_contiguous = tr.Compose([tr.Strip(), tr.ReduceToSingleSentence(), tr.ReduceToListOfListOfChars()])
