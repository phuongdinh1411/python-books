"""Tests for learning_examples, systems_examples and printer (standard library only)."""
import itertools
import math
import random
import threading
import unittest

from learning_examples import (Framer, HashMap, OrderBook, Position, RollingMean, longest_subarray,
                               max_overlap, merge, next_greater, welford_variance)
from printer import PrimePipeline, find_prime
from systems_examples import MarketDataBus, count_false_sharing, numa_placement_cost, simulate_tlb


class Algorithms(unittest.TestCase):
    def test_next_greater_matches_brute_force(self):
        for n in range(6):
            for values in itertools.product(range(3), repeat=n):
                expected = [next((v for v in values[i + 1:] if v > x), -1) for i, x in enumerate(values)]
                self.assertEqual(next_greater(list(values)), expected)

    def test_longest_subarray_nonnegative_contract(self):
        rng = random.Random(1)
        for _ in range(300):
            nums = [rng.randint(0, 4) for _ in range(rng.randint(0, 8))]
            k = rng.randint(0, 8)
            brute = max([0] + [j - i for i in range(len(nums)) for j in range(i + 1, len(nums) + 1)
                               if sum(nums[i:j]) <= k])
            self.assertEqual(longest_subarray(nums, k), brute)
        for bad in [([5, -4], 1), ([1], -1), ([math.nan], 1)]:
            with self.assertRaises(ValueError):
                longest_subarray(*bad)

    def test_interval_conventions(self):
        source = [(3, 5), (1, 3)]
        self.assertEqual(merge(source), [(1, 5)])  # closed: touching endpoints merge
        self.assertEqual(source, [(3, 5), (1, 3)])  # caller's list not mutated
        self.assertEqual(merge([]), [])
        self.assertEqual(max_overlap([(1, 3), (3, 5), (2, 2)]), 1)  # half-open, empty span ignored
        with self.assertRaises(ValueError):
            merge([(2, 1)])

    def test_hash_map_resizes_and_updates(self):
        m = HashMap(2)
        for i in range(100):
            m.put(i, i * i)
        m.put(5, -1)
        self.assertEqual((m.get(5), m.get(99), m._size), (-1, 9801, 100))
        self.assertGreater(len(m._buckets), 100 / 0.75)
        with self.assertRaises(KeyError):
            m.get("missing")


class Streams(unittest.TestCase):
    def test_framer_every_split_gives_same_messages(self):
        wire = b"".join(len(p).to_bytes(4, "big") + p for p in [b"", b"abc", b"xy"])
        for cut in range(len(wire) + 1):
            f = Framer()
            self.assertEqual(f.feed(wire[:cut]) + f.feed(wire[cut:]), [b"", b"abc", b"xy"])
            f.finish()
        f = Framer()
        f.feed(b"\x00\x00\x00\x05ab")
        with self.assertRaises(ValueError):
            f.finish()
        f = Framer(max_payload_bytes=2)
        with self.assertRaises(ValueError):
            f.feed(b"\x00\x00\x00\x03")
        with self.assertRaises(ValueError):
            f.feed(b"")  # closed after an oversized frame

    def test_rolling_mean_recovers_after_nonfinite_leaves(self):
        rm = RollingMean(2)
        out = [rm.update(v) for v in [math.nan, 1, 2, math.inf, 3, 4]]
        self.assertTrue(math.isnan(out[0]) and math.isnan(out[1]))
        self.assertEqual(out[2:], [1.5, math.inf, math.inf, 3.5])
        with self.assertRaises(ValueError):
            RollingMean(0)

    def test_welford_sample_variance(self):
        self.assertAlmostEqual(welford_variance([1e9 + 1, 1e9 + 2, 1e9 + 3]), 1.0)
        for bad in [[], [1.0], [1.0, math.nan]]:
            with self.assertRaises(ValueError):
                welford_variance(bad)


