"""Tests for quant_examples (needs numpy, pandas, scipy, statsmodels)."""
import unittest

import numpy as np
import pandas as pd
from scipy.stats import norm

from quant_examples import (attribute_pnl, best_tree_split, deflated_sharpe_ratio, engle_granger_spread,
                            fit_boosted_stumps, mc_down_and_out_call, ols, predict_boosted_stumps,
                            probabilistic_sharpe, rank_loop, rank_vectorized, ridge_path, rolling_vwap,
                            sample_weights_from_overlap, stationary_linear, stationary_power,
                            walk_forward_backtest, zscore_signal)


class Signals(unittest.TestCase):
    def test_zscore_uses_preceding_window(self):
        z = zscore_signal([100, 102, 101, 103, 105, 104], 3)
        self.assertTrue(np.isnan(z[:3]).all())
        np.testing.assert_allclose(z[3:], [2.0, 3.0, 0.5])
        z[3] = 0  # result is writable, also under pandas 3
        self.assertEqual(zscore_signal([1, 1, 1, 5], 3)[3], 0.0)  # zero historical std

    def test_rank_vectorized_matches_loop(self):
        np.testing.assert_allclose(rank_vectorized([[1, 1, 2]]), [[0, 0, 1]])
        rng = np.random.default_rng(0)
        r = rng.integers(0, 5, (60, 7)).astype(float)
        r[rng.random(r.shape) < 0.2] = np.nan
        r[0] = np.nan
        np.testing.assert_allclose(rank_vectorized(r), rank_loop(r), equal_nan=True)

    def test_rolling_vwap_sorts_and_handles_zero_volume(self):
        v = rolling_vwap(pd.DataFrame({"timestamp": [3, 1, 2], "price": [10., 20., 30.], "volume": [1., 1., 0.]}), 2)
        self.assertEqual(v.index.tolist(), [1, 2, 0])
        np.testing.assert_allclose(v.to_numpy(), [np.nan, 20.0, 10.0])


class Regression(unittest.TestCase):
    def test_ols_ridge_tree_boosting(self):
        w, b, r2 = ols([[1.], [2.], [3.]], [3., 5., 7.])
        np.testing.assert_allclose([w[0], b, r2], [2, 1, 1])
        self.assertTrue(np.isnan(ols([[1.], [2.]], [4., 4.])[2]))
        weights, intercepts = ridge_path(np.array([[0.], [1.], [2.]]), np.array([1., 3., 5.]), [0., 1.])
        np.testing.assert_allclose(weights[:, 0], [2, 4 / 3])
        np.testing.assert_allclose(intercepts, [1, 5 / 3])
        self.assertEqual(best_tree_split([[0.], [1.], [2.], [3.]], [0., 0., 10., 10.]), (0, 1., 0., 10., 0.))
        self.assertIsNone(best_tree_split([[1.], [1.]], [0., 1.]))
        model = fit_boosted_stumps([[0.], [1.], [2.], [3.]], [0., 0., 10., 10.], rounds=1, learning_rate=1.)
        self.assertEqual(list(predict_boosted_stumps(model, [[0.], [1.], [2.], [3.]])), [0., 0., 10., 10.])

    def test_tree_split_matches_direct_sse(self):
        rng = np.random.default_rng(3)
        for _ in range(50):
            X = rng.integers(0, 4, (8, 2)).astype(float)
            y = rng.normal(size=8)
            best = None
            for f in range(2):
                for t in sorted(set(X[:, f]))[:-1]:
                    left, right = y[X[:, f] <= t], y[X[:, f] > t]
                    sse = ((left - left.mean()) ** 2).sum() + ((right - right.mean()) ** 2).sum()
                    best = sse if best is None else min(best, sse)
            got = best_tree_split(X, y)
            self.assertAlmostEqual(got[-1] if got else None, best)


