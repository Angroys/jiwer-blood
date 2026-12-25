"""Writes src/tables.blood: which characters are punctuation or alphanumeric, for each Unicode version.

    gen.py PYTHON...     one interpreter for each Unicode version (CPython 3.8, 3.9, 3.11 to 3.15)
"""
import os
import subprocess
import sys

DUMP = ("import sys, unicodedata as u; sys.stdout.buffer.write(u.unidata_version.encode() + b'\\n' + bytes("
        "(u.category(chr(c))[0] == 'P') | (chr(c).isalnum() or c == 95) << 1 for c in range(0x110000)))")
versions, index, pages = [], [], {}
for python in sys.argv[1:]:
    version, data = subprocess.run([python, "-I", "-c", DUMP], stdout=subprocess.PIPE, check=True).stdout.split(b"\n", 1)
    assert len(data) == 0x110000
    versions.append(version.decode())
    index += [pages.setdefault(data[p:p + 256], len(pages)) for p in range(0, 0x110000, 256)]


def array(name, kind, values):
    rows = "".join("    " + ", ".join(map(str, values[i:i + 32])) + ",\n" for i in range(0, len(values), 32))
    return f"priv const {name}: [{kind}; {len(values)}] = [\n{rows}]\n"


here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
with open(os.path.join(here, "src", "tables.blood"), "w") as f:
    f.write("/// Written by tools/gen.py from Unicode character data (Unicode licence); do not edit.\n"
            "/// Bit 0: punctuation. Bit 1: a letter, a digit or `_`. One index per Unicode version, shared pages.\n"
            "namespace wer\n\n" + array("PAGE_OF", "u16", index) + "\n"
            + array("PAGES", "u8", [b for page in pages for b in page]))
with open(os.path.join(here, "jiwer_blood", "_unicode.py"), "w") as f:
    f.write(f"# Written by tools/gen.py: the Unicode versions the library has tables for, in order.\nVERSIONS = {tuple(versions)!r}\n")
print(versions, len(pages), "pages")
