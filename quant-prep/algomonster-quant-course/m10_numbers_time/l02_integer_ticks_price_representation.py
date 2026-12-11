"""Integer Ticks and Price Representation.

Source: https://algo.monster/courses/quant/quant_integer_ticks_price_representation
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"How should a trading system store prices? Convert '190.105' with tick size
0.01, and tell me what can overflow."

Model
-----
* **Store prices as integers.** Two common schemes:
    1. **ticks**: price = ticks x tick_size per instrument (equities 0.01
       above $1, futures e.g. ES = 0.25 index points). An integer tick count
       makes book levels exact array indices (a tick ladder) and comparisons
       exact;
    2. **fixed-point scaled ints**: price x 10^k with a global k (ITCH uses
       10^4 for prices, many systems use 10^8 or 10^9 for crypto). Simple
       cross-instrument arithmetic.
* **Converting at the edges** (config, display, FIX tag 44 strings): parse
  decimal **strings** directly into integers. Never `int(float(s) * 100)`:
  `float("1.15") * 100 = 114.99999999999999`, which truncates to 114.
* **Off-tick prices** need a rounding *policy*, not an accident. Buy limits
  round **down** (never pay more), sell limits round **up**, and display or
  mid uses half-even. Or reject. `to_ticks` implements these with exact
  integer math.
* Tick-size regimes change: tick-size tables by price band (EU MiFID II,
  Japan), sub-penny below $1 (0.0001), and the US half-penny ticks for some
  stocks (2025). Store `tick_size` as a rational or an int in a fine base unit,
  not as a float.
* **Overflow** checks, with int64 max ≈ 9.22e18:
    - notional = price x qty: 10^8-scaled price 1e3 x 1e8 = 1e11, times qty
      1e7 = 1e18. That's close! Use 128-bit or check before multiplying;
    - sums over the day (volume x price): accumulate in int128 or wider
      scale;
    - **NumPy int64 wraps silently** (lesson 2.8), and Python int never
      overflows (slow but safe for aggregates).
* Money and PnL: integers in the smallest currency unit times a scale, and
  cross-currency conversions are explicit with documented rounding.
  `p01_price_ticks.py` (this module) is the graded drill.

C++ -> Python
-------------
* `to_ticks(text, tick)` parses the decimal string with integer arithmetic.
  `decimal.Decimal` with `quantize(rounding=ROUND_FLOOR/CEILING/HALF_EVEN)`
  is the library route, and `Fraction` checks exactness.
* `notional_fits_int64` checks the multiplication against 2^63 - 1, the C++
  overflow guard.

Say it out loud
---------------
"Prices are integer ticks or fixed-point ints, parsed from decimal strings
without floats. Off-tick inputs follow an explicit rule: buys round down,
sells round up, or reject. I bound notional and daily aggregates against
int64, or use 128-bit, because a 1e-8 scale eats most of the 9.2e18 headroom."

Checkpoint
----------
Q: `int(float("1.15") * 100)` gives what?
A: 114, because 1.15 is stored as 1.149999..., multiplied gives
   114.99999999999999, and truncation drops it to 114. Parse the string
   exactly instead.
"""

from __future__ import annotations

from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN, Decimal
from fractions import Fraction

INT64_MAX = 2**63 - 1


def parse_scaled(text: str, scale_digits: int) -> tuple[int, int]:
    """Exact decimal string -> (numerator, 10**digits_in_text) without floats."""
    text = text.strip()
    neg = text.startswith("-")
    if neg or text.startswith("+"):
        text = text[1:]
    whole, _, frac = text.partition(".")
    if not (whole or frac) or not (whole + frac).isdigit():
        raise ValueError(f"bad price {text!r}")
    num = int(whole or "0") * 10 ** len(frac) + int(frac or "0")
    return (-num if neg else num), 10 ** len(frac)


def to_ticks(text: str, tick: str, policy: str) -> int:
    """policy: 'buy' (floor), 'sell' (ceil), 'nearest' (half-even), 'exact' (reject off-tick)."""
    pn, pd = parse_scaled(text, 0)
    tn, td = parse_scaled(tick, 0)
    q = Fraction(pn, pd) / Fraction(tn, td)  # exact number of ticks
    if q.denominator == 1:
        return q.numerator
    if policy == "exact":
        raise ValueError(f"{text} is not a multiple of tick {tick}")
    if policy == "buy":
        return q.numerator // q.denominator
    if policy == "sell":
        return -((-q.numerator) // q.denominator)
    floor = q.numerator // q.denominator
    rem = q - floor
    if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and floor % 2 == 1):
        return floor + 1
    return floor


def ticks_to_str(ticks: int, tick: str) -> str:
    return str(Decimal(ticks) * Decimal(tick))


def decimal_route(text: str, tick: str, policy: str) -> int:
    mode = {"buy": ROUND_FLOOR, "sell": ROUND_CEILING, "nearest": ROUND_HALF_EVEN}[policy]
    return int((Decimal(text) / Decimal(tick)).quantize(Decimal(1), rounding=mode))


def notional_fits_int64(price_scaled: int, qty: int) -> bool:
    return abs(price_scaled) <= INT64_MAX // max(1, abs(qty))


def main() -> None:
    print("int(float('1.15') * 100) =", int(float("1.15") * 100), "| exact:", to_ticks("1.15", "0.01", "exact"))
    for policy in ("buy", "sell", "nearest"):
        print(f"190.105 @ 0.01, {policy:>7}: {to_ticks('190.105', '0.01', policy)} ticks"
              f" (Decimal route {decimal_route('190.105', '0.01', policy)})")
    print("ES 4512.30 @ 0.25, buy:", to_ticks("4512.30", "0.25", "buy"), "->", ticks_to_str(to_ticks("4512.30", "0.25", "buy"), "0.25"))
    price_1e8 = 1_000 * 10**8  # $1,000 at a 1e-8 scale
    for qty in (10**6, 10**8):
        print(f"notional {price_1e8:.0e} x {qty:.0e} fits int64: {notional_fits_int64(price_1e8, qty)}")


def check() -> None:
    assert int(float("1.15") * 100) == 114 and to_ticks("1.15", "0.01", "exact") == 115
    assert to_ticks("190.105", "0.01", "buy") == 19010
    assert to_ticks("190.105", "0.01", "sell") == 19011
    assert to_ticks("190.105", "0.01", "nearest") == 19010  # half-even
    assert to_ticks("190.115", "0.01", "nearest") == 19012
    assert to_ticks("-0.015", "0.01", "buy") == -2 and to_ticks("-0.015", "0.01", "sell") == -1
    assert to_ticks("4512.30", "0.25", "buy") == 18049 and ticks_to_str(18049, "0.25") == "4512.25"
    for p in ("buy", "sell", "nearest"):
        assert to_ticks("190.105", "0.01", p) == decimal_route("190.105", "0.01", p)
    try:
        to_ticks("190.105", "0.01", "exact")
        raise AssertionError
    except ValueError:
        pass
    assert notional_fits_int64(10**11, 10**7) and not notional_fits_int64(10**11, 10**8)


if __name__ == "__main__":
    main()
