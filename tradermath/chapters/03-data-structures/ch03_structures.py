"""Chapter 3 reference: hand-built data structures (original teaching code).

RingBuffer, OpenAddressMap, IndexedMinHeap, LFUCache, TTLLRUCache.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Any, Hashable, Iterator


# --------------------------------------------------------------------------- ring buffer

class RingBuffer:
    """Fixed-capacity FIFO over one preallocated list. All operations O(1)."""

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buf: list[Any] = [None] * capacity
        self._head = 0  # index of the oldest element
        self._size = 0

    def __len__(self) -> int:
        return self._size

    @property
    def capacity(self) -> int:
        return len(self._buf)

    def full(self) -> bool:
        return self._size == len(self._buf)

    def push(self, item: Any) -> bool:
        """Append; returns False (and changes nothing) when full."""
        if self.full():
            return False
        self._buf[(self._head + self._size) % len(self._buf)] = item
        self._size += 1
        return True

    def push_overwrite(self, item: Any) -> Any:
        """Append; when full, evict and return the oldest item (else return None)."""
        evicted = None
        if self.full():
            evicted = self.pop()
        self.push(item)
        return evicted

    def pop(self) -> Any:
        if not self._size:
            raise IndexError("pop from empty RingBuffer")
        item = self._buf[self._head]
        self._buf[self._head] = None  # drop the reference so it can be freed
        self._head = (self._head + 1) % len(self._buf)
        self._size -= 1
        return item

    def peek(self) -> Any:
        if not self._size:
            raise IndexError("peek at empty RingBuffer")
        return self._buf[self._head]

    def __iter__(self) -> Iterator[Any]:
        for i in range(self._size):
            yield self._buf[(self._head + i) % len(self._buf)]


# --------------------------------------------------------------------------- hash map

_EMPTY = object()
_TOMB = object()


class OpenAddressMap:
    """Hash map with linear probing and tombstones.

    Resizes when (live + tombstones) / capacity > 2/3, so a probe always hits an
    empty slot eventually. Resize rehashes live entries only, discarding tombstones.
    """

    def __init__(self, capacity: int = 8):
        cap = 8
        while cap < capacity:
            cap *= 2  # power of two -> index with a bit mask
        self._keys: list[Any] = [_EMPTY] * cap
        self._vals: list[Any] = [None] * cap
        self._live = 0
        self._tombs = 0

    def __len__(self) -> int:
        return self._live

    def _probe(self, key: Hashable) -> tuple[int, bool]:
        """Return (slot, found). If not found, slot is where the key should be inserted
        (the first tombstone seen, or the terminating empty slot)."""
        mask = len(self._keys) - 1
        i = hash(key) & mask
        first_tomb = -1
        while True:
            k = self._keys[i]
            if k is _EMPTY:
                return (first_tomb if first_tomb >= 0 else i), False
            if k is _TOMB:
                if first_tomb < 0:
                    first_tomb = i
            elif k is key or k == key:
                return i, True
            i = (i + 1) & mask

    def __setitem__(self, key: Hashable, value: Any) -> None:
        slot, found = self._probe(key)
        if found:
            self._vals[slot] = value
            return
        if self._keys[slot] is _TOMB:
            self._tombs -= 1
        self._keys[slot], self._vals[slot] = key, value
        self._live += 1
        if (self._live + self._tombs) * 3 > len(self._keys) * 2:
            self._resize(len(self._keys) * 2 if self._live * 3 > len(self._keys) else len(self._keys))

    def __getitem__(self, key: Hashable) -> Any:
        slot, found = self._probe(key)
        if not found:
            raise KeyError(key)
        return self._vals[slot]

    def get(self, key: Hashable, default: Any = None) -> Any:
        slot, found = self._probe(key)
        return self._vals[slot] if found else default

    def __contains__(self, key: Hashable) -> bool:
        return self._probe(key)[1]

    def __delitem__(self, key: Hashable) -> None:
        slot, found = self._probe(key)
        if not found:
            raise KeyError(key)
        # A tombstone, not EMPTY: an empty slot would cut probe chains of later keys.
        self._keys[slot], self._vals[slot] = _TOMB, None
        self._live -= 1
        self._tombs += 1

    def items(self) -> Iterator[tuple[Any, Any]]:
        for k, v in zip(self._keys, self._vals):
            if k is not _EMPTY and k is not _TOMB:
                yield k, v

    def _resize(self, new_cap: int) -> None:
        old = list(self.items())
        self._keys, self._vals = [_EMPTY] * new_cap, [None] * new_cap
        self._live = self._tombs = 0
        for k, v in old:
            self[k] = v


# --------------------------------------------------------------------------- indexed heap

class IndexedMinHeap:
    """Binary min-heap with an item -> position index, enabling O(log n)
    update (decrease *or* increase key) and removal of arbitrary items.
    Ties on priority are broken by insertion order, so results are deterministic."""

    def __init__(self) -> None:
        self._heap: list[list[Any]] = []  # entries: [priority, seq, item]
        self._pos: dict[Hashable, int] = {}
        self._seq = 0

    def __len__(self) -> int:
        return len(self._heap)

    def __contains__(self, item: Hashable) -> bool:
        return item in self._pos

    def push(self, item: Hashable, priority: Any) -> None:
        if item in self._pos:
            raise KeyError(f"{item!r} already in heap; use update()")
        self._seq += 1
        self._heap.append([priority, self._seq, item])
        self._pos[item] = len(self._heap) - 1
        self._up(len(self._heap) - 1)

    def peek(self) -> tuple[Any, Any]:
        if not self._heap:
            raise IndexError("peek at empty heap")
        p, _, item = self._heap[0]
        return item, p

    def pop(self) -> tuple[Any, Any]:
        item, p = self.peek()
        self.remove(item)
        return item, p

    def update(self, item: Hashable, priority: Any) -> None:
        i = self._pos[item]
        old = self._heap[i][0]
        self._heap[i][0] = priority
        if priority < old:
            self._up(i)
        else:
            self._down(i)

    def remove(self, item: Hashable) -> None:
        i = self._pos.pop(item)
        last = self._heap.pop()
        if i < len(self._heap):  # removed something other than the last slot
            self._heap[i] = last
            self._pos[last[2]] = i
            self._up(i)
            self._down(self._pos[last[2]])

    def _less(self, a: int, b: int) -> bool:
        return self._heap[a][:2] < self._heap[b][:2]

    def _swap(self, a: int, b: int) -> None:
        h = self._heap
        h[a], h[b] = h[b], h[a]
        self._pos[h[a][2]], self._pos[h[b][2]] = a, b

    def _up(self, i: int) -> None:
        while i and self._less(i, (i - 1) // 2):
            self._swap(i, (i - 1) // 2)
            i = (i - 1) // 2

    def _down(self, i: int) -> None:
        n = len(self._heap)
        while True:
            smallest = i
            for c in (2 * i + 1, 2 * i + 2):
                if c < n and self._less(c, smallest):
                    smallest = c
            if smallest == i:
                return
            self._swap(i, smallest)
            i = smallest

    def check(self) -> None:
        for i in range(1, len(self._heap)):
            assert not self._less(i, (i - 1) // 2)
        assert all(self._heap[i][2] == k for k, i in self._pos.items())
        assert len(self._pos) == len(self._heap)


# --------------------------------------------------------------------------- caches

class LFUCache:
    """Evict the least frequently used key; ties -> least recently used.

    get() and put() on an existing key both count as a use. All ops O(1).
    get() returns `default` (None) on a miss, so stored values may be anything but
    callers needing to store None should use `in` first.
    """

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._val: dict[Hashable, Any] = {}
        self._freq: dict[Hashable, int] = {}
        self._buckets: dict[int, OrderedDict[Hashable, None]] = {}
        self._min = 0

    def __contains__(self, key: Hashable) -> bool:
        return key in self._val

    def __len__(self) -> int:
        return len(self._val)

    def _touch(self, key: Hashable) -> None:
        f = self._freq[key]
        bucket = self._buckets[f]
        del bucket[key]
        if not bucket:
            del self._buckets[f]
            if self._min == f:
                self._min = f + 1
        self._freq[key] = f + 1
        self._buckets.setdefault(f + 1, OrderedDict())[key] = None

    def get(self, key: Hashable, default: Any = None) -> Any:
        if key not in self._val:
            return default
        self._touch(key)
        return self._val[key]

    def put(self, key: Hashable, value: Any) -> Hashable | None:
        """Insert/update. Returns the evicted key, if any."""
        if key in self._val:
            self._val[key] = value
            self._touch(key)
            return None
        evicted = None
        if len(self._val) >= self.capacity:
            evicted, _ = self._buckets[self._min].popitem(last=False)
            if not self._buckets[self._min]:
                del self._buckets[self._min]
            del self._val[evicted], self._freq[evicted]
        self._val[key], self._freq[key] = value, 1
        self._buckets.setdefault(1, OrderedDict())[key] = None
        self._min = 1
        return evicted


class TTLLRUCache:
    """LRU cache whose entries expire. An entry put at time t with ttl d is
    readable while now < t + d (expired when now >= t + d). Expired entries never
    count as hits, never refresh recency, and are removed when encountered or
    when they reach the LRU end during eviction. Time is passed in explicitly so
    tests are deterministic (no hidden clock)."""

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._d: OrderedDict[Hashable, tuple[Any, float]] = OrderedDict()  # key -> (value, expires_at)

    def get(self, key: Hashable, now: float, default: Any = None) -> Any:
        entry = self._d.get(key)
        if entry is None:
            return default
        if now >= entry[1]:
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return entry[0]

    def put(self, key: Hashable, value: Any, now: float, ttl: float) -> None:
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        entry = self._d.get(key)
        if entry is not None and now < entry[1]:
            self._d.move_to_end(key)  # live update: refresh recency, no eviction
        else:
            self._d.pop(key, None)  # expired entry counts as absent
            self.purge_expired(now)
            if len(self._d) >= self.capacity:
                self._d.popitem(last=False)
        self._d[key] = (value, now + ttl)

    def purge_expired(self, now: float) -> int:
        """O(n) sweep. A production cache would keep a min-heap by expiry instead."""
        dead = [k for k, (_, exp) in self._d.items() if now >= exp]
        for k in dead:
            del self._d[k]
        return len(dead)

    def __len__(self) -> int:
        return len(self._d)
