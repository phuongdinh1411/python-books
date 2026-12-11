"""Condition Variables and Producer-Consumer Queues.

Source: https://algo.monster/courses/quant/quant_condition_variables_producer_consumer
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Write a bounded blocking queue. Why must `wait` be in a `while` loop? How do
you shut it down cleanly?"

Model
-----
* A condition variable lets a thread **sleep until a predicate over shared
  state becomes true**. It's always used with the mutex that protects that
  state:

      std::unique_lock lk(m);
      not_empty.wait(lk, [&]{ return !q.empty() || closed; });   // loops inside

* `wait` atomically unlocks and sleeps, then re-locks before returning. The
  **while loop** (or the predicate overload) is mandatory:
    - **spurious wakeups** are allowed by the standard;
    - **stolen wakeups**: between the notify and you re-acquiring the lock,
      another consumer can take the item;
    - with `notify_all`, every waiter wakes but only one finds work.
* **Lost wakeup**: changing the predicate *without* holding the mutex lets
  the change land between a waiter's check and its sleep, so the waiter
  sleeps forever. Always modify the state under the lock. The notify itself
  may happen after unlocking, which avoids waking a thread straight into a
  blocked mutex.
* A bounded queue uses one mutex, a `not_empty` CV (consumers wait),
  `not_full` CV (producers wait), and `notify_one` on each transition.
  Bounding is **backpressure**: a slow consumer throttles producers instead
  of growing memory without limit (`p04_bounded_queue_trace.py` traces exact
  block/wake order).
* **Shutdown**: a `closed` flag in the predicate. `close()` sets it under the
  lock and calls `notify_all` on both CVs. Consumers drain what's left, then
  get "closed". Producers get an error. A poison pill (one per consumer) is
  the alternative.
* Latency: a CV handoff costs a futex wake plus a context switch, several µs
  and jittery. HFT hot paths **spin** on an SPSC ring instead (lesson 4.5)
  and save CVs for control paths.

C++ -> Python
-------------
* `threading.Condition(lock)` has the same semantics, and
  `cond.wait_for(predicate)` is the predicate overload. `queue.Queue` is built
  exactly like this: one mutex and the conditions `not_empty`, `not_full`,
  `all_tasks_done`. Python 3.13 adds `Queue.shutdown()`.
* `BoundedQueue` below is the interview answer in Python, with `close()`.
* asyncio has `asyncio.Condition` / `asyncio.Queue(maxsize)` with the same
  contract. Cooperative scheduling removes OS-level spurious wakeups, but
  stolen wakeups (another task takes the item first) still happen, so keep
  the `while` loop or use `wait_for(predicate)`.

Say it out loud
---------------
"One mutex, two condition variables. Wait in a predicate loop because of
spurious and stolen wakeups. Mutate state only under the lock so no wakeup is
lost. A capacity bound gives backpressure. Shutdown is a closed flag in the
predicate plus notify_all."

Checkpoint
----------
Q: A producer does `ready = true; cv.notify_one();` without the mutex, and
   the consumer does `lock; if (!ready) cv.wait(lk);`. What can go wrong?
A: A lost wakeup: the consumer checks `ready` (false), then the producer sets
   it and notifies before the consumer sleeps, so the consumer sleeps forever.
   Set `ready` under the mutex, and wait in a loop.
"""

from __future__ import annotations

import threading
from collections import deque


class Closed(Exception):
    pass


class BoundedQueue:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.items: deque = deque()
        self.closed = False
        self.lock = threading.Lock()
        self.not_empty = threading.Condition(self.lock)
        self.not_full = threading.Condition(self.lock)
        self.producer_waits = 0

    def put(self, item) -> None:
        with self.lock:
            while len(self.items) >= self.capacity and not self.closed:
                self.producer_waits += 1
                self.not_full.wait()
            if self.closed:
                raise Closed
            self.items.append(item)
            self.not_empty.notify()

    def get(self):
        with self.lock:
            self.not_empty.wait_for(lambda: self.items or self.closed)
            if not self.items:  # closed and drained
                raise Closed
            item = self.items.popleft()
            self.not_full.notify()
            return item

    def close(self) -> None:
        with self.lock:
            self.closed = True
            self.not_empty.notify_all()
            self.not_full.notify_all()


def pipeline(producers: int = 3, consumers: int = 2, per_producer: int = 500, capacity: int = 8):
    q = BoundedQueue(capacity)
    totals: list[int] = []
    totals_lock = threading.Lock()

    def produce(base: int) -> None:
        for i in range(per_producer):
            q.put(base * per_producer + i)

    def consume() -> None:
        s = 0
        while True:
            try:
                s += q.get()
            except Closed:
                break
        with totals_lock:
            totals.append(s)

    cs = [threading.Thread(target=consume) for _ in range(consumers)]
    ps = [threading.Thread(target=produce, args=(b,)) for b in range(producers)]
    for t in cs + ps:
        t.start()
    for t in ps:
        t.join()
    q.close()
    for t in cs:
        t.join()
    n = producers * per_producer
    return sum(totals), n * (n - 1) // 2, q.producer_waits


def main() -> None:
    got, expected, waits = pipeline()
    print(f"sum consumed {got:,} == expected {expected:,}: {got == expected}; producers blocked {waits} times (backpressure)")
    q = BoundedQueue(2)
    q.put("a")
    q.close()
    print("after close, a consumer drains:", q.get())
    try:
        q.get()
    except Closed:
        print("then sees Closed")


def check() -> None:
    got, expected, waits = pipeline()
    assert got == expected and waits > 0
    q = BoundedQueue(1)
    q.put(1)
    q.close()
    assert q.get() == 1
    for op in (q.get, lambda: q.put(2)):
        try:
            op()
            raise AssertionError
        except Closed:
            pass


if __name__ == "__main__":
    main()
