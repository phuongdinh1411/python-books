"""Tests for ch06_quant."""
import asyncio
import math
import random
import threading
import time
import unittest

import numpy as np
import pandas as pd
from ch06_quant import (
    EWMA,
    Blotter,
    LockedCounter,
    RollingMedian,
    RollingStats,
    Welford,
    adjust_for_splits,
    attach_quotes,
    backtest_sign_strategy,
    bs_call,
    causal_zscore,
    cross_sectional_rank,
    cross_sectional_rank_loop,
    logsumexp,
    mc_call,
    merge_feeds,
    naive_variance,
    ols,
    threaded_pipeline,
)


class Vectorising(unittest.TestCase):
    def test_rank_matches_loop(self):
        rng = np.random.default_rng(0)
        for _ in range(50):
            x = rng.integers(0, 4, size=(5, 6)).astype(float)
            x[rng.random(x.shape) < 0.25] = np.nan
            np.testing.assert_array_equal(np.isnan(cross_sectional_rank(x)), np.isnan(cross_sectional_rank_loop(x)))
            np.testing.assert_allclose(cross_sectional_rank(x), cross_sectional_rank_loop(x), equal_nan=True)
        np.testing.assert_allclose(cross_sectional_rank(np.array([[1.0, 1.0, 2.0]])), [[0, 0, 1]])
        nan = np.nan
        edge = np.array([[nan, nan, nan], [np.inf, -np.inf, 0.0], [5.0, nan, 5.0]])
        np.testing.assert_allclose(cross_sectional_rank(edge), cross_sectional_rank_loop(edge), equal_nan=True)
        np.testing.assert_allclose(cross_sectional_rank(np.array([[3.0], [nan]])), [[0.0], [nan]])
        self.assertEqual(cross_sectional_rank(np.empty((0, 4))).shape, (0, 4))

    def test_zscore_is_causal(self):
        s = pd.Series([1.0, 2, 3, 4, 5, 6, 7, 8])
        z = causal_zscore(s, 3)
        changed = s.copy()
        changed.iloc[6:] = 1000  # change the future...
        pd.testing.assert_series_equal(z.iloc[:6], causal_zscore(changed, 3).iloc[:6])  # ...past z unchanged
        self.assertTrue(z.iloc[:3].isna().all())
        self.assertAlmostEqual(z.iloc[3], (4 - 2) / 1.0)
        self.assertEqual(causal_zscore(pd.Series([5.0] * 6), 3).iloc[-1], 0.0)


class Alignment(unittest.TestCase):
    def test_asof_never_uses_future_and_respects_staleness(self):
        ts = pd.Timestamp("2024-01-02 09:30:00")
        trades = pd.DataFrame({"time": [ts + pd.Timedelta(s, "s") for s in (1, 5, 30)],
                               "symbol": ["X", "X", "X"], "px": [10.0, 10.2, 10.4]})
        quotes = pd.DataFrame({"time": [ts, ts + pd.Timedelta(4, "s"), ts + pd.Timedelta(6, "s")],
                               "symbol": ["X"] * 3, "mid": [9.9, 10.1, 99.0]})
        out = attach_quotes(trades, quotes, "10s")
        self.assertEqual(out["mid"].iloc[0], 9.9)
        self.assertEqual(out["mid"].iloc[1], 10.1)      # not the 99.0 quote 1s in the future
        self.assertTrue(math.isnan(out["mid"].iloc[2]))  # last quote is 24s old: too stale

    def test_lookahead_inflates_backtest(self):
        rng = np.random.default_rng(1)
        prices = pd.Series(100 + rng.standard_normal(2000).cumsum())
        honest = backtest_sign_strategy(prices, lag=True)
        cheating = backtest_sign_strategy(prices, lag=False)
        self.assertGreater(cheating, 10 * abs(honest))  # sum |returns|: impossible in reality

    def test_split_adjustment(self):
        idx = pd.to_datetime(["2024-01-01", "2024-01-02", "2024-01-03"])
        adj = adjust_for_splits(pd.Series([200.0, 202.0, 101.0], idx), {pd.Timestamp("2024-01-03"): 2.0})
        self.assertEqual(list(adj), [100.0, 101.0, 101.0])


