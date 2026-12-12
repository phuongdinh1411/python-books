"""Tests for ch03_structures: each structure is fuzzed against a trivially-correct model."""
import random
import unittest
from collections import OrderedDict, deque

from ch03_structures import (
    DLLLFUCache,
    IndexedMinHeap,
    LFUCache,
    LRUCache,
    OpenAddressMap,
    OrderedDictLRU,
    RingBuffer,
    SimpleLFUCache,
    TTLLRUCache,
)


class RingBufferTests(unittest.TestCase):
    def test_against_deque(self):
        rng = random.Random(1)
        for cap in range(1, 6):
            rb, model = RingBuffer(cap), deque()
            for i in range(500):
                op = rng.random()
                if op < 0.4:
                    self.assertEqual(rb.push(i), len(model) < cap)
                    if len(model) < cap:
                        model.append(i)
                elif op < 0.6:
                    ev = rb.push_overwrite(i)
                    exp = model.popleft() if len(model) == cap else None
                    model.append(i)
                    self.assertEqual(ev, exp)
                elif model:
                    self.assertEqual(rb.peek(), model[0])
                    self.assertEqual(rb.pop(), model.popleft())
                else:
                    with self.assertRaises(IndexError):
                        rb.pop()
                self.assertEqual(list(rb), list(model))
                self.assertEqual(len(rb), len(model))

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            RingBuffer(0)


class Collide:
    """Key with a terrible hash, to force long probe chains."""
    def __init__(self, v): self.v = v
    def __hash__(self): return self.v % 3
    def __eq__(self, o): return isinstance(o, Collide) and o.v == self.v
    def __repr__(self): return f"C{self.v}"


class OpenAddressMapTests(unittest.TestCase):
    def fuzz(self, make_key, n_keys, steps, seed):
        rng = random.Random(seed)
        m, model = OpenAddressMap(), {}
        for step in range(steps):
            k = make_key(rng.randrange(n_keys))
            op = rng.random()
            if op < 0.5:
                m[k] = step
                model[k] = step
            elif op < 0.8:
                if k in model:
                    del m[k]
                    del model[k]
                else:
                    with self.assertRaises(KeyError):
                        del m[k]
            else:
                self.assertEqual(m.get(k, "miss"), model.get(k, "miss"))
            self.assertEqual(len(m), len(model))
        self.assertEqual(dict(m.items()), model)

    def test_ints(self):
        self.fuzz(lambda x: x, 200, 5000, 2)

    def test_collisions_and_tombstones(self):
        self.fuzz(Collide, 30, 3000, 3)

    def test_delete_then_reinsert_finds_key_past_tombstone(self):
        m = OpenAddressMap()
        a, b, c = Collide(0), Collide(3), Collide(6)  # same bucket
        m[a], m[b], m[c] = 1, 2, 3
        del m[b]
        self.assertEqual(m[c], 3)  # must probe past b's tombstone
        m[b] = 22
        self.assertEqual((m[a], m[b], m[c], len(m)), (1, 22, 3, 3))

    def test_tombstones_do_not_grow_table_forever(self):
        m = OpenAddressMap()
        for i in range(10_000):
            m[i] = i
            del m[i]
        self.assertLessEqual(len(m._keys), 16)


class IndexedHeapTests(unittest.TestCase):
    def test_against_sorted_model(self):
        rng = random.Random(4)
        h, model = IndexedMinHeap(), {}
        order = {}
        seq = 0
        for _ in range(3000):
            op = rng.random()
            item = rng.randrange(40)
            if op < 0.35 and item not in model:
                p = rng.randrange(20)
                h.push(item, p)
                seq += 1
                model[item], order[item] = p, seq
            elif op < 0.6 and item in model:
                p = rng.randrange(20)
                h.update(item, p)
                model[item] = p
            elif op < 0.75 and item in model:
                h.remove(item)
                del model[item]
            elif op < 1 and model:
                exp = min(model, key=lambda k: (model[k], order[k]))
                self.assertEqual(h.pop(), (exp, model.pop(exp)))
            h.check()
            self.assertEqual(len(h), len(model))

    def test_duplicate_push_rejected(self):
        h = IndexedMinHeap()
        h.push("a", 1)
        with self.assertRaises(KeyError):
            h.push("a", 2)


class NaiveLFU:
    def __init__(self, cap):
        self.cap, self.d, self.t = cap, {}, 0  # key -> [value, freq, last_used]

    def get(self, k):
        if k not in self.d:
            return None
        self.t += 1
        self.d[k][1] += 1
        self.d[k][2] = self.t
        return self.d[k][0]

    def put(self, k, v):
        self.t += 1
        if k in self.d:
            self.d[k][0] = v
            self.d[k][1] += 1
            self.d[k][2] = self.t
            return None
        ev = None
        if len(self.d) >= self.cap:
            ev = min(self.d, key=lambda x: (self.d[x][1], self.d[x][2]))
            del self.d[ev]
        self.d[k] = [v, 1, self.t]
        return ev


