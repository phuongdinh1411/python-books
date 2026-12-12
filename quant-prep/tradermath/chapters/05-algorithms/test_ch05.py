"""Tests for ch05_algorithms: everything checked against brute force on small inputs."""
import itertools
import math
import random
import unittest
from functools import cache
from itertools import pairwise

from ch05_algorithms import (
    assign_rooms,
    count_compositions,
    count_subarrays_with_sum,
    dijkstra,
    find_arbitrage,
    largest_rectangle,
    lis_length,
    longest_window_sum_at_most,
    max_concurrent,
    max_profit_cooldown,
    max_profit_k_trades,
    merge_intervals,
    sliding_window_max,
    stock_span,
    topo_order,
)

rng = random.Random(42)


def arrays(lo, hi, max_len=7, count=400):
    for _ in range(count):
        yield [rng.randint(lo, hi) for _ in range(rng.randint(0, max_len))]


class Windows(unittest.TestCase):
    def test_window_max(self):
        for a in arrays(-5, 5):
            for k in range(1, len(a) + 1):
                self.assertEqual(sliding_window_max(a, k), [max(a[i:i + k]) for i in range(len(a) - k + 1)])

    def test_subarray_count(self):
        for a in arrays(-3, 3):
            for t in range(-3, 4):
                brute = sum(sum(a[i:j]) == t for i in range(len(a)) for j in range(i + 1, len(a) + 1))
                self.assertEqual(count_subarrays_with_sum(a, t), brute)

    def test_longest_window(self):
        for a in arrays(0, 5):
            for lim in range(10):
                brute = max((j - i for i in range(len(a)) for j in range(i + 1, len(a) + 1)
                             if sum(a[i:j]) <= lim), default=0)
                self.assertEqual(longest_window_sum_at_most(a, lim), brute)
        with self.assertRaises(ValueError):
            longest_window_sum_at_most([1, -1], 0)

    def test_stack_patterns(self):
        for a in arrays(0, 6):
            span = [next((i - j for j in range(i - 1, -1, -1) if a[j] > a[i]), i + 1) for i in range(len(a))]
            self.assertEqual(stock_span(a), span)
            rect = max((min(a[i:j]) * (j - i) for i in range(len(a)) for j in range(i + 1, len(a) + 1)), default=0)
            self.assertEqual(largest_rectangle(a), rect)


class Intervals(unittest.TestCase):
    def rand_intervals(self):
        out = []
        for _ in range(rng.randint(0, 6)):
            s = rng.randint(0, 10)
            out.append((s, s + rng.randint(0, 4)))
        return out

    def test_merge_closed(self):
        self.assertEqual(merge_intervals([(5, 6), (1, 2), (2, 3)]), [(1, 3), (5, 6)])
        for _ in range(300):
            iv = self.rand_intervals()
            covered = {x for s, e in iv for x in range(2 * s, 2 * e + 1)}  # x2 so touching shows
            merged = merge_intervals(iv)
            self.assertEqual({x for s, e in merged for x in range(2 * s, 2 * e + 1)}, covered)
            for (_, b), (c, _) in pairwise(merged):
                self.assertLess(b, c)

    def test_concurrency_and_rooms(self):
        self.assertEqual(max_concurrent([(1, 3), (3, 5)]), 1)  # half-open
        with self.assertRaises(ValueError):
            max_concurrent([(5, 2)])
        for _ in range(300):
            iv = self.rand_intervals()
            brute = max(sum(s <= t < e for s, e in iv) for t in range(20))
            self.assertEqual(max_concurrent(iv), brute)
            nonempty = [m for m in iv if m[0] < m[1]]
            rooms = assign_rooms(nonempty)
            self.assertEqual(len(set(rooms)), max_concurrent(nonempty))
            for i, j in itertools.combinations(range(len(nonempty)), 2):
                (a, b), (c, d) = nonempty[i], nonempty[j]
                if rooms[i] == rooms[j]:
                    self.assertTrue(b <= c or d <= a)


