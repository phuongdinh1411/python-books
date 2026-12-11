"""Published examples for every free Tradermath problem, plus local oracles.

Examples are copied from each problem page (read 2026-12-04). Oracles are
brute-force or library computations over small random inputs; passing them
is evidence for the stated contract, not for the site's hidden tests.
"""
import itertools
import random
import unittest
from datetime import date
from functools import cache

from tradermath_free import (
    CircularQueue,
    Matrix,
    RingBuffer,
    chunk_order,
    count_subarrays,
    crossing_cost,
    days_between,
    decode_feed,
    employee_pairs,
    expected_exit_time,
    fill_order,
    find_gaps,
    group_anagrams,
    is_valid_email,
    kfold_splits,
    load_employees,
    max_drawdown,
    max_events_in_window,
    max_subarray_sum,
    min_crossing_cost,
    min_descent_cost,
    net_backtest,
    ols_fit,
    parse_order,
    probability_hits_total,
    rank_cross_section,
    realized_pnl,
    reservoir_sample,
    roc_auc,
    run_circular_ops,
    run_lru_ops,
    run_program,
    run_ring_buffer,
    schedule_tasks,
    search_sorted_grid,
    top_k_symbols,
    top_of_book,
)


def _brute_force_crossing(costs: list[int]) -> int:
    """Exhaustive recursion over positions -1 (near bank) .. n (far bank)."""
    @cache
    def cheapest(pos: int) -> int:
        if pos >= len(costs):
            return 0
        return (costs[pos] if pos >= 0 else 0) + min(cheapest(pos + 1), cheapest(pos + 2))
    return cheapest(-1)


class TopOfBookOracle(unittest.TestCase):
    def test_random_add_cancel_against_brute_force(self):
        # Few prices and heavy cancel churn: exercises stale heap entries being reused.
        rng = random.Random(7)
        for _ in range(200):
            events, live, expected = [], {}, []
            for oid in range(60):
                if live and rng.random() < 0.5:
                    events.append(("cancel", rng.choice([*live, 999])))
                    live.pop(events[-1][1], None)
                else:
                    side, price = rng.choice("BS"), rng.randint(95, 105)
                    events.append(("add", oid, side, price, 1))
                    live[oid] = (side, price)
                bids = [p for s_, p in live.values() if s_ == "B"]
                asks = [p for s_, p in live.values() if s_ == "S"]
                expected.append((max(bids, default=None), min(asks, default=None)))
            self.assertEqual(top_of_book(events), expected)


