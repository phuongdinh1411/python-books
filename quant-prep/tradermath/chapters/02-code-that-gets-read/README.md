# Chapter 2 — Warm-Up: Code That Gets Read

Original teaching material for the topics in Section 2 of the course outline (lessons 6–7). It isn't the course's text.

In a trading firm, code that moves money is reviewed, audited and debugged at 3 a.m. by someone other than its author. Clarity is part of correctness. In a live interview, the interviewer is also judging whether they'd want to review your code every day.

---

## 1. Writing code someone else will read (lesson 6)

### A before/after

The task: given fills, compute the volume-weighted average price per symbol, ignoring cancelled fills.

**Before** (it works, but it's hard to review):

```python
def f(d):
    r = {}
    for x in d:
        if x[3] != 'C':
            if x[0] not in r: r[x[0]] = [0, 0]
            r[x[0]][0] += x[1] * x[2]; r[x[0]][1] += x[2]
    return {k: r[k][0] / r[k][1] for k in r}
```

**After:**

```python
from collections import defaultdict
from dataclasses import dataclass

@dataclass(frozen=True)
class Fill:
    symbol: str
    price: float
    qty: int          # > 0; side doesn't matter for VWAP
    status: str       # "F" filled, "C" cancelled

def vwap_by_symbol(fills: list[Fill]) -> dict[str, float]:
    """Volume-weighted average price per symbol over non-cancelled fills.
    Symbols with zero filled volume are omitted."""
    notional: defaultdict[str, float] = defaultdict(float)
    volume: defaultdict[str, int] = defaultdict(int)
    for fill in fills:
        if fill.status == "C":
            continue
        notional[fill.symbol] += fill.price * fill.qty
        volume[fill.symbol] += fill.qty
    return {s: notional[s] / volume[s] for s in volume if volume[s]}
```

What changed:

| Principle | Applied |
|---|---|
| Names carry meaning and units | `notional`, `volume`, not `r[k][0]` |
| Data has a shape | a `Fill` dataclass, not positional tuple indices |
| Early `continue` | the happy path isn't nested |
| The docstring states the contract | including the edge case (zero volume), which the original would crash on with `ZeroDivisionError` |
| Types | the reader knows what goes in and out |

### Naming conventions worth stealing

- **Units in names:** `price_ticks`, `qty_lots`, `latency_ns`, `notional_usd`, `cost_bps`, `ttl_s`.
- **Signed vs unsigned:** `position` (signed, negative = short) vs `fill_qty` (always positive, with `side` carrying the direction). Mixing these up is a classic P&L bug.
- **Booleans read as questions:** `is_aggressive`, `has_crossed`.
- **Collections are plural; mappings say what maps to what:** `orders_by_id`, `levels_by_price`.

### Other habits

- **No hidden state:** avoid module-level mutable globals and mutable defaults (`def f(x, seen=[])`). Pass in clocks and RNGs (`now`, `rng`) so behavior is deterministic and testable.
- **Fail loudly at boundaries:** validate input once, at the edge (the parser), and raise with a message that names the bad value. Inside the core, trust the types.
- **Comments say *why* and *invariants*, not *what*:**
  - Bad: `# increment i`
  - Good: `# tombstone, not EMPTY: an empty slot would end probe chains for later keys`
- **Small functions with one job each.** If you can't name a function without "and", split it.
- **Avoid cleverness on the hot path of review:** a 3-line loop beats a 1-line nested comprehension with a walrus operator.
- **Never compare money floats with `==`** (see Chapter 6).

---

## 2. The shape of a good solution (lesson 7)

### In a live round: the six steps

1. **Restate and clarify (2–3 min).** Confirm the input and output types, sizes and edge cases. Ask about ties, empty input and invalid input.
2. **Examples:** walk through one small example by hand, plus one edge case.
3. **Brute force, out loud:** "the naive way is O(n²): for each…". This shows you understand the problem, and it becomes your test oracle.
4. **Optimize:** name the pattern (Chapter 5), state the target complexity from the constraints, and agree on it before coding.
5. **Code:** clean but fast. Narrate decisions, not keystrokes.
6. **Test:** trace your example through the code, run the edge cases, and state the time and space complexity.

### Structure of a good solution

- **A narrow public interface:** a few methods with clear contracts (e.g. `submit`, `cancel`, `best_bid`).
- **One source of truth per fact.** If an order's quantity is stored in two places, one of them will become wrong. If you must index it twice (by id and by price level), share the *same object* and remove it through *one* code path.
- **Explicit invariants**, checked in a debug method (`check_invariants()` in [`../07-order-books/orderbook.py`](../07-order-books/orderbook.py)).
- **Separation of I/O from logic:** parse → pure core → format. The core is then trivial to test.
- **Honest complexity:** include the output size (returning m results is Ω(m)), sorting, and copies (slicing makes a copy).

### Self-review checklist (use it before saying "done")

- [ ] Does it handle empty input, one element, and all-equal values?
- [ ] Are ties resolved exactly as the spec says?
- [ ] Is any input mutated that shouldn't be?
- [ ] Are any names unclear, or units missing?
- [ ] Is there any duplicated logic that could drift apart?
- [ ] Did I state the complexity, including hidden costs?

---

## Practice

1. Take any of your old LeetCode solutions and refactor it with the table in §1. Have a friend read both versions cold and time how long each takes to understand.
2. Implement `vwap_by_symbol` with tests for: cancelled-only symbols, a single fill, and many symbols. Then extend it: "only fills inside a time window `[start, end)`". Note how much of the function changed.
3. Record yourself (screen + voice) solving a medium problem using the six steps. Watch it back and count the silent stretches over 30 seconds.
