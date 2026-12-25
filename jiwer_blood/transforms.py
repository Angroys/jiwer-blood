# jiwer-blood: a rebuild of JiWER 4.0.0 (Copyright 2018 - present 8x8, Inc.) in the Blood language.
# Licensed under the Apache License, Version 2.0; see LICENSE.
"""
Building blocks that turn input text into the lists of words or characters that are compared.

A pipeline for word error rates ends with `ReduceToListOfListOfWords`, one for character error rates with
`ReduceToListOfListOfChars`. A chain of these transformations runs in one call of the Blood library; your own
transformations can stand anywhere in the chain.
"""
import re
import string
from struct import pack
from typing import Iterable, List, Mapping, Union

from . import _native
from ._names import settle

__all__ = [
    "AbstractTransform",
    "Compose",
    "ExpandCommonEnglishContractions",
    "RemoveEmptyStrings",
    "ReduceToListOfListOfWords",
    "ReduceToListOfListOfChars",
    "ReduceToSingleSentence",
    "RemoveKaldiNonWords",
    "RemoveMultipleSpaces",
    "RemovePunctuation",
    "RemoveSpecificWords",
    "RemoveWhiteSpace",
    "Strip",
    "SubstituteRegexes",
    "SubstituteWords",
    "ToLowerCase",
    "ToUpperCase",
]

_STR = {str}


class AbstractTransform(object):
    """The base class of all transformations. Override `process_string`, `process_list` or both."""

    def __call__(self, sentences: Union[str, List[str]]):
        """Transforms one string or a list of strings."""
        if isinstance(sentences, str):
            return self.process_string(sentences)
        if isinstance(sentences, list):
            return self.process_list(sentences)
        raise ValueError(f"input {sentences} was expected to be a string or list of strings")

    def process_string(self, s: str):
        raise NotImplementedError()

    def process_list(self, inp: List[str]):
        return [self.process_string(s) for s in inp]


class Compose(object):
    """
    Applies transformations one after the other.

        jiwer.Compose([jiwer.RemoveMultipleSpaces(), jiwer.ReduceToListOfListOfWords()])
    """

    def __init__(self, transforms: List[AbstractTransform]):
        """
        Args:
            transforms: The transformations, in order.
        """
        self.transforms = transforms

    def __call__(self, text):
        return _apply(self.transforms, text)


def _apply(transforms, text):
    """Applies transformations in order, neighbours that the library knows together."""
    waiting = []
    for transform in transforms:
        part = _part(transform)
        if part is None:
            if waiting:
                text = _run(waiting, text)
                waiting = []
            text = transform(text)
            continue
        waiting.append((transform, part))
        if part[2]:
            text = _run(waiting, text)
            waiting = []
    return _run(waiting, text) if waiting else text


def _run(waiting, text):
    """Applies known transformations, in one call if there are several and the input is plain text."""
    if len(waiting) > 1:
        lone = type(text) is str
        if lone or type(text) is list and set(map(type, text)) == _STR:
            steps, traits, end = _chain([part for _, part in waiting])
            got = _native.apply([text] if lone else text, steps, traits, lone, end == _native.WORDS)
            if got is not None:
                if end == _native.WORDS:
                    return [s.split(" ") if s else [] for s in got] or [[]]
                if end:
                    return list(map(list, got)) or [[]]
                return got[0] if lone else got
    for transform, _ in waiting:
        text = transform(text)
    return text


def _chain(parts):
    """The parts as one program: (steps, traits, end)."""
    traits = 0
    for part in parts:
        if part[1]:
            traits |= part[1] | (_native.RECASED if traits & part[1] & _native.CASED else 0)
    return b"".join([part[0] for part in parts]), traits, parts[-1][2]


def _tail(transform):
    """The transformations of a pipeline, how many the caller has to apply, and a program for the rest.

    The program is None if the library cannot do the end of the pipeline."""
    transforms = transform.transforms if type(transform) is Compose else [transform]
    if type(transforms) is not list:
        return [transform], 1, None
    parts = []
    for t in reversed(transforms):
        part = _part(t)
        if part is None or (part[2] == 0) == (not parts):
            break
        parts.append(part)
    if not parts:
        return [transform], 1, None
    parts.reverse()
    return transforms, len(transforms) - len(parts), _chain(parts)


