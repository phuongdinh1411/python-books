"""Market Data to Strategy Handoff.

Source: https://algo.monster/courses/quant/quant_market_data_to_strategy_handoff
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"The feed handler thread maintains books and twelve strategy threads read
them. How do you hand data over: every event, or latest state? How do readers
see a consistent top of book without locks?"

Model
-----
* Two kinds of consumer need different handoffs:
    1. **Event consumers** (need every update in order: trade prints, order
       events, book replay, some signals): an **SPSC ring per consumer**
       (lesson 4.5) or a broadcast ring (one writer, many readers, each with
       its own read cursor, as in the LMAX Disruptor pattern). A slow reader
       must be detected (its cursor lags past the ring size) and resynced
       from a snapshot.
    2. **State consumers** (only the *current* top of book or levels
       matter): **conflation**. The writer overwrites the latest state per
       instrument and readers read when they're ready. A slow reader skips
       intermediate states but never sees stale-by-backlog data
       (`p03_conflating_queue.py` in Module 7).
* **Seqlock** for lock-free consistent reads of small state written by one
  thread:

      writer:  seq++ (odd: write in progress) ; write fields ; seq++ (even)
      reader:  do { s1 = seq (acquire); if odd retry; copy fields; s2 = seq }
               while (s1 != s2)

  The writer never waits (readers can't block it, which is essential for the
  feed thread), readers retry if they overlap a write, and there's no shared
  cache-line writes by readers. In C++ the fields must be read with atomics
  or `memcpy` plus fences (the formal-model subtlety). Good for a top-of-book
  per instrument (≤ 64-128 bytes), not for big structures.
* Topology choices: keep the strategy on the **same core or thread** as the
  book when possible (no handoff at all: a function call), on another core of
  the same socket (fast: the handoff goes through the shared L3; on Intel/AMD
  only SMT siblings share L2, and they compete for the core), or across sockets (slow, so avoid it). Publish
  **normalized** events (integer ticks, instrument ids) once, not per
  consumer.
* Timestamps travel with the data (receive time, exchange time), so the
  strategy can measure staleness and refuse to act on old state.

C++ -> Python
-------------
* `SeqlockCell` below implements the protocol, and `seqlock_interleavings`
  injects a write in the middle of every possible reader step to prove a
  reader never accepts a torn snapshot. A torn read is when bid comes from one
  update and ask from another, which is exactly what goes wrong without the
  protocol.
* `ConflatingBoard` is the latest-state-per-symbol handoff.

Say it out loud
---------------
"Event consumers get SPSC or broadcast rings with lag detection; state
consumers get conflated latest-value cells. For small per-instrument state I
use a seqlock: the writer bumps the sequence to odd, writes, bumps to even, so
it never blocks, and readers retry when the sequence was odd or changed.
Timestamps ride along so strategies can reject stale state."

Checkpoint
----------
Q: Why not a mutex around the top-of-book struct?
A: Readers could block the feed writer (priority inversion on the most
   latency-critical thread), and the lock's cache line ping-pongs among
   twelve readers. A seqlock never blocks the writer, and readers only read
   shared lines.
"""

from __future__ import annotations

from collections import OrderedDict


class SeqlockCell:
    def __init__(self) -> None:
        self.seq = 0
        self.bid = 0
        self.ask = 0
        self.ts = 0

    def write(self, bid: int, ask: int, ts: int) -> None:
        self.seq += 1  # odd: in progress
        self.bid, self.ask, self.ts = bid, ask, ts
        self.seq += 1  # even: stable

    def write_steps(self, bid: int, ask: int, ts: int):
        """Generator version so tests can interleave a reader mid-write."""
        self.seq += 1
        yield
        self.bid = bid
        yield
        self.ask = ask
        yield
        self.ts = ts
        self.seq += 1
        yield

    def read_steps(self):
        """Reader as a generator: yields between steps, returns (bid, ask, ts, retries)."""
        retries = 0
        while True:
            s1 = self.seq
            yield
            if s1 & 1:
                retries += 1
                continue
            bid = self.bid
            yield
            ask = self.ask
            yield
            ts = self.ts
            yield
            if self.seq == s1:
                return bid, ask, ts, retries
            retries += 1


def seqlock_interleavings() -> set[tuple[int, int, int]]:
    """Inject the full writer at every reader step and every writer split; collect accepted snapshots."""
    accepted = set()
    for reader_steps_before in range(5):
        for writer_steps in range(5):
            cell = SeqlockCell()
            cell.write(100, 101, 1)
            r = cell.read_steps()
            w = cell.write_steps(200, 201, 2)
            result = None
            try:
                for _ in range(reader_steps_before):
                    next(r)
                for _ in range(writer_steps):  # writer partially done
                    next(w, None)
                while True:
                    next(r)
                    next(w, None)  # writer keeps going while the reader runs
            except StopIteration as stop:
                result = stop.value
            accepted.add(result[:3])
    return accepted


class ConflatingBoard:
    """Latest state per symbol; readers drain only what changed since last time."""

    def __init__(self) -> None:
        self.latest: OrderedDict[str, tuple[int, int]] = OrderedDict()

    def publish(self, sym: str, bid: int, ask: int) -> None:
        self.latest.pop(sym, None)
        self.latest[sym] = (bid, ask)

    def drain(self) -> list[tuple[str, tuple[int, int]]]:
        out = list(self.latest.items())
        self.latest.clear()
        return out


def main() -> None:
    print("snapshots a seqlock reader can accept under any interleaving:", sorted(seqlock_interleavings()))
    board = ConflatingBoard()
    for sym, b, a in (("AAPL", 100, 101), ("MSFT", 300, 301), ("AAPL", 102, 103), ("AAPL", 101, 102)):
        board.publish(sym, b, a)
    print("slow strategy drains:", board.drain())


def check() -> None:
    assert seqlock_interleavings() == {(100, 101, 1), (200, 201, 2)}  # never torn
    c = SeqlockCell()
    c.write(1, 2, 3)
    r = c.read_steps()
    try:
        while True:
            next(r)
    except StopIteration as s:
        assert s.value == (1, 2, 3, 0)
    b = ConflatingBoard()
    b.publish("A", 1, 2)
    b.publish("A", 3, 4)
    assert b.drain() == [("A", (3, 4))] and b.drain() == []


if __name__ == "__main__":
    main()