class PublishedExamples(unittest.TestCase):
    def test_order_books(self):
        events = [("add", 1, "B", 100, 5), ("add", 2, "S", 102, 3), ("add", 3, "B", 101, 2), ("cancel", 3)]
        self.assertEqual(top_of_book(events), [(100, None), (100, 102), (101, 102), (100, 102)])
        self.assertEqual(fill_order([(100, 5), (101, 10), (102, 7)], 12, 101, "B"), ([(100, 5), (101, 7)], 0))
        self.assertEqual(fill_order([(100, 5), (101, 10)], 20, 100, "B"), ([(100, 5)], 15))
        self.assertEqual(fill_order([], 5, 100, "B"), ([], 5))
        self.assertEqual(fill_order([(100, 5)], 0, 100, "B"), ([], 0))

    def test_data_structures(self):
        self.assertEqual(run_ring_buffer(2, [("push", 1), ("push", 2), ("push", 3)]), [True, True, False])
        self.assertEqual(run_ring_buffer(2, [("push", 7), ("push", 8), ("pop",), ("push", 9), ("pop",), ("pop",)]),
                         [True, True, 7, True, 8, 9])
        self.assertEqual(run_circular_ops(2, [("enqueue", 7), ("enqueue", 8), ("enqueue", 9), ("size",), ("peek",),
                                              ("dequeue",), ("dequeue",), ("dequeue",)]),
                         [True, True, False, 2, 7, 7, 8, None])
        self.assertEqual(run_circular_ops(3, [("dequeue",), ("peek",), ("enqueue", 1), ("dequeue",), ("enqueue", 2),
                                              ("size",), ("peek",)]),
                         [None, None, True, 1, True, 1, 2])
        self.assertEqual(run_lru_ops(2, [("put", 1, 10), ("put", 2, 20), ("get", 1), ("get_stale",), ("put", 3, 30),
                                         ("get", 2), ("get", 3)]),
                         [None, None, 10, 2, None, -1, 30])
        self.assertEqual(run_lru_ops(2, [("get_stale",), ("put", 1, 1), ("put", 2, 2), ("put", 1, 99), ("put", 3, 3),
                                         ("get", 1), ("get", 2), ("get_stale",)]),
                         [-1, None, None, None, None, 99, -1, 3])

    def test_parsing(self):
        self.assertEqual(run_program(["PUSH 3", "PUSH 4", "ADD", "PUSH 2", "MUL"]), ("OK", (14,)))
        self.assertEqual(run_program(["PUSH 5", "DUP", "SUB", "POP", "POP"]), ("ERROR", 5))
        self.assertEqual(parse_order("B 100 AAPL @ 152.35"), ("BUY", 100, "AAPL", 152.35))
        self.assertEqual(parse_order("S 50 TSLA @ MKT"), ("SELL", 50, "TSLA", None))
        self.assertEqual((parse_order("B 100 aapl @ 152.35"), parse_order("S 5 MSFT @ 401.10")),
                         (None, ("SELL", 5, "MSFT", 401.1)))
        self.assertEqual(find_gaps([1, 2, 5, 4, 8], 1), ([(3, 3), (6, 7)], 0, 5))
        self.assertEqual(find_gaps([7, 8, 8, 9, 7, 12], 7), ([(10, 11)], 2, 4))
        rows = [(1, "Ava", "Reed", None, None), (16, "Noah", "Patel", 1, None),
                (30, "Ethan", "Brooks", 1, "2025-11-30"), (21, "Mia", "Chen", 16, None),
                (22, "Liam", "Okafor", 16, None), (25, "Zoe", "Varga", 16, None), (40, "Omar", "Haddad", 22, None)]
        self.assertEqual(employee_pairs(load_employees(rows)), [
            (16, "Noah Patel", 21, "Mia Chen", 22, "Liam Okafor"),
            (16, "Noah Patel", 21, "Mia Chen", 25, "Zoe Varga"),
            (16, "Noah Patel", 22, "Liam Okafor", 25, "Zoe Varga")])

    def test_algorithms(self):
        self.assertEqual(schedule_tasks([(0, 3), (1, 9), (2, 3)]), [(0, 3), (2, 6), (1, 15)])
        self.assertEqual(schedule_tasks([(5, 2), (0, 4)]), [(1, 4), (0, 7)])
        self.assertEqual(schedule_tasks([]), [])
        self.assertEqual([decode_feed(s) for s in ["3~ab", "2~ab^1", "2~ab^1^1", "1~zq2~x"]],
                         ["ababab", "ababbcbc", "ababbcbccdcd", "zqxx"])
        self.assertEqual(max_subarray_sum([-2, 1, -3, 4, -1, 2, 1, -5, 4]), 6)
        self.assertEqual(max_subarray_sum([-3, -1, -7]), -1)
        self.assertEqual(days_between("2024-02-28", "2024-03-01"), 2)
        self.assertEqual(days_between("2024-01-01", "2025-01-01"), 366)
        self.assertEqual(days_between("2026-03-01", "2026-02-01"), -28)
        self.assertEqual(top_k_symbols([("AAPL", 100), ("MSFT", 250), ("AAPL", 200), ("NVDA", 50)], 2), ["AAPL", "MSFT"])
        self.assertEqual(top_k_symbols([("XOM", 10), ("BP", 10), ("SHEL", 5)], 2), ["BP", "XOM"])
        self.assertEqual(count_subarrays([1, 1, 1], 2), 2)
        self.assertEqual(count_subarrays([3, 4, 7, 2, -3, 1, 4, 2], 7), 4)
        self.assertEqual(count_subarrays([0, 0, 0], 0), 6)
        self.assertEqual(max_events_in_window([0, 10, 20, 70, 80], 60), 3)
        self.assertEqual(max_events_in_window([5, 5, 30, 64, 65, 100], 60), 4)
        self.assertEqual(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]),
                         [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]])
        self.assertEqual(group_anagrams(["ab", "ba", "ab"]), [["ab", "ba", "ab"]])
        grid = [[1, 4, 7, 11], [2, 5, 8, 12], [3, 6, 9, 16], [10, 13, 14, 17]]
        self.assertTrue(search_sorted_grid(grid, 5))
        self.assertFalse(search_sorted_grid(grid, 15))
        self.assertEqual(min_descent_cost([[3, 8, 6, 2], [7, 1, 9, 5], [4, 6, 2, 8], [9, 3, 7, 1]]), 7)
        self.assertEqual(min_descent_cost([[4, -2, 7], [-5, 3, 1], [2, -6, 0]]), -13)
        self.assertEqual(min_crossing_cost([10, 15, 20]), 15)
        self.assertEqual(min_crossing_cost([1, 100, 1, 1, 1, 100, 1, 1, 100, 1]), 6)
        self.assertEqual([min_crossing_cost(c) for c in ([], [5])], [0, 0])

    def test_quant_python(self):
        self.assertEqual([probability_hits_total(n) for n in (1, 2, 7)], [0.166667, 0.194444, 0.253604])
        self.assertEqual(probability_hits_total(200_000), round(2 / 7, 6))
        self.assertEqual(reservoir_sample(range(10), 3, 42), [4, 1, 9])
        self.assertEqual(reservoir_sample(["AAPL", "MSFT", "NVDA", "AMZN", "GOOG", "META", "TSLA"], 2, 7),
                         ["TSLA", "AMZN"])
        self.assertEqual(realized_pnl([
            {"symbol": "AAPL", "side": "B", "qty": 100, "price": 10.0},
            {"symbol": "AAPL", "side": "B", "qty": 100, "price": 12.0},
            {"symbol": "AAPL", "side": "S", "qty": 150, "price": 13.0}]), [("AAPL", 300.0)])
        self.assertEqual(realized_pnl([
            {"symbol": "CL", "side": "S", "qty": 50, "price": 80.0},
            {"symbol": "CL", "side": "B", "qty": 80, "price": 78.0},
            {"symbol": "CL", "side": "S", "qty": 30, "price": 77.0},
            {"symbol": "NG", "side": "B", "qty": 10, "price": 3.5}]), [("CL", 70.0), ("NG", 0.0)])
        self.assertEqual(rank_cross_section([("AAA", 1, 10), ("BBB", 1, 30), ("CCC", 1, 20)]),
                         [(1, "AAA", 3), (1, "BBB", 1), (1, "CCC", 2)])
        self.assertEqual(rank_cross_section([("A", 1, 5), ("B", 1, 5), ("C", 1, 1)]),
                         [(1, "A", 1), (1, "B", 1), (1, "C", 2)])
        self.assertEqual(crossing_cost([("ES", "B", 10, 5000, 9998), ("ES", "S", 10, 5000, 10002)]), [("ES", 40)])
        self.assertEqual(crossing_cost([("A", "B", 2, 10, 21), ("B", "S", 3, 10, 19)]), [("A", -2), ("B", -3)])
        self.assertEqual(max_drawdown([100, 120, 90, 130]), (30, 1, 2, 3))
        self.assertEqual(max_drawdown([100, 90, 80, 70]), (30, 0, 3, -1))
        self.assertEqual(chunk_order(100, [1, 1, 1]), [34, 33, 33])
        self.assertEqual(chunk_order(10, [1, 1, 1, 1]), [3, 3, 2, 2])
        self.assertEqual(net_backtest([5, 20, -30, 40], [1, -1, 1, 0], 5), (90, 30, 60, 6))
        self.assertEqual(net_backtest([10, -5, 20], [2, 2, 2], 10), (30, 20, 10, 2))
        self.assertEqual(ols_fit([[1], [2], [3]], [3, 5, 7]), ([1.0, 2.0], 1.0))
        self.assertEqual(ols_fit([[1, 2], [2, 1], [3, 4], [4, 3]], [10, 11, 20, 21]), ([3.0, 3.0, 2.0], 1.0))
        self.assertEqual(Matrix([[1, 2], [3, 4]]).matmul(Matrix([[5], [6]])).tolist(), [[17], [39]])
        self.assertEqual(Matrix([[1, 2, 3], [4, 5, 6]]).transpose().tolist(), [[1, 4], [2, 5], [3, 6]])
        self.assertEqual(expected_exit_time(3, 2, 5000, 20000, 1), (5.9588, 0.4023))
        self.assertEqual(expected_exit_time(5, 5, 5500, 20000, 7), (23.0908, 0.7325))

    def test_machine_learning(self):
        self.assertEqual(roc_auc([0.1, 0.4, 0.35, 0.8], [0, 0, 1, 1]), 0.75)
        self.assertEqual(roc_auc([0.5, 0.5, 0.2, 0.8], [1, 0, 0, 1]), 0.875)
        self.assertEqual(kfold_splits(7, 3, "standard"),
                         [([3, 4, 5, 6], [0, 1, 2]), ([0, 1, 2, 5, 6], [3, 4]), ([0, 1, 2, 3, 4], [5, 6])])
        self.assertEqual(kfold_splits(7, 3, "forward"), [([0, 1, 2], [3, 4]), ([0, 1, 2, 3, 4], [5, 6])])


