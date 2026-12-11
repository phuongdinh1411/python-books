# Statistical Arbitrage Strategies: 6 Used by Quant Funds

> Source: [https://www.quantt.co.uk/resources/statistical-arbitrage-strategies](https://www.quantt.co.uk/resources/statistical-arbitrage-strategies) · Published 2026-06-15 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Six statistical arbitrage strategies actually used by hedge funds and prop firms - pairs trading, basket arbitrage, mean reversion, momentum reversal._

## Stat Arb in One Paragraph

Statistical arbitrage - "stat arb" - is the broad family of trading strategies that exploit pricing relationships expected to hold on average but that deviate temporarily. Unlike pure arbitrage (where you can lock in a guaranteed profit), stat arb relies on probabilistic mean reversion with no guaranteed outcome on any individual trade. The strategies work in expectation across many trades; individual trades can lose.

Stat arb is the bread and butter of many quant hedge funds (Renaissance, DE Shaw, Two Sigma, Citadel) and a meaningful share of prop trading firm revenue. The edges have shrunk dramatically since the 1990s as compute and data have democratised, but the family of techniques remains foundational.

This guide covers 6 specific stat arb strategies with practical implementations. If you want the fundamentals first - how signals, portfolio construction and risk fit together - start with our [statistical arbitrage guide](statistical-arbitrage-guide.md). For the introductory pairs trading walkthrough with detailed code, see our [pairs trading tutorial](pairs-trading-tutorial.md). For broader algorithmic trading context, see [what is algorithmic trading](what-is-algorithmic-trading.md).

---

## Strategy 1: Pairs Trading

### The idea

Two stocks that historically move together (cointegrated) will revert when they diverge. Long the underperformer; short the outperformer; close on convergence.

### When it works

- Sectors with similar fundamentals (regional banks, oil majors, tobacco companies)
- Stocks with shared regulatory environments
- Periods when the broader market is mean-reverting rather than trending

### When it fails

- One company has a material idiosyncratic event (earnings miss, M&A, downgrade)
- Sector rotates out of favour, breaking historical relationships
- "Risk-off" periods when correlations move toward 1, killing pair-specific signals

For full implementation walkthrough, see our [pairs trading tutorial](pairs-trading-tutorial.md).

---

## Strategy 2: Basket Arbitrage

### The idea

Trade the spread between an asset and its replicating basket. The classic example: an ETF and the underlying constituents.

### Implementation sketch

``` python
import yfinance as yf
import pandas as pd
import numpy as np

# SPY vs the top 50 holdings
spy = yf.download('SPY', start='2024-01-01')['Adj Close']
holdings = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', ...]  # top 50
weights = [0.07, 0.06, 0.04, 0.04, 0.05, 0.025, ...]  # approximate weights
data = yf.download(holdings, start='2024-01-01')['Adj Close']

# Synthetic basket
basket = (data * weights).sum(axis=1)

# Standardise both to compare
spread = (spy - spy.iloc[0]) / spy.iloc[0] - (basket - basket.iloc[0]) / basket.iloc[0]

# Rolling z-score
zscore = (spread - spread.rolling(60).mean()) / spread.rolling(60).std()

# Trade the divergence: when spread > +2 z, short SPY long basket; reverse for < -2
```

### When it works

- Major ETFs vs their underlying baskets - mechanical convergence at end of day via creation/redemption
- Index futures vs cash-equivalent basket - mechanical convergence at expiry
- ETF pairs that hold overlapping baskets

### When it fails

- Tracking-error noise from real ETFs (cash drag, sampling, dividends timing)
- High transaction costs eating the basket-vs-ETF spread
- Basket reweightings that change the relationship without warning

This is the strategy that ETF market makers run on a continuous basis. As a retail or small fund operation, you're usually too slow to compete on the same execution speeds, so the edges are thin.

---

## Strategy 3: Mean Reversion

### The idea

Single-asset mean reversion: when a stock is unusually low (vs its recent average), it tends to revert upward. When unusually high, downward.

### Implementation

``` python
def mean_reversion_signal(prices, lookback=20, entry=2.0):
    sma = prices.rolling(lookback).mean()
    sd = prices.rolling(lookback).std()
    zscore = (prices - sma) / sd
    long = zscore < -entry
    short = zscore > entry
    return long, short
```

### When it works

- Short-horizon mean reversion (intraday or 1-5 day) is genuine in many liquid stocks
- Less-followed names where momentum chasers don't pile in
- During non-trending market regimes

### When it fails

- Strong trends (most of 2017, 2020-2021 - momentum dominated)
- Single-name catalysts (earnings, news) that justify the move
- Crowded trades where everyone is doing the same mean reversion

In modern markets, raw mean reversion edges have largely been arbitraged away. Sophisticated implementations layer mean reversion on top of fundamental or sentiment signals.

---

## Strategy 4: Momentum Reversal (Cross-Sectional)

### The idea

In any given period, the cross-section of stock returns has a tail of "winners" and "losers". The DeBondt-Thaler effect: extreme winners over a long horizon (3-5 years) tend to underperform; extreme losers tend to outperform.

### Implementation sketch

``` python
def momentum_reversal(prices, formation_period=252*3, holding_period=252):
    """Long bottom-decile losers, short top-decile winners."""
    formation_returns = prices.pct_change(formation_period)
    deciles = formation_returns.quantile(np.linspace(0, 1, 11))

    # On each rebalance date
    bottom_decile = formation_returns < deciles.iloc[1]
    top_decile = formation_returns > deciles.iloc[9]

    # Long bottom, short top, hold for holding_period
    # ...
```

### When it works

- Long-horizon (3-5 year) cross-sectional reversal
- Universes of mid-cap and small-cap stocks
- During regime changes when prior winners are reset

### When it fails

- Short-horizon momentum (1-12 month) typically continues, not reverses
- Quality persistence: some stocks are persistently strong
- High costs of trading small-caps eat the alpha

This is more of a factor-investing strategy than a typical stat arb strategy. Used by long-horizon quantitative asset managers (AQR, Research Affiliates) more than by hedge funds running short-horizon stat arb.

---

## Strategy 5: ETF / Underlying Arbitrage (Real-World)

### The idea

ETFs occasionally trade at premium or discount to their net asset value (NAV). Authorised participants can create or redeem ETF shares for the underlying basket and lock in the spread.

### When you can do this

- You need to be an Authorised Participant (broker-dealer with creation/redemption authority)
- You need significant capital (creation units are typically 50,000 ETF shares, often \$5-10M+)
- You need real-time NAV calculation infrastructure
- You need rapid execution of basket trades

### When it works

- Highly liquid ETFs with clean baskets (SPY, QQQ, IWM)
- ETFs tracking liquid international markets where local markets are open at different hours
- ETFs with concentrated positioning (sector or thematic ETFs) where the basket can be cleanly assembled

### When you can't compete

- Major ETF market makers (Citadel Securities, Susquehanna, Jane Street, Virtu) execute creation/redemption at scale and have built dedicated infrastructure. Retail and small funds are essentially shut out.

For retail-accessible ETF arbitrage, the realistic version is intraday spread trading - not the actual creation/redemption arbitrage.

---

## Strategy 6: ML-Based Statistical Arbitrage

### The idea

Use machine learning to identify "spreads" that revert, where the relationships are too complex for human-defined pair selection. Examples:

- Cluster stocks into ML-defined "synthetic peer groups" based on returns history, not just sector
- Train a regression model to predict each stock's expected return given peer behaviour; trade the residual
- Use a sequence model (LSTM, Transformer) to predict short-horizon mean reversion vs continuation

### Implementation sketch

``` python
from sklearn.cluster import KMeans
from sklearn.linear_model import Ridge

# Cluster stocks by 1-year return characteristics
features = compute_return_features(prices)  # vol, autocorr, beta, etc.
clusters = KMeans(n_clusters=20).fit_predict(features)

# For each stock, predict its return from its cluster's average
predictions = pd.DataFrame()
for cluster_id in range(20):
    members = [s for s in stocks if clusters[s] == cluster_id]
    cluster_avg = prices[members].pct_change().mean(axis=1)
    for stock in members:
        # Train regression: stock_return ~ cluster_average
        model = Ridge().fit(cluster_avg.values.reshape(-1,1), prices[stock].pct_change().values)
        predictions[stock] = model.predict(cluster_avg.values.reshape(-1,1))

# Trade the residual: actual - predicted
residual = prices.pct_change() - predictions
# Trading rule: long bottom-decile residual; short top-decile
```

### When it works

- When the ML can identify subtle relationships humans miss
- With enough data (multi-year, broad universe) to train robustly
- When the strategy has been validated on truly out-of-sample periods

### When it fails

- Overfitting (a constant risk with ML on financial data; see our [quant research interview questions](quant-research-interview-questions.md))
- Regime changes - the ML learned 2020-2024 patterns; 2026 is different
- Capacity issues - ML strategies often involve many small bets across many stocks; trading costs scale roughly linearly

For more on ML for trading, see our [machine learning for trading tutorial](machine-learning-for-trading-tutorial.md) and [machine learning finance guide](machine-learning-finance-guide.md).

---

## Common Themes Across All Stat Arb

### 1. Position sizing is critical

Stat arb edges are typically small. To convert small edges into meaningful returns, you need:

- Many independent bets (large portfolio of pairs/positions)
- Inverse-volatility weighting
- Disciplined rebalancing
- Strict drawdown limits

### 2. Costs eat alpha

A naive stat arb backtest typically shows much higher returns than the live version because:

- Bid-ask spreads are wider in real fills
- Slippage at scale is non-trivial
- Borrow costs (for shorts) are real, especially on hard-to-borrow names
- Exchange fees, regulatory fees, ECN fees add up

Build cost models into your backtests realistically (round-trip 10-30 bps for liquid US equities; 50+ bps for less liquid).

### 3. Capacity is finite

Most stat arb strategies have capacity limits. A strategy that works at \$10M may not work at \$100M. Capacity comes from:

- Total daily volume in your universe
- Bid-ask spread tolerance
- Borrow availability
- Risk capacity at the firm level

### 4. Edges decay

Every stat arb edge tends to decay as more participants discover it. Continuously research new signals; don't depend on a single edge persisting.

### 5. Out-of-sample everything

The single most important rule. Backtest performance that hasn't been validated on truly unseen data is essentially meaningless.

For more on the methodology pitfalls (look-ahead bias, multiple testing, regime change, etc.), see our [quant research interview questions](quant-research-interview-questions.md).

---

## Where to Implement

For all six strategies above, the implementation infrastructure matters:

- **Backtesting:** QuantConnect, Backtrader, Zipline, or self-hosted Lean. See our [backtesting platforms comparison](backtesting-platforms-comparison.md).
- **Live execution:** Interactive Brokers + a backtesting platform's live mode, or direct API integration. See our [best brokers for algo trading](best-brokers-for-algo-trading.md) and [Interactive Brokers API tutorial](interactive-brokers-api-tutorial.md).
- **Data:** For backtesting, free tier of QuantConnect or paid data subscriptions. For live, your broker's market data subscription.

---

## Further Reading

- *Quantitative Trading: How to Build Your Own Algorithmic Trading Business* (Ernie Chan) - includes pairs trading and stat arb implementations
- *Statistical Arbitrage in the U.S. Equities Market* (Avellaneda and Lee) - influential academic paper
- *Algorithmic Trading and DMA* (Barry Johnson) - execution-focused but useful context
- *Advances in Financial Machine Learning* (Marcos Lopez de Prado) - the modern reference for ML-based stat arb

For more strategy walkthroughs:

- [Pairs trading tutorial](pairs-trading-tutorial.md) - the deep dive on pairs
- [Machine learning for trading tutorial](machine-learning-for-trading-tutorial.md) - ML applications

For broader career and learning paths:

- [Quantitative analyst career guide](quantitative-analyst-career-guide.md)
- [Quant trader career guide](quant-trader-career-guide.md)
- [How to become a quant](how-to-become-a-quant.md)