class Graphs(unittest.TestCase):
    def test_arbitrage(self):
        rates = {("USD", "EUR"): 0.9, ("EUR", "USD"): 1.1, ("EUR", "JPY"): 160.0,
                 ("JPY", "USD"): 0.0072}  # 0.9*160*0.0072 = 1.037
        cyc = find_arbitrage(rates)
        self.assertEqual(cyc[0], cyc[-1])
        self.assertGreater(math.prod(rates[(a, b)] for a, b in pairwise(cyc)), 1)
        fair = {("A", "B"): 2.0, ("B", "A"): 0.5, ("B", "C"): 3.0, ("C", "B"): 1 / 3}
        self.assertIsNone(find_arbitrage(fair))
        self.assertIsNone(find_arbitrage({}))

    def test_arbitrage_random_vs_brute(self):
        for _ in range(200):
            cur = ["A", "B", "C", "D"]
            rates = {(a, b): rng.choice([0.5, 0.9, 1.0, 1.1, 2.0]) for a in cur for b in cur
                     if a != b and rng.random() < 0.6}
            brute = any(
                all((p[i], p[(i + 1) % len(p)]) in rates for i in range(len(p)))
                and math.prod(rates[(p[i], p[(i + 1) % len(p)])] for i in range(len(p))) > 1 + 1e-9
                for r in range(2, 5) for p in itertools.permutations(cur, r))
            cyc = find_arbitrage(rates)
            self.assertEqual(cyc is not None, brute, rates)
            if cyc:
                self.assertGreater(math.prod(rates[(a, b)] for a, b in pairwise(cyc)), 1)

    def test_topo(self):
        self.assertEqual(topo_order({"app": ["lib", "util"], "lib": ["util"]}), ["util", "lib", "app"])
        with self.assertRaises(ValueError):
            topo_order({"a": ["b"], "b": ["a"]})

    def test_dijkstra(self):
        g = {"a": [("b", 4), ("c", 1)], "c": [("b", 1), ("d", 7)], "b": [("d", 1)]}
        self.assertEqual(dijkstra(g, "a"), {"a": 0, "b": 2, "c": 1, "d": 3})


class DP(unittest.TestCase):
    def brute_k(self, prices, k):
        best = 0
        n = len(prices)
        for m in range(1, k + 1):
            for idx in itertools.combinations(range(n), 2 * m):
                best = max(best, sum(prices[idx[2 * i + 1]] - prices[idx[2 * i]] for i in range(m)))
        return best

    def test_k_trades(self):
        for a in arrays(1, 9, max_len=7, count=200):
            for k in range(4):
                self.assertEqual(max_profit_k_trades(a, k), self.brute_k(a, k))

    def brute_cooldown(self, p, fee):
        @cache
        def f(i, holding):
            if i >= len(p):
                return 0
            skip = f(i + 1, holding)
            act = p[i] - fee + f(i + 2, False) if holding else -p[i] + f(i + 1, True)
            return max(skip, act)
        return f(0, False)

    def test_cooldown(self):
        self.assertEqual(max_profit_cooldown([1, 2, 3, 0, 2]), 3)
        for a in arrays(1, 9, max_len=9, count=300):
            for fee in (0, 1):
                self.assertEqual(max_profit_cooldown(a, fee), self.brute_cooldown(tuple(a), fee))

    def test_lis(self):
        for a in arrays(0, 6):
            brute = max((r for r in range(1, len(a) + 1) for c in itertools.combinations(a, r)
                         if all(x < y for x, y in pairwise(c))), default=0)
            self.assertEqual(lis_length(a), brute)

    def test_compositions(self):
        self.assertEqual(count_compositions(2, [1, 2, 3], 3), 2)
        for n in range(4):
            for t in range(8):
                brute = sum(sum(c) == t for c in itertools.product([1, 2, 3], repeat=n))
                self.assertEqual(count_compositions(n, [1, 2, 3], t), brute)
        with self.assertRaises(ValueError):  # negatives would need sums outside 0..target
            count_compositions(2, [-1, 2], 1)


if __name__ == "__main__":
    unittest.main()
