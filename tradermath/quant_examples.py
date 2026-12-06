"""Independent numerical teaching references. Requires numpy, pandas, scipy,
plus statsmodels for the Engle-Granger example. See tests/test_quant.py.
SciPy/statsmodels are NOT available in Tradermath's judge (numpy 2 + pandas 2 only).
No production execution, tax, or portfolio-risk guarantees are implied.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata


def zscore_signal(prices, w):
    """Compare observation i with the preceding w values; ddof=1, zero std=>0."""
    values = np.asarray(prices, dtype=float)
    if w < 2 or values.ndim != 1 or not np.isfinite(values).all():
        raise ValueError("finite 1-D prices and w>=2 required")
    series = pd.Series(values)
    mean = series.rolling(w).mean().shift(1)
    std = series.rolling(w).std(ddof=1).shift(1)
    # mask() instead of in-place assignment: pandas 3 returns read-only arrays.
    return np.array(((series - mean) / std).mask(std == 0, 0.), dtype=float)


def rank_loop(returns):
    values = np.asarray(returns, dtype=float)
    out = np.full(values.shape, np.nan)
    for t, row in enumerate(values):
        valid = ~np.isnan(row)
        n = valid.sum()
        if not n:
            continue
        for i in np.flatnonzero(valid):
            out[t, i] = (row[valid] < row[i]).sum() / (n - 1) if n > 1 else 0.
    return out


def rank_vectorized(returns):
    """Strict-less-than/minimum-rank semantics; NaNs omitted, singleton=>0."""
    values = np.asarray(returns, dtype=float)
    if values.ndim != 2 or np.isinf(values).any():
        raise ValueError("2-D returns without infinities required")
    ranks = rankdata(values, axis=1, method="min", nan_policy="omit") - 1
    count = (~np.isnan(values)).sum(axis=1, keepdims=True)
    return ranks / np.maximum(count - 1, 1)


def ols(X, y):
    """SVD-based least squares with intercept; rank-deficient inputs allowed."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    if X.ndim != 2 or y.shape != (len(X),) or len(X) == 0:
        raise ValueError("nonempty (n,p) X and (n,) y required")
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("finite data required")
    design = np.column_stack([np.ones(len(X)), X])
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    residual = y - design @ coefficients
    total = ((y - y.mean()) ** 2).sum()
    r2 = 1 - (residual ** 2).sum() / total if total > 0 else np.nan
    return coefficients[1:], float(coefficients[0]), float(r2)


def probabilistic_sharpe(returns, benchmark_sr=0.):
    """Approximate PSR; per-observation Sharpe, IID/stationary-return assumptions."""
    r = np.asarray(returns, dtype=float)
    if r.ndim != 1 or len(r) < 4 or not np.isfinite(r).all() or not np.isfinite(benchmark_sr):
        raise ValueError("at least four finite returns and finite benchmark required")
    sd = r.std(ddof=1)
    if sd == 0:
        raise ValueError("zero-variance returns")
    sr = r.mean() / sd
    centered = r - r.mean()
    m2 = np.mean(centered ** 2)
    skew = np.mean(centered ** 3) / m2 ** 1.5
    kurtosis = np.mean(centered ** 4) / m2 ** 2  # non-excess kurtosis
    variance_factor = 1 - skew * sr + (kurtosis - 1) / 4 * sr ** 2
    if variance_factor <= 0:
        raise ValueError("invalid Sharpe standard-error approximation")
    return float(norm.cdf((sr - benchmark_sr) * np.sqrt(len(r) - 1) / np.sqrt(variance_factor)))


def deflated_sharpe_ratio(returns, n_trials, trial_sr_std, sr_benchmark=0.):
    """PSR against an expected-maximum selection benchmark.

    trial_sr_std is dispersion of trial Sharpes on the SAME per-observation
    scale. n_trials is an assumed effective number of independent trials;
    correlated strategies require a justified effective-trial estimate.
    This is a frequentist approximation, not a posterior probability of truth.
    """
    if not isinstance(n_trials, int) or n_trials < 1 or not np.isfinite(trial_sr_std) or trial_sr_std < 0:
        raise ValueError("positive trial count and nonnegative finite dispersion required")
    expected_max = 0.
    if n_trials > 1:
        gamma = np.euler_gamma
        expected_max = trial_sr_std * ((1 - gamma) * norm.ppf(1 - 1 / n_trials)
                                      + gamma * norm.ppf(1 - 1 / (n_trials * np.e)))
    return probabilistic_sharpe(returns, sr_benchmark + expected_max)


