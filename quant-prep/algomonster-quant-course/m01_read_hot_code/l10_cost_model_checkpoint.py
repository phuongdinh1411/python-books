"""Cost Model Checkpoint.

Source: https://algo.monster/courses/quant/quant_cost_model_checkpoint
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Purpose
-------
A self-test over Module 1. Read the hot path below, name every cost using the
seven questions from lesson 1, rank them, and propose fixes with the
measurement that proves each one. Then do the same for the Python version,
where `slow_vwap` vs `fast_vwap` is a fix you can run.

The C++ snippet
---------------
    struct Strategy { virtual void on_trade(const Trade&) = 0; };   // (a)

    void on_batch(std::vector<Trade> trades,                         // (b)
                  std::vector<Strategy*>& strategies,
                  std::unordered_map<std::string, double>& vwap) {
        for (auto t : trades) {                                      // (c)
            std::string key = std::string(t.symbol) + ".XNAS";       // (d)
            vwap[key] = (vwap[key] + t.price * t.qty) / 2;           // (e)
            if (t.qty > 0 && rand() % 2) log_trade(t);               // (f)
            for (Strategy* s : strategies) s->on_trade(t);           // (g)
        }
    }

Answer key (ranked)
-------------------
1. (b) The vector is passed **by value**: a full copy plus an allocation per
   batch. Use `const std::vector<Trade>&` or a `std::span<const Trade>`.
2. (d) String concatenation per trade: one or two allocations once the result
   is past the SSO limit, and ".XNAS" makes 9+ chars, fine for libc++'s 22 but
   at the edge for longer symbols. Key by an integer instrument id assigned
   at startup.
3. (e) Two hash lookups for the same key, plus string hashing; a new key
   allocates a node and may rehash. Look up once (`auto& v = map[id]`), or
   use a dense `std::vector<double>` indexed by id (Module 3).
4. (f) `log_trade` on the hot path means formatting and maybe a syscall
   (question 7). The `rand() % 2` branch is unpredictable by construction
   (question 4), and `rand()` takes a lock in some libcs. Push a POD record to
   an SPSC ring and let a logging thread format it.
5. (g) A virtual call per trade per strategy: no inlining and mixed targets
   (lesson 7). Invert to `s->on_batch(span)`, or use a variant/template over
   the known strategy set.
6. (c) `auto t` copies each Trade. It's cheap if Trade is POD, but write
   `const auto&` to show intent.
7. Measurement: benchmark with realistic symbol mixes and sizes, report p50
   and p99 per batch, and confirm with allocation counts (a malloc hook or
   heaptrack) and `perf stat` branch-misses.

Also flag the bug: `(old + px*qty) / 2` isn't a VWAP. A VWAP needs
`sum(px*qty) / sum(qty)`. A cost review that misses correctness fails the
round.

Say it out loud
---------------
"I rank by expected cost per iteration times frequency: per-batch copies,
per-trade allocations and hash lookups, syscalls and logging, then dispatch.
For each one I name the mechanism and the measurement that confirms the fix."
"""

from __future__ import annotations

import timeit
from collections import defaultdict
from dataclasses import dataclass


@dataclass(frozen=True)
class Trade:
    symbol: str
    price: int
    qty: int


def slow_vwap(trades: list[Trade]) -> dict[str, float]:
    """Python transliteration of the snippet's costs (minus the bug)."""
    notional: dict[str, float] = {}
    volume: dict[str, int] = {}
    for t in list(trades):  # (b) copy
        key = t.symbol + ".XNAS"  # (d) a new string per trade
        notional[key] = notional.get(key, 0) + t.price * t.qty  # (e) lookups
        volume[key] = volume.get(key, 0) + t.qty
    return {k: notional[k] / volume[k] for k in notional}


def fast_vwap(trades: list[Trade], symbol_ids: dict[str, int]) -> dict[str, float]:
    """Integer ids resolved once; dense per-id accumulators; no per-trade strings."""
    n = len(symbol_ids)
    notional, volume = [0] * n, [0] * n
    for t in trades:
        i = symbol_ids[t.symbol]
        notional[i] += t.price * t.qty
        volume[i] += t.qty
    names = sorted(symbol_ids, key=symbol_ids.get)
    return {names[i] + ".XNAS": notional[i] / volume[i] for i in range(n) if volume[i]}


def reference_vwap(trades: list[Trade]) -> dict[str, float]:
    num, den = defaultdict(int), defaultdict(int)
    for t in trades:
        num[t.symbol] += t.price * t.qty
        den[t.symbol] += t.qty
    return {s + ".XNAS": num[s] / den[s] for s in num}


def make_trades(n: int) -> list[Trade]:
    syms = ["AAPL", "MSFT", "NVDA", "AMZN"]
    return [Trade(syms[i % 4], 19_000 + i % 50, 1 + i % 7) for i in range(n)]


def main() -> None:
    trades = make_trades(100_000)
    ids = {"AAPL": 0, "MSFT": 1, "NVDA": 2, "AMZN": 3}
    assert slow_vwap(trades) == fast_vwap(trades, ids) == reference_vwap(trades)
    for name, fn in (("slow", lambda: slow_vwap(trades)), ("fast", lambda: fast_vwap(trades, ids))):
        t = min(timeit.repeat(fn, number=3, repeat=3)) / 3
        print(f"{name}: {t / len(trades) * 1e9:5.1f} ns per trade")


def check() -> None:
    trades = make_trades(1000)
    ids = {"AAPL": 0, "MSFT": 1, "NVDA": 2, "AMZN": 3}
    ref = reference_vwap(trades)
    assert slow_vwap(trades) == ref == fast_vwap(trades, ids)


if __name__ == "__main__":
    main()
