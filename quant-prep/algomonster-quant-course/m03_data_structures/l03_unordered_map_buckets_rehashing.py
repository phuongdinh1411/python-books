"""unordered_map Buckets, Load Factor, and Rehashing.

Source: https://algo.monster/courses/quant/quant_unordered_map_buckets_rehashing
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Your order-id map is O(1), yet p99.9 has 2 ms spikes every few minutes. What's
happening inside `std::unordered_map`?"

Model
-----
* `std::unordered_map` is **separate chaining**: a bucket array of pointers
  into singly linked node lists. The standard's iterator and reference
  guarantees effectively force nodes. Each insert allocates a node (key,
  value, next pointer, often a cached hash).
* `load_factor = size / bucket_count`. When an insert would exceed
  `max_load_factor` (default **1.0**), the table **rehashes**: it allocates
  a bigger bucket array (about 2x; libstdc++ uses primes) and relinks every
  node. That's O(n) in one insert, and it's the 2 ms spike. Iterators are
  invalidated; references and pointers to elements stay valid.
* Lookup cost: hash the key, index the bucket (`% prime` is a slow integer
  division; power-of-two masks need good hash mixing), then chase 1+ node
  pointers, each a likely cache miss.
* Hash quality: `std::hash<int>` is the identity in libstdc++ and libc++. With
  power-of-two bucket counts, keys sharing low bits (order ids that step by
  64) collide into the same bucket. Prime moduli hide this at the cost of
  the division.
* Fixes for the hot path:
    - `reserve(expected_max)` at startup: no rehash during the session;
    - an open-addressing flat map (`absl::flat_hash_map`, `boost::unordered_flat_map`,
      robin hood, Swiss tables): no per-node allocation, one probe sequence in
      contiguous memory, metadata bytes checked with SIMD;
    - if ids are dense and exchange-assigned, use a plain vector indexed by
      `id - base` (lesson 3.1);
    - the Chained Hash Map and Open-Addressing Map problems
      (`p01_chained_hash_map.py`, `p02_open_addressing_map.py`) build both.

C++ -> Python
-------------
* CPython `dict` is **open addressing** with a perturbed probe sequence, a
  compact insertion-ordered entries array, and a sparse index table. It
  resizes when 2/3 full, to a size based on `used * 3`. Resizes are O(n)
  spikes just like rehashes, and `dict_resize_points` finds them with
  `sys.getsizeof`. There's no `reserve`. Building with `dict.fromkeys(keys)`
  or a comprehension sizes the table once.
* `hash(int)` is (nearly) the identity (`hash(-1) == -2`, because -1 is the
  C error code). Probing perturbs with the high bits, so strided keys don't
  degrade the way they do with identity-hash + power-of-two buckets.
* String hashes are randomized per process (`PYTHONHASHSEED`) to stop
  hash-flooding DoS. The C++ lesson: an attacker-controlled key on a
  chained map degrades it to O(n).

Say it out loud
---------------
"Chaining with nodes: an allocation per insert and a pointer chase per lookup.
When size passes max_load_factor x buckets it rehashes everything in one
insert, which is my latency spike. I reserve the worst case at startup, or
move to a flat open-addressing map, or index a vector if ids are dense."

Checkpoint
----------
Q: After `reserve(1'000'000)`, can inserting the 500,000th element rehash?
A: No. reserve sets bucket_count >= n / max_load_factor, so no rehash
   happens until size exceeds 1M (unless you lower max_load_factor).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass, field


@dataclass
class ChainedMapModel:
    buckets: int = 8
    max_load: float = 1.0
    size: int = 0
    rehashes: list[int] = field(default_factory=list)  # sizes at which a rehash happened
    relinked: int = 0
    node_allocs: int = 0

    def reserve(self, n: int) -> None:
        need = int(n / self.max_load) + 1
        if need > self.buckets:
            self.buckets = need

    def insert(self) -> None:
        self.node_allocs += 1
        if (self.size + 1) / self.buckets > self.max_load:
            self.rehashes.append(self.size)
            self.relinked += self.size
            self.buckets *= 2
        self.size += 1


def bucket_collisions(keys: list[int], buckets: int) -> int:
    """Max chain length with identity hash and a power-of-two mask."""
    counts: dict[int, int] = {}
    for k in keys:
        b = k & (buckets - 1)
        counts[b] = counts.get(b, 0) + 1
    return max(counts.values())


def dict_resize_points(n: int) -> list[int]:
    d: dict[int, int] = {}
    last, points = sys.getsizeof(d), []
    for i in range(n):
        d[i] = i
        s = sys.getsizeof(d)
        if s != last:
            points.append(len(d))
            last = s
    return points


def main() -> None:
    m = ChainedMapModel()
    for _ in range(1_000_000):
        m.insert()
    print(f"no reserve: {len(m.rehashes)} rehashes, {m.relinked:,} node relinks, largest at size {m.rehashes[-1]:,}")
    r = ChainedMapModel()
    r.reserve(1_000_000)
    for _ in range(1_000_000):
        r.insert()
    print(f"reserve(1M): {len(r.rehashes)} rehashes; node allocations still {r.node_allocs:,}")
    strided = [i * 64 for i in range(1024)]
    print("ids stepping by 64 into 1024 power-of-two buckets: longest chain =", bucket_collisions(strided, 1024))
    print("CPython dict resize points:", dict_resize_points(2000))
    print("hash(-1) =", hash(-1), "| hash(12345) =", hash(12345))


def check() -> None:
    m = ChainedMapModel(buckets=1)
    for _ in range(9):
        m.insert()
    assert m.rehashes == [1, 2, 4, 8] and m.relinked == 15
    r = ChainedMapModel()
    r.reserve(1000)
    for _ in range(1000):
        r.insert()
    assert r.rehashes == [] and r.node_allocs == 1000
    assert bucket_collisions([i * 64 for i in range(1024)], 1024) == 64
    assert bucket_collisions(list(range(1024)), 1024) == 1
    pts = dict_resize_points(1000)
    assert pts and pts == sorted(pts) and len(pts) < 15
    assert hash(-1) == -2


if __name__ == "__main__":
    main()