def walk_forward_backtest(prices, signal_fn, train_window, test_window, cost_bps=5.):
    """Simple holdings-based, dollar-neutral backtest with one-way fees.

    At close t-1, choose targets from observations no later than t-2, then
    earn the close(t-1)->close(t) return. Signals are retrained every
    test_window periods. Targets have gross exposure one and net zero (or
    all zero). Positions drift between rebalances. Costs are charged per
    absolute traded notional/pre-period NAV, deducted at period end; they
    are NOT round-trip fees. Cash earns zero, shorting is unrestricted,
    prices are adjusted, and fills at close t-1 are an idealized assumption.
    No dividends, borrow, impact, terminal liquidation, or margin rules.
    """
    if train_window < 1 or test_window < 1 or not np.isfinite(cost_bps) or cost_bps < 0:
        raise ValueError("positive windows and nonnegative finite costs required")
    if prices.empty or not prices.index.is_unique or not prices.index.is_monotonic_increasing or not prices.columns.is_unique:
        raise ValueError("nonempty prices with unique ordered dates and unique symbols required")
    if not np.isfinite(prices.to_numpy()).all() or (prices <= 0).any().any():
        raise ValueError("positive finite prices required")
    holdings = pd.Series(0., index=prices.columns)
    pnl = []
    dates = []
    start = train_window + 1
    for t in range(start, len(prices)):
        fee = 0.
        if (t - start) % test_window == 0:
            train = prices.iloc[t - train_window - 1:t - 1]
            raw = signal_fn(train)
            if not isinstance(raw, pd.Series) or not raw.index.is_unique or set(raw.index) != set(prices.columns):
                raise ValueError("signal must be a Series with exactly the price symbols")
            signal = raw.reindex(prices.columns).astype(float)
            if not np.isfinite(signal).all():
                raise ValueError("finite signals required")
            centered = signal - signal.mean()
            gross = centered.abs().sum()
            target = centered / gross if gross > 0 else centered * 0
            fee = (target - holdings).abs().sum() * cost_bps / 10_000
            holdings = target
        returns = prices.iloc[t] / prices.iloc[t - 1] - 1
        net = float((holdings * returns).sum() - fee)
        if net <= -1:
            raise ValueError("portfolio exhausted its NAV")
        pnl.append(net)
        dates.append(prices.index[t])
        holdings = holdings * (1 + returns) / (1 + net)  # drift relative to new NAV
    return pd.Series(pnl, index=pd.Index(dates, name=prices.index.name), dtype=float, name="return")


def engle_granger_spread(y, x, maxlag=0):
    """Constant-intercept Engle-Granger test, fixed lag count, 5% significance."""
    from statsmodels.tsa.stattools import coint
    if not y.index.equals(x.index) or not y.index.is_unique or not y.index.is_monotonic_increasing:
        raise ValueError("aligned, unique, ordered observations required")
    if len(y) < 10 or not np.isfinite(y).all() or not np.isfinite(x).all() or x.std() == 0 or y.std() == 0:
        raise ValueError("at least ten finite, nonconstant observations required")
    beta, intercept, _ = ols(x.to_numpy()[:, None], y.to_numpy())
    spread = y - intercept - beta[0] * x
    statistic, pvalue, critical = coint(y, x, trend="c", maxlag=maxlag, autolag=None)
    return {"hedge_ratio": float(beta[0]), "intercept": intercept, "spread": spread,
            "adf_stat": float(statistic), "pvalue": float(pvalue), "critical_5pct": float(critical[1]),
            "is_cointegrated": bool(pvalue < .05), "spread_mean": float(spread.mean()),
            "spread_std": float(spread.std(ddof=1))}


