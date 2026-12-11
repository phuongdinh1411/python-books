"""Struct Layout and Padding.

Source: https://algo.monster/problems/quant_ps_struct_layout (C++ original)

Problem
-------
Model the x86-64 compiler's struct layout rules. Input: a line count, then
commands:

    STRUCT S k        followed by k field lines "type name" or "type name[N]"
    LAYOUT S          print every field and padding run of S
    REORDER S         lay S out with fields sorted by decreasing alignment
    ARRAY S n start   count cache lines touched by S[n] starting `start`
                      bytes past a 64-byte line boundary

Scalars: bool/char/int8/uint8 = 1, int16/uint16 = 2, int32/uint32/float = 4,
int64/uint64/double = 8, any pointer `T*` = 8. Alignment equals size. A field
can also be an earlier struct (size = its sizeof, align = its alignof), and
`[N]` multiplies size but keeps the element's alignment.

Rules: each field starts at the next multiple of its alignment, alignof(S) is
the maximum field alignment, sizeof(S) rounds the end up to alignof(S).

Output formats:
    layout S sizeof X alignof Y padding Z      (then field/pad lines)
    field offset size name
    pad offset size
    reorder S sizeof X alignof Y padding Z saved D
    array S count n start s bytes B lines L straddling K

C++ -> Python
-------------
`sizeof`/`alignof` become explicit arithmetic. The same arithmetic is what
`ctypes.Structure` and `struct.calcsize("@...")` do for you in Python.

Approach
--------
* layout: one pass, `off = round_up(off, align)`; record gaps as pads.
* reorder: Python's sort is stable, so `sorted(key=-align)` keeps declaration
  order among equal alignments.
* array: n can be 10^9, so don't loop. Lines = last_line - first_line + 1
  (the bytes are contiguous). An element straddles when its start offset mod
  64 is > 64 - size. Start offsets mod 64 repeat every 64 / gcd(size, 64)
  elements, so count one period and multiply.
"""

from __future__ import annotations

import math
import sys

SCALARS = {
    "bool": 1, "char": 1, "int8_t": 1, "uint8_t": 1,
    "int16_t": 2, "uint16_t": 2,
    "int32_t": 4, "uint32_t": 4, "float": 4,
    "int64_t": 8, "uint64_t": 8, "double": 8,
}  # fmt: skip


def _round_up(x: int, a: int) -> int:
    return (x + a - 1) // a * a


class Struct:
    def __init__(self, name: str, fields: list[tuple[str, int, int]]):
        self.name = name
        self.fields = fields  # (printed name, size, align)
        self.sizeof, self.alignof, self.regions = _place(fields)


def _place(fields):
    off, regions, align = 0, [], 1
    for name, size, a in fields:
        start = _round_up(off, a)
        if start > off:
            regions.append(("pad", off, start - off))
        regions.append(("field", start, size, name))
        off = start + size
        align = max(align, a)
    total = _round_up(off, align)
    if total > off:
        regions.append(("pad", off, total - off))
    return total, align, regions


def _field(type_name: str, name: str, structs: dict[str, Struct]) -> tuple[str, int, int]:
    if type_name.endswith("*"):
        size = align = 8
    elif type_name in SCALARS:
        size = align = SCALARS[type_name]
    else:
        s = structs[type_name]
        size, align = s.sizeof, s.alignof
    if "[" in name:
        size *= int(name[name.index("[") + 1 : -1])
    return name, size, align


def _block(head: str, s_name: str, sizeof: int, alignof: int, regions, fields) -> list[str]:
    padding = sizeof - sum(f[1] for f in fields)
    out = [f"{head} {s_name} sizeof {sizeof} alignof {alignof} padding {padding}"]
    for r in regions:
        out.append(f"field {r[1]} {r[2]} {r[3]}" if r[0] == "field" else f"pad {r[1]} {r[2]}")
    return out


def _array(s: Struct, n: int, start: int) -> str:
    size = s.sizeof
    total = n * size
    lines = (start + total - 1) // 64 - start // 64 + 1
    if size > 64:
        straddling = n
    else:
        period = 64 // math.gcd(size, 64)

        def count(m: int) -> int:  # straddlers among the first m elements
            return sum(1 for i in range(m) if (start + i * size) % 64 > 64 - size)

        full, rem = divmod(n, period)
        straddling = full * count(period) + count(rem)
    return f"array {s.name} count {n} start {start} bytes {total} lines {lines} straddling {straddling}"


def process_commands(commands: list[str]) -> list[str]:
    structs: dict[str, Struct] = {}
    out: list[str] = []
    i = 0
    while i < len(commands):
        parts = commands[i].split()
        i += 1
        if parts[0] == "STRUCT":
            name, k = parts[1], int(parts[2])
            fields = [_field(*commands[i + j].split(), structs) for j in range(k)]
            i += k
            structs[name] = Struct(name, fields)
        elif parts[0] == "LAYOUT":
            s = structs[parts[1]]
            out += _block("layout", s.name, s.sizeof, s.alignof, s.regions, s.fields)
        elif parts[0] == "REORDER":
            s = structs[parts[1]]
            fields = sorted(s.fields, key=lambda f: -f[2])
            size, align, regions = _place(fields)
            block = _block("reorder", s.name, size, align, regions, fields)
            block[0] += f" saved {max(0, s.sizeof - size)}"
            out += block
        elif parts[0] == "ARRAY":
            out.append(_array(structs[parts[1]], int(parts[2]), int(parts[3])))
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(line + "\n" for line in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """13
STRUCT MarketUpdate 4
uint64_t sequence
char symbol[8]
int64_t price
int32_t qty
LAYOUT MarketUpdate
STRUCT Tagged 5
bool is_bid
uint64_t sequence
char symbol[8]
int64_t price
int32_t qty
LAYOUT Tagged
"""
SAMPLE_OUT = """layout MarketUpdate sizeof 32 alignof 8 padding 4
field 0 8 sequence
field 8 8 symbol[8]
field 16 8 price
field 24 4 qty
pad 28 4
layout Tagged sizeof 40 alignof 8 padding 11
field 0 1 is_bid
pad 1 7
field 8 8 sequence
field 16 8 symbol[8]
field 24 8 price
field 32 4 qty
pad 36 4
"""

# Own cases: reorder saves 8 bytes; 40-byte elements from offset 0 -> 5 lines
# for 8 elements (320 bytes), and elements 1, 3, 4, 6 straddle.
EXTRA_CASES = [
    (
        "9\nSTRUCT T 5\nbool is_bid\nuint64_t sequence\nchar symbol[8]\nint64_t price\n"
        "int32_t qty\nREORDER T\nARRAY T 8 0\nARRAY T 1000000000 8\n",
        "reorder T sizeof 32 alignof 8 padding 3 saved 8\nfield 0 8 sequence\n"
        "field 8 8 price\nfield 16 4 qty\nfield 20 1 is_bid\nfield 21 8 symbol[8]\n"
        "pad 29 3\narray T count 8 start 0 bytes 320 lines 5 straddling 4\n"
        "array T count 1000000000 start 8 bytes 40000000000 lines 625000001 "
        "straddling 500000000\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