# Up to this length, a call of `re` for one str is faster than a call of the library.
_SHORT = 250


def _one(transform, s):
    """One known transformation of one str by the library, or None."""
    if type(s) is not str:
        return None
    part = _part(transform)
    if part is not None:
        got = _native.apply([s], part[0], part[1], True)
        if got is not None:
            return got[0]
    return None


def _many(transform, texts):
    """One known transformation of a list, in one call if it holds plain text only."""
    if type(texts) is list and set(map(type, texts)) == _STR:
        part = _part(transform)
        if part is not None:
            got = _native.apply(texts, part[0], part[1])
            if got is not None:
                return got
    return list(map(transform.process_string, texts))


class BaseRemoveTransform(AbstractTransform):
    """Replaces each of some tokens, one after the other."""

    def __init__(self, tokens_to_remove: Iterable[str], replace_token=""):
        self.tokens_to_remove = tokens_to_remove
        self.replace_token = replace_token

    def process_string(self, s: str):
        for token in self.tokens_to_remove:
            s = s.replace(token, self.replace_token)
        return s


class ReduceToListOfListOfWords(AbstractTransform):
    """
    Splits each sentence into its words: `["hi", "this is it"]` gives `[["hi"], ["this", "is", "it"]]`.
    An empty sentence gives an empty list, and an empty list gives `[[]]`.
    """

    def __init__(self, word_delimiter: str = " "):
        """
        Args:
            word_delimiter: The text between words.
        """
        self.word_delimiter = word_delimiter

    def process_string(self, s: str):
        return [[w for w in s.split(self.word_delimiter) if w]]

    def process_list(self, inp: List[str]):
        if type(self).process_string is not ReduceToListOfListOfWords.process_string:
            return [self.process_string(s)[0] for s in inp] or [[]]
        delimiter = self.word_delimiter
        return [[w for w in s.split(delimiter) if w] for s in inp] or [[]]


class ReduceToListOfListOfChars(AbstractTransform):
    """Splits each sentence into its characters: `["hi", "a b"]` gives `[["h", "i"], ["a", " ", "b"]]`."""

    def process_string(self, s: str):
        return [list(s)]

    def process_list(self, inp: List[str]):
        return [self.process_string(s)[0] for s in inp] or [[]]


class ReduceToSingleSentence(AbstractTransform):
    """
    Joins all sentences that are not empty: `["hi", "this is it"]` gives `["hi this is it"]`.
    Useful when the numbers of reference and hypothesis sentences differ. The order of the sentences then
    matters for the result.
    """

    def __init__(self, word_delimiter: str = " "):
        """
        Args:
            word_delimiter: The text to put between sentences.
        """
        self.word_delimiter = word_delimiter

    def process_string(self, s: str):
        return s

    def process_list(self, inp: List[str]):
        full = [s for s in inp if len(s)]
        return [format(self.word_delimiter).join(full)] if full else []


class SubstituteRegexes(AbstractTransform):
    r"""
    Replaces matches of regular expressions, in the syntax of Python's `re` and evaluated by it.

        jiwer.SubstituteRegexes({r"doom": r"sacr", r"\b(\w+)ed\b": r"\1"})("is the world doomed or loved?")
        # is the world sacr or lov?
    """

    def __init__(self, substitutions: Mapping[str, str]):
        """
        Args:
            substitutions: The replacement of each expression, as for `re.sub`.
        """
        self.substitutions = substitutions

    def process_string(self, s: str):
        for pattern, replacement in self.substitutions.items():
            s = re.sub(pattern, replacement, s)
        return s


