"""Container Invalidation and Stable Handles.

Source: https://algo.monster/courses/quant/quant_container_invalidation_stable_handles
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your order book keeps `Order*` into a `std::vector<Order>` for O(1) cancel.
What breaks, and how do you give out handles that stay valid?"

Model: what each operation invalidates
--------------------------------------
    container       insert                               erase
    vector          growth: ALL; else at/after the point at/after the point
    deque           middle: all; ends: iterators only    middle: all; ends: erased only
                    (references survive end inserts)
    list / map/set  nothing                              only the erased node
    unordered_map   rehash: iterators (refs/ptrs stay)   only the erased node
    flat/open-addr  any insert may move everything       may move (backward shift)

Stable-handle designs, from simplest to most robust:
1. **Index into a vector you never shrink or reorder**: stable across growth
   (the index survives a reallocation; the pointer doesn't). It fails once you
   erase or compact.
2. **Node containers** (`list`, `map`, `unordered_map` values): stable
   addresses, but scattered memory.
3. **Pools/arenas with a free list**: stable addresses, contiguous chunks,
   O(1) alloc and free (`p06_pool_allocator.py` in Module 3).
4. **Generational handles / slot maps**: handle = (index, generation). On
   free, the slot's generation is bumped, so a stale handle is *detected*
   instead of silently aliasing a reused slot (the ABA problem for handles).
   `p03_generational_handle_pool.py` in this module is the drill, and the
   `SlotMap` below is the compact version.
* Also: `reserve()` up front if a hard maximum exists. Don't hold iterators
  across calls that might mutate. Erase-while-iterating with
  `it = c.erase(it)`.

C++ -> Python
-------------
* Python can't dangle, but the logical bugs remain:
    - **list + index**: insert/pop shifts the elements, so a stored index
      silently names a different order (lesson 2.1's `stale_index`);
    - **mutating a dict/set during iteration** raises `RuntimeError` (Python
      detects it);
    - **mutating a list during iteration** silently skips elements
      (`skip_on_remove` shows this). Iterate over a copy, or build a new list.
* A Python order book keys orders by exchange order id in a `dict`. Python
  dict entries don't have stable *positions* (compaction on resize), but keys
  are the handle. Use a `SlotMap` when you want dense, reusable integer
  handles (for NumPy-backed state, or IDs shared with C).

Say it out loud
---------------
"Vector growth invalidates every pointer; indices survive growth but not
erasure. For handles that survive churn I use a slot map: index plus
generation, so stale handles fail loudly instead of aliasing a reused slot."

Checkpoint
----------
Q: unordered_map rehashes. Is a stored `Order&` to a value still valid? An
   iterator?
A: The reference yes (the node didn't move), the iterator no.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Handle:
    index: int
    generation: int


class SlotMap:
    def __init__(self) -> None:
        self.values: list[object] = []
        self.generations: list[int] = []
        self.free: list[int] = []

    def insert(self, value: object) -> Handle:
        if self.free:
            i = self.free.pop()
            self.values[i] = value
        else:
            i = len(self.values)
            self.values.append(value)
            self.generations.append(0)
        return Handle(i, self.generations[i])

    def get(self, h: Handle) -> object | None:
        if h.index < len(self.values) and self.generations[h.index] == h.generation:
            return self.values[h.index]
        return None  # stale handle detected

    def remove(self, h: Handle) -> bool:
        if self.get(h) is None:
            return False
        self.values[h.index] = None
        self.generations[h.index] += 1
        self.free.append(h.index)
        return True


def skip_on_remove() -> list[int]:
    qtys = [0, 0, 5, 0, 7]
    for q in qtys:  # BUG: removing while iterating shifts the next element under the cursor
        if q == 0:
            qtys.remove(q)
    return qtys


def dict_mutation_detected() -> bool:
    book = {1: "a", 2: "b"}
    try:
        for k in book:
            book[k + 10] = "x"
    except RuntimeError:
        return True
    return False


def main() -> None:
    sm = SlotMap()
    h1 = sm.insert("order 101")
    sm.remove(h1)
    h2 = sm.insert("order 202")  # reuses slot 0
    print("handles:", h1, h2, "| stale lookup:", sm.get(h1), "| live lookup:", sm.get(h2))
    print("remove-while-iterating leaves:", skip_on_remove())
    print("dict mutation during iteration raises:", dict_mutation_detected())


def check() -> None:
    sm = SlotMap()
    h1 = sm.insert("a")
    assert sm.remove(h1) and not sm.remove(h1)
    h2 = sm.insert("b")
    assert h2.index == h1.index and h2.generation == h1.generation + 1
    assert sm.get(h1) is None and sm.get(h2) == "b"
    assert skip_on_remove() == [5, 0, 7]  # a zero survived
    assert dict_mutation_detected()


if __name__ == "__main__":
    main()
