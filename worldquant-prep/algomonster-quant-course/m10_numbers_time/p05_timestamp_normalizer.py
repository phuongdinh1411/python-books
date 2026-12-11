"""Timestamp Normalizer.

Source: https://algo.monster/problems/quant_ps_timestamp_normalizer (C++ original)

Problem
-------
Normalize stamps to int nanoseconds since the epoch (UTC):

    1792416600000000000ns | 1792416600000250us |
    YYYY-MM-DDTHH:MM:SS[.f{1,9}](Z | +hh:mm | -hh:mm)

    EV src stamp     print "src t" with t = stamp + offset[src]; print
                     "OUT_OF_ORDER src line" if t < that source's max so far
                     (the max is not lowered)
    OFFSET src ns    replace src's clock offset
    MERGE            "MERGE n", then the buffered events sorted by
                     (t, src, line) as "t src line"

No date library: compute the days from the civil date.

C++ -> Python
-------------
`datetime.fromisoformat` parses this format in 3.11+, but `datetime` only
has microsecond precision, so the nanosecond fraction is lost. That's the
real reason pandas has its own `Timestamp` (int64 ns) and NumPy has
`datetime64[ns]`. Here we do the integer math ourselves, Howard Hinnant's
`days_from_civil`, the same algorithm behind C++20 `<chrono>`.

Approach
--------
days_from_civil is O(1). MERGE sorts the buffer, O(k log k).
"""

from __future__ import annotations

import sys

NS = 1_000_000_000


def days_from_civil(y: int, m: int, d: int) -> int:
    y -= m <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def parse_stamp(s: str) -> int:
    if s.endswith("ns"):
        return int(s[:-2])
    if s.endswith("us"):
        return int(s[:-2]) * 1000
    y, mo, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
    hh, mm, ss = int(s[11:13]), int(s[14:16]), int(s[17:19])
    rest = s[19:]
    frac_ns = 0
    if rest.startswith("."):
        j = 1
        while j < len(rest) and rest[j].isdigit():
            j += 1
        digits = rest[1:j]
        frac_ns = int(digits.ljust(9, "0"))
        rest = rest[j:]
    local = (days_from_civil(y, mo, d) * 86400 + hh * 3600 + mm * 60 + ss) * NS + frac_ns
    if rest == "Z":
        return local
    sign = 1 if rest[0] == "+" else -1
    zone = (int(rest[1:3]) * 3600 + int(rest[4:6]) * 60) * NS
    return local - sign * zone  # +hh:mm is ahead of UTC, so subtract it


def process_commands(commands: list[str]) -> list[str]:
    offset: dict[str, int] = {}
    max_seen: dict[str, int] = {}
    buffer: list[tuple[int, str, int]] = []
    out: list[str] = []
    for lineno, line in enumerate(commands, 1):
        p = line.split()
        if p[0] == "EV":
            src = p[1]
            t = parse_stamp(p[2]) + offset.get(src, 0)
            out.append(f"{src} {t}")
            if src in max_seen and t < max_seen[src]:
                out.append(f"OUT_OF_ORDER {src} {lineno}")
            else:
                max_seen[src] = t
            buffer.append((t, src, lineno))
        elif p[0] == "OFFSET":
            offset[p[1]] = int(p[2])
        else:  # MERGE
            out.append(f"MERGE {len(buffer)}")
            out += [f"{t} {src} {ln}" for t, src, ln in sorted(buffer)]
            buffer.clear()
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    n = int(lines[0])
    return "".join(x + "\n" for x in process_commands(lines[1 : 1 + n]))


SAMPLE_IN = """7
EV EXCH 2026-10-19T09:30:00-04:00
EV FEED 1792416600000000000ns
EV GW 1792416600000250us
EV EXCH 2026-10-19T09:30:00.000250001-04:00
EV LDN 2026-10-19T14:30:00.0002+01:00
EV REF 2026-10-19T13:30:00.000000001Z
EV FEED 1792416600000250001ns
"""
SAMPLE_OUT = """EXCH 1792416600000000000
FEED 1792416600000000000
GW 1792416600000250000
EXCH 1792416600000250001
LDN 1792416600000200000
REF 1792416600000000001
FEED 1792416600000250001
"""

# Own case: an offset that steps the clock back; MERGE ties sort by source
# name; the limits of the range.
EXTRA_CASES = [
    (
        "6\nEV A 100ns\nOFFSET A -50\nEV A 120ns\nEV CME2 70ns\nEV CME 70ns\nMERGE\n",
        "A 100\nA 70\nOUT_OF_ORDER A 3\nCME2 70\nCME 70\nMERGE 4\n70 A 3\n70 CME 5\n70 CME2 4\n100 A 1\n",
    ),
    (
        "2\nEV X 1900-01-01T00:00:00Z\nEV X 2199-12-31T23:59:59.999999999Z\n",
        "X -2208988800000000000\nX 7258118399999999999\n",
    ),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
