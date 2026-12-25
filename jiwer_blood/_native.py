"""The calls into _core.dylib, which is written in Blood (see ../src)."""
import ctypes
import mmap
import os
import sys
import unicodedata

from ._unicode import VERSIONS

_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_core.dylib")
# Short calls keep the interpreter lock, because releasing it costs more than they take. Long ones release it.
_short, _long = ctypes.PyDLL(_path), ctypes.CDLL(_path)
_LONG = 20000
_text, _ptr, _len, _i64, _u64 = ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int64, ctypes.c_uint64


def _bind(name, *args):
    pair = []
    for lib in (_short, _long):
        f = getattr(lib, name)
        f.argtypes, f.restype = args, _i64
        pair.append(f)
    return pair


_compare = _bind("jw_compare", _text, _len, _text, _len, _text, _len, _text, _len, _u64, _u64, _u64, _u64,
                 _ptr, _len, _ptr, _len, _ptr, _len)
_compare_ids = _bind("jw_compare_ids", _text, _len, _u64, _u64, _ptr, _len, _ptr, _len)
_apply = _bind("jw_apply", _text, _len, _text, _len, _u64, _u64, _ptr, _len, _ptr, _len)
_punctuation = _bind("jw_punctuation", _u64, _ptr, _len)[0]
_draw = _bind("jw_draw", _text, _len, _text, _len, _u64, _u64, _u64, _i64, ctypes.c_uint32, _ptr, _len)

_SEPARATOR, _UNEVEN, _ROOM, _ODD = 2, 3, 4, 5
_Stats = _i64 * 9
_seed = int.from_bytes(os.urandom(8), "little")
_version = VERSIONS.index(unicodedata.unidata_version) if unicodedata.unidata_version in VERSIONS else None

# What matters about the steps of a program: it changes case, once or more often; it asks what kind of character
# something is; it adds text that is not ASCII.
CASED, KINDS, RECASED, WIDE = 1, 2, 4, 8
WORDS, CHARS = 1, 2
LOWER, UPPER = b"\5", b"\6"

# Spare buffers. list.pop and list.append are atomic, so threads never share one.
_TEXT_ROOM, _NUM_ROOM = 2048, 2048
_pool = []


def _buffers():
    try:
        return _pool.pop()
    except IndexError:
        return _Stats(), ctypes.create_string_buffer(_TEXT_ROOM), (ctypes.c_int32 * _NUM_ROOM)()


def _buffer(size):
    """`size` bytes. ctypes clears its buffers and so uses all of their memory; the pages of a map cost nothing
    until something is written to them, so a large buffer may be larger than necessary."""
    if size < 1 << 18:
        return ctypes.create_string_buffer(size)
    return (ctypes.c_char * size).from_buffer(mmap.mmap(-1, size))


def _refused():
    message = _short.blood_last_trap_msg
    message.restype = ctypes.c_char_p
    return RuntimeError(f"jiwer_blood: the Blood library stopped: {(message() or b'').decode('utf-8', 'replace')}")


def _encode(text):
    try:
        return text.encode()
    except UnicodeEncodeError:
        return text.encode("utf-8", "surrogatepass")


def _pack(texts, odd):
    """The texts in one bytes object. `odd` says that one of them holds NUL, which otherwise separates them."""
    return b"\xff".join(map(_encode, texts)) if odd else _encode("\0".join(texts))


def _unpack(data, odd):
    if odd:
        return [str(part, "utf-8", "surrogatepass") for part in data.split(b"\xff")]
    return str(data, "utf-8", "surrogatepass").split("\0")


def _ready(texts, steps, traits, odd):
    """(encoded texts, steps left to do), or None if the library cannot do these steps on these texts."""
    if not traits:
        return _pack(texts, odd), steps
    joined = "" if odd else "\0".join(texts)
    if (traits & WIDE or not (all(map(str.isascii, texts)) if odd else joined.isascii())):
        # Python knows the case mappings of all characters, the library those of ASCII.
        if traits & CASED:
            case, steps = steps[:1], steps[1:]
            if case == LOWER:
                change = str.lower
            elif case == UPPER:
                change = str.upper
            else:
                return None
            if traits & (RECASED | WIDE):
                return None
            if odd:
                texts = list(map(change, texts))
            else:
                joined = change(joined)
        if traits & KINDS and _version is None:
            return None
    return (_pack(texts, True) if odd else _encode(joined)), steps