class DomainState(unittest.TestCase):
    def test_position_partial_close_reversal_and_short_extension(self):
        p = Position("X")
        p.fill(10, 100)
        p.fill(-4, 110)
        self.assertEqual((p.qty, p.avg_price, p.realised_pnl), (6, 100, 40))
        p.fill(-11, 120)
        self.assertEqual((p.qty, p.avg_price, p.realised_pnl), (-5, 120, 160))
        p.fill(-5, 100)
        self.assertEqual((p.qty, p.avg_price), (-10, 110))
        p.fill(10, 105)
        self.assertEqual((p.qty, p.avg_price, p.realised_pnl), (0, 0, 210))

    def _assert_consistent(self, book):
        ids = {oid for side in (book.bids, book.asks) for level in side.values() for oid in level}
        self.assertEqual(ids, set(book._orders))
        self.assertTrue(all(side[p] for side in (book.bids, book.asks) for p in side))

    def test_order_book_lifecycle_keeps_indexes_in_sync(self):
        book = OrderBook()
        book.add_order("sell", 101, 3, 1)
        book.add_order("sell", 101, 4, 2)
        book.add_order("sell", 102, 5, 3)
        fills, remaining = book.match("buy", 5, 101)
        self.assertEqual(fills, [{"price": 101, "qty": 3, "passive_id": 1}, {"price": 101, "qty": 2, "passive_id": 2}])
        self.assertEqual(remaining, 0)
        self._assert_consistent(book)
        book.amend(2, new_qty=1)  # reduction keeps priority
        book.add_order("sell", 101, 1, 4)
        self.assertEqual(list(book.asks[101]), [2, 4])
        book.amend(2, new_qty=3)  # increase loses priority
        self.assertEqual(list(book.asks[101]), [4, 2])
        book.amend(3, new_price=101)
        self.assertEqual(list(book.asks[101]), [4, 2, 3])
        self._assert_consistent(book)
        book.cancel(4)
        with self.assertRaises(KeyError):
            book.cancel(1)  # filled orders are gone
        with self.assertRaises(ValueError):
            book.add_order("sell", 101, 1, 2)  # duplicate live ID
        self.assertEqual(book.match("buy", 100, 105), ([{"price": 101, "qty": 3, "passive_id": 2},
                                                        {"price": 101, "qty": 5, "passive_id": 3}], 92))
        self.assertIsNone(book.best_ask())
        self._assert_consistent(book)


class Systems(unittest.TestCase):
    def test_tlb_false_sharing_numa(self):
        self.assertEqual(simulate_tlb([0, 4096, 4, 8192, 4096], {0: 10, 1: 11, 2: 12}, 2),
                         ([40960, 45056, 40964, 49152, 45056], 1, 4))
        self.assertEqual(simulate_tlb([0, 0], {0: 1}, 0)[1:], (0, 2))
        with self.assertRaises(KeyError):
            simulate_tlb([4096], {0: 1}, 1)
        self.assertEqual(count_false_sharing([(0, 0), (1, 8), (0, 8), (1, 64), (0, 72)]), 2)
        self.assertEqual(count_false_sharing([(0, 0), (1, 0), (1, 8)]), 0)  # true sharing, then same thread
        self.assertEqual(numa_placement_cost([(0, 7), (1, 7), (1, 8)], {7: 0, 8: 1}), 5)

    def test_bus_snapshot_and_reentrancy(self):
        bus, seen = MarketDataBus(), []
        bus.subscribe("a", lambda e: (seen.append(("a", e)), bus.subscribe("b", lambda e: seen.append(("b", e)))))
        bus.publish(1)
        self.assertEqual(seen, [("a", 1)])  # 'b' joins from the next publish
        bus.unsubscribe("a")
        bus.publish(2)
        self.assertEqual(seen[-1], ("b", 2))
        bus.subscribe("r", lambda e: bus.publish(e))
        with self.assertRaises(RuntimeError):
            bus.publish(3)


class PrimeHandshake(unittest.TestCase):
    def test_find_prime(self):
        self.assertEqual([find_prime(n) for n in (0, 2, 14, 97)], [2, 2, 17, 97])
        self.assertIsNone(find_prime(10, lambda: True))

    def test_primes_arrive_in_order(self):
        out = []
        done = threading.Event()

        def sink(v):
            out.append(v)
            if len(out) == 10:
                done.set()
        p = PrimePipeline(sink)
        p.start()
        self.assertTrue(done.wait(5))
        p.stop()
        p.join()
        self.assertEqual(out[:10], [2, 3, 5, 7, 11, 13, 17, 19, 23, 29])

    def test_stop_during_search_never_publishes(self):
        searching, release = threading.Event(), threading.Event()

        def slow_search(start, cancelled):
            searching.set()
            release.wait(5)
            return 2  # ignores cancellation on purpose: the finder must still drop it
        out = []
        p = PrimePipeline(out.append, search=slow_search)
        p.start()
        self.assertTrue(searching.wait(5))
        p.stop()
        release.set()
        p.join()
        self.assertEqual(out, [])
        self.assertIsNone(p.prime)

    def test_sink_failure_stops_and_reports(self):
        def bad_sink(v):
            raise OSError("disk full")
        p = PrimePipeline(bad_sink)
        p.start()
        with self.assertRaises(RuntimeError) as ctx:
            p.join()
        self.assertIsInstance(ctx.exception.__cause__, OSError)
        with self.assertRaises(RuntimeError):
            p.start()  # single use


if __name__ == "__main__":
    unittest.main()
