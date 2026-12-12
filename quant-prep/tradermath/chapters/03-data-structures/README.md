# Chapter 3 — Data Structures You Implement, Not Import

Original teaching material for the topics in Section 3 of the course outline (lessons 8–11). It isn't the course's text.

Reference code is in [`ch03_structures.py`](ch03_structures.py) and tests in [`test_ch03.py`](test_ch03.py). Every structure is fuzz-tested against a trivially correct model: a `deque`, a `dict`, or a brute-force LFU.

```bash
uv run pytest chapters/03-data-structures -v
```

**Why "implement, not import"?** These structures are the inside of trading systems: ring buffers carry messages between threads, hash maps index orders by id, heaps track the best price and the next timer to fire, and caches hold reference data. Interviewers ask you to build them so they can see whether you understand **invariants** and **costs**, and so they can extend them live.

---

## 1. Arrays, nodes and the cost of a pointer (lesson 8)

### Memory: why contiguous wins

A CPU doesn't fetch single bytes. It fetches 64-byte **cache lines**, and it prefetches the next lines when you walk memory sequentially. Rough latencies:

| Access | Approx. cost |
|---|---|
| L1 cache hit | ~1 ns |
| L2 / L3 | ~4 / ~15 ns |
| Main memory (cache miss) | ~80–100 ns |

- An **array** walk touches consecutive lines, so the prefetcher hides almost all the latency.
- A **linked list** walk follows a pointer to an arbitrary address, so each node can be a full cache miss. A list traversal can be 10–50× slower than an array traversal of the same length.

That's why low-latency C++ code prefers flat arrays, ring buffers and object pools. **Python caveat:** a Python `list` is a contiguous array of *pointers* to objects scattered on the heap, so even a list of ints involves pointer chasing. That's one reason NumPy, with its contiguous raw values, is so much faster (Chapter 6).

### Dynamic arrays

`list.append` is **amortized O(1)**: when the array is full, CPython allocates a bigger one (growing by ~1.125× plus a constant) and copies. Over n appends, the total copying is O(n). Name the amortized-vs-worst-case distinction when you talk about complexity.

### Ring buffer (circular queue)

A fixed array, a `head` index and a `size`. The slot for the k-th element is `(head + k) % capacity`.

```
capacity 5, head=3, size=3:   [ C | _ | _ | A | B ]      logical order: A B C
                                 ^tail          ^head
```

Invariants: `0 <= size <= capacity`; logical element i is at `(head + i) % capacity`.

Design decisions you must state (see `RingBuffer`):

- **When full:** reject (`push` → `False`), overwrite the oldest (`push_overwrite`, good for "last N ticks"), or block (a thread-safe queue).
- **When empty:** return a sentinel or raise. A sentinel like `None` is ambiguous if `None` can be a stored value, which is why the reference raises `IndexError`.
- **Clear popped slots** (`buf[head] = None`) so the buffer doesn't keep dead objects alive.
- `head + size` vs separate `head`/`tail`: with only head and tail you can't tell full from empty without wasting a slot or keeping a count.

**Lock-free single-producer/single-consumer (SPSC) queue (concept).** In C++, a ring buffer where only the producer writes `tail` and only the consumer writes `head` needs no locks, just atomic loads and stores with acquire/release ordering. It's the classic low-latency inter-thread channel. In Python you'd use `queue.Queue` instead (Chapter 6).

---

## 2. Hash maps from the inside (lesson 9)

### Mechanics

`index = hash(key) mod capacity`. Two keys landing in the same slot is a **collision**. Two families handle it:

