# Chapter 7 — Order Books and Matching (deep dive)

> **Scope:** core for trading-technology and quant-developer roles. For a data-platform/ETL role, it's optional: build the book once as a live-coding warm-up (it is a reported prompt), then move on.

Original teaching material for the topics in Section 7 of the course outline (lessons 30–33). It isn't the course's text. The reference code is [`orderbook.py`](orderbook.py) and the tests are [`test_orderbook.py`](test_orderbook.py).

```bash
uv run pytest chapters/07-order-books -v
```

**Plan for working through this chapter**

1. Read §1–§3 and draw the book on paper for the worked example.
2. **Without looking at `orderbook.py`**, implement `submit` / `cancel` / `amend` yourself (Exercise 1). Run the tests against your version.
3. Read the reference and compare your design choices.
4. Do the extension exercises (§7) and the mock interview (§8) under a timer.

---

## 1. What an order book is (lesson 30)

An exchange keeps, for each instrument, the list of all **resting limit orders**: orders that said "buy up to price X" or "sell at least price Y" and haven't traded yet.

```
          ASKS (sellers)            best ask = lowest sell price
   price  qty   orders (oldest first)
    103    7    [#8: 7]
    102   12    [#5: 2] [#6: 10]
    101    4    [#4: 4]            <- best ask
   ------------------------------- spread = 101 - 100 = 1 tick
    100    9    [#1: 5] [#3: 4]    <- best bid
     99    6    [#2: 6]
          BIDS (buyers)             best bid = highest buy price
```

Key facts:

- **Bids** are sorted high to low and **asks** low to high. The best of each side is the **top of book** (L1).
- At each price there's a **queue** in arrival order. Your place in the queue is valuable to a market maker, which is why the rules for losing it matter (§4).
- After matching completes, a book is never **crossed** (best bid ≥ best ask). If it were, those orders would already have traded. (Some problems give you a "book" of raw quotes that never match, which *can* be crossed. Read the spec.)
- Three levels of detail:
  - **L1:** best bid and best ask
  - **L2:** total quantity per price level (`depth()` in the reference)
  - **L3:** every individual order, which is what the exchange itself holds

### Choosing the data structures

You need three operations to be fast:

| Need | Structure | Cost |
|---|---|---|
| Best price on each side | heap of prices with lazy deletion; or a sorted map; or an array indexed by tick | O(log L) / O(log L) / O(1) amortized scan |
| FIFO within a price | `OrderedDict[order_id, Order]` (or `deque` + lazy cancels, or an intrusive doubly linked list) | O(1) append, pop-front, remove-by-id |
| Find an order by id (cancel/amend) | `dict[order_id, Order]`, where the Order knows its side and price | O(1) expected |

L = number of price levels and N = number of orders.

**Core invariant** (`check_invariants()` asserts it): *every live order is in exactly one price level and in the id index, with the same object; no price level is empty; the best-price structure agrees with the levels; the book isn't crossed.* Almost every order book bug breaks this invariant, so in an interview say it out loud and write a checker.

**Why lazy deletion on the heap?** `heapq` can't delete from the middle of a heap. When a level empties, the reference just deletes it from the `levels` dict and leaves its price in the heap. `best()` throws away heap tops that no longer exist in `levels`. Keep a set of prices that are already in the heap (live or stale) and push a price only if it isn't there: recreating a level then reuses its stale entry. Without that set, a level that is created and emptied over and over *behind* the best price pushes a new copy every time and is never popped, so the heap grows with order churn rather than with the number of live levels, which is a memory leak in a long-running book. With it, each distinct price is in the heap at most once and every pop is paid for by an earlier push.

**The array alternative:** when prices stay within a known band (say ±5,000 ticks around a reference price), use `levels[price - base]` with a moving best-index pointer. This has no hashing and no heap, and it's cache-friendly, which is why low-latency C++ books are often built this way. It's a good thing to mention as "what I'd do in production".

---

## 2. Matching: price-time priority (lesson 31)

When an order arrives:

1. While it still has quantity **and** the best opposite price **crosses** its limit (buy: `best_ask ≤ limit`; sell: `best_bid ≥ limit`; market orders always cross):
   - Take the **oldest** order at that best price.
   - Trade `min(incoming remaining, resting remaining)` **at the resting order's price**.
   - Reduce both orders. Remove the resting one if it's filled, and remove its level if that's now empty.
2. Whatever's left over:
   - **GTC limit** (good-till-cancelled) → rests on its own side, at the back of its price queue.
   - **IOC** (immediate-or-cancel) or **market** → cancelled. A market order never rests, because it has no price to rest at.
   - **FOK** (fill-or-kill) → checked *before* matching: if the crossing liquidity is less than the full quantity, do nothing at all.

### Worked example (matches `test_price_then_time_priority_and_passive_price`)

