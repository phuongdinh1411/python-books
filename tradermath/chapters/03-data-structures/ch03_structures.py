"""Chapter 3 reference: hand-built data structures (original teaching code).

RingBuffer, OpenAddressMap, IndexedMinHeap, LRUCache, OrderedDictLRU, LFUCache,
DLLLFUCache, SimpleLFUCache, TTLLRUCache.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Hashable, Iterator
from typing import Any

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
            self._resize(
                len(self._keys) * 2 if self._live * 3 > len(self._keys) else len(self._keys)
            )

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
        for k, v in zip(self._keys, self._vals, strict=True):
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

_MISSING = object()


class _Node:
    __slots__ = ("key", "next", "prev", "value")

    def __init__(self, key: Any, value: Any):
        self.key = key
        self.value = value
        self.prev: _Node | None = None
        self.next: _Node | None = None


class LRUCache:
    """Hash map key -> node, plus a doubly linked list ordered by recency. All ops O(1).

    Layout:  head <-> [most recent] <-> ... <-> [least recent] <-> tail

    head and tail are sentinels: every real node always has a non-None prev and
    next, so unlink/push_front never special-case an empty list or the ends, and
    the eviction victim is always tail.prev. get() and put() both count as a use;
    `in` does not.
    """

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._map: dict[Hashable, _Node] = {}
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head

    def _unlink(self, node: _Node) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _push_front(self, node: _Node) -> None:
        node.prev = self._head
        node.next = self._head.next
        self._head.next.prev = node
        self._head.next = node

    def get(self, key: Hashable, default: Any = None) -> Any:
        node = self._map.get(key)
        if node is None:
            return default
        self._unlink(node)
        self._push_front(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> None:
        node = self._map.get(key)
        if node is not None:  # update: refresh recency, no eviction
            node.value = value
            self._unlink(node)
            self._push_front(node)
            return
        if len(self._map) >= self.capacity:
            lru = self._tail.prev
            self._unlink(lru)
            del self._map[lru.key]  # why each node stores its key
        node = _Node(key, value)
        self._map[key] = node
        self._push_front(node)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._map

    def __len__(self) -> int:
        return len(self._map)

    def keys(self) -> list[Any]:
        """Keys from most to least recently used."""
        out, node = [], self._head.next
        while node is not self._tail:
            out.append(node.key)
            node = node.next
        return out


class OrderedDictLRU:
    """Same policy as LRUCache on OrderedDict (a dict + linked list in C).
    OrderedDict order is least -> most recent: the end is the newest entry."""

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._d: OrderedDict[Hashable, Any] = OrderedDict()

    def get(self, key: Hashable, default: Any = None) -> Any:
        value = self._d.get(key, _MISSING)
        if value is _MISSING:
            return default
        self._d.move_to_end(key)
        return value

    def put(self, key: Hashable, value: Any) -> None:
        if key in self._d:
            self._d.move_to_end(key)
        self._d[key] = value
        if len(self._d) > self.capacity:
            self._d.popitem(last=False)

    def __contains__(self, key: Hashable) -> bool:
        return key in self._d

    def __len__(self) -> int:
        return len(self._d)

    def keys(self) -> list[Any]:
        """Keys from most to least recently used (matches LRUCache.keys)."""
        return list(reversed(self._d))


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
            bucket = self._buckets[self._min]
            evicted, _ = bucket.popitem(last=False)
            if not bucket:
                del self._buckets[self._min]
            del self._val[evicted], self._freq[evicted]
        self._val[key], self._freq[key] = value, 1
        self._buckets.setdefault(1, OrderedDict())[key] = None
        self._min = 1
        return evicted


class _LFUNode:
    """One cache entry; lives in exactly one _FreqList at any moment."""

    __slots__ = ("freq", "key", "next", "prev", "value")

    def __init__(self, key: Any, value: Any, freq: int = 1):
        self.key = key
        self.value = value
        self.freq = freq
        self.prev: _LFUNode | None = None
        self.next: _LFUNode | None = None


class _FreqList:
    """Doubly linked list for a single frequency bucket.

    Layout:  head <-> [most-recently-touched] <-> ... <-> [LRU] <-> tail

    head/tail are sentinels so push_front / remove / pop_lru never
    special-case an empty list or the boundary nodes.
    """

    __slots__ = ("head", "size", "tail")

    def __init__(self) -> None:
        self.head = _LFUNode(None, None, 0)
        self.tail = _LFUNode(None, None, 0)
        self.head.next = self.tail
        self.tail.prev = self.head
        self.size = 0

    # ---- O(1) primitives --------------------------------------------------

    def push_front(self, node: _LFUNode) -> None:
        """Insert node right after the head sentinel (most-recent position)."""
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node
        self.size += 1

    def remove(self, node: _LFUNode) -> None:
        """Unlink node from wherever it currently sits."""
        node.prev.next = node.next
        node.next.prev = node.prev
        self.size -= 1

    def pop_lru(self) -> _LFUNode:
        """Remove and return the tail sentinel's predecessor (least-recently-touched)."""
        if not self.size:
            raise IndexError("pop_lru from empty _FreqList")
        node = self.tail.prev
        self.remove(node)
        return node

    def is_empty(self) -> bool:
        return self.size == 0