class LRUTests(unittest.TestCase):
    IMPLS = (LRUCache, OrderedDictLRU)

    def test_against_ordereddict_model(self):
        rng = random.Random(4)
        for cls in self.IMPLS:
            for cap in (1, 2, 5, 16):
                c, model = cls(cap), OrderedDict()
                for i in range(3000):
                    k = rng.randrange(cap * 3)
                    if rng.random() < 0.5:
                        exp = model.get(k)
                        if k in model:
                            model.move_to_end(k)
                        self.assertEqual(c.get(k), exp)
                    else:
                        model[k] = i
                        model.move_to_end(k)
                        if len(model) > cap:
                            model.popitem(last=False)
                        c.put(k, i)
                    self.assertEqual(c.keys(), list(reversed(model)), cls.__name__)
                    self.assertEqual(len(c), len(model))

    def test_policies(self):
        for cls in self.IMPLS:
            with self.subTest(cls=cls.__name__):
                c = cls(2)
                c.put("a", 1)
                c.put("b", 2)
                c.put("a", 10)                 # update refreshes a, no eviction
                self.assertEqual(len(c), 2)
                self.assertIn("b", c)          # `in` must not refresh b
                c.put("c", 3)                  # evicts b
                self.assertNotIn("b", c)
                self.assertEqual(c.get("a"), 10)
                c.put("z", 0)
                self.assertEqual(c.get("z", -1), 0)   # falsy value is a hit
                self.assertEqual(c.get("b", -1), -1)  # miss returns default

    def test_bad_capacity(self):
        for cls in self.IMPLS:
            with self.assertRaises(ValueError):
                cls(0)


class CacheTests(unittest.TestCase):
    LFU_IMPLS = (LFUCache, DLLLFUCache)  # LRU tie-breaking, so exactly comparable

    def test_lfu_against_naive(self):
        for cls in self.LFU_IMPLS:
            rng = random.Random(5)
            for cap in (1, 2, 3, 5):
                c, n = cls(cap), NaiveLFU(cap)
                for i in range(2000):
                    k = rng.randrange(8)
                    if rng.random() < 0.5:
                        self.assertEqual(c.get(k), n.get(k), cls.__name__)
                    else:
                        self.assertEqual(c.put(k, i), n.put(k, i), cls.__name__)
                    self.assertEqual(len(c), len(n.d))

    def test_lfu_example(self):
        for cls in self.LFU_IMPLS:
            with self.subTest(cls=cls.__name__):
                c = cls(2)
                c.put("a", 1)
                c.put("b", 2)
                c.get("a")                         # a:2, b:1
                self.assertEqual(c.put("c", 3), "b")
                c.get("c")                         # a:2, c:2 -> tie, a older
                self.assertEqual(c.put("d", 4), "a")

    def test_simple_lfu_evicts_a_least_frequent_key(self):
        # Ties are arbitrary, so check the evicted key's frequency, not its identity.
        rng = random.Random(7)
        c, freq = SimpleLFUCache(3), {}
        for i in range(2000):
            k = rng.randrange(8)
            if rng.random() < 0.5:
                self.assertEqual(c.get(k) is not None, k in freq)
                if k in freq:
                    freq[k] += 1
            else:
                if k in freq:
                    freq[k] += 1
                    self.assertIsNone(c.put(k, i))
                    continue
                full = len(freq) >= 3
                lowest = min(freq.values(), default=0)
                ev = c.put(k, i)
                if full:
                    self.assertEqual(freq.pop(ev), lowest)
                else:
                    self.assertIsNone(ev)
                freq[k] = 1
            self.assertEqual(len(c), len(freq))

    def test_ttl_boundaries_and_recency(self):
        c = TTLLRUCache(2)
        c.put("a", 1, now=0, ttl=10)
        self.assertEqual(c.get("a", now=9.999), 1)
        self.assertIsNone(c.get("a", now=10))   # expired exactly at t + ttl
        self.assertEqual(len(c), 0)
        c.put("a", 1, now=0, ttl=100)
        c.put("b", 2, now=0, ttl=5)
        c.put("c", 3, now=6, ttl=100)            # b is expired: purged, a survives
        self.assertEqual((c.get("a", 7), c.get("c", 7)), (1, 3))
        c.get("a", 8)
        c.put("d", 4, now=9, ttl=100)            # c is LRU now
        self.assertIsNone(c.get("c", 9))
        self.assertEqual(c.get("a", 9), 1)

    def test_ttl_insert_purges_only_when_full(self):
        c = TTLLRUCache(3)
        c.put("old", 0, now=0, ttl=1)
        c.put("x", 1, now=5, ttl=100)            # not full: O(1), no sweep
        self.assertEqual(len(c), 2)               # expired "old" not yet reclaimed
        c.put("y", 2, now=5, ttl=100)
        c.put("z", 3, now=5, ttl=100)            # full: sweep frees "old" instead of evicting x
        self.assertEqual((len(c), c.get("x", 5)), (3, 1))

    def test_ttl_matches_model(self):
        rng = random.Random(6)
        c, model, now = TTLLRUCache(3), OrderedDict(), 0.0
        for i in range(2000):
            now += rng.choice([0, 0.5, 1, 3])
            k = rng.randrange(6)
            for dead in [kk for kk, (_, e) in model.items() if now >= e]:
                del model[dead]
            if rng.random() < 0.5:
                exp = model[k][0] if k in model else None
                if k in model:
                    model.move_to_end(k)
                self.assertEqual(c.get(k, now), exp)
            else:
                if k in model:
                    model.move_to_end(k)
                elif len(model) >= 3:
                    model.popitem(last=False)
                model[k] = (i, now + rng.choice([1, 2, 5]))
                c.put(k, i, now, model[k][1] - now)


if __name__ == "__main__":
    unittest.main()