```
Asks: 100: [#3: 5]   101: [#1: 3] [#2: 4]
Incoming: #9 BUY 10 @ 101
  best ask 100 <= 101 -> fill #3 5 @ 100   (remaining 5)
  best ask 101 <= 101 -> fill #1 3 @ 101   (remaining 2)
                         fill #2 2 @ 101   (remaining 0)
Asks after: 101: [#2: 2]
```

The buyer was willing to pay 101 but got 5 lots at 100. That **price improvement** happens because trades print at the passive price.

### Complexity

`submit` costs O(F + log L) amortized, where F is the number of fills it produces. Each fill either completes a resting order (which is then gone for good) or ends the loop. So across any sequence of operations, total matching work is O(total orders + total fills). That amortized argument is exactly what interviewers want to hear.

---

## 3. Order types you should be able to explain

| Type | Behavior | In the reference |
|---|---|---|
| Limit GTC | Match what crosses, rest the remainder | `submit(..., price, TIF.GTC)` |
| Market | Match at any price, never rest | `price=None` |
| IOC | Match what crosses now, cancel the rest | `TIF.IOC` |
| FOK | All-or-nothing, right now | `TIF.FOK` |
| Post-only | Reject (or reprice) if it *would* cross, so you're guaranteed to be a maker | exercise |
| Stop | Becomes a market/limit order once the last trade price reaches a trigger | exercise |
| Iceberg | Shows only a slice; refills from hidden quantity, losing priority on each refill | exercise |

---

## 4. Cancels, amends and state (lesson 32)

**Cancel:** id → order → remove from its level → drop the level if it's empty → remove from the id index. That's O(1) expected, plus lazy heap cleanup later. Cancelling an unknown or already-filled id raises `KeyError` in the reference. Some specs want a silent no-op instead, so **ask**.

**Amend (cancel/replace)**, using the most common exchange convention:

| Change | Priority | Why |
|---|---|---|
| Reduce qty, same price | **kept** (updated in place) | You're asking for less, which can't hurt anyone behind you |
| Increase qty | **lost** (back of queue) | Otherwise you could join early with 1 lot and grow to 1,000 lots |
| Change price | **lost**, and it may **trade immediately** | It's a new order at a new price; if it now crosses, it's aggressive |

`amend(oid, new_qty, new_price)` takes the new **remaining** quantity. Some real protocols (FIX `OrderQty` on a cancel/replace) specify a new **total** quantity, including what's already filled. That's a classic misunderstanding to clarify.

**Ids:** the reference rejects a duplicate *live* id but lets a filled or cancelled id be reused. A stricter system rejects any id it has ever seen, which matters for replay and audit. Again, it's a policy to state.

---

## 5. The OMS: our side of the wire (lesson 33)

The order book above is the **exchange's** view. A trading firm also runs an **order management system** that tracks *its own* orders through messages that arrive asynchronously:

```
             new_order()            on_ack()
 (risk fail)   PENDING_NEW ───────────────► NEW ─────────┐
   REJECTED ◄──┘   │  on_reject()            │ on_fill()  │ request_cancel()
                   └──────► REJECTED         ▼            ▼
                                     PARTIALLY_FILLED ─► PENDING_CANCEL
                                          │  on_fill (all)      │ on_cancelled()   │ on_cancel_reject()
                                          ▼                     ▼                  ▼
                                        FILLED              CANCELLED    back to NEW / PARTIALLY_FILLED
```

Things that go wrong in real life, all handled and tested in `OMS`:

- **Duplicate execution reports** (after a reconnect or replay). Store `exec_id`s and ignore repeats. Applying a fill must be **idempotent**.
- **Late fill after a cancel request.** The cancel and a trade can cross on the wire. That fill is real: apply it and update position. Only a *cancelled ack* makes the order terminal.
- **Cancel reject.** The exchange can refuse a cancel ("too late", unknown order). The order is still working, so `on_cancel_reject` puts it back to `NEW` or `PARTIALLY_FILLED`. Forgetting this leaves orders stuck in `PENDING_CANCEL`. If the order filled while the cancel was in flight, the reject changes nothing.
- **Overfill.** The cumulative fill would exceed the order quantity. It's never legitimate, so raise loudly; it means a bug or a corrupted feed.
- **Pre-trade risk:** max order size, plus a worst-case position check (current position + this order + every other live order on the same side all filling). Rejected orders never leave the building.
- **Separation of concerns:** order state answers "what's the status of order X?", while the position ledger answers "what do we hold?". Only fills move the position. In bigger systems these are separate components fed by the same fill events.

---

## 6. Auctions (lesson 33)

Exchanges open and close the day with a **call auction**: they collect orders without matching any of them, then trade everything at **one price**.

Algorithm in `clearing_price`:

1. For each candidate price p (the order prices):
   - demand(p) = total buy qty with limit ≥ p
   - supply(p) = total sell qty with limit ≤ p
   - executable volume = min(demand, supply)
2. Choose the p with the **maximum volume**. Break ties by **smallest imbalance** |demand − supply|, then **closest to a reference price** (e.g. the last close), then the lower price.
3. `uncross`: allocate at p by price-time (the most aggressive limits first, then arrival order) until the volume is used up.