class StatementEdgeCases(unittest.TestCase):
    def test_command_interpreter_rejections(self):
        for bad in ["PUSH +5", "PUSH 1_0", "PUSH x", "PUSH \u0663", "push 1", "PUSH", "PUSH 1 2", "POP 1", ""]:
            self.assertEqual(run_program([bad]), ("ERROR", 1), bad)
        self.assertEqual(run_program(["PUSH -4", "PUSH 007"]), ("OK", (-4, 7)))
        self.assertEqual(run_program([]), ("OK", ()))

    def test_parse_order_near_misses(self):
        for bad in ["B 100 AAPL @ .35", "B 100 AAPL @ 152.", "B 100 AAPL @ 152.345", "B 100 AAPL @ 0",
                    "B 100 AAPL @ 0.00", "BUY 100 AAPL @ 1", "b 100 AAPL @ 1", "B 0100 AAPL @ 1", "B 0 AAPL @ 1",
                    "B 100 ABCDEFG @ 1", "B 100 AAPL 1", "B  100 AAPL @ 1", " B 100 AAPL @ 1",
                    "B 100 AAPL @ 1\n", "B 100 AAPL @ mkt"]:
            self.assertIsNone(parse_order(bad), bad)
        self.assertEqual(parse_order("S 1 X @ 0.50"), ("SELL", 1, "X", 0.5))
        self.assertEqual(parse_order("B 7 ABCDEF @ 7"), ("BUY", 7, "ABCDEF", 7.0))

    def test_email_rules(self):
        good = ["jane.doe@example.com", "JANE@EXAMPLE.COM", "a_b+c@mail.desk.example.co", "a@b-c.io",
                "x" * 64 + "@a.bc", "a@" + "b" * 63 + ".cd"]
        bad = ["jane doe@example.com", "trader@example", ".a@b.co", "a.@b.co", "a..b@c.co", "a@-b.co",
               "a@b-.co", "a@b.c", "a@b.c0", "a@@b.co", "a@b@c.co", "a@b.co\n", "jos\u00e9@b.co",
               "x" * 65 + "@a.bc", "a@" + "b" * 64 + ".cd", "@b.co", "a@", "a@b..co", "_a@b.co"]
        for s in good:
            self.assertTrue(is_valid_email(s), s)
        for s in bad:
            self.assertFalse(is_valid_email(s), s)

    def test_buffers_wrap_and_report_state(self):
        rb = RingBuffer(3)
        for i in range(10):
            self.assertTrue(rb.push(i))
            self.assertEqual(rb.front(), i)
            self.assertEqual(rb.pop(), i)
        self.assertTrue(rb.empty() and not rb.full() and rb.pop() is None and rb.front() is None)
        self.assertEqual(run_ring_buffer(2, [("rotate", 1), ("rotate", 2), ("rotate", 3), ("swap", 4), ("pop",),
                                             ("pop",), ("full",), ("empty",)]),
                         [None, None, 1, 2, 3, 4, False, True])
        q = CircularQueue(1)
        self.assertEqual([q.enqueue(5), q.enqueue(6), q.peek(), q.size(), q.dequeue(), q.dequeue()],
                         [True, False, 5, 1, 5, None])

    def test_edges_named_in_statements(self):
        self.assertEqual(max_drawdown([]), (0, -1, -1, -1))
        self.assertEqual(max_drawdown([1, 2, 3]), (0, -1, -1, -1))
        self.assertEqual(max_drawdown([5, 1, 5, 1]), (4, 0, 1, 2))  # earliest trough; first peak index
        self.assertEqual(chunk_order(5, []), [])
        self.assertEqual(chunk_order(5, [0, 0]), [0, 0])
        self.assertEqual(chunk_order(7, [0, 3, 0, 1]), [0, 5, 0, 2])
        self.assertEqual(find_gaps([], 3), ([], 0, 0))
        self.assertEqual(find_gaps([10**18], 0), ([(0, 10**18 - 1)], 0, 1))  # no span-sized work
        self.assertEqual(net_backtest([], [], 5), (0, 0, 0, 0))
        self.assertIsNone(roc_auc([1.0, 2.0], [1, 1]))
        self.assertEqual(ols_fit([1, 2, 3], [4, 4, 4]), ([4.0, 0.0], 1.0))
        self.assertEqual(ols_fit([[1, 2], [2, 4], [3, 6]], [1, 2, 3])[1], 1.0)  # collinear columns
        self.assertEqual(expected_exit_time(2, 3, 10000, 5, 0), (2.0, 1.0))
        self.assertEqual(expected_exit_time(2, 3, 0, 5, 0), (3.0, 0.0))
        for args in [(5, 1, "standard"), (3, 4, "forward"), (5, 2, "shuffled")]:
            with self.assertRaises(ValueError):
                kfold_splits(*args)
        self.assertFalse(search_sorted_grid([], 1) or search_sorted_grid([[]], 1))
        self.assertEqual(top_of_book([("cancel", 9), ("add", 1, "S", 5, 1), ("add", 2, "B", 6, 1), ("cancel", 1),
                                      ("cancel", 1)]),
                         [(None, None), (None, 5), (6, 5), (6, None), (6, None)])  # crossed book stays crossed
        self.assertEqual(fill_order([(100, 5), (99, 5)], 8, 99, "S"), ([(100, 5), (99, 3)], 0))
        self.assertEqual(fill_order([(98, 5)], 8, 99, "S"), ([], 8))
        m = Matrix([[1, 2], [3, 4]])
        self.assertEqual(m.trace(), 5)
        with self.assertRaises(ValueError):
            Matrix([[1, 2]]).trace()
        with self.assertRaises(ValueError):
            Matrix([[1, 2]]).matmul(Matrix([[1, 2]]))
        rows = [[1, 2]]
        copy = Matrix(rows)
        rows[0][0] = 99
        self.assertEqual(copy.tolist(), [[1, 2]])
        with self.assertRaises(ValueError):
            reservoir_sample([1], 0, 1)
        self.assertEqual(reservoir_sample((x for x in "ab"), 5, 1), ["a", "b"])