class DLLLFUCache:
    """LFU cache (evict least frequent; ties → LRU) built on explicit doubly
    linked lists — one list per frequency bucket.

    Design contrast with LFUCache
    ─────────────────────────────
    LFUCache stores keys only inside each bucket (the values live in a
    separate ``_val`` dict and frequencies in a separate ``_freq`` dict —
    three dicts total).  DLLLFUCache embeds *everything* (key, value, freq,
    and the two list pointers) inside a single ``_LFUNode`` object, so each
    cache entry is exactly one heap allocation and all three operations
    (lookup, touch, evict) touch the same object.

    Both variants are O(1) for get/put.  See the module-level comparison
    comment for a detailed trade-off analysis.

    API is identical to LFUCache so they are drop-in replacements.
    """

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._nodes: dict[Hashable, _LFUNode] = {}  # key  -> node
        self._lists: dict[int, _FreqList] = {}  # freq -> DLL bucket
        self._min = 0

    def __contains__(self, key: Hashable) -> bool:
        return key in self._nodes

    def __len__(self) -> int:
        return len(self._nodes)

    # ---- internal ---------------------------------------------------------

    def _bucket(self, freq: int) -> _FreqList:
        """Return (creating if necessary) the list for `freq`."""
        lst = self._lists.get(freq)
        if lst is None:
            lst = self._FreqList_cls()
            self._lists[freq] = lst
        return lst

    _FreqList_cls = _FreqList  # indirection so subclasses can swap the list type

    def _touch(self, node: _LFUNode) -> None:
        """Promote node from freq f to freq f+1."""
        f = node.freq
        lst = self._lists[f]
        lst.remove(node)
        if lst.is_empty():
            del self._lists[f]
            if self._min == f:
                self._min = f + 1
        node.freq = f + 1
        self._bucket(f + 1).push_front(node)

    # ---- public API -------------------------------------------------------

    def get(self, key: Hashable, default: Any = None) -> Any:
        node = self._nodes.get(key)
        if node is None:
            return default
        self._touch(node)
        return node.value

    def put(self, key: Hashable, value: Any) -> Hashable | None:
        """Insert/update.  Returns the evicted key, if any."""
        node = self._nodes.get(key)
        if node is not None:  # ── update path: no eviction ──────────
            node.value = value
            self._touch(node)
            return None
        evicted = None
        if len(self._nodes) >= self.capacity:  # ── eviction path ──────────
            lst = self._lists[self._min]
            evicted_node = lst.pop_lru()
            if lst.is_empty():
                del self._lists[self._min]
            evicted = evicted_node.key
            del self._nodes[evicted]
        node = _LFUNode(key, value, 1)  # ── insert path ────────────
        self._nodes[key] = node
        self._bucket(1).push_front(node)
        self._min = 1
        return evicted


