"""SPSC Ring Buffer Handoff.

Source: https://algo.monster/courses/quant/quant_spsc_ring_buffer_handoff
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Hand market-data updates from the feed thread to the strategy thread with
minimal latency. Design the queue: indices, memory ordering, cache layout,
and what happens when it's full."

Model
-----
* **Single producer, single consumer** means each index has exactly one
  writer. The producer owns `tail`, the consumer owns `head`. No CAS and no
  locks are needed, just loads and stores with acquire/release.
* Layout and operations:
    - capacity is a power of two, so `slot = index & (cap - 1)`. Use
      ever-increasing 64-bit indices (they never wrap in practice). Then
      `size = tail - head` and full means `tail - head == cap`, with no wasted
      slot and no ambiguity.
    - push: write `buf[tail & mask]`, then `tail.store(tail + 1, release)`.
    - pop: `t = tail.load(acquire)`. If `head < t`, read `buf[head & mask]`,
      then `head.store(head + 1, release)`.
    - release/acquire makes the slot contents visible before the index that
      publishes them (lesson 4.4).
* **Cache layout is the performance**:
    - put `head` and `tail` on **separate cache lines** (`alignas(64)`), or
      every push invalidates the consumer's line (false sharing, Module 5);
    - **cached opposite index**: the producer keeps a local copy of `head` and
      only re-reads the shared one when the ring *looks* full. The consumer
      does the same with `tail`. Most operations then touch only lines the
      thread owns. `SpscRing.shared_index_reads` counts how often each side
      has to look at the other's index;
    - slots sized or padded so one message isn't split across lines, and
      batch publishing (write 8 slots, publish tail once).
* **Full-queue policy** is a business decision: block or spin (lossless,
  backpressures the feed, which is dangerous because the NIC keeps arriving),
  drop newest, drop oldest, or **conflate** (keep the latest per symbol,
  `p03_conflating_queue.py`). `p05_ring_buffer_backpressure.py` simulates the
  policies.
* Waiting: busy-spin on a pinned core (lowest latency, burns a core), spin
  then `pause`/yield, or block on a futex. Latency is 50-100 ns core-to-core
  for a spinning design vs µs for a CV handoff.

C++ -> Python
-------------
* `SpscRing` below has the same algorithm over a preallocated list. Under the
  GIL, each index store is atomic and ordered, so the logic is correct, and
  the cached-index trick still cuts the number of shared reads (useful in a
  shared-memory version between processes).
* `collections.deque.append`/`popleft` is thread-safe for one producer and
  one consumer and is the fastest stdlib handoff. `queue.Queue` adds a mutex
  and conditions (about 1 µs or more per op) but gives you blocking and
  bounding.
* For process-to-process: a ring in `multiprocessing.shared_memory` with
  NumPy indices. Python can't emit release/acquire, so pair it with a lock
  or semaphore, or use one slot per message with a sequence number.

Say it out loud
---------------
"Producer owns tail, consumer owns head. Monotonic 64-bit indices masked into
a power-of-two buffer. Write the slot, then release-store tail; acquire-load
tail, then read the slot. Head and tail on separate lines, each side caching
the other's index, and an explicit full policy: drop, conflate, or
backpressure."

Checkpoint
----------
Q: Why can't the producer publish `tail` before writing the slot, even on
   x86?
A: The consumer could see the new tail and read a stale slot. On x86 the
   hardware keeps store order, but the compiler can reorder unless the store
   is a release (or stronger). The publish has to come last.
"""

from __future__ import annotations

import threading


class SpscRing:
    def __init__(self, capacity: int) -> None:
        assert capacity & (capacity - 1) == 0, "power of two"
        self.mask = capacity - 1
        self.buf = [None] * capacity
        self.head = 0  # written only by the consumer
        self.tail = 0  # written only by the producer
        self._head_cache = 0  # producer's view of head
        self._tail_cache = 0  # consumer's view of tail
        self.shared_index_reads = {"producer": 0, "consumer": 0}

    def try_push(self, item) -> bool:
        t = self.tail
        if t - self._head_cache > self.mask:  # looks full: refresh
            self._head_cache = self.head
            self.shared_index_reads["producer"] += 1
            if t - self._head_cache > self.mask:
                return False
        self.buf[t & self.mask] = item
        self.tail = t + 1  # release: publish after the slot write
        return True

    def try_pop(self):
        h = self.head
        if h == self._tail_cache:  # looks empty: refresh
            self._tail_cache = self.tail
            self.shared_index_reads["consumer"] += 1
            if h == self._tail_cache:
                return None
        item = self.buf[h & self.mask]
        self.buf[h & self.mask] = None
        self.head = h + 1
        return item

    def __len__(self) -> int:
        return self.tail - self.head


def burst_reads(n: int, capacity: int, burst: int) -> dict[str, int]:
    """Producer writes `burst` items, consumer drains them, repeat (deterministic)."""
    ring = SpscRing(capacity)
    for start in range(0, n, burst):
        for i in range(start, min(n, start + burst)):
            assert ring.try_push(i)
        while ring.try_pop() is not None:
            pass
    return ring.shared_index_reads


def handoff(n: int, capacity: int = 1024) -> tuple[bool, dict[str, int]]:
    ring = SpscRing(capacity)
    received: list[int] = []

    def produce():
        i = 0
        while i < n:
            if ring.try_push(i):
                i += 1

    def consume():
        while len(received) < n:
            item = ring.try_pop()
            if item is not None:
                received.append(item)

    ts = [threading.Thread(target=produce), threading.Thread(target=consume)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return received == list(range(n)), ring.shared_index_reads


def main() -> None:
    ok, _ = handoff(50_000)
    print("threaded in-order, lossless handoff of 50,000 items:", ok)
    print("shared-index reads for 50,000 items in bursts of 64 (vs 50,000 per side uncached):",
          burst_reads(50_000, 1024, 64))
    r = SpscRing(4)
    print("push 5 into capacity 4:", [r.try_push(i) for i in range(5)], "| size", len(r))


def check() -> None:
    r = SpscRing(4)
    assert [r.try_push(i) for i in range(5)] == [True] * 4 + [False]
    assert [r.try_pop() for _ in range(5)] == [0, 1, 2, 3, None]
    for i in range(10):  # wrap-around
        assert r.try_push(i) and r.try_pop() == i
    ok, _ = handoff(20_000, capacity=256)
    assert ok
    reads = burst_reads(10_000, 1024, 100)
    assert reads["producer"] <= 100 and reads["consumer"] <= 2 * 100 + 1


if __name__ == "__main__":
    main()