class Oracles(unittest.TestCase):
    rng = random.Random(20261204)

    def test_subarray_algorithms_match_brute_force(self):
        for _ in range(300):
            values = [self.rng.randint(-4, 4) for _ in range(self.rng.randint(1, 9))]
            sums = [sum(values[i:j]) for i in range(len(values)) for j in range(i + 1, len(values) + 1)]
            self.assertEqual(max_subarray_sum(values), max(sums))
            target = self.rng.randint(-5, 5)
            self.assertEqual(count_subarrays(values, target), sums.count(target))

    def test_drawdown_matches_pairwise_definition(self):
        for _ in range(300):
            eq = [self.rng.randint(-3, 3) for _ in range(self.rng.randint(0, 9))]
            depth = max([0] + [max(eq[:j + 1]) - eq[j] for j in range(len(eq))])
            got = max_drawdown(eq)
            self.assertEqual(got[0], depth)
            if depth:
                peak, trough, rec = got[1:]
                self.assertEqual(peak, eq.index(max(eq[:trough + 1])))
                self.assertEqual(trough, next(j for j in range(len(eq)) if max(eq[:j + 1]) - eq[j] == depth))
                later = [j for j in range(trough + 1, len(eq)) if eq[j] >= eq[peak]]
                self.assertEqual(rec, later[0] if later else -1)

    def test_window_and_grid_and_dates(self):
        for _ in range(200):
            ts = sorted(self.rng.randint(0, 30) for _ in range(self.rng.randint(0, 12)))
            w = self.rng.randint(1, 10)
            brute = max([0] + [sum(t <= x < t + w for x in ts) for t in ts])
            self.assertEqual(max_events_in_window(ts, w), brute)
        for _ in range(100):
            r, c = self.rng.randint(1, 5), self.rng.randint(1, 5)
            grid = [[i + j + self.rng.randint(0, 1) for j in range(c)] for i in range(r)]
            for i in range(r):
                for j in range(1, c):
                    grid[i][j] = max(grid[i][j], grid[i][j - 1])
            for i in range(1, r):
                for j in range(c):
                    grid[i][j] = max(grid[i][j], grid[i - 1][j])
            for target in range(-1, 12):
                self.assertEqual(search_sorted_grid(grid, target), any(target in row for row in grid))
        for _ in range(500):
            a = date.fromordinal(self.rng.randint(date(1583, 1, 1).toordinal(), date(9999, 12, 31).toordinal()))
            b = date.fromordinal(self.rng.randint(date(1583, 1, 1).toordinal(), date(9999, 12, 31).toordinal()))
            self.assertEqual(days_between(a.isoformat(), b.isoformat()), (b - a).days)
        self.assertEqual(days_between("1900-02-28", "1900-03-01"), 1)
        self.assertEqual(days_between("2000-02-28", "2000-03-01"), 2)

    def test_dp_and_ranking_match_enumeration(self):
        for _ in range(100):
            r, c = self.rng.randint(1, 4), self.rng.randint(1, 4)
            grid = [[self.rng.randint(-5, 5) for _ in range(c)] for _ in range(r)]
            best = min(sum(grid[i][p[i]] for i in range(r))
                       for p in itertools.product(range(c), repeat=r)
                       if all(abs(p[i + 1] - p[i]) <= 1 for i in range(r - 1)))
            self.assertEqual(min_descent_cost(grid), best)
        for _ in range(100):
            costs = [self.rng.randint(0, 9) for _ in range(self.rng.randint(0, 8))]
            self.assertEqual(min_crossing_cost(costs), _brute_force_crossing(costs))
        for _ in range(200):
            n = self.rng.randint(1, 10)
            scores = [self.rng.randint(0, 3) / 2 for _ in range(n)]
            labels = [self.rng.randint(0, 1) for _ in range(n)]
            pos = [s for s, y in zip(scores, labels, strict=True) if y]
            neg = [s for s, y in zip(scores, labels, strict=True) if not y]
            expected = None
            if pos and neg:
                expected = round(sum((p > q) + 0.5 * (p == q) for p in pos for q in neg) / (len(pos) * len(neg)), 4)
            self.assertEqual(roc_auc(scores, labels), expected)

    def test_books_gaps_and_apportionment(self):
        for _ in range(200):
            events, live, next_id = [], {}, 1
            for _ in range(self.rng.randint(1, 15)):
                if live and self.rng.random() < 0.4:
                    events.append(("cancel", self.rng.choice([*live, 999])))
                    live.pop(events[-1][1], None)
                else:
                    side = self.rng.choice("BS")
                    live[next_id] = (side, self.rng.randint(1, 5))
                    events.append(("add", next_id, side, live[next_id][1], 1))
                    next_id += 1
            expected, state = [], {}
            for e in events:
                if e[0] == "add":
                    state[e[1]] = (e[2], e[3])
                else:
                    state.pop(e[1], None)
                bids = [p for s, p in state.values() if s == "B"]
                asks = [p for s, p in state.values() if s == "S"]
                expected.append((max(bids, default=None), min(asks, default=None)))
            self.assertEqual(top_of_book(events), expected)
        for _ in range(200):
            first = self.rng.randint(0, 5)
            seqs = [self.rng.randint(first, first + 12) for _ in range(self.rng.randint(0, 10))]
            got = find_gaps(seqs, first)
            if seqs:
                absent = [s for s in range(first, max(seqs) + 1) if s not in seqs]
                self.assertEqual([s for lo, hi in got[0] for s in range(lo, hi + 1)], absent)
            self.assertEqual(got[1:], (len(seqs) - len(set(seqs)), len(set(seqs))))
        for _ in range(300):
            weights = [self.rng.randint(0, 5) for _ in range(self.rng.randint(0, 6))]
            total = self.rng.randint(0, 50)
            slices = chunk_order(total, weights)
            self.assertEqual(sum(slices), total if sum(weights) else 0)
            for s, w in zip(slices, weights, strict=True):
                if sum(weights):
                    self.assertLessEqual(abs(s - total * w / sum(weights)), 1)
                if w == 0:
                    self.assertEqual(s, 0)


if __name__ == "__main__":
    unittest.main()
