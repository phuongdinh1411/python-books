"""Floating-Point Representation.

Source: https://algo.monster/courses/quant/quant_floating_point_representation
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Why is `0.1 + 0.2 != 0.3`? What's the precision of a double around a price
of 190.10, and why do trading systems avoid doubles for prices?"

Model
-----
* IEEE 754 **binary64**: 1 sign bit, 11 exponent bits (bias 1023), 52 stored
  fraction bits (plus an implicit leading 1, so 53 bits of precision). Value =
  (-1)^s x 1.f x 2^(e-1023). About 15-17 significant decimal digits.
* **Most decimals aren't representable**: 0.1 = 0x3FB999999999999A is the
  nearest binary value, slightly above 0.1. Every operation rounds to the
  nearest representable value (round-half-to-even by default), so errors
  accumulate.
* **ULP** (unit in the last place) scales with magnitude: ulp(190.10) =
  2^-45 ≈ 2.8e-14, and ulp(1e16) = 2. Above 2^53 (≈ 9.007e15) not every
  integer is representable, which matters for **nanosecond timestamps in
  doubles**: 1.7e18 ns has ulp 256 ns, so you lose sub-µs precision.
* Special values: ±0 (`-0.0 == 0.0` but has a sign, so `1/-0.0 = -inf`),
  ±inf, **NaN** (`NaN != NaN`; comparisons are false and NaN poisons
  min/max/sort), and subnormals (gradual underflow, which can be 10-100x slower
  on some CPUs; FTZ/DAZ flags turn them off).
* Pitfalls in trading code:
    - **comparing prices with `==`**: `price == 190.10` after arithmetic can
      fail, which causes duplicate price levels in a book keyed by double;
    - **rounding to ticks**: `round(px / 0.01) * 0.01` gives a binary value
      again (190.10 is still not exact);
    - **accumulation**: summing fills, PnL and notional in floats drifts;
      reconciliation against the exchange (decimal) fails by a cent;
    - **non-associativity** breaks reproducibility across SIMD/thread counts
      (lesson 5.6);
    - parse/format round-trip: use shortest round-trip printing (`repr`,
      `std::to_chars`) and 17 significant digits to guarantee it.
* Use doubles for **models and signals** (volatility, fair values,
  regressions), where relative error is fine. Use **integers in ticks** for
  prices, quantities and money (lesson 10.2).

C++ -> Python
-------------
* Python `float` *is* binary64. `float.hex()`, `math.ulp`, `math.nextafter`,
  `struct.pack('>d')` expose its bits, and `math.isclose(a, b, rel_tol, abs_tol)`
  is the right comparison. `decimal.Decimal` is decimal arithmetic (slow, but
  exact for decimal inputs), and `fractions.Fraction` is exact rational.
* `Decimal(0.1)` shows the exact binary value:
  0.1000000000000000055511151231257827021181583404541015625.
* `decompose` below splits a double into its fields.

Say it out loud
---------------
"A double has 53 bits of binary precision, so most decimal prices are
approximations, every operation rounds, and ULP grows with magnitude. Above
2^53 integers stop being exact, which is why ns timestamps don't go in doubles.
Prices and money are integer ticks; doubles are for models and are compared
with tolerances. Watch NaN and -0.0."

Checkpoint
----------
Q: Can a double represent every integer nanosecond timestamp in 2025?
A: No. Epoch ns ≈ 1.7e18 > 2^53 ≈ 9.0e15, so the spacing is 256 ns. Use int64
   nanoseconds.
"""

from __future__ import annotations

import math
import struct
from decimal import Decimal


def decompose(x: float) -> tuple[int, int, int]:
    """(sign, unbiased exponent, 52-bit fraction) of a binary64."""
    bits = struct.unpack(">Q", struct.pack(">d", x))[0]
    sign = bits >> 63
    exp = (bits >> 52) & 0x7FF
    frac = bits & ((1 << 52) - 1)
    return sign, exp - 1023, frac


def exact_value(x: float) -> str:
    return str(Decimal(x))


def double_spacing_at(x: float) -> float:
    return math.ulp(x)


def main() -> None:
    print("0.1 + 0.2 =", repr(0.1 + 0.2), "| == 0.3:", 0.1 + 0.2 == 0.3, "| isclose:", math.isclose(0.1 + 0.2, 0.3))
    print("0.1 exactly =", exact_value(0.1))
    print("0.1.hex() =", (0.1).hex(), "| fields:", decompose(0.1))
    for x in (190.10, 1e9, 2.0**53, 1.7e18):
        print(f"ulp({x:g}) = {double_spacing_at(x):g}")
    print("2**53 + 1 as float:", float(2**53 + 1) == 2**53)
    nan = float("nan")
    print("NaN == NaN:", nan == nan, "| max(1, nan):", max(1.0, nan), "| max(nan, 1):", max(nan, 1.0))
    print("-0.0 == 0.0:", -0.0 == 0.0, "| copysign(1, -0.0):", math.copysign(1, -0.0))
    total = 0.0
    for _ in range(10):
        total += 0.1
    print("adding 0.1 ten times:", repr(total))


def check() -> None:
    assert 0.1 + 0.2 != 0.3 and math.isclose(0.1 + 0.2, 0.3)
    assert decompose(1.0) == (0, 0, 0) and decompose(-2.0) == (1, 1, 0)
    assert decompose(0.1) == (0, -4, 0x999999999999A)
    assert exact_value(0.1).startswith("0.1000000000000000055511151231257827")
    assert math.ulp(2.0**53) == 2.0 and float(2**53 + 1) == 2.0**53
    assert math.ulp(1.7e18) == 256.0
    nan = float("nan")
    assert nan != nan and max(nan, 1.0) != max(nan, 1.0)  # NaN poisons comparisons
    assert math.copysign(1, -0.0) == -1.0


if __name__ == "__main__":
    main()