# ─── LFUCache vs DLLLFUCache: design comparison ────────────────────────────
#
#  Dimension         LFUCache (OrderedDict)      DLLLFUCache (explicit DLL)
#  ─────────────     ─────────────────────────── ──────────────────────────
#  Bucket repr       OrderedDict[key, None]       _FreqList  (DLL + sentinels)
#  Key bookkeeping   key stored in 3 dicts:        embedded in _LFUNode:
#                      _val[key]  → value           node.value
#                      _freq[key] → freq            node.freq
#                      _buckets[f][key] → None      (key in node itself)
#  Allocations       1 OrderedDict per freq level  1 _FreqList per freq level,
#                    (plus a C-level node per key)  1 _LFUNode per key (Python obj)
#  _touch()          3 dict lookups + 2 dict        1 dict lookup (node ptr) +
#                    writes + 1 setdefault           4 pointer swaps
#  Eviction          OrderedDict.popitem(last=F)   _FreqList.pop_lru()
#                    (C-level linked-list splice)   (pure Python pointer swaps)
#  Data per entry    value/freq in 2 separate      all data for an entry in one
#                    dicts (3 lookups per touch)   object (1 lookup per touch).
#                    In CPython both are pointer-chasing; "one object" saves
#                    lookups, not cache misses.
#  Python overhead   lower: C OrderedDict ops       higher: each pointer swap
#                    for touch/evict                is a Python bytecode op
#  Readability       concise; bucket == built-in    explicit; teaches the DLL
#                    type, intent is less obvious   pattern used by LRUCache
#  Tie-breaking      LRU (OrderedDict ordering)     LRU (DLL push_front)
#  Big-O             O(1) all ops                   O(1) all ops
#
#  Rule of thumb
#  ─────────────
#  • Pure-Python workloads with moderate hot-set sizes → LFUCache wins
#    (fewer Python ops; C does the list work).
#  • Teaching / porting to another language → DLLLFUCache wins
#    (every pointer manipulation is explicit and mirrors C/Java/Go idioms).
#  • If you later embed this in a Cython/C extension or rewrite node layout
#    for memory efficiency, DLLLFUCache's struct-like _LFUNode is the
#    natural starting point.
# ─────────────────────────────────────────────────────────────────────────────


class SimpleLFUCache:
    """Evict the least frequently used key; ties are broken arbitrarily (no LRU).

    Compared with LFUCache, each frequency bucket is a plain ``set`` instead of
    an ``OrderedDict``.  This makes the tie-breaking behaviour undefined, which
    is acceptable when only the frequency matters and ordering within a bucket is
    irrelevant.  All ops remain O(1).

    API is identical to LFUCache so the two are drop-in replacements.
    """

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._val: dict[Hashable, Any] = {}
        self._freq: dict[Hashable, int] = {}
        self._buckets: dict[int, set[Hashable]] = {}  # freq -> unordered set of keys
        self._min = 0

    def __contains__(self, key: Hashable) -> bool:
        return key in self._val

    def __len__(self) -> int:
        return len(self._val)

    def _touch(self, key: Hashable) -> None:
        """Increment the access count for an already-present key."""
        f = self._freq[key]
        bucket = self._buckets[f]
        bucket.discard(key)
        if not bucket:
            del self._buckets[f]
            if self._min == f:
                self._min = f + 1
        self._freq[key] = f + 1
        self._buckets.setdefault(f + 1, set()).add(key)

    def get(self, key: Hashable, default: Any = None) -> Any:
        if key not in self._val:
            return default
        self._touch(key)
        return self._val[key]

    def put(self, key: Hashable, value: Any) -> Hashable | None:
        """Insert/update.  Returns the evicted key, if any."""
        if key in self._val:
            self._val[key] = value
            self._touch(key)
            return None
        evicted = None
        if len(self._val) >= self.capacity:
            bucket = self._buckets[self._min]
            evicted = bucket.pop()  # set.pop() removes an arbitrary element, O(1)
            if not bucket:
                del self._buckets[self._min]
            del self._val[evicted], self._freq[evicted]
        self._val[key], self._freq[key] = value, 1
        self._buckets.setdefault(1, set()).add(key)
        self._min = 1
        return evicted


class TTLLRUCache:
    """LRU cache whose entries expire. An entry put at time t with ttl d is
    readable while now < t + d (expired when now >= t + d). Expired entries never
    count as hits and never refresh recency. They are removed lazily: when a get
    or put finds one, or by a full purge when an insert finds the cache full (so a
    live entry is never evicted while an expired one still holds a slot). Inserts
    into a non-full cache are O(1); the purge is O(n). Note that __len__ may include
    expired entries not yet reclaimed. Time is passed in explicitly so tests are
    deterministic (no hidden clock)."""

    def __init__(self, capacity: int):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        # key -> (value, expires_at); order is least -> most recently used
        self._d: OrderedDict[Hashable, tuple[Any, float]] = OrderedDict()

    def get(self, key: Hashable, now: float, default: Any = None) -> Any:
        entry = self._d.get(key)
        if entry is None:
            return default
        value, expires_at = entry
        if now >= expires_at:
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return value

    def put(self, key: Hashable, value: Any, now: float, ttl: float) -> None:
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        entry = self._d.get(key)
        if entry is not None and now < entry[1]:
            self._d.move_to_end(key)  # live update: refresh recency, no eviction
        else:
            self._d.pop(key, None)  # expired entry counts as absent
            if len(self._d) >= self.capacity:
                self.purge_expired(now)  # only pay O(n) when a slot is actually needed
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
