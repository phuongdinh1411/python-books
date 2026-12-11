"""Market Data Feed Handler Shape.

Source: https://algo.monster/courses/quant/quant_market_data_feed_handler_shape
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Design the feed handler between the exchange multicast and your strategies.
What are the stages, what runs on which thread, and what happens on a gap?"

Model: the pipeline
-------------------
    NIC (A + B lines) -> receive -> arbitrate -> sequence/gap check -> decode
       -> book build -> publish (normalized events / top-of-book) -> strategies

* **Receive**: one pinned thread per channel (or per NIC queue), busy-polling
  sockets or bypass rings. Hardware timestamp each packet (lesson 7.5).
* **A/B arbitration**: take the first copy of each sequence number and drop
  duplicates. Line health metrics show which line is lagging.
* **Sequencing**: per-channel expected seq.
    - `seq == expected`: process it;
    - `seq < expected`: duplicate or old, drop it;
    - `seq > expected`: **gap**. Buffer later packets, request a retransmit
      or wait for a **snapshot**. While the gap is open the book is
      **stale**: mark instruments as such so strategies stop quoting.
* **Decode**: zero-copy over the packet buffer. Fixed-offset fields with
  explicit endianness. Validate message length before reading.
* **Book build**: an order-by-order book (MBO, by order id) aggregated into
  price levels (MBP). Integer prices in ticks (Module 10). Preallocated
  structures and no allocation per message.
* **Publish**: to strategies on other cores through SPSC rings or a
  **seqlock-ed top-of-book** in shared memory (Module 9). Conflate if the
  consumer only needs the latest state (`p03_conflating_queue.py`).
* Ownership: **single writer per book**. One thread owns the decode and book
  for a channel, so there are no locks. Scale by channel or symbol
  partitioning, never by sharing one book between threads.
* Observability without hot-path cost: counters in thread-local structs read
  by a monitor thread, and packet capture (pcap) on a mirror port for replay.
* Replay: the same handler code consumes pcap files, which gives backtests
  and incident reproduction with production code.

C++ -> Python
-------------
* Python can't be the hot handler at exchange rates, but this shape is exactly
  what you write for **research replay, pcap analysis, and feed
  verification**. `FeedHandler` below implements arbitration, gap detection
  with a buffer, staleness, decoding with `struct`, and a book update in about
  60 lines. It's the interview whiteboard answer, made runnable.

Say it out loud
---------------
"One pinned thread per channel does receive, A/B arbitration, sequence
checking, zero-copy decode and book update, as a single writer without locks.
Gaps buffer later packets, mark the book stale and trigger retransmit or
snapshot recovery. Strategies read through SPSC rings or a seqlocked top of
book. The same code replays pcap for testing."

Checkpoint
----------
Q: Seq 101 arrives while you expect 100. What do you do with 101, and what do
   you tell strategies?
A: Buffer 101 (don't apply it, since the book is missing 100's effect),
   request 100 (retransmit or snapshot), and mark the instrument stale so
   nobody trades on a possibly wrong book. Apply the buffered packets in
   order once the gap fills.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

MSG = struct.Struct("<QcqI")  # seq, side (b'B'/b'S'), price ticks, qty  (level update)


def packet(seq: int, side: bytes, price: int, qty: int) -> bytes:
    return MSG.pack(seq, side, price, qty)


@dataclass
class FeedHandler:
    expected: int = 1
    stale: bool = False
    pending: dict[int, bytes] = field(default_factory=dict)
    bids: dict[int, int] = field(default_factory=dict)
    asks: dict[int, int] = field(default_factory=dict)
    stats: dict[str, int] = field(default_factory=lambda: {"applied": 0, "dup": 0, "gaps": 0})
    requests: list[tuple[int, int]] = field(default_factory=list)  # retransmit (from, to)

    def on_packet(self, data: bytes) -> None:
        (seq,) = struct.unpack_from("<Q", data)
        if seq < self.expected or seq in self.pending:
            self.stats["dup"] += 1  # A/B duplicate or old
            return
        if seq > self.expected:
            if not self.stale:
                self.stats["gaps"] += 1
                self.requests.append((self.expected, seq - 1))
            self.stale = True
            self.pending[seq] = data
            return
        self._apply(data)
        while self.expected in self.pending:  # drain buffered packets in order
            self._apply(self.pending.pop(self.expected))
        if self.stale and not self.pending:
            self.stale = False

    def _apply(self, data: bytes) -> None:
        seq, side, price, qty = MSG.unpack_from(data)
        book = self.bids if side == b"B" else self.asks
        if qty:
            book[price] = qty
        else:
            book.pop(price, None)
        self.expected = seq + 1
        self.stats["applied"] += 1

    def top(self) -> tuple[int | None, int | None]:
        return (max(self.bids) if self.bids else None, min(self.asks) if self.asks else None)


def run_session() -> FeedHandler:
    pkts = {s: p for s, p in enumerate([
        packet(1, b"B", 19_010, 100), packet(2, b"S", 19_012, 50), packet(3, b"B", 19_011, 70),
        packet(4, b"S", 19_012, 0), packet(5, b"S", 19_013, 40)], start=1)}
    line_a = [1, 2, 4, 5]  # A dropped 3
    line_b = [1, 2, 3, 4, 5]
    fh = FeedHandler()
    arrivals = [("A", 1), ("B", 1), ("A", 2), ("B", 2), ("A", 4), ("A", 5), ("B", 3), ("B", 4), ("B", 5)]
    for line, s in arrivals:
        if s in (line_a if line == "A" else line_b):
            fh.on_packet(pkts[s])
    return fh


def main() -> None:
    fh = run_session()
    print("stats:", fh.stats, "| retransmit requests:", fh.requests, "| stale:", fh.stale)
    print("top of book (bid, ask):", fh.top())


def check() -> None:
    fh = run_session()
    assert fh.stats == {"applied": 5, "dup": 4, "gaps": 1}
    assert fh.requests == [(3, 3)] and not fh.stale and fh.top() == (19_011, 19_013)
    g = FeedHandler()
    g.on_packet(packet(2, b"B", 1, 1))
    assert g.stale and g.bids == {}  # don't apply past a gap


if __name__ == "__main__":
    main()