class SubstituteWords(AbstractTransform):
    """
    Replaces whole words: `{"foo": "bar"}` changes `foo` but not `foobar`.

        jiwer.SubstituteWords({"pretty": "awesome", "you": "i", "'re": " am"})("you're pretty")  # i am awesome
    """

    def __init__(self, substitutions: Mapping[str, str]):
        """
        Args:
            substitutions: The replacement of each word.
        """
        self.substitutions = substitutions

    def process_string(self, s: str):
        long = type(s) is str and len(s) * (1 + len(self.substitutions) // 4) >= _SHORT
        got = _one(self, s) if long else None
        if got is None:
            got = s
            for word, replacement in self.substitutions.items():
                got = re.sub(rf"\b{re.escape(word)}\b", replacement, got)
        return got

    def process_list(self, inp: List[str]):
        return _many(self, inp)


class RemoveSpecificWords(SubstituteWords):
    """
    Puts a space in place of each of some words. Use `RemoveMultipleSpaces`, `Strip` and `RemoveEmptyStrings`
    after it.
    """

    def __init__(self, words_to_remove: List[str]):
        """
        Args:
            words_to_remove: The words to remove.
        """
        super().__init__(dict.fromkeys(words_to_remove, " "))


class RemoveWhiteSpace(BaseRemoveTransform):
    """
    Removes ASCII white space, spaces included. With `replace_by_space=True` each white space character
    becomes a space instead, so that the text can still be split into words.
    """

    def __init__(self, replace_by_space: bool = False):
        """
        Args:
            replace_by_space: Put a space in place of each white space character.
        """
        super().__init__(list(string.whitespace), replace_token=" " if replace_by_space else "")

    def process_list(self, inp: List[str]):
        if type(inp) is list and set(map(type, inp)) == _STR and _part(self):
            # Six replacements in one long str are faster than any call for each sentence.
            got = self.process_string("\0".join(inp)).split("\0")
            if len(got) == len(inp):
                return got
        return super().process_list(inp)


_punctuation = _all_punctuation = None


def _get_punctuation_characters():
    """The set of all characters whose Unicode category starts with P."""
    global _punctuation, _all_punctuation
    if _punctuation is None:
        characters = _native.punctuation()
        _all_punctuation = frozenset(characters)
        _punctuation = characters
    return _punctuation


class RemovePunctuation(BaseRemoveTransform):
    """Removes all characters whose Unicode category starts with P: `"hello. goodbye!"` gives `"hello goodbye"`."""

    def __init__(self):
        super().__init__(_get_punctuation_characters())

    def process_string(self, s: str):
        got = _one(self, s) if s else None
        return super().process_string(s) if got is None else got

    def process_list(self, inp: List[str]):
        return _many(self, inp)


class RemoveMultipleSpaces(AbstractTransform):
    """Puts one space in place of two or more white space characters in a row."""

    def process_string(self, s: str):
        got = _one(self, s) if type(s) is str and len(s) >= _SHORT else None
        return re.sub(r"\s\s+", " ", s) if got is None else got

    def process_list(self, inp: List[str]):
        return _many(self, inp)


class Strip(AbstractTransform):
    """Removes white space at both ends."""

    def process_string(self, s: str):
        return s.strip()

    def process_list(self, inp: List[str]):
        return [s.strip() for s in inp] if _part(self) else super().process_list(inp)


class RemoveEmptyStrings(AbstractTransform):
    """Drops the strings of a list that are empty or white space. A single string is stripped."""

    def process_string(self, s: str):
        return s.strip()

    def process_list(self, inp: List[str]):
        return [s for s in inp if self.process_string(s) != ""]


_CONTRACTIONS = (
    ("won't", "will not"), ("can't", "can not"), ("let's", "let us"), ("n't", " not"), ("'re", " are"), ("'s", " is"),
    ("'d", " would"), ("'ll", " will"), ("'t", " not"), ("'ve", " have"), ("'m", " am"),
)


class ExpandCommonEnglishContractions(AbstractTransform):
    """
    Writes common contractions out: `won't` as `will not`, `can't` as `can not`, `let's` as `let us`, and the
    endings `n't`, `'re`, `'s`, `'d`, `'ll`, `'t`, `'ve`, `'m` as `not`, `are`, `is`, `would`, `will`, `not`,
    `have`, `am`.
    """

    def process_string(self, s: str):
        if type(s) is str and "'" not in s:
            return s
        got = _one(self, s)
        if got is None:
            got = s
            for short, full in _CONTRACTIONS:
                got = re.sub(short, full, got)
        return got

    def process_list(self, inp: List[str]):
        return _many(self, inp)


class ToLowerCase(AbstractTransform):
    """Makes every character lower case."""

    def process_string(self, s: str):
        return s.lower()

    def process_list(self, inp: List[str]):
        return [s.lower() for s in inp] if _part(self) else super().process_list(inp)


class ToUpperCase(AbstractTransform):
    """Makes every character upper case."""

    def process_string(self, s: str):
        return s.upper()

    def process_list(self, inp: List[str]):
        return [s.upper() for s in inp] if _part(self) else super().process_list(inp)


class RemoveKaldiNonWords(AbstractTransform):
    """Removes what stands between `[]` or `<>`, such as `[laugh]` and `<unk>`, together with the brackets."""

    def process_string(self, s: str):
        got = _one(self, s) if type(s) is str and len(s) >= _SHORT else None
        return re.sub(r"[<\[][^>\]]*[>\]]", "", s) if got is None else got

    def process_list(self, inp: List[str]):
        return _many(self, inp)


# ---- what the Blood library knows ----

def _text(s):
    """`s` as an argument of a step, or None if it is not plain text or holds the separator."""
    if type(s) is not str or "\0" in s:
        return None
    data = _native._encode(s)
    return pack("<I", len(data)) + data


def _space_part(t):
    if t.tokens_to_remove == _WHITE_SPACE and type(t.tokens_to_remove) is list:
        if t.replace_token == "":
            return b"\3\0", 0, 0
        if t.replace_token == " ":
            return b"\3\1", 0, 0
    return None


def _punctuation_part(t):
    if t.replace_token == "" and type(t.tokens_to_remove) is set and t.tokens_to_remove == _all_punctuation:
        return b"\4", _native.KINDS, 0
    return None


def _join_part(t):
    delimiter = _text(t.word_delimiter)
    return delimiter and (b"\12" + delimiter, 0 if t.word_delimiter.isascii() else _native.WIDE, 0)


def _words_part(t):
    return (b"", 0, _native.WORDS) if type(t.word_delimiter) is str and t.word_delimiter == " " else None


def _substitute_part(t):
    if type(t.substitutions) is not dict:
        return None
    parts = [b"\13" + pack("<I", len(t.substitutions))]
    traits = _native.KINDS
    for word, replacement in t.substitutions.items():
        a, b = _text(word), _text(replacement)
        # `re` gives a backslash in the replacement a meaning, and an empty word matches at every boundary.
        if not a or not b or not word or "\\" in replacement:
            return None
        parts += a, b
        if not replacement.isascii():
            traits |= _native.WIDE
    return b"".join(parts), traits, 0


_WHITE_SPACE = list(string.whitespace)
_PARTS = {
    RemoveMultipleSpaces: (b"\1", 0, 0),
    Strip: (b"\2", 0, 0),
    RemoveWhiteSpace: _space_part,
    RemovePunctuation: _punctuation_part,
    ToLowerCase: (_native.LOWER, _native.CASED, 0),
    ToUpperCase: (_native.UPPER, _native.CASED, 0),
    ExpandCommonEnglishContractions: (b"\7", 0, 0),
    RemoveKaldiNonWords: (b"\10", 0, 0),
    RemoveEmptyStrings: (b"\11", 0, 0),
    ReduceToSingleSentence: _join_part,
    SubstituteWords: _substitute_part,
    RemoveSpecificWords: _substitute_part,
    ReduceToListOfListOfWords: _words_part,
    ReduceToListOfListOfChars: (b"", 0, _native.CHARS),
}
_PARTS = {kind: (part, kind.process_string, kind.process_list) for kind, part in _PARTS.items()}


def _part(transform):
    """(steps, traits, end) of a transformation of this module, or None if it is another one or was changed."""
    kind = type(transform)
    known = _PARTS.get(kind)
    if known is None or kind.process_string is not known[1] or kind.process_list is not known[2]:
        return None
    own = transform.__dict__
    if own and ("process_string" in own or "process_list" in own):
        return None
    part = known[0]
    return part if type(part) is tuple else part(transform)


settle(globals())