def mc_down_and_out_call(S0, K, B, r, sigma, T, n_steps, n_paths, seed=0):
    """DISCRETELY monitored GBM barrier with antithetic pair-based stderr."""
    if not all(np.isfinite(v) for v in [S0, K, B, r, sigma, T]) or not 0 < B < S0 or K < 0 or sigma < 0 or T <= 0:
        raise ValueError("invalid option parameters")
    if n_steps < 1 or n_paths < 4 or n_paths % 2:
        raise ValueError("positive step count and even n_paths>=4 required")
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths // 2, n_steps))
    z = np.vstack([z, -z])
    dt = T / n_steps
    paths = S0 * np.exp(np.cumsum((r - .5 * sigma ** 2) * dt + sigma * np.sqrt(dt) * z, axis=1))
    payoff = np.exp(-r * T) * np.where(paths.min(axis=1) <= B, 0., np.maximum(paths[:, -1] - K, 0))
    pairs = (payoff[:n_paths // 2] + payoff[n_paths // 2:]) / 2
    return float(pairs.mean()), float(pairs.std(ddof=1) / np.sqrt(len(pairs)))


def stationary_linear(P):
    """Unique stationary vector only; rejects degenerate/singular systems."""
    P = np.asarray(P, dtype=float)
    if P.ndim != 2 or P.shape[0] != P.shape[1] or len(P) == 0 or not np.isfinite(P).all() or (P < 0).any() or not np.allclose(P.sum(axis=1), 1):
        raise ValueError("nonnegative square row-stochastic matrix required")
    n = len(P)
    A = P.T - np.eye(n)
    A[-1] = 1
    b = np.zeros(n)
    b[-1] = 1
    try:
        pi = np.linalg.solve(A, b)
    except np.linalg.LinAlgError as exc:
        raise ValueError("stationary distribution is not uniquely determined") from exc
    if (pi < -1e-10).any() or not np.allclose(pi @ P, pi, atol=1e-10):
        raise ValueError("invalid stationary solution")
    pi = np.maximum(pi, 0)
    return pi / pi.sum()


def stationary_power(P, n_iter=10_000, tol=1e-10):
    stationary_linear(P)  # validates stochasticity and uniqueness, not aperiodicity
    pi = np.ones(len(P)) / len(P)
    for _ in range(n_iter):
        new = pi @ P
        if np.max(np.abs(new - pi)) <= tol:
            return new
        pi = new
    raise ValueError("power iteration did not converge; consider a periodic chain")


def stationary_eigen(P):
    # The linear method deliberately centralizes validation and uniqueness;
    # eigenvector selection is an exercise, not a supposedly 'exact' solution.
    return stationary_linear(P)


def rolling_vwap(trades, window):
    """Contemporaneous trailing trade-count VWAP, including current trade."""
    if window < 1:
        raise ValueError("positive window required")
    ordered = trades.sort_values("timestamp", kind="stable")
    if not np.isfinite(ordered[["price", "volume"]]).all().all() or (ordered.price <= 0).any() or (ordered.volume < 0).any():
        raise ValueError("positive finite prices and nonnegative finite volumes required")
    volume = ordered.volume.rolling(window).sum()
    return (ordered.price * ordered.volume).rolling(window).sum() / volume.replace(0, np.nan)


def sample_weights_from_overlap(intervals):
    """Independent pairwise-overlap heuristic, NOT per-bar average uniqueness."""
    if not intervals:
        return np.array([], dtype=float)
    if any(a >= b for a, b in intervals):
        raise ValueError("nonempty half-open intervals required")
    raw = np.array([1 / sum(max(a, c) < min(b, d) for c, d in intervals) for a, b in intervals])
    return raw / raw.sum()


def attribute_pnl(portfolio_qty, hedge_qty, entry_price, exit_price):
    change = exit_price - entry_price
    portfolio, hedge = portfolio_qty * change, hedge_qty * change
    return {"portfolio": portfolio, "hedge": hedge, "residual": 0., "total": portfolio + hedge}


def ridge_path(X, y, penalties):
    """Centered ridge: minimize ||y-b-Xw||² + lambda||w||²; b unpenalized."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    penalties = np.asarray(penalties, dtype=float)
    if X.ndim != 2 or not len(X) or y.shape != (len(X),) or penalties.ndim != 1:
        raise ValueError("nonempty (n,p) X, (n,) y and 1-D penalties required")
    if not all(np.isfinite(a).all() for a in [X, y, penalties]) or (penalties < 0).any():
        raise ValueError("finite data and nonnegative penalties required")
    xm, ym = X.mean(axis=0), y.mean()
    xc, yc = X - xm, y - ym
    weights = []
    intercepts = []
    for penalty in penalties:
        # Augmented least squares avoids an explicit normal-equation inverse
        # and handles lambda=0/rank deficiency through the SVD solver.
        design = np.vstack([xc, np.sqrt(penalty) * np.eye(X.shape[1])])
        target = np.concatenate([yc, np.zeros(X.shape[1])])
        w = np.linalg.lstsq(design, target, rcond=None)[0]
        weights.append(w)
        intercepts.append(ym - xm @ w)
    return np.asarray(weights).reshape(len(penalties), X.shape[1]), np.asarray(intercepts)


def best_tree_split(X, y, min_leaf=1):
    """Best squared-error stump; ties feature then split position. None if no split.

    Return (feature, threshold, left_mean, right_mean, SSE), left uses <=.
    All data finite. Stable sort per feature; O(p*n*log n) time, O(n) scratch.
    """
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    if X.ndim != 2 or not len(X) or y.shape != (len(X),) or min_leaf < 1:
        raise ValueError("nonempty aligned data and positive min_leaf required")
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("finite data required")
    # Center to reduce cancellation in prefix sum-of-squares subtraction.
    center = y.mean()
    best = None
    for feature in range(X.shape[1]):
        order = np.argsort(X[:, feature], kind="stable")
        values, target = X[order, feature], y[order] - center
        sums, squares = np.cumsum(target), np.cumsum(target ** 2)
        for i in range(min_leaf, len(y) - min_leaf + 1):
            if values[i - 1] == values[i]:
                continue
            left_sum, right_sum = sums[i - 1], sums[-1] - sums[i - 1]
            score = max(0., squares[i - 1] - left_sum ** 2 / i)
            score += max(0., squares[-1] - squares[i - 1] - right_sum ** 2 / (len(y) - i))
            if best is None or score < best[-1]:
                # Use the lower observed boundary: avoids midpoint rounding to
                # the upper endpoint and still partitions the training data.
                best = (feature, float(values[i - 1]), float(left_sum / i + center),
                        float(right_sum / (len(y) - i) + center), float(score))
    return best


def fit_boosted_stumps(X, y, rounds=10, learning_rate=.1, min_leaf=1):
    """Squared-error boosting; intercept + eta * residual stump each round."""
    X, y = np.asarray(X, dtype=float), np.asarray(y, dtype=float)
    if X.ndim != 2 or not len(X) or y.shape != (len(X),) or rounds < 0 or not 0 < learning_rate <= 1:
        raise ValueError("aligned nonempty data, nonnegative rounds, eta in (0,1] required")
    if not np.isfinite(X).all() or not np.isfinite(y).all():
        raise ValueError("finite data required")
    intercept = float(y.mean())
    prediction = np.full(len(y), intercept)
    stumps = []
    for _ in range(rounds):
        split = best_tree_split(X, y - prediction, min_leaf)
        if split is None:
            break
        feature, threshold, left, right, _ = split
        stumps.append((feature, threshold, left, right))
        prediction += learning_rate * np.where(X[:, feature] <= threshold, left, right)
    return intercept, learning_rate, stumps


def predict_boosted_stumps(model, X):
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or not np.isfinite(X).all():
        raise ValueError("finite 2-D features required")
    intercept, rate, stumps = model
    prediction = np.full(len(X), intercept)
    for feature, threshold, left, right in stumps:
        prediction += rate * np.where(X[:, feature] <= threshold, left, right)
    return prediction
