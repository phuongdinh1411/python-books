"""Large Number Arithmetic on decimal strings.

Source: https://algo.monster/problems/quant_ps_large_number_arithmetic (C++ original)

Problem
-------
Input: op (ADD | SUB | MUL), then a, then b, all canonical non-negative
decimal strings. Output the exact canonical result. SUB guarantees a >= b.
ADD/SUB take up to 10^5 digits, MUL up to 2000. You must work from the
digits: no `int(a)` on a whole operand.

C++ -> Python
-------------
In real Python you'd write `str(int(a) * int(b))`, because CPython ints are
arbitrary precision. They use 30-bit limbs, Karatsuba above ~70 limbs, and,
since 3.12, sub-quadratic str<->int conversion. (`sys.set_int_max_str_digits`
limits that conversion to 4300 digits by default, as a DoS guard.) This
exercise is the C++ reality, where nothing is built in. Grade-school
long multiplication is O(n*m).

Approach
--------
* ADD/SUB: walk both reversed digit lists with a carry or borrow, O(n).
* MUL: pack digits into base-10^4 limbs (4 digits at a time with ord()
  arithmetic, so it's still digit-built), schoolbook-multiply the limbs into
  int accumulators, then normalize carries. That's ~16x fewer inner steps than
  base 10 for 2000-digit operands, and Python ints can't overflow the
  accumulator. The C++ version needs 64-bit accumulators, which is the
  "32,805 overflows int16" warning in the statement.
"""

from __future__ import annotations

import sys

ZERO = ord("0")


def _digits(s: str) -> list[int]:
    return [ord(c) - ZERO for c in reversed(s)]  # least significant first


def _canon(rev: list[int]) -> str:
    while len(rev) > 1 and rev[-1] == 0:
        rev.pop()
    return "".join(chr(d + ZERO) for d in reversed(rev))


def add(a: str, b: str) -> str:
    x, y = _digits(a), _digits(b)
    out, carry = [], 0
    for i in range(max(len(x), len(y))):
        s = (x[i] if i < len(x) else 0) + (y[i] if i < len(y) else 0) + carry
        carry, d = divmod(s, 10)
        out.append(d)
    if carry:
        out.append(carry)
    return _canon(out)


def sub(a: str, b: str) -> str:
    x, y = _digits(a), _digits(b)
    out, borrow = [], 0
    for i in range(len(x)):
        d = x[i] - (y[i] if i < len(y) else 0) - borrow
        borrow = d < 0
        out.append(d + 10 if borrow else d)
    return _canon(out)


BASE, W = 10_000, 4


def _limbs(s: str) -> list[int]:
    limbs = []
    for end in range(len(s), 0, -W):
        v = 0
        for c in s[max(0, end - W) : end]:
            v = v * 10 + (ord(c) - ZERO)
        limbs.append(v)
    return limbs  # least significant first


def mul(a: str, b: str) -> str:
    if a == "0" or b == "0":
        return "0"
    x, y = _limbs(a), _limbs(b)
    acc = [0] * (len(x) + len(y))
    for i, xi in enumerate(x):
        if xi:
            for j, yj in enumerate(y):
                acc[i + j] += xi * yj
    carry = 0
    for k in range(len(acc)):
        carry, acc[k] = divmod(acc[k] + carry, BASE)
    while len(acc) > 1 and acc[-1] == 0:
        acc.pop()
    return str(acc[-1]) + "".join(f"{limb:04d}" for limb in reversed(acc[:-1]))


def compute(op: str, a: str, b: str) -> str:
    return {"ADD": add, "SUB": sub, "MUL": mul}[op](a, b)


def solve(text: str) -> str:
    op, a, b = (line.strip() for line in text.splitlines()[:3])
    return compute(op, a, b) + "\n"


SAMPLE_IN = """ADD
12345678901234567890
987654321
"""
SAMPLE_OUT = """12345678902222222211
"""

EXTRA_CASES = [
    ("SUB\n1000000\n1\n", "999999\n"),
    ("SUB\n5\n5\n", "0\n"),
    ("MUL\n" + "9" * 405 + "\n" + "9" * 405 + "\n", str(int("9" * 405) ** 2) + "\n"),
    ("MUL\n0\n123\n", "0\n"),
]

if __name__ == "__main__":
    sys.stdout.write(solve(sys.stdin.read()))
