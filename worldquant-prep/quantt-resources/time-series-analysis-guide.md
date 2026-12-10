# Time Series Analysis: A Complete Guide for Trading 2026

> Source: [https://www.quantt.co.uk/resources/time-series-analysis-guide](https://www.quantt.co.uk/resources/time-series-analysis-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A hands-on guide to time series analysis for finance - stationarity testing, decomposition, ARIMA modelling, forecasting techniques, and Python implementations for trading applications._

## What Is Time Series Analysis?

Time series analysis is the study of data points collected sequentially over time, with the goal of identifying patterns, modelling underlying structures, and making predictions. If you work in quantitative finance, it's the toolkit you reach for whenever you need to understand how a variable - prices, returns, volatility, interest rates - behaves across time and what it might do next.

Unlike cross-sectional data (where you observe many subjects at a single point in time), time series data has a natural ordering. The sequence matters. Yesterday's closing price isn't interchangeable with last month's. This temporal dependence is what makes time series analysis both powerful and tricky: the observations aren't independent, and the patterns you find today might not hold tomorrow.

In finance, time series analysis underpins everything from forecasting equity returns and modelling interest rate curves to detecting regime changes and building alpha signals. Hedge funds, banks, and proprietary trading firms all rely on time series methods daily. Whether you're fitting an [ARIMA](arima-model-explained.md) model to forecast volatility or testing whether two assets are [cointegrated](cointegration-explained.md), you're doing time series analysis.

This guide covers the core concepts, the standard models, and the Python implementations you need to apply time series analysis to real financial data in 2026.

---

## Components of a Time Series

Every time series can be broken down into four components. Understanding these is the first step before fitting any model, because different components require different treatment.

**Trend** is the long-term direction of the series. A stock index rising over decades has an upward trend. UK gilt yields falling from 15% in the 1990s to under 4% by the 2020s show a downward trend. Trends can be linear, exponential, or follow more complex paths. In financial time series, price levels almost always contain a trend, which is why analysts typically work with returns (which strip the trend out) rather than raw prices.

**Seasonality** refers to regular, calendar-driven patterns that repeat at fixed intervals. Retail sales spike every December. Energy consumption peaks in winter. In finance, seasonality shows up as day-of-week effects (the "Monday effect" in stock returns), end-of-month rebalancing flows, and quarterly earnings cycles. Seasonality is deterministic - you know when it will occur.

**Cyclical patterns** are longer-term fluctuations that don't follow a fixed calendar. Business cycles, credit cycles, and bull/bear market regimes are cyclical. Unlike seasonality, cycles have variable length and amplitude, making them harder to model and predict.

**Irregular (noise)** is the random variation left over after removing trend, seasonality, and cyclical components. In an efficient market, most of the variation in returns is noise. The signal-to-noise ratio in financial time series is notoriously low, which is why so much of quantitative finance is about extracting faint signals from noisy data.

| Component | Pattern | Predictability | Example |
|----|----|----|----|
| Trend | Long-term direction | High (but can reverse) | S&P 500 long-run upward drift |
| Seasonality | Fixed calendar cycles | High | December retail sales spike |
| Cyclical | Variable-length waves | Moderate | Credit expansion/contraction |
| Irregular | Random noise | None | Daily return fluctuations |

A key modelling decision is whether these components combine additively ($Y_t = T_t + S_t + C_t + I_t$) or multiplicatively ($Y_t = T_t \times S_t \times C_t \times I_t$). If the seasonal swings grow proportionally with the level of the series, you want a multiplicative model. If they stay roughly constant regardless of the level, additive works. For financial returns, the additive model is standard; for price levels or economic quantities like GDP, multiplicative is often more appropriate.

---

## Stationarity and Why It Matters

Stationarity is the single most important concept in time series analysis. A time series is stationary if its statistical properties - mean, variance, and autocovariance structure - don't change over time. Most time series models (ARIMA, GARCH, VAR) assume stationarity, so if your data isn't stationary, your model's assumptions are violated and its outputs are unreliable.

Stock prices are the classic example of a non-stationary series. The mean of Apple's share price in 2020 is nothing like its mean in 2025. The variance changes too. Fitting a model that assumes a constant mean to stock prices is meaningless. But stock returns - the percentage change from one day to the next - are approximately stationary. The mean daily return is roughly constant over time, and the variance, while it clusters, doesn't trend upward or downward indefinitely.

### Testing for Stationarity

Two tests are standard for checking stationarity: the Augmented Dickey-Fuller (ADF) test and the KPSS test.

The **ADF test** tests the null hypothesis that the series has a unit root (is non-stationary). A small p-value (below 0.05) rejects the null, suggesting the series is stationary. The test is the workhorse of stationarity testing in finance and [econometrics](statistics-for-quantitative-trading.md).

The **KPSS test** flips the null hypothesis: it tests the null that the series is stationary. A small p-value rejects the null, suggesting non-stationarity. Running both tests together gives you more confidence. If ADF rejects (stationary) and KPSS doesn't reject (stationary), you're in good shape. If they disagree, you may need differencing or detrending.

``` python
import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import adfuller, kpss

np.random.seed(42)
n = 1000

# Simulate a random walk (non-stationary) and its returns (stationary)
random_walk = np.cumsum(np.random.normal(0.0002, 0.01, n))
returns = np.diff(random_walk)

print("=== Random Walk (Price Levels) ===")
adf_result = adfuller(random_walk, autolag="AIC")
print(f"ADF statistic: {adf_result[0]:.4f}")
print(f"ADF p-value:   {adf_result[1]:.4f}")
print(f"Conclusion:    {'Stationary' if adf_result[1] < 0.05 else 'Non-stationary'}")
print()

kpss_result = kpss(random_walk, regression="c", nlags="auto")
print(f"KPSS statistic: {kpss_result[0]:.4f}")
print(f"KPSS p-value:   {kpss_result[1]:.4f}")
print(f"Conclusion:     {'Non-stationary' if kpss_result[1] < 0.05 else 'Stationary'}")
print()

print("=== Returns (First Differences) ===")
adf_result_ret = adfuller(returns, autolag="AIC")
print(f"ADF statistic: {adf_result_ret[0]:.4f}")
print(f"ADF p-value:   {adf_result_ret[1]:.4f}")
print(f"Conclusion:    {'Stationary' if adf_result_ret[1] < 0.05 else 'Non-stationary'}")
print()

kpss_result_ret = kpss(returns, regression="c", nlags="auto")
print(f"KPSS statistic: {kpss_result_ret[0]:.4f}")
print(f"KPSS p-value:   {kpss_result_ret[1]:.4f}")
print(f"Conclusion:     {'Non-stationary' if kpss_result_ret[1] < 0.05 else 'Stationary'}")
```

The random walk will fail the ADF test (high p-value, can't reject non-stationarity) and fail the KPSS test (low p-value, rejects stationarity). The returns will pass both tests comfortably. This is exactly why quant models operate on returns rather than prices.

### Making a Series Stationary

If your series is non-stationary, you have two main options:

**Differencing** transforms $X_t$ into $\Delta X_t = X_t - X_{t-1}$. First differencing removes a stochastic trend (unit root). For log prices, first differencing gives you log returns. If one round of differencing isn't enough (rare in finance), you can difference again, but be careful - over-differencing introduces artificial negative [autocorrelation](autocorrelation-explained.md).

**Detrending** removes a deterministic trend by regressing the series on time and subtracting the fitted values. This works when the trend is a smooth, predictable function of time (linear, polynomial, or exponential). Detrending is appropriate for macroeconomic series with clear deterministic trends but less common for financial prices, where trends are stochastic.

---

## Autocorrelation and Partial Autocorrelation

Autocorrelation - the correlation of a time series with lagged copies of itself - is the bread and butter of time series analysis. The [autocorrelation function (ACF)](autocorrelation-explained.md) at lag *k* measures the linear dependence between $X_t$ and $X_{t-k}$. The partial autocorrelation function (PACF) measures the direct dependence at lag *k* after removing the influence of all intermediate lags.

Together, the ACF and PACF plots are the primary diagnostic tools for identifying time series models:

- **ACF decays slowly, PACF cuts off after lag *p*** → AR(*p*) process. The series depends directly on its last *p* values.
- **ACF cuts off after lag *q*, PACF decays slowly** → MA(*q*) process. The series depends on the last *q* random shocks.
- **Both decay gradually** → ARMA(*p*, *q*) process. You'll need information criteria (AIC, BIC) to select the orders.

For financial returns, you'll typically see very little significant autocorrelation in either plot - consistent with markets being approximately efficient. But squared returns show strong, slowly decaying autocorrelation in the ACF, reflecting [volatility clustering](heteroscedasticity-explained.md). This is the empirical fact that motivates GARCH models.

Our [detailed guide to autocorrelation](autocorrelation-explained.md) covers ACF and PACF interpretation, formal testing (Durbin-Watson, Ljung-Box, Breusch-Godfrey), and Python implementations in depth.

---

## Time Series Decomposition

Decomposition separates a time series into its constituent parts - trend, seasonality, and residual - so you can analyse and model each one individually. It's both a diagnostic tool (understanding your data) and a preprocessing step (removing known structure before fitting a model to the residuals).

### Additive vs Multiplicative Decomposition

In additive decomposition, the observed value is the sum of the components:

$$
Y_t = T_t + S_t + R_t
$$

In multiplicative decomposition, the observed value is the product:

$$
Y_t = T_t \times S_t \times R_t
$$

Use additive when the seasonal variation is constant in absolute terms regardless of the series level. Use multiplicative when the seasonal variation scales with the level - common in economic data where a 10% seasonal swing means a bigger absolute change when GDP is £2 trillion than when it's £1 trillion.

### Decomposition in Python

The `seasonal_decompose` function in statsmodels handles both types. For more sophisticated decomposition that handles irregular spacing and changing seasonality, STL (Seasonal and Trend decomposition using Loess) is the better choice.

``` python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.tsa.seasonal import seasonal_decompose, STL

np.random.seed(42)
n = 504  # 2 years of daily data (252 trading days per year)

# Simulate a financial series with trend, seasonality, and noise
t = np.arange(n)
trend = 100 + 0.05 * t
seasonality = 3 * np.sin(2 * np.pi * t / 63)  # Quarterly cycle (~63 trading days)
noise = np.random.normal(0, 1.5, n)
series = trend + seasonality + noise

dates = pd.bdate_range(start="2024-01-02", periods=n)
ts = pd.Series(series, index=dates, name="Price")

# Classical additive decomposition
decomposition = seasonal_decompose(ts, model="additive", period=63)

fig, axes = plt.subplots(4, 1, figsize=(12, 8), sharex=True)
decomposition.observed.plot(ax=axes[0])
axes[0].set_ylabel("Observed")
decomposition.trend.plot(ax=axes[1])
axes[1].set_ylabel("Trend")
decomposition.seasonal.plot(ax=axes[2])
axes[2].set_ylabel("Seasonal")
decomposition.resid.plot(ax=axes[3])
axes[3].set_ylabel("Residual")
plt.tight_layout()
plt.savefig("decomposition.png", dpi=150)
plt.show()

# STL decomposition (more flexible)
stl = STL(ts, period=63, seasonal=13).fit()
print(f"Trend strength:    {1 - stl.resid.var() / (stl.trend + stl.resid).var():.3f}")
print(f"Seasonal strength: {1 - stl.resid.var() / (stl.seasonal + stl.resid).var():.3f}")
```

The trend strength and seasonal strength metrics (both between 0 and 1) tell you how much of the variation is captured by each component. A trend strength close to 1 means the series is heavily trended; a seasonal strength close to 1 means seasonality dominates. For liquid equity returns, both will be weak because most of the variation is in the residual - which is exactly what you'd expect.

---

## ARIMA Models

ARIMA (AutoRegressive Integrated Moving Average) is the standard parametric framework for modelling and forecasting stationary (or stationarity-transformable) time series. An ARIMA(*p*, *d*, *q*) model combines three ingredients:

- **AR(*p*)** - autoregressive terms. The current value depends linearly on the previous *p* values.
- **I(*d*)** - integration (differencing). The series is differenced *d* times to achieve stationarity.
- **MA(*q*)** - moving average terms. The current value depends linearly on the previous *q* forecast errors.

### Model Identification

Choosing *p*, *d*, and *q* follows a systematic process:

1.  **Determine *d*.** Use the ADF and KPSS tests. If the series is non-stationary, difference once and retest. For financial prices, *d* = 1 is almost always sufficient. For returns, *d* = 0.
2.  **Determine *p* and *q*.** Examine the ACF and PACF of the (differenced) series. The PACF cutoff suggests *p*; the ACF cutoff suggests *q*. If both tail off gradually, try several ARMA(*p*, *q*) combinations.
3.  **Use information criteria.** Fit candidate models with different *p* and *q* values and select the one with the lowest AIC or BIC. BIC penalises complexity more heavily and tends to choose simpler models.

### Fitting ARIMA in Python

``` python
import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller
from statsmodels.stats.diagnostic import acorr_ljungbox
import warnings
warnings.filterwarnings("ignore")

np.random.seed(42)
n = 600

# Simulate an ARMA(2,1) process
errors = np.random.normal(0, 1, n)
y = np.zeros(n)
for t in range(2, n):
    y[t] = 0.5 * y[t - 1] - 0.25 * y[t - 2] + errors[t] + 0.3 * errors[t - 1]

series = pd.Series(y)

# Step 1: confirm stationarity (d = 0)
adf_pval = adfuller(series, autolag="AIC")[1]
print(f"ADF p-value: {adf_pval:.6f} -> {'Stationary' if adf_pval < 0.05 else 'Non-stationary'}")
print()

# Step 2: grid search over p, q using AIC and BIC
results = []
for p in range(0, 5):
    for q in range(0, 5):
        try:
            model = ARIMA(series, order=(p, 0, q)).fit()
            results.append({"p": p, "q": q, "AIC": model.aic, "BIC": model.bic})
        except Exception:
            continue

results_df = pd.DataFrame(results).sort_values("BIC")
print("=== Top 5 Models by BIC ===")
print(results_df.head().to_string(index=False))
print()

# Step 3: fit the best model and run diagnostics
best = results_df.iloc[0]
best_model = ARIMA(series, order=(int(best["p"]), 0, int(best["q"]))).fit()
print(f"Selected: ARMA({int(best['p'])},{int(best['q'])})")
print(f"AR coefficients: {[f'{v:.4f}' for k, v in best_model.params.items() if 'ar' in k]}")
print(f"MA coefficients: {[f'{v:.4f}' for k, v in best_model.params.items() if 'ma' in k]}")
print()

# Step 4: check residuals
lb_test = acorr_ljungbox(best_model.resid, lags=[10, 20], return_df=True)
print("=== Ljung-Box Test on Residuals ===")
for lag in lb_test.index:
    pval = lb_test.loc[lag, "lb_pvalue"]
    print(f"Lag {lag}: p-value = {pval:.4f} -> {'Autocorrelated' if pval < 0.05 else 'White noise'}")
```

The grid search should identify ARMA(2,1) or something close as the best-fitting model, recovering the true parameters. The Ljung-Box test on the residuals should show large p-values, confirming that the model has captured all systematic dependence and the residuals behave like white noise.

### SARIMA for Seasonal Data

When your data contains seasonality, SARIMA extends ARIMA by adding seasonal AR, differencing, and MA terms. A SARIMA(*p*, *d*, *q*)(*P*, *D*, *Q*)*s* model includes both non-seasonal parameters (*p*, *d*, *q*) and seasonal parameters (*P*, *D*, *Q*) at seasonal period *s*. For monthly data with annual seasonality, *s* = 12. For daily trading data with weekly patterns, *s* = 5.

SARIMA is particularly useful for macroeconomic forecasting (GDP, inflation, unemployment) where strong calendar seasonality is present. For intraday financial data, seasonal ARIMA can capture time-of-day patterns in volatility and volume.

---

## GARCH for Volatility Modelling

While ARIMA models the conditional mean of a time series, the [GARCH model](garch-model-explained.md) (Generalised Autoregressive Conditional Heteroscedasticity) models the conditional variance. In financial time series, the mean is nearly unpredictable, but the variance is highly predictable - that's volatility clustering.

The GARCH(1,1) specification is:

$$
\sigma_t^2 = \omega + \alpha \epsilon_{t-1}^2 + \beta \sigma_{t-1}^2
$$

where $\sigma_t^2$ is today's conditional variance, $\epsilon_{t-1}^2$ is yesterday's squared innovation, and $\sigma_{t-1}^2$ is yesterday's conditional variance. The parameter $\alpha$ controls how quickly volatility reacts to shocks; $\beta$ controls how persistent the volatility is.

In practice, you'll often combine ARIMA for the mean equation and GARCH for the variance equation. The arch library in Python makes this straightforward:

``` python
import numpy as np
import pandas as pd
from arch import arch_model

np.random.seed(42)
n = 2000

# Simulate returns with GARCH(1,1) volatility
returns = np.zeros(n)
sigma2 = np.zeros(n)
sigma2[0] = 0.0001
omega, alpha, beta = 0.000005, 0.07, 0.91

for t in range(1, n):
    sigma2[t] = omega + alpha * returns[t - 1] ** 2 + beta * sigma2[t - 1]
    returns[t] = np.sqrt(sigma2[t]) * np.random.normal()

returns_pct = pd.Series(returns * 100, name="Returns")

# Fit GARCH(1,1)
garch = arch_model(returns_pct, vol="Garch", p=1, q=1, mean="Constant", dist="normal")
result = garch.fit(disp="off")

print("=== GARCH(1,1) Parameter Estimates ===")
print(f"omega: {result.params['omega']:.6f}")
print(f"alpha: {result.params['alpha[1]']:.4f}  (true: {alpha})")
print(f"beta:  {result.params['beta[1]']:.4f}  (true: {beta})")
print(f"alpha + beta: {result.params['alpha[1]'] + result.params['beta[1]']:.4f}")
print()

# Forecast volatility 5 steps ahead
forecasts = result.forecast(horizon=5)
print("=== 5-Step Ahead Volatility Forecast ===")
print(forecasts.variance.iloc[-1].to_string())
```

Our [full GARCH guide](garch-model-explained.md) covers EGARCH, GJR-GARCH, and other asymmetric extensions, along with applications in option pricing and risk management.

---

## Modern Time Series Methods

Beyond classical ARIMA and GARCH, several modern approaches have become standard in financial time series forecasting in 2026.

### Exponential Smoothing (ETS)

Exponential smoothing assigns exponentially decreasing weights to older observations. Simple exponential smoothing handles level only; Holt's method adds trend; Holt-Winters adds seasonality. The ETS (Error, Trend, Seasonal) framework generalises all of these into a state-space model with automatic parameter estimation.

ETS is fast, requires minimal tuning, and works surprisingly well for many financial applications - particularly for forecasting slowly evolving quantities like realised volatility over medium horizons. It's not designed for return prediction (where the signal is too weak), but it's excellent for operational forecasts like trading volume or revenue.

### Facebook Prophet

Prophet, developed by Meta, is a decomposable time series model that handles trends, multiple seasonalities, and holiday effects. It uses a piecewise linear or logistic growth curve for the trend and Fourier series for seasonality. Prophet is designed for business forecasting rather than financial returns - it works well for series like website traffic, sales data, or even implied volatility surfaces where seasonality patterns are strong and interpretable.

For financial returns at daily or higher frequency, Prophet is typically outperformed by ARIMA-GARCH combinations because financial returns have very different statistical properties (near-zero autocorrelation, heavy tails, volatility clustering) from the business metrics Prophet was built for.

### Machine Learning Approaches

Machine learning methods - gradient-boosted trees (XGBoost, LightGBM), random forests, and neural networks - can capture nonlinear relationships that linear time series models miss. In quantitative finance, they're used for:

- **Feature-based forecasting.** Rather than feeding raw lagged values into a model, you engineer features (rolling means, volatility ratios, momentum scores, cross-asset signals) and let a gradient-boosted model learn which combinations are predictive.
- **LSTM networks.** Long Short-Term Memory networks are recurrent neural networks designed for sequential data. They can, in theory, learn complex temporal patterns. In practice, LSTMs for financial return forecasting face severe overfitting challenges because the signal-to-noise ratio is so low. They tend to work better for volatility forecasting or for higher-frequency data where patterns are stronger.
- **Transformer models.** Attention-based architectures from NLP have been adapted for time series (e.g., Temporal Fusion Transformers, PatchTST). These show promise on benchmark datasets but require large amounts of data and careful regularisation for financial applications.

The honest assessment: ML methods haven't replaced ARIMA and GARCH for most financial time series tasks. Where they add value is in combining many features from diverse data sources - something classical models can't do easily. If your edge comes from processing alternative data (satellite imagery, sentiment, supply chain data), ML is the right tool. If you're modelling a single univariate series, classical methods are hard to beat.

| Method | Best For | Strengths | Weaknesses |
|----|----|----|----|
| ARIMA | Stationary univariate forecasting | Interpretable, well-understood theory | Linear only, no volatility modelling |
| GARCH | Volatility forecasting | Captures clustering, heavy tails | Mean equation is simple |
| ETS | Trended/seasonal business series | Fast, automatic, minimal tuning | Not suited for financial returns |
| Prophet | Business metrics with seasonality | Handles holidays, changepoints | Poor for financial return series |
| XGBoost/LightGBM | Multi-feature prediction | Nonlinear, handles many inputs | Overfitting risk, less interpretable |
| LSTM | Complex sequential patterns | Can learn long-range dependencies | Data hungry, prone to overfitting |

---

## Time Series Analysis in Trading

Time series methods translate directly into trading applications. Here's how quantitative traders use them in practice.

### Feature Engineering for Alpha Signals

Raw time series rarely go directly into a trading model. Instead, traders extract features - transformations of the raw data that capture specific statistical properties:

- **Lagged returns and rolling statistics.** Rolling means, standard deviations, skewness, and kurtosis over various windows (5, 21, 63 days) capture the recent behaviour of a series at different timescales.
- **Autocorrelation features.** The [autocorrelation](autocorrelation-explained.md) at specific lags, or summary statistics of the ACF, can distinguish between trending and mean-reverting regimes.
- **Cross-asset signals.** Time series analysis isn't limited to a single asset. Lead-lag relationships between related instruments - equity indices and futures, credit spreads and equities, commodity prices and commodity stocks - are all time series phenomena.
- **Residuals from time series models.** The residuals from an ARIMA fit represent the "surprise" component of each observation. Large positive surprises might signal momentum; large negative surprises might signal overreaction.

### Forecasting Returns and Volatility

Direct return forecasting using ARIMA is possible but the forecasts are typically weak - financial returns are close to unpredictable. The real value of time series forecasting in trading comes from:

1.  **Volatility forecasting.** GARCH forecasts feed into position sizing (bet less when volatility is high), option pricing (compare your forecast to implied volatility), and risk management (dynamic VaR calculations).
2.  **Spread forecasting.** For [cointegrated](cointegration-explained.md) pairs, forecasting the spread using an error-correction model gives you entry and exit signals for pairs trades.
3.  **Regime detection.** Hidden Markov models and regime-switching models identify whether the market is in a high-volatility or low-volatility regime, a trending or mean-reverting state. Your strategy parameters should change with the regime.

### A Simple Mean-Reversion Signal

Here's a basic example: using time series analysis to build a mean-reversion signal from rolling z-scores.

``` python
import numpy as np
import pandas as pd

np.random.seed(42)
n = 1000

# Simulate a mean-reverting spread (Ornstein-Uhlenbeck process)
spread = np.zeros(n)
theta = 0.05  # speed of mean reversion
mu = 0.0      # long-run mean
sigma = 0.3   # volatility
for t in range(1, n):
    spread[t] = spread[t - 1] + theta * (mu - spread[t - 1]) + sigma * np.random.normal()

spread_series = pd.Series(spread)

# Rolling z-score signal
lookback = 63
rolling_mean = spread_series.rolling(lookback).mean()
rolling_std = spread_series.rolling(lookback).std()
z_score = (spread_series - rolling_mean) / rolling_std

# Generate positions: buy when z < -1.5, sell when z > 1.5, flatten near zero
positions = pd.Series(0.0, index=spread_series.index)
positions[z_score < -1.5] = 1.0   # buy the spread
positions[z_score > 1.5] = -1.0   # sell the spread
positions[(z_score > -0.5) & (z_score < 0.5)] = 0.0  # flatten
positions = positions.ffill().fillna(0.0)

# Compute returns
spread_returns = spread_series.diff()
strategy_returns = positions.shift(1) * spread_returns

# Performance summary
sharpe = strategy_returns.mean() / strategy_returns.std() * np.sqrt(252)
total_return = strategy_returns.sum()
print(f"Annualised Sharpe ratio: {sharpe:.2f}")
print(f"Total P&L (spread units): {total_return:.2f}")
print(f"Number of trades: {(positions.diff().abs() > 0).sum()}")
```

This is a toy example, but it illustrates the workflow: identify a stationary process (the spread), measure how far it's deviated from its mean (the z-score), and trade the reversion. In production, you'd add transaction cost modelling, out-of-sample validation, and proper risk controls.

---

## Common Pitfalls

Time series analysis in finance is full of traps. Here are the ones that catch people most often.

### Non-Stationarity

Fitting ARIMA to non-stationary data produces spurious results. Always test for stationarity before modelling. Always. If your ADF test doesn't reject the unit root null, difference the series or work with returns. Running correlations or regressions on non-stationary variables leads to spurious relationships - two unrelated random walks can appear highly correlated purely by chance.

### Look-Ahead Bias

Look-ahead bias occurs when your model uses information that wouldn't have been available at the time of the prediction. In time series analysis, this creeps in through:

- **Using the full sample to estimate parameters.** If you fit an ARIMA model on all 10 years of data and then "forecast" values within that window, you're cheating. Use expanding or rolling windows for genuine out-of-sample testing.
- **Data transformations that peek into the future.** Centred moving averages, for instance, use future values. Always use backward-looking (trailing) windows for trading signals.
- **Survivorship bias in your universe.** If you only analyse stocks that survived to 2026, you're excluding the ones that delisted, which biases your results.

### Overfitting

With enough parameters, any model can fit historical data perfectly and predict nothing useful going forward. Time series overfitting is particularly dangerous because:

- Financial data has very low signal-to-noise ratios. Complex models are fitting noise.
- The number of independent observations is smaller than you think. Daily returns over 10 years give you about 2,500 data points, but due to autocorrelation in volatility, the effective sample size for some tests is much smaller.
- Out-of-sample performance is the only honest test. AIC and BIC help, but nothing replaces a proper out-of-sample backtest with realistic transaction costs.

### Structural Breaks

Financial time series change their behaviour over time. The statistical properties of equity returns before and after the 2008 financial crisis are different. The correlation structure between assets shifts during stress periods. A model estimated on calm-period data will perform poorly in a crisis, and vice versa.

Structural break tests (Chow test, CUSUM, Bai-Perron) can detect when the data-generating process has changed. In practice, many quant firms deal with structural breaks by using shorter estimation windows (so the model adapts faster) or by explicitly modelling regime switches.

---

## Frequently Asked Questions

### What is time series analysis used for in finance?

Time series analysis is used across virtually every area of quantitative finance. The primary applications are volatility forecasting (GARCH models for option pricing and risk management), return prediction (alpha signal generation for systematic trading), spread modelling ([cointegration](cointegration-explained.md) analysis for pairs trading), risk measurement (Value-at-Risk and Expected Shortfall calculations), and macroeconomic forecasting (interest rate and inflation modelling for fixed-income desks). Any situation where you need to model how a financial variable evolves over time falls under time series analysis.

### What is the difference between ARIMA and GARCH?

ARIMA models the conditional mean of a time series - it predicts the expected value of the next observation based on past values and past errors. GARCH models the conditional variance - it predicts how volatile the next observation will be, not its direction. In finance, ARIMA is used for the mean equation (forecasting the expected return) while GARCH is used for the variance equation (forecasting volatility). They address different parts of the same problem and are often combined. For example, an ARIMA(1,0,1)-GARCH(1,1) model simultaneously forecasts both the expected return and the volatility of that return.

### Is Python good for time series analysis?

Python is the dominant language for time series analysis in 2026, both in academia and industry. The statsmodels library provides ARIMA, SARIMA, VAR, and classical decomposition. The arch library handles GARCH and related volatility models. pandas has built-in support for time-indexed data, resampling, and rolling statistics. scikit-learn and XGBoost enable machine learning approaches. For deep learning, PyTorch and TensorFlow support LSTM and transformer architectures. The ecosystem is mature, well-documented, and the same tools scale from research notebooks to production systems.

### How do you check if a time series is stationary?

Start with visual inspection - plot the series and look for trends or changing variance over time. Then run formal tests. The Augmented Dickey-Fuller (ADF) test checks the null hypothesis that the series has a unit root (non-stationary); a p-value below 0.05 rejects the null and suggests stationarity. The KPSS test checks the opposite null (that the series is stationary); a p-value below 0.05 rejects stationarity. Running both tests gives you a more complete picture. If the series isn't stationary, apply differencing or detrending and retest.

### What are the limitations of ARIMA for financial data?

ARIMA has several limitations in a financial context. First, it's a linear model and can't capture the nonlinear dynamics present in financial markets. Second, it assumes homoscedastic errors (constant variance), which contradicts the volatility clustering observed in virtually all financial return series - this is why you need [GARCH](garch-model-explained.md) for the variance equation. Third, ARIMA forecasts for financial returns tend to converge quickly to the unconditional mean, giving you essentially a flat forecast beyond a few steps. Fourth, ARIMA assumes the data-generating process is stable, but financial markets experience structural breaks and regime changes that violate this assumption.

### How far ahead can you forecast financial time series?

It depends on what you're forecasting. For return direction, reliable forecasts barely extend beyond one step - and even one-step forecasts are weak for liquid assets. For volatility, GARCH models produce useful forecasts out to 10 to 20 trading days because volatility is persistent and mean-reverting. For macroeconomic variables (GDP, inflation), quarterly forecasts 1 to 4 quarters ahead are standard. The general rule in financial time series forecasting: the more efficient the market and the higher the frequency, the shorter the useful forecast horizon. Forecast accuracy degrades rapidly as the horizon extends, and beyond a few steps most models converge to the unconditional mean or variance.