| | Chaining | Open addressing (`OpenAddressMap`, and CPython's `dict`) |
|---|---|---|
| Collision | a list per bucket | probe other slots: linear (i+1, i+2, …) in `OpenAddressMap`; CPython's `dict` uses a pseudo-random sequence (`i = (5*i + 1 + perturb) % size`, with `perturb` taking in the higher hash bits) |
| Memory | a pointer per node | one flat array, cache-friendly |
| Delete | remove from the list | needs **tombstones** |
| Load factor limit | can exceed 1 | must stay well below 1 (typically ≤ 2/3) |

### Why tombstones?

Keys A, B and C all hash to slot 2, so with linear probing they end up in slots 2, 3 and 4. Delete B by marking slot 3 **EMPTY**, and a lookup for C now stops at slot 3 and wrongly reports "not found". A **tombstone** says "keep probing past me". Inserts can reuse the first tombstone they pass. `test_delete_then_reinsert_finds_key_past_tombstone` checks exactly this.

Tombstones pile up and lengthen probes, so the reference counts them in the resize trigger, `(live + tombstones) / capacity > 2/3`. On resize it rehashes only live keys, keeping the same size if most slots are tombstones. `test_tombstones_do_not_grow_table_forever` inserts and deletes 10,000 keys and checks the table stays tiny.

### Complexity you should state precisely

- **Expected** O(1) per operation under reasonable hashing, with **amortized** resize cost.
- **Worst case** O(n) when all keys collide (see the `Collide` key in the tests). Attackers can force this ("hash flooding"), which is why Python randomizes `str` hashes per process (`PYTHONHASHSEED`).
- A resize is a single O(n) operation. Doubling capacity makes it amortized O(1) per insert.

### Python details worth knowing

- Keys must be hashable, and `a == b` must imply `hash(a) == hash(b)`. Don't use mutable objects as keys.
- `dict` preserves insertion order. CPython 3.6 did this as an implementation detail, and 3.7 made it a language guarantee. It's a compact array of entries plus a sparse index table (see below).
- Why CPython doesn't probe linearly: `hash(int) == int` and the first slot uses only the low bits, so keys like `0, 1024, 2048, …` (same low bits) all collide at one slot, and linear probing would turn that into a long cluster. Mixing in the higher bits via `perturb` spreads them out, and the `5*i + 1` recurrence still visits every slot eventually. (Consecutive ints are the *good* case: they land in distinct slots.)
- `hash(-1) == hash(-2)` in CPython (−1 is reserved as an error code). It's a fun trivia question.

### How `dict` keeps insertion order

Before 3.6, CPython's `dict` was one sparse array of `(hash, key, value)` slots, so iteration order was whatever order the slots happened to be in. The compact dict splits that into two arrays:

- **Entries:** a dense array of `(hash, key, value)` rows, appended in insertion order. It holds only about 2/3 of the capacity, because the table resizes before it gets fuller than that.
- **Indices:** a sparse array of size `capacity`, which is the actual hash table. Each slot is EMPTY, a tombstone (DUMMY), or an integer position into the entries array. The slots are as narrow as they can be: `int8` while there are fewer than 128 entries, then `int16`, `int32`, `int64`.

After `d = {"b": 1, "a": 2, "c": 3}` with capacity 8, it might look like this:

```
indices: [ _, 2, _, 0, _, _, 1, _ ]     # _ = EMPTY; slot chosen by hash(key) and probing
entries: [ (h_b, "b", 1),               # 0
           (h_a, "a", 2),               # 1
           (h_c, "c", 3) ]              # 2
```

How each operation works:

- **Lookup** `d[k]`: hash `k`, probe `indices` exactly as in section 2, follow each stored position into `entries`, and compare the hash first, then `is`, then `==`. That's one extra indirection compared with the old layout.
- **Insert a new key:** append a row to `entries` and write its position into the first free (or tombstone) slot in `indices`. The new key is always last in iteration order.
- **Update an existing key:** overwrite the value in place. The key keeps its original position.
- **Delete:** the `indices` slot becomes a tombstone and the `entries` row becomes a hole (key and value set to NULL). Nothing shifts, so deletion stays O(1). If you delete a key and insert it again, it goes to the end.
- **Iterate:** walk `entries` front to back and skip holes. That's why the order is insertion order, and why iteration is a linear scan of dense memory.
- **Resize:** build a new `indices` array and copy only the live rows into a new `entries` array. Holes disappear at this point.

Why CPython made this change:

- **Memory.** The old layout spent 24 bytes (three 8-byte fields) on every slot, empty or not. Now the empty slots live in `indices`, where they cost 1–8 bytes each, and `entries` has almost no slack. Small dicts got roughly 20–25% smaller.
- **Speed.** Iterating over `keys()`, `values()` and `items()` reads a contiguous array, and resizing copies a dense array without walking a sparse one.
- **Ordering** came along for free. It wasn't the original goal.

Interview follow-ups:

- `dict` equality ignores order: `{"a": 1, "b": 2} == {"b": 2, "a": 1}` is `True`. With `collections.OrderedDict`, two ordered dicts compare equal only if their order matches too.
- `OrderedDict` is still useful when you want to reorder entries. `move_to_end` and `popitem(last=False)` are O(1), which makes it a simple LRU cache. Plain `dict` can only pop the last item.
- `set` does **not** use this layout and has no order guarantee. If you need an ordered set, use `dict.fromkeys(items)`.

---

## 3. Heaps and priority queues (lesson 10)

### The array heap

A complete binary tree stored in an array. The children of `i` are `2i+1` and `2i+2`, and the parent is `(i-1)//2`. **Heap property:** each parent ≤ its children (for a min-heap).

| Op | Cost | How |
|---|---|---|
| peek | O(1) | `a[0]` |
| push | O(log n) | append, sift up |
| pop | O(log n) | move last to root, sift down |
| heapify | **O(n)** | sift down from n/2 to 0 (not O(n log n), which is a common trick question) |

Python's `heapq` works on plain lists, is a min-heap only, and compares tuples lexicographically. Use `(priority, seq, item)` so that ties never fall through to comparing items, which might not be comparable.

### Patterns

- **Top-k of a stream:** a min-heap of size k. Push each item, pop if size > k. O(n log k).
- **Merge k sorted streams:** a heap of each stream's head (`heapq.merge`). Used for replaying feeds (Chapter 4).
- **Scheduling / timers:** a heap keyed by fire time.
- **Best bid/ask:** a max-heap of bid prices and a min-heap of ask prices, with **lazy deletion** for cancels: leave the dead entry in the heap and skip it when it reaches the top (Chapter 7).

### Indexed heap (decrease-key)

Dijkstra, order expiry timers, and "update this order's priority" all need to change the priority of an item already in the heap. A plain heap can't do that directly. It can find the minimum in O(1), but finding any other item means scanning the array, which is O(n).

#### Option 1: lazy deletion

Don't touch the old entry. Push a new `(new_priority, item)` entry, and remember the current priority in a dict. When `pop` returns an entry whose priority doesn't match the dict, it's stale, so throw it away and pop again. This is what the `heapq` docs recommend, and it's often the right call in an interview because it's short and hard to get wrong.

The costs:

- The heap holds every update ever made, not just the n live items. With u updates, each operation is O(log(n + u)) and memory is O(n + u). In Dijkstra that's O(E log E) instead of O(E log V), which is usually fine since log E ≤ 2 log V.
- `len(heap)` is no longer the number of live items, and `peek` has to clean stale entries off the top first.
- If one item is updated over and over (an order whose priority is re-quoted all day), the garbage keeps growing until you rebuild the heap.

#### Option 2: the indexed heap

The **indexed heap** (`IndexedMinHeap`) fixes the lookup problem directly. Next to the array it keeps a dict `pos[item] = index of item in the array`. With that, finding an item is O(1), and everything else is the normal sift-up and sift-down at a known index.

The catch is that `pos` must be correct after **every** move. In the reference, all moves go through one `_swap`, which updates the array and both `pos` entries together:

```python
def _swap(self, a, b):
    h = self._heap
    h[a], h[b] = h[b], h[a]
    self._pos[h[a][2]], self._pos[h[b][2]] = a, b
```

Each heap entry is `[priority, seq, item]`. `seq` is an insertion counter that breaks ties, so two items with the same priority come out in the order they were pushed and the item itself is never compared. The entry is a list rather than a tuple so `update` can change the priority in place.

The operations:

- `push(item, p)`: append, set `pos[item] = len - 1`, sift up. Pushing an item that's already in the heap raises `KeyError`, because one item with two entries would break `pos`. Use `update` instead.
- `update(item, p)`: `i = pos[item]`, overwrite the priority, then sift **up** if it went down (the item might now beat its parent) or **down** if it went up (a child might now beat it). Only one direction can be needed. O(log n). Decrease-key is the case Dijkstra uses, but the reference supports increase-key too.
- `remove(item)`: move the last element into the hole at `i`, pop the end, then sift the moved element. It came from the bottom of a *different* subtree, so it can be smaller than its new parent (sift up) or larger than its new children (sift down). You can't tell in advance, so do both. If the removed item was the last element, there's nothing to fix. O(log n).
- `pop()`: `remove(peek())`. That's the same steps as a normal heap pop.

A worked `update`, with `pos` shown next to the array:

```
before: [ (1,A), (5,B), (3,C), (7,D) ]     pos = {A:0, B:1, C:2, D:3}

update(D, 0): set priority at pos[D] = 3, then sift up
  swap 3 <-> 1:  [ (1,A), (0,D), (3,C), (5,B) ]     pos = {A:0, D:1, C:2, B:3}
  swap 1 <-> 0:  [ (0,D), (1,A), (3,C), (5,B) ]     pos = {D:0, A:1, C:2, B:3}
```

Every swap changes two `pos` entries. Miss one and the next `update(B, …)` sifts whatever is at B's old index, which quietly corrupts the heap.

The invariant (`check()`): the heap property holds at every index, `pos[item]` points at that item for every item, and `len(pos) == len(heap)`.

#### Which one to use

| | Lazy deletion | Indexed heap |
|---|---|---|
| Code size | a few lines on top of `heapq` | a class with its own sift code |
| Update / cancel | O(log(n+u)) push / O(1) mark | O(log n) |
| Memory | grows with every update | exactly n entries |
| `len`, `peek` | need stale entries cleaned first | always exact |
| Items must be | anything | hashable and unique |

Use lazy deletion for one-off algorithms like Dijkstra on a single graph. Use the indexed heap for long-running structures with many updates per item, such as timers that get rescheduled, re-prioritized orders, or a top-k that's updated live (exercises 4 and 5). There, unbounded garbage and inexact sizes cause real problems.

#### Bugs to watch for

- **Forgetting `pos` in one swap path**, usually in hand-written code that moves elements without going through `_swap`. The fuzz test (`test_against_sorted_model`) runs thousands of random push/update/remove/pop operations against a dict model and calls `check()` after each one, so it catches this in milliseconds.
- **Sifting only one way in `remove`.** It works on most inputs and fails on a few, which is why it needs the fuzz test.
- **Using a stale index.** In `remove`, the moved element's index can change during the sift up, so the reference reads `pos[moved]` again before sifting down rather than reusing `i`.
- **Forgetting to delete `pos[item]`** on remove or pop, which leaves `item in heap` returning `True` for an item that's gone.

---

## 4. Caches: LRU, LFU, and what they really test (lesson 11)

### LRU

Evict the **least recently used** key. You need O(1) lookup (a hash map) and O(1) "move to most recent" and "remove the oldest" (a doubly linked list). `OrderedDict` is exactly that pairing: `move_to_end(key)` and `popitem(last=False)`.

Be able to write the linked-list version by hand too. Some interviewers ban `OrderedDict`. `LRUCache` is that version, and `OrderedDictLRU` is the stdlib one; both are fuzzed against the same `OrderedDict` model. Use sentinel head and tail nodes so every real node always has a non-`None` `prev` and `next`: unlink and push-front become unconditional, and the eviction victim is always `tail.prev`. (One sentinel in a circular list works too; CPython's `lru_cache` does that.)

### LFU

Evict the **least frequently used** key, and among equal frequencies the least recently used. `LFUCache` uses:

- `value[key]`, `freq[key]`
- `buckets[f]`: an `OrderedDict` of keys with frequency f, in recency order
- `min_freq`: the smallest non-empty bucket. A new key resets it to 1, and touching the only key in the `min_freq` bucket moves it up by one.

All operations are O(1). Policies to **state out loud**: does `put` on an existing key count as a use? (Here yes.) Does a miss return `None` or −1? (Here a default.)

Two variants sit next to it, with the same API:

- **`DLLLFUCache`** replaces each `OrderedDict` bucket with a hand-written doubly linked list per frequency, and keeps key, value and frequency in one node object. It's the version to write when `OrderedDict` is banned, or when you'll port it to C++/Java. In CPython it's usually slower, since every pointer swap is bytecode, not C. The module has a comment block comparing the two. It's fuzzed against the same naive LFU as `LFUCache`.
- **`SimpleLFUCache`** uses a plain `set` per frequency, so ties within the lowest frequency are broken arbitrarily rather than by LRU. Use it only when the spec doesn't define tie-breaking; the test checks that the evicted key always has the minimum frequency.

### TTL + LRU (the classic extension)

`TTLLRUCache` shows the decisions an extension forces you to make:

- **Clock:** passed in as `now`, so tests are deterministic. Never call `time.time()` inside the data structure.
- **Boundary:** expired when `now >= put_time + ttl`, and the tests check the exact boundary.
- **Expired entries:** they're never a hit, never refresh recency, and are treated as absent on `put`.
- **Reclamation:** lazy. `get` and `put` drop an expired entry when they touch it, and an insert into a *full* cache first sweeps all expired entries, so a live entry is never evicted while a dead one holds a slot. Inserts into a non-full cache stay O(1). The sweep is O(n); production code would keep a min-heap by expiry, which turns it into O(log n) per expired key. One consequence to state: `len()` can count expired entries that haven't been reclaimed yet.

### What they're really testing

1. Keeping **two or more structures consistent** under every path (hit, miss, update, insert, evict, expire).
2. Precise policy decisions (ties, updates, boundaries).
3. Whether your design survives an **extension**: TTL, a "peek at the next victim" query, byte-size capacity, thread safety (one lock around every method, then discuss lock striping and sharding).

---

## Exercises

1. **Linked-list LRU** with sentinel nodes, no `OrderedDict`. Fuzz it against `OrderedDict`. Write it from scratch before reading `LRUCache`, then redo it with a single circular sentinel.
2. **Chained hash map** with resize. Then measure the average chain length at load factors 0.5, 1 and 2, against the theory (≈ 1 + α/2 probes for a successful search).
3. **`OpenAddressMap` with quadratic probing.** Explain why a power-of-two capacity needs the triangular-number sequence (i(i+1)/2) to visit every slot.
4. **Top-k most traded symbols** over a stream of (symbol, qty), with updates. Use `IndexedMinHeap` of size k plus a dict of totals. What happens when a symbol outside the heap overtakes one inside?
5. **Timer wheel:** `schedule(id, fire_at)`, `cancel(id)`, `advance(now) -> fired ids`, using an indexed heap. Then implement a hashed timing wheel and compare.
6. **Thread-safe ring buffer** with `threading.Condition`: `put` blocks when full, `get` blocks when empty, plus `close()`, which wakes everyone.
7. **LFU extension:** add `get_stale()`, which returns the key that would be evicted next without changing any state.

## Mock interview (45 min)

"Implement an LRU cache with `get`/`put`, O(1)." (15 min) → "Now entries expire after a per-key TTL." (15 min) → "Now it's accessed from multiple threads; make it safe and discuss contention." (10 min) → "What's the memory overhead per entry in CPython, and how would you reduce it?" (5 min: dict entry, node object, `__slots__`, or storing in parallel arrays.)