class Statistics(unittest.TestCase):
    def test_sharpe_family(self):
        r = np.random.default_rng(1).normal(0.001, 0.01, 500)
        self.assertAlmostEqual(deflated_sharpe_ratio(r, 1, 0.05), probabilistic_sharpe(r))
        self.assertLess(deflated_sharpe_ratio(r, 100, 0.05), deflated_sharpe_ratio(r, 10, 0.05))

    def test_engle_granger_rejects_spurious_pair(self):
        g = np.random.default_rng(3)
        y = pd.Series(g.normal(size=250).cumsum())
        x = pd.Series(g.normal(size=250).cumsum())
        result = engle_granger_spread(y, x)
        self.assertLess(result["critical_5pct"], -3.0)
        self.assertFalse(result["is_cointegrated"])

    def test_stationary_distribution_contracts(self):
        np.testing.assert_allclose(stationary_linear([[0, 1, 0], [0, 0, 1], [1, 0, 0]]), [1 / 3] * 3)
        np.testing.assert_allclose(stationary_power([[0.9, 0.1], [0.5, 0.5]]), [5 / 6, 1 / 6], atol=1e-8)
        with self.assertRaises(ValueError):
            stationary_linear(np.eye(2))
        periodic = [[0, 1, 0], [0.5, 0, 0.5], [0, 1, 0]]  # unique pi=[1/4,1/2,1/4], powers oscillate
        np.testing.assert_allclose(stationary_linear(periodic), [0.25, 0.5, 0.25])
        with self.assertRaises(ValueError):
            stationary_power(periodic)

    def test_weights_and_attribution(self):
        np.testing.assert_allclose(sample_weights_from_overlap([(0, 3), (1, 4), (2, 5), (10, 11)]),
                                   [1 / 6, 1 / 6, 1 / 6, 1 / 2])
        self.assertEqual(attribute_pnl(100, -80, 10, 15), {"portfolio": 500, "hedge": -400, "residual": 0., "total": 100})


class MonteCarloAndBacktest(unittest.TestCase):
    def test_barrier_mc(self):
        price, se = mc_down_and_out_call(100, 90, 50, 0.0, 0.0, 1.0, 10, 4)
        self.assertEqual((price, se), (10.0, 0.0))
        with self.assertRaises(ValueError):
            mc_down_and_out_call(100, 90, 50, 0.0, 0.2, 1.0, 10, 5)
        S, K, B, r, s, T = 100, 100, 90, 0.05, 0.2, 1

        def bs(spot, strike):
            d1 = (np.log(spot / strike) + (r + s * s / 2) * T) / (s * np.sqrt(T))
            return spot * norm.cdf(d1) - strike * np.exp(-r * T) * norm.cdf(d1 - s * np.sqrt(T))
        lam = (r + s * s / 2) / s ** 2
        y = np.log(B * B / (S * K)) / (s * np.sqrt(T)) + lam * s * np.sqrt(T)
        knock_in = S * (B / S) ** (2 * lam) * norm.cdf(y) - K * np.exp(-r * T) * (B / S) ** (2 * lam - 2) * norm.cdf(
            y - s * np.sqrt(T))
        continuous = bs(S, K) - knock_in
        price, se = mc_down_and_out_call(S, K, B, r, s, T, 252, 100_000, seed=1)
        self.assertGreater(price - 3 * se, continuous)  # discrete monitoring knocks out less often
        self.assertLess(price, bs(S, K))

    def test_walk_forward_invariants(self):
        idx = pd.date_range("2024-01-01", periods=12)
        flat = pd.DataFrame({"A": 100., "B": 100., "C": 100.}, index=idx)
        signal = lambda train: pd.Series({"A": 1., "B": -1., "C": 0.})
        a = walk_forward_backtest(flat, signal, 3, 4, 10)
        b = walk_forward_backtest(flat[["C", "A", "B"]], signal, 3, 4, 10)
        np.testing.assert_allclose(a.to_numpy(), b.to_numpy())
        self.assertAlmostEqual(a.iloc[0], -0.001)  # one-way cost on gross 1
        self.assertEqual((a.iloc[1:4] == 0).all(), True)
        equal = walk_forward_backtest(flat, lambda train: pd.Series(1., index=flat.columns), 3, 4, 10)
        self.assertTrue((equal == 0).all())


if __name__ == "__main__":
    unittest.main()