def compare(refs, hyps, ref_program, hyp_program, want):
    """Compares lists of str. A program is (steps, traits, WORDS or CHARS).

    Returns (stats, references, hypotheses, chunks, chunks of each pair), only stats without `want`, a pair of
    lengths if the numbers of sentences differ, or None if the library cannot run these programs."""
    odd = False
    by_char = ref_program[2] == CHARS
    while True:
        a = _ready(refs, ref_program[0], ref_program[1], odd)
        b = _ready(hyps, hyp_program[0], hyp_program[1], odd)
        if a is None or b is None:
            return None
        (a, x), (b, y) = a, b
        flags = by_char | want << 1 | (0xFF00 if odd else 0) | (_version or 0) << 16
        size = len(a) + len(b)
        spare = stats, texts, nums = _buffers()
        room, places = _TEXT_ROOM, _NUM_ROOM
        f = _compare[size > _LONG]
        if want and size > 300:
            room, places = size + 65, (size if by_char else size // 2 + len(refs) * 2) * 5 + len(refs) + 16
            texts, nums = _buffer(room), _buffer(places * 4)
        elif not want:
            texts = nums = None
            room = places = 0
        while True:
            got = f(a, len(a), b, len(b), x, len(x), y, len(y), len(refs), len(hyps), flags, _seed,
                    stats, 9, texts, room, nums, places)
            if got != _ROOM:
                break
            room, places = stats[7] + stats[8], stats[6] + len(refs) + 1
            texts, nums = _buffer(room), _buffer(places * 4)
        counts = stats[:]
        try:
            if got == 1:
                if not want:
                    return counts
                sentences = _unpack(ctypes.string_at(texts, counts[7] + counts[8]), odd)
                k, n = counts[6], len(sentences) // 2
                ops = nums[:k + n] if nums is spare[2] else memoryview(nums).cast("B").cast("i")[:k + n].tolist()
                counts_of = ops[k:]
                del ops[k:]
                return counts, sentences[:n], sentences[n:], ops, counts_of
        finally:
            _pool.append(spare)
        if got == _UNEVEN:
            return tuple(counts[:2])
        if got != _SEPARATOR or odd:
            raise _refused()
        odd = True


def compare_ids(ids, count, symbols, want):
    """Compares sentences of numbers: (stats, chunks, chunks of each pair)."""
    places = 5 * (len(ids) - 2 * count) + count + 1 if want else 0
    stats, data = _Stats(), ids.tobytes()
    nums = _buffer(places * 4) if want else None
    f = _compare_ids[len(ids) > _LONG // 4]
    if f(data, len(ids), count, symbols, stats, 9, nums, places) != 1:
        raise _refused()
    counts = stats[:]
    if not want:
        return counts, None, None
    ops, k = memoryview(nums).cast("B").cast("i"), counts[6]
    return counts, ops[:k].tolist(), ops[k:k + count].tolist()


def apply(texts, steps, traits=0, lone=False, words=False):
    """Runs steps on a list of str and returns the list of results, or None if the library cannot."""
    odd = False
    while True:
        ready = _ready(texts, steps, traits, odd)
        if ready is None:
            return None
        data, left = ready
        flags = lone | words << 1 | (0xFF00 if odd else 0) | (_version or 0) << 16
        spare = stats, out, _ = _buffers()
        room = _TEXT_ROOM
        if len(data) > _TEXT_ROOM:
            room = len(data) + len(data) // 2
            out = _buffer(room)
        while True:
            got = _apply[len(data) > _LONG](data, len(data), left, len(left), len(texts), flags, stats, 9, out, room)
            if got != _ROOM:
                break
            room = stats[1]
            out = _buffer(room)
        count, size = stats[0], stats[1]
        result = _unpack(ctypes.string_at(out, size), odd) if got == 1 and count else []
        _pool.append(spare)
        if got == 1:
            return result
        if got != _SEPARATOR or odd:
            raise _refused()
        odd = True


def punctuation():
    """All punctuation characters of this Python's Unicode version."""
    if _version is None:
        return {c for c in map(chr, range(sys.maxunicode + 1)) if unicodedata.category(c)[0] == "P"}
    out = ctypes.create_string_buffer(1 << 14)
    got = _punctuation(_version, out, len(out))
    if not 1 < got <= len(out):
        raise _refused()
    return set(str(out.raw[:got - 1], "utf-8"))


def draw(nums, words, count, by_char, line):
    """The drawing of `count` sentences, or None if an index is negative."""
    limited = line is not None
    data = nums.tobytes()
    odd = False
    room = max(4096, 6 * len(words) + 4 * sum(map(len, words)) + 64 * count)
    while True:
        text = _pack(words, odd)
        out = _buffer(room)
        size = len(data) + len(text)
        got = _draw[size > _LONG](data, len(nums), text, len(text), count, len(words), by_char | (0xFF00 if odd else 0),
                                  line if limited else 0, limited, out, room)
        if got == -_ODD:
            return None
        if got == -_SEPARATOR and not odd:
            odd = True
        elif got < 1:
            raise _refused()
        elif got - 1 > room:
            room = got - 1
        else:
            return str(ctypes.string_at(out, got - 1), "utf-8", "surrogatepass")
