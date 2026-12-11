"""Price Ticks Converter (exact decimal <-> integer ticks).

Source: https://algo.monster/problems/quant_ps_price_ticks (C++ original)

Problem
-------
Input: tick_size (a decimal string with D decimals), command count, commands.

    TICKS price        n if price == n * tick exactly, else OFF_TICK
    PRICE n            n * tick printed with exactly D decimals
    ROUND price mode   "ticks price" for DOWN/BUY (floor), UP/SELL (ceil),
                       or NEAREST_EVEN (ties go to the even tick count)

Prices may be negative (Part 3) with up to 9+9 digits. Zero never prints a
sign. No floats and no `decimal` module.

C++ -> Python
-------------
`0.29 / 0.01 == 28.999999999999996` in both languages. Python ints are
unbounded, so scaling both numbers to a common power of ten and using `//`
(floor division, which already rounds toward -inf for negatives, unlike
C++'s truncating `/`) solves it in a few lines. In production, also consider
`decimal.Decimal` with an explicit quantize, or keep int ticks end to end.

Approach
--------
Parse "123.45" into (12345, 2). Scale price and tick to the same exponent,
so P and T are ints, and then lower = P // T, rem = P - lower*T. Everything is
O(digits).
"""

from __future__ import annotations

import sys


def _parse(s: str) -> tuple[int, int]:
    """'-190.105' -> (-190105, 3)"""
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    whole, _, frac = s.partition(".")
    v = int(whole + frac) if (whole + frac) else 0
    return (-v if neg else v), len(frac)


def process_commands(tick_size: str, commands: list[str]) -> list[str]:
    tnum, D = _parse(tick_size)

    def fmt(ticks: int) -> str:
        v = ticks * tnum  # scaled by 10^D
        sign = "-" if v < 0 else ""
        v = abs(v)
        whole, frac = divmod(v, 10**D)
        return f"{sign}{whole}" + (f".{frac:0{D}d}" if D else "")

    def scaled(price: str) -> tuple[int, int]:
        pnum, pd = _parse(price)
        s = max(pd, D)
        return pnum * 10 ** (s - pd), tnum * 10 ** (s - D)

    out: list[str] = []
    for line in commands:
        p = line.split()
        if p[0] == "TICKS":
            P, T = scaled(p[1])
            out.append(str(P // T) if P % T == 0 else "OFF_TICK")
        elif p[0] == "PRICE":
            out.append(fmt(int(p[1])))
        else:  # ROUND
            P, T = scaled(p[1])
            lower, rem = divmod(P, T)  # floor, and 0 <= rem < T
            mode = p[2]
            if rem == 0 or mode in ("DOWN", "BUY"):
                n = lower
            elif mode in ("UP", "SELL"):
                n = lower + 1
            else:  # NEAREST_EVEN
                if 2 * rem < T:
                    n = lower
                elif 2 * rem > T:
                    n = lower + 1
                else:
                    n = lower if lower % 2 == 0 else lower + 1
            out.append(f"{n} {fmt(n)}")
    return out


def solve(text: str) -> str:
    lines = text.splitlines()
    tick, n = lines[0].strip(), int(lines[1])
    return "".join(x + "\n" for x in process_commands(tick, lines[2 : 2 + n]))


SAMPLE_IN = """0.01
6
TICKS 190.10
TICKS 190.1
TICKS 190.105
TICKS 0.29
PRICE 19010
PRICE 5
"""
SAMPLE_OUT = """19010
19010
OFF_TICK
29
190.10
0.05
"""

# Own cases taken from the rules: banker's rounding, negative spreads, zero
# without a sign, D = 0.
EXTRA_CASES = [
    (
        "0.05\n2\nROUND 0.125 NEAREST_EVEN\nROUND 0.175 NEAREST_EVEN\n",
        "2 0.10\n4 0.20\n",
    ),
    (
        "0.01\n6\nROUND -190.104 DOWN\nROUND -190.104 UP\nPRICE -3\nTICKS -0.00\n"
        "ROUND -0.004 UP\nROUND -0.015 NEAREST_EVEN\n",
        "-19011 -190.11\n-19010 -190.10\n-0.03\n0\n0 0.00\n-2 -0.02\n",
    ),
    ("5\n2\nPRICE 38\nTICKS 190.0\n", "190\n38\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