class BlotterTests(unittest.TestCase):
    def test_lifecycle(self):
        b = Blotter()
        b.fill("e1", "X", 10, 100)
        b.fill("e2", "X", 10, 110)            # avg 105
        self.assertFalse(b.fill("e2", "X", 10, 110))   # exact resend ignored
        with self.assertRaisesRegex(ValueError, "conflicting duplicate"):
            b.fill("e2", "X", 10, 111)        # same id, different content: corruption
        b.fill("e3", "X", -5, 120, fee=1)     # realize 75, keep avg
        p = b.positions["X"]
        self.assertEqual((p.qty, p.avg_price, p.realized), (15, 105, 75))
        b.fill("e4", "X", -20, 100)           # close 15 (-75), open short 5 @ 100
        self.assertEqual((p.qty, p.avg_price, p.realized), (-5, 100, 0))
        self.assertEqual(b.unrealized({"X": 90}), 50)
        self.assertEqual(b.total_pnl({"X": 90}), 49)

    def test_pnl_conservation(self):
        """Realized + unrealized must equal the cash flow view, for any fill sequence."""
        rng = random.Random(3)
        for _ in range(300):
            b, cash = Blotter(), 0.0
            for i in range(rng.randint(1, 12)):
                q = rng.choice([-3, -2, -1, 1, 2, 3])
                px = rng.randint(90, 110)
                b.fill(str(i), "X", q, px)
                cash -= q * px
            mark = rng.randint(90, 110)
            qty = b.positions["X"].qty
            self.assertAlmostEqual(b.total_pnl({"X": mark}), cash + qty * mark)


class MonteCarlo(unittest.TestCase):
    def test_estimators_cover_black_scholes(self):
        self.assertAlmostEqual(bs_call(100, 90, 0.0, 0.25, 0.0), 10.0)   # expiry: intrinsic
        self.assertAlmostEqual(bs_call(100, 105, 0.05, 0.0, 1.0), max(100 - 105 * math.exp(-0.05), 0))
        with self.assertRaises(ValueError):
            bs_call(100, 100, 0.0, 0.2, -1.0)
        args = {"S": 100, "K": 105, "r": 0.03, "sigma": 0.25, "T": 0.5}
        exact = bs_call(**args)
        ses = {}
        for m in ("plain", "antithetic", "control"):
            est, se = mc_call(**args, n=100_000, seed=11, method=m)
            self.assertLess(abs(est - exact), 4 * se, m)
            ses[m] = se
        self.assertLess(ses["antithetic"], ses["plain"])
        self.assertLess(ses["control"], 0.75 * ses["plain"])  # ~0.5x for this OTM call

    def test_error_shrinks_like_sqrt_n(self):
        args = {"S": 100, "K": 100, "r": 0.0, "sigma": 0.2, "T": 1.0}
        _, se1 = mc_call(**args, n=10_000)
        _, se2 = mc_call(**args, n=40_000)
        self.assertAlmostEqual(se1 / se2, 2.0, delta=0.15)


class Numerics(unittest.TestCase):
    def test_welford_beats_naive_on_large_mean(self):
        xs = [1e9 + x for x in (4.0, 7.0, 13.0, 16.0)]  # true sample variance = 30
        w = Welford()
        for x in xs:
            w.add(x)
        self.assertAlmostEqual(w.variance, 30.0, places=6)
        self.assertNotAlmostEqual(naive_variance(xs), 30.0, places=1)

    def test_welford_merge(self):
        rng = random.Random(4)
        xs = [rng.gauss(5, 2) for _ in range(1000)]
        a, b, full = Welford(), Welford(), Welford()
        for i, x in enumerate(xs):
            (a if i < 300 else b).add(x)
            full.add(x)
        m = a.merge(b)
        self.assertAlmostEqual(m.mean, full.mean)
        self.assertAlmostEqual(m.variance, full.variance)

    def test_float_facts(self):
        self.assertNotEqual(0.1 + 0.2, 0.3)
        self.assertTrue(math.isclose(0.1 + 0.2, 0.3))
        self.assertAlmostEqual(logsumexp([1000, 1000]), 1000 + math.log(2))

    def test_ols(self):
        rng = np.random.default_rng(5)
        X = rng.standard_normal((500, 2))
        y = 1.5 + X @ np.array([2.0, -3.0]) + 0.01 * rng.standard_normal(500)
        a, b = ols(X, y)
        self.assertAlmostEqual(a, 1.5, places=2)
        np.testing.assert_allclose(b, [2, -3], atol=0.01)


