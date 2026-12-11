"""Threads, Shared State, and Data Races.

Source: https://algo.monster/courses/quant/quant_threads_shared_state_data_races (C++)

Interview prompt
----------------
"Two threads each did 5M increments and the counter reads 5,027,405. Why?"
and "Is a data race the same thing as a race condition?"

Model
-----
* A thread has its own stack, registers and code position. The heap, globals
  and anything reachable through a pointer are shared. The scheduler can pause
  a thread between any two instructions.
* `++counter` is load -> add -> store. If A loads 41 and gets paused, then B
  loads 41 and stores 42, then A stores 42, both increments ran and the counter
  moved by one: a **lost update**. Two threads, one increment each, starting at
  41: the result is 42 or 43. `enumerate_interleavings` counts all 20
  schedules. 2 of them give 43 and 18 give 42.
* **Data race** (an access fault): two threads touch the same location, at
  least one writes, and nothing synchronizes them. In C++ that is
  **undefined behavior** for the whole program. The compiler assumes there are
  no races, so it may keep the counter in a register and store it once.
  ThreadSanitizer (`-fsanitize=thread`) catches the access itself.
* **Race condition** (an ordering fault): the outcome depends on timing even
  when every access is synchronized. Example: "if position < limit, send." Two
  threads both pass the check before either records its order, and the limit
  is breached. The fix is to make check and act one atomic step.
* Get it correct first, then fast: mutex, then atomics, then design the
  sharing away (SPSC queues).

C++ -> Python
-------------
* `counter += 1` is still several bytecodes (`LOAD_GLOBAL`, `BINARY_OP`,
  `STORE_GLOBAL`, see `increment_bytecode`). The GIL makes each bytecode
  atomic, but **not the sequence**. Code that relies on the GIL for
  `+=` is wrong.
* In CPython 3.12 a thread switch only happens at eval-breaker checks (calls,
  backward jumps), so a bare `counter += 1` loop rarely loses updates in
  practice. It can still lose them, and it will lose them on the free-threaded
  3.13t build (PEP 703), where there is no GIL. `forced_lost_update` uses a
  `Barrier` to force the bad schedule deterministically.
* Python has no UB. A race gives wrong values, never time-travel optimizations.
* Python tools: `threading.Lock` (mutex), `queue.Queue` (synchronized
  handoff), `itertools.count()` / `next()` (atomic under the GIL in CPython,
  but an implementation detail). For processes use `multiprocessing.Value`
  with `get_lock()`.
* The check-then-act race condition is identical in Python and is the one
  that matters for risk code. `RiskGate` shows both the broken and the fixed
  version.

Say it out loud
---------------
* "Data race vs race condition?" -> "Data race: unsynchronized conflicting
  access, UB in C++. Race condition: an outcome that depends on ordering
  (check-then-act), possible even with every access synchronized."
* "Why does racy code pass tests?" -> "The interleavings depend on the
  scheduler, and at -O2 the compiler may hoist the variable into a register.
  Use TSan."

Checkpoint: two increments from 41 can end at 42 or 43, and in C++ a data race
technically allows even stranger results.
"""

from __future__ import annotations

import dis
import itertools
import threading
import time
from collections import Counter

# ---------------------------------------------------------------- the model


def enumerate_interleavings(start: int = 41, threads: int = 2) -> Counter[int]:
    """Every schedule of `threads` x (load, add, store). Final value -> count."""
    steps = [t for t in range(threads) for _ in range(3)]
    results: Counter[int] = Counter()
    for schedule in set(itertools.permutations(steps)):
        memory, reg, pc = start, [0] * threads, [0] * threads
        for t in schedule:
            if pc[t] == 0:
                reg[t] = memory  # load
            elif pc[t] == 1:
                reg[t] += 1  # add
            else:
                memory = reg[t]  # store
            pc[t] += 1
        results[memory] += 1
    return results


counter = 0


def increment_bytecode() -> list[str]:
    def bump() -> None:
        global counter
        counter += 1

    ops = [i.opname for i in dis.get_instructions(bump) if i.opname != "RESUME"]
    # keep load .. store; drop the implicit `return None` (RETURN_CONST <=3.13, LOAD_CONST+RETURN_VALUE 3.14)
    return ops[: next(k for k, op in enumerate(ops) if op.startswith("STORE")) + 1]


# ------------------------------------------------------- real threads


def forced_lost_update(start: int = 41) -> int:
    """Both threads load before either stores (forced with a Barrier) -> 42."""
    box = {"value": start}
    both_loaded = threading.Barrier(2)

    def worker() -> None:
        reg = box["value"]  # load
        both_loaded.wait()  # the scheduler "pauses" us here
        box["value"] = reg + 1  # add + store from a stale read

    ts = [threading.Thread(target=worker) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return box["value"]


def racy_counter(n: int, threads: int = 4) -> int:
    """Widened window (sleep(0) yields the GIL between load and store)."""
    box = {"value": 0}

    def worker() -> None:
        for _ in range(n):
            reg = box["value"]
            time.sleep(0)
            box["value"] = reg + 1

    ts = [threading.Thread(target=worker) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return box["value"]


def locked_counter(n: int, threads: int = 4) -> int:
    box, lock = {"value": 0}, threading.Lock()

    def worker() -> None:
        for _ in range(n):
            with lock:  # load-add-store becomes one critical section
                reg = box["value"]
                time.sleep(0)
                box["value"] = reg + 1

    ts = [threading.Thread(target=worker) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return box["value"]


# ------------------------------------------- race condition, no data race


class RiskGate:
    """Every access to `position` is locked, yet `try_send_racy` can breach."""

    def __init__(self, limit: int) -> None:
        self.limit, self.position = limit, 0
        self.lock = threading.Lock()

    def read(self) -> int:
        with self.lock:
            return self.position

    def add(self, qty: int) -> None:
        with self.lock:
            self.position += qty

    def try_send_racy(self, qty: int, between=lambda: None) -> bool:
        if self.read() + qty <= self.limit:  # check
            between()  # another thread checks here too
            self.add(qty)  # act
            return True
        return False

    def try_send(self, qty: int) -> bool:
        with self.lock:  # check and act are one step
            if self.position + qty <= self.limit:
                self.position += qty
                return True
            return False


def check_then_act(fixed: bool, limit: int = 100, qty: int = 60) -> tuple[list[bool], int]:
    gate = RiskGate(limit)
    gate_open = threading.Barrier(2)
    results: list[bool] = []

    def worker() -> None:
        if fixed:
            gate_open.wait()
            results.append(gate.try_send(qty))
        else:
            results.append(gate.try_send_racy(qty, between=gate_open.wait))

    ts = [threading.Thread(target=worker) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return sorted(results), gate.position


def main() -> None:
    print("all schedules of 2 x (load, add, store) from 41:", dict(enumerate_interleavings()))
    print("`counter += 1` bytecode:", increment_bytecode())
    print("forced lost update, 41 + 2 increments =", forced_lost_update())
    n, k = 2_000, 4
    print(f"racy counter (window widened): expected {n * k}, got {racy_counter(n, k)}")
    print(f"locked counter:                expected {n * k}, got {locked_counter(n, k)}")
    print("check-then-act, racy  (sent, position):", check_then_act(fixed=False), "limit 100")
    print("check-then-act, fixed (sent, position):", check_then_act(fixed=True), "limit 100")


if __name__ == "__main__":
    main()
