# Chapter 4 — Parsing and Data Hygiene

Original teaching material for the topics in Section 4 of the course outline (lessons 12–14). It isn't the course's text.

Reference code is in [`ch04_feeds.py`](ch04_feeds.py) and tests in [`test_ch04.py`](test_ch04.py).

```bash
uv run pytest chapters/04-parsing-and-data-hygiene -v
```

Market data arrives over the network as bytes: split arbitrarily, sometimes duplicated, sometimes reordered, sometimes lost, occasionally garbage. Strategies trust whatever the feed handler gives them. A bug here produces wrong trades *with confidence*, and that's why interviewers love these problems.

---

## 1. Parsing a message stream (lesson 12)

### The core fact: reads ≠ messages

TCP is a *byte stream*. One `recv()` can return half a message, exactly one, or seven and a half. UDP preserves datagram boundaries, but one datagram often packs several messages. Either way you need **framing**, a rule for where each message ends:

| Framing | Example | Parse rule |
|---|---|---|
| Length prefix | many binary feeds, MoldUDP64/SoupBinTCP-style protocols | read N header bytes → length L → wait for L bytes |
| Delimiter | FIX (`\x01` between fields; message ends after tag 10) | scan for the delimiter / trailer |
| Fixed size per type | ITCH-style: a type byte determines the length | look up the length by type |

### The buffering pattern (`LengthPrefixFramer`)

```
feed(chunk):
    buffer += chunk
    while buffer holds a full header:
        length = header
        if length > limit: fail closed
        if buffer lacks header+length bytes: break   # wait for more
        emit payload; advance
    compact buffer once
```

Points that separate good answers from great ones:

- **Test with every possible chunking.** `test_any_chunking_gives_same_frames` splits a stream at random points 50 times and checks the frames are identical each time. This one test catches nearly every framing bug.
- **Guard the length.** A corrupt header saying "2 GB" must not make you allocate or wait forever. Reject it and **fail closed**: you can't find the next message boundary in a length-prefixed stream after corruption.
- **At EOF**, leftover bytes mean a truncated frame. That's an error, not silence (`finish()`).
- **Avoid O(n²):** don't `del buf[:k]` once per frame. Compact once per feed, as the reference does, or use an offset.
- **`struct`:** `>` means big-endian (network order), `I` = uint32, `H` = uint16, `Q` = uint64, `q` = int64. `struct.Struct(fmt).unpack_from(buf, offset)` avoids slicing copies.

### FIX in five minutes

FIX is the industry's text protocol for orders (and some market data): `tag=value` pairs separated by SOH (`\x01`).

```
8=FIX.4.4|9=33|35=D|55=XYZ|54=1|38=100|44=50.25|10=077|     (| shown for SOH)
```

Those numbers are real: `build_fix([(35, "D"), (55, "XYZ"), (54, "1"), (38, "100"), (44, "50.25")])` produces exactly this message. BodyLength 33 counts the body bytes from `35=` through the SOH before `10=`, and CheckSum 077 is the byte sum of everything before `10=`, mod 256. Recomputing both by hand once is a good way to learn the rules.

| Tag | Meaning | | Tag | Meaning |
|---|---|---|---|---|
| 8 | BeginString (version) | | 54 | Side (1 buy, 2 sell) |
| 9 | BodyLength: bytes after the 9= field up to the 10= field | | 38 | OrderQty |
| 35 | MsgType (D new order, F cancel, G replace, 8 exec report) | | 44 | Price |
| 55 | Symbol | | 10 | CheckSum: sum of preceding bytes mod 256, 3 digits |

`parse_fix` validates the structure, BodyLength and CheckSum, and returns a **list** of pairs, not a dict, because **repeating groups** reuse tags (e.g. several 269/270 entries for market data levels).

---

## 2. Cleaning a feed you didn't write (lesson 13)

### Sequence numbers are the backbone

Every message on a sequenced feed carries `seq`, which increases by 1 per message per session/channel. With an `expected` counter you can classify everything:

| Arrival | Meaning | Action (`SequenceTracker`) |
|---|---|---|
| `seq == expected` | normal | deliver, then drain buffered successors |
| `seq < expected` | duplicate or late-after-gap | report `dup`, drop |
| `seq > expected` | a hole: reordering, or loss | buffer it, and wait (bounded) |
| buffer over capacity | the hole isn't going to fill | report `gap(expected..next-1)`, skip ahead |

Real systems respond to a gap by **requesting a retransmission** or **re-syncing from a snapshot**. Market data often comes as two identical multicast lines (A/B) and you take whichever copy arrives first. That's "line arbitration", which is just this tracker with duplicates expected.

