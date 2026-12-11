"""Lock-Free Queue Concepts.

Source: https://algo.monster/courses/quant/quant_lock_free_queue_concepts
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What does lock-free actually mean? Walk me through the ABA problem in a CAS
stack, and why is memory reclamation the hard part?"

Model
-----
* Progress guarantees:
    - **blocking**: a thread stalled while holding a lock stalls everyone;
    - **obstruction-free**: a thread running alone finishes;
    - **lock-free**: *some* thread always makes progress (system-wide), and
      individual threads may starve;
    - **wait-free**: *every* thread finishes in a bounded number of steps.
  Lock-free is about **robustness to preemption**, not raw speed. A
  contended CAS loop can be slower than a good mutex.
* Treiber stack: `push`: `n->next = top; CAS(top, n->next, n)`.
  `pop`: `old = top; CAS(top, old, old->next)`.
* **ABA**: T1 reads `top = A`, `A->next = B`, then gets preempted. T2 pops A,
  pops B, frees B, pushes A back (or a new node reusing A's address). T1's CAS
  sees `top == A` and succeeds, installing `B`, which is freed or garbage.
  The stack is corrupted. `aba_scenario` replays this exactly.
* Fixes:
    - **tagged pointers / version counters**: CAS on (pointer, counter),
      using a 128-bit `cmpxchg16b` or spare high bits. The counter changed, so
      the CAS fails (`tagged=True` below);
    - **safe memory reclamation**: hazard pointers (readers publish what
      they're touching; free only unprotected nodes), epoch-based reclamation
      or RCU (free after every thread has passed a quiescent point), or never
      free (a pool with type-stable memory, plus tags);
    - in GC languages ABA from reuse mostly disappears (no address reuse
      while it's referenced).
* MPMC queues in practice: Michael-Scott (linked, needs SMR), and
  **Vyukov's bounded MPMC**: an array of slots, each with a sequence number.
  Producers and consumers CAS a ticket and then wait on their slot's
  sequence. It's simple, fast, and has no reclamation problem. Prefer bounded
  arrays.
* Engineering verdict: use SPSC rings where the topology allows (most HFT
  pipelines), a proven library (folly MPMCQueue, moodycamel, boost.lockfree)
  otherwise, and never a hand-rolled MPMC queue in production without model
  checking (Relacy, CDSChecker, TLA+).

C++ -> Python
-------------
* Python has no CAS on object references, and the GIL makes lock-free
  structures pointless for pure-Python data. The *concepts* still show up in
  distributed systems: **optimistic concurrency** with version numbers (a SQL
  `UPDATE ... WHERE version = ?`, etcd/ZooKeeper compare-and-swap, S3
  conditional writes). ABA appears there too, and the fix is the same:
  monotonically increasing versions instead of comparing values.
* `aba_scenario` simulates memory as a dict of addresses with CAS, so you can
  replay the interleaving exactly.

Say it out loud
---------------
"Lock-free means system-wide progress even if a thread is preempted mid-
operation. ABA: a CAS sees the same pointer value after the node was popped,
freed and reused. Tagged pointers or hazard pointers or epochs fix it.
Reclamation is the hard part, which is why I prefer bounded array-based
queues and SPSC topologies."

Checkpoint
----------
Q: Does a GC language make the Treiber stack ABA-safe?
A: Mostly, for node reuse: a node can't be recycled while T1 still holds a
   reference, so `top == A` really means the same live node. ABA on *values*
   (versions, counters) still needs tags.
"""

from __future__ import annotations


class Memory:
    """Nodes by address; `top` is a (pointer, tag) cell supporting CAS."""

    def __init__(self) -> None:
        self.nodes: dict[int, dict] = {}
        self.top: tuple[int | None, int] = (None, 0)
        self.free_list: list[int] = []
        self.next_addr = 0x1000

    def alloc(self, value: str) -> int:
        addr = self.free_list.pop() if self.free_list else self._fresh()
        self.nodes[addr] = {"value": value, "next": None}
        return addr

    def _fresh(self) -> int:
        self.next_addr += 0x40
        return self.next_addr

    def free(self, addr: int) -> None:
        self.nodes[addr] = {"value": "<freed>", "next": 0xDEAD}
        self.free_list.append(addr)

    def cas_top(self, expected: tuple, new_ptr: int | None, tagged: bool) -> bool:
        cur_ptr, cur_tag = self.top
        exp_ptr, exp_tag = expected
        if cur_ptr == exp_ptr and (not tagged or cur_tag == exp_tag):
            self.top = (new_ptr, cur_tag + 1)
            return True
        return False


def push(mem: Memory, value: str, tagged: bool) -> int:
    addr = mem.alloc(value)
    while True:
        snap = mem.top
        mem.nodes[addr]["next"] = snap[0]
        if mem.cas_top(snap, addr, tagged):
            return addr


def pop(mem: Memory, tagged: bool) -> int | None:
    while True:
        snap = mem.top
        if snap[0] is None:
            return None
        nxt = mem.nodes[snap[0]]["next"]
        if mem.cas_top(snap, nxt, tagged):
            return snap[0]


def walk(mem: Memory) -> list[str]:
    out, p, seen = [], mem.top[0], 0
    while p is not None and seen < 10:
        node = mem.nodes.get(p)
        if node is None or p == 0xDEAD:
            out.append("<garbage>")
            break
        out.append(node["value"])
        p, seen = node["next"], seen + 1
    return out


def aba_scenario(tagged: bool) -> tuple[bool, list[str]]:
    """T1 starts pop(), stalls; T2 pops A and B, frees B, pushes A's address again."""
    mem = Memory()
    push(mem, "C", tagged)
    push(mem, "B", tagged)
    push(mem, "A", tagged)  # stack: A -> B -> C
    t1_snapshot = mem.top  # T1 reads top = A
    t1_next = mem.nodes[t1_snapshot[0]]["next"]  # and A->next = B, then is preempted
    a = pop(mem, tagged)  # T2 pops A
    b = pop(mem, tagged)  # T2 pops B
    mem.free(b)
    mem.free(a)
    push(mem, "A'", tagged)  # the allocator reuses A's address
    t1_cas = mem.cas_top(t1_snapshot, t1_next, tagged)  # T1 resumes
    return t1_cas, walk(mem)


def main() -> None:
    for tagged in (False, True):
        ok, stack = aba_scenario(tagged)
        print(f"tagged={tagged!s:5}: T1's stale CAS succeeded={ok!s:5} -> stack {stack}")


def check() -> None:
    ok, stack = aba_scenario(tagged=False)
    assert ok and stack[0] == "<freed>"  # top now points at freed node B
    ok, stack = aba_scenario(tagged=True)
    assert not ok and stack == ["A'", "C"]
    mem = Memory()
    for v in "xyz":
        push(mem, v, True)
    assert walk(mem) == ["z", "y", "x"]
    assert pop(mem, True) is not None and walk(mem) == ["y", "x"]


if __name__ == "__main__":
    main()