Worked example (from the tests):

| p | demand (buys ≥ p) | supply (sells ≤ p) | volume |
|---|---|---|---|
| 99 | 15 | 4 | 4 |
| 100 | 15 | 8 | 8 |
| **101** | **10** | **14** | **10** |
| 102 | 5 | 14 | 5 |

The auction clears 10 lots at 101. Pro-rata allocation (split in proportion to size) is a different policy used by some futures markets. Don't mix the two policies without saying so.

The naive loop is O(P·N). Exercise 6 asks you to bring it to O(N log N) with sorting and prefix sums.

---

## 7. Exercises

Do these in your own file. Reuse the `NaiveBook` oracle trick from `test_orderbook.py`: **for any matching change, extend the oracle too, then fuzz-compare.**

1. **Build it blind.** Implement `OrderBook.submit/cancel/amend/depth` from §1–§4 without reading `orderbook.py`. Point the tests at your module. *Target: 45 min.*
2. **Self-trade prevention.** Add an `owner` field. An incoming order must not trade with a resting order from the same owner. Implement "cancel resting" mode (remove the resting order and keep matching). Then discuss "cancel incoming" and "cancel both".
3. **Post-only.** A `post_only=True` order that would cross is rejected and changes nothing. Variant: reprice it to one tick behind the best opposite price.
4. **Multi-symbol engine.** `Exchange.submit(symbol, ...)` routes to per-symbol books, with ids unique across all symbols. What changes in the cancel path?
5. **Event output.** Instead of returning fills, emit a stream of events: `Accepted`, `Fill`, `Rested`, `Cancelled`, `Rejected`. Then write `replay(events) -> L2 depth` and prove that replaying the event log rebuilds the same book. (This joins Chapter 4's replay ideas with this chapter.)
6. **Fast auction.** Rewrite `clearing_price` to run in O(N log N): sort the distinct prices, then compute demand with a suffix sum and supply with a prefix sum. Fuzz it against the slow version.
7. **Iceberg orders.** A displayed slice plus hidden reserve. When the slice fills, refill it from the reserve *at the back of the queue*. `depth()` must show only displayed quantity.
8. **Stop orders.** Hold stops off-book. After each trade, trigger the stops whose price was reached, in trigger order. Watch for cascades, where one stop's fills trigger another.
9. **Array-indexed book.** Replace the heap with a fixed tick array and best-index pointers. Benchmark 10⁶ random operations against the reference and explain the difference.
10. **FIX-style amend.** Change `amend` to take a new *total* quantity (including filled). Define what happens when the new total ≤ the quantity already filled.

---

## 8. Mock interview script (60 min)

Use this alone with a timer or with a friend playing the interviewer.

**0–5 min. Prompt:** "Implement a limit order book for one symbol supporting add (limit) and cancel. Return the trades produced by each add."

*Questions you should ask:* Are prices integers or floats (→ use ticks)? Do trades print at the passive price? What should cancelling an unknown id do? Can ids repeat? Is it single-threaded? How large is the input (→ what complexity is needed)?

**5–35 min. Build it.** State the invariant first. Get to a correct version with tests on the worked example before optimizing.

**35–45 min. Extension 1:** "Add market orders and IOC." (This tests whether the remainder handling was isolated in one place.)

**45–55 min. Extension 2:** "Add amend. Reducing quantity should keep priority." (This tests in-place versus cancel-and-reinsert, and whether a re-priced order can cross.)

**55–60 min. Discussion questions:**
- What's the complexity of each operation? What's the amortized argument for matching?
- How would you make it faster in C++? (Array by tick, an intrusive list of orders, object pools, no allocation on the hot path, a single thread per book.)
- How do you test it? (Invariant checker, a brute-force oracle, randomized comparison. That's exactly what `test_matches_naive_oracle` does.)
- How do you scale to 10,000 symbols? (Shard books by symbol across cores; each book stays single-threaded and is fed by a queue.)
- What happens on restart? (Snapshot + replay of a sequenced event log; deterministic matching.)

**Self-grade:** correct worked example ☐ · edge cases (empty side, exact fill, partial, unknown cancel) ☐ · invariant stated ☐ · complexity stated ☐ · each extension added without breaking old tests ☐ · clear names (`price_ticks`, `remaining`) ☐.

---

## 9. Go deeper

- Larry Harris, *Trading and Exchanges*, chapters on order types and order-driven markets.
- An exchange's own matching rules, e.g. the CME Globex matching algorithm documentation (FIFO vs pro-rata) and the NASDAQ ITCH 5.0 spec (how add/execute/cancel/replace messages describe a book).
- The FIX protocol's `NewOrderSingle`, `OrderCancelReplaceRequest` and `ExecutionReport` messages, which are what the OMS states in §5 map onto.
- Open-source matching engines on GitHub (search "limit order book" or "matching engine"). Read one critically against this chapter's invariant.