class Streaming(unittest.TestCase):
    def test_rolling_stats_and_median(self):
        rng = random.Random(6)
        xs = [rng.uniform(-1e3, 1e3) + 1e6 for _ in range(2000)]
        rs, rm = RollingStats(20), RollingMedian(7)
        for i, x in enumerate(xs):
            rs.update(x)
            med = rm.update(x)
            win = xs[max(0, i - 19): i + 1]
            self.assertAlmostEqual(rs.mean, sum(win) / len(win), places=6)
            if len(win) > 1:
                exact = sum((v - sum(win) / len(win)) ** 2 for v in win) / (len(win) - 1)
                self.assertAlmostEqual(rs.variance / exact, 1, places=6)
            self.assertEqual(med, float(np.median(xs[max(0, i - 6): i + 1])))

    def test_rolling_median_rejects_bad_window(self):
        with self.assertRaises(ValueError):
            RollingMedian(0)

    def test_ewma_halflife(self):
        e = EWMA(halflife=10)
        e.update(0)
        for _ in range(10):
            v = e.update(1)
        self.assertAlmostEqual(v, 0.5)  # after one half-life, halfway to the new level
        for bad in (0, -5):
            with self.assertRaises(ValueError):
                EWMA(bad)


class Concurrency(unittest.TestCase):
    def test_pipeline_order_and_io_overlap(self):
        def slow_io(x):
            time.sleep(0.02)
            return x * x
        t0 = time.perf_counter()
        self.assertEqual(threaded_pipeline(range(40), slow_io, n_workers=8), [x * x for x in range(40)])
        self.assertLess(time.perf_counter() - t0, 0.5)  # serial would be 0.8 s

    def test_pipeline_propagates_errors(self):
        before = threading.active_count()
        def boom(x):
            if x == 13:
                raise RuntimeError("bad item")
            return x
        with self.assertRaisesRegex(RuntimeError, "bad item"):
            threaded_pipeline(range(1000), boom)
        self.assertEqual(threading.active_count(), before)

    def test_pipeline_cleans_up_when_producer_raises(self):
        before = threading.active_count()
        def broken_items():
            yield 1
            yield 2
            raise RuntimeError("producer failed")
        with self.assertRaisesRegex(RuntimeError, "producer failed"):
            threaded_pipeline(broken_items(), lambda x: x)
        self.assertEqual(threading.active_count(), before)

    def test_locked_counter(self):
        c = LockedCounter()

        def hammer():
            for _ in range(10_000):
                c.incr()

        ts = [threading.Thread(target=hammer) for _ in range(8)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(c.n, 80_000)


async def feed(prefix, n, delay):
    for i in range(n):
        await asyncio.sleep(delay)
        yield f"{prefix}{i}"


async def broken_feed():
    yield "ok"
    raise ConnectionError("feed dropped")


class Async(unittest.TestCase):
    def test_merge_feeds(self):
        out = asyncio.run(merge_feeds({"a": feed("a", 3, 0.01), "b": feed("b", 2, 0.015)}))
        self.assertEqual(sorted(m for _, m in out), ["a0", "a1", "a2", "b0", "b1"])
        self.assertEqual([m for n, m in out if n == "a"], ["a0", "a1", "a2"])  # per-feed order kept

    def test_idle_timeout_and_failure(self):
        out = asyncio.run(merge_feeds({"slow": feed("s", 5, 0.3)}, idle_timeout=0.05))
        self.assertEqual(out, [])
        with self.assertRaises(ExceptionGroup):
            asyncio.run(merge_feeds({"bad": broken_feed(), "ok": feed("a", 100, 0.01)}))


if __name__ == "__main__":
    unittest.main()