**Properties to test** (see `test_shuffled_stream_conserves_messages`):

1. Output is strictly increasing and never duplicated.
2. Every sequence number up to the highest seen is either delivered or declared lost. Nothing silently vanishes.
3. A message can't be both delivered and lost.
4. A loss at the very end can't be detected until something later arrives, or a heartbeat or end-of-session message tells you the last seq.

Per-session state matters: a sequence reset (new session, a new trading day) must start a new tracker, not trigger a giant "gap".

### Bad ticks

Even an in-order feed contains values that are wrong: zero or negative prices, NaN, fat-finger prints 10× away from the market. `flag_bad_ticks` shows the key design choices:

- **The reference is built from past *good* values only** (the median of the last w accepted prices). If you include the candidate itself, or past bad values, one spike drags the reference toward itself and the next spike looks normal (`test_spike_does_not_poison_reference`).
- **It's causal:** it uses only past data, so the same code works live and in backtests.
- **Median, not mean:** it's robust to the outliers you're trying to catch.
- **Flag, don't delete.** Downstream code decides what to do. Keep an audit trail.

### Missing data: what's safe to fill

| Field | Forward-fill? | Why |
|---|---|---|
| Last quote / mid | Often OK **with staleness tracking** | the quote really was the best known state |
| Trade price | For marking only, flagged stale | no new trade happened |
| Trade volume / count | **Never** | you'd invent trading activity |
| Corporate events | No | they're point events |

---

## 3. Replaying a log in order (lesson 14)

Backtests, simulations and incident post-mortems all replay recorded events. A good replay is:

1. **Deterministic:** the same input gives the same output, every run. Merge sorted sources with an **explicit total order** (`merge_sorted_streams` uses `(timestamp, source_index, position_in_source)`), so ties never depend on dict order or thread timing.
2. **Validated:** check each source is actually sorted. A silently mis-sorted file corrupts everything downstream, so the reference raises.
3. **Idempotent:** replaying a duplicate event must not double-count. `replay_positions` dedupes by `exec_id` and **raises on a conflicting duplicate** (same id, different content), because that's corruption, not a resend.

### Time is subtle

- **Exchange timestamp vs receive timestamp:** the exchange time says when it happened, and the local receive time says when *you could have known*. **Backtests must order decisions by when you could have known.** Using exchange time for decisions creates lookahead (Chapter 6).
- **Clock skew:** timestamps from different machines differ by microseconds to milliseconds even with PTP/NTP. Within one stream, **sequence numbers** are the order of truth.
- **Late events:** decide explicitly whether you drop them, apply them late (and flag it), or rewind and recompute.

### `heapq.merge` notes

It's lazy (O(k) memory for k streams) and stable for equal keys in argument order, and each item costs O(log k). Pass `key=`. For very large replays, keep it streaming and never `list()` the whole thing.

---

## Exercises

1. **ITCH-style parser:** define three fixed-size binary message types (Add: type 'A', u64 order id, char side, u32 qty, u32 price; Execute: 'E', id, qty; Delete: 'D', id) and parse a byte stream into events with `struct`. Feed the events into Chapter 7's order book and print the L2 depth.
2. **FIX framer:** given a TCP byte stream of concatenated FIX messages, split it into messages. Hint: find `8=`, read `9=` to know the body length, then expect `10=xxx\x01`. Handle split reads.
3. **A/B line arbitration:** two lists of `(seq, payload)` with independent losses, merged into one gap-free stream where possible. Report gaps only when *both* lines missed a seq.
4. **Snapshot + incremental:** given a book snapshot at seq 1000 and incrementals from seq 990, apply only those > 1000, and detect if the incrementals skip past 1001.
5. **Session reset:** extend `SequenceTracker` to accept `(session_id, seq)` and reset on a new session id.
6. **Bad tick v2:** make the threshold volatility-aware (k × rolling median absolute deviation) instead of a fixed percentage.
7. **Replay with a late-event policy:** events carry `(event_time, arrival_time)`. Replay in arrival order but compute per-minute VWAP by event time, and report the minute buckets that changed after they were first published.

## Mock interview (45 min)

"Here's a stream of messages with sequence numbers, possibly duplicated or out of order. Write a function that outputs them in order, exactly once, and reports gaps." (20 min) → "Messages arrive as raw bytes chunks with a 2-byte length prefix." (10 min) → "Now there are two redundant feeds; take the first copy of each message." (10 min) → "How would you test this?" (chunking fuzz, conservation properties, end-of-stream behavior).
