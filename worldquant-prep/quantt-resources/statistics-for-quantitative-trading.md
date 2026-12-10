# Statistics for Quantitative Trading

> Source: [https://www.quantt.co.uk/resources/statistics-for-quantitative-trading](https://www.quantt.co.uk/resources/statistics-for-quantitative-trading) · Published 2026-02-04 · Mathematics
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_The statistical methods every quant trader needs — volatility estimation, hypothesis testing, regression, and factor models._

## From Theory to Data

[Probability](probability-for-quant-finance.md) tells you how the world *should* behave given a model. Statistics goes the other direction: given data, what can you infer about the world?

Every quant job involves statistics in some form. Estimating expected returns and volatility. Testing whether a trading signal is genuine or just noise. Building regression models to explain asset returns. Understanding the difference between "statistically significant" and "actually profitable."

---

## Estimation: Pinning Down the Numbers

You rarely know the true mean or volatility of an asset's returns. You *estimate* them from historical data.

### Point Estimates

The **sample mean** estimates expected return:

$$
\hat{\mu} = \frac{1}{n} \sum_{i=1}^{n} r_i
$$

The **sample standard deviation** estimates [volatility](greeks-and-volatility-in-options.md):

$$
\hat{\sigma} = \sqrt{\frac{1}{n-1} \sum_{i=1}^{n} (r_i - \hat{\mu})^2}
$$

(The $n-1$ rather than $n$ is **Bessel's correction** — it removes a small bias.)

### Confidence Intervals

A point estimate without uncertainty is dangerous. A 95% confidence interval says: if we repeated this estimation many times, 95% of the intervals would contain the true value.

For the mean: $\hat{\mu} \pm 1.96 \cdot \frac{\hat{\sigma}}{\sqrt{n}}$

The key insight: the uncertainty shrinks with $\sqrt{n}$, not $n$. You need four times as much data to halve the uncertainty. This has real implications — estimating expected returns precisely requires decades of data, which is why quants are much better at estimating volatility (which converges faster) than expected returns.

---

## Hypothesis Testing

Hypothesis testing asks: is this effect real, or could it be random noise?

### The Framework

1.  **Null hypothesis** $H_0$: the boring explanation (no effect, no alpha, no trend)
2.  **Alternative hypothesis** $H_1$: the interesting claim
3.  **Test statistic:** a number computed from data
4.  **p-value:** the probability of seeing data this extreme if $H_0$ is true
5.  **Decision:** reject $H_0$ if p-value \< significance level (typically 0.05)

### In Practice: Testing a Trading Strategy

You have a strategy that returned 8% annually over 5 years. Is that skill or luck?

The t-statistic is approximately:

$$
t = \frac{\hat{\mu}}{\hat{\sigma} / \sqrt{n}}
$$

If $|t| > 2$ (roughly), you reject the null of zero expected return at the 5% level.

But beware: if you tested 100 strategies and picked the best one, you have a **multiple testing problem**. By chance alone, several will look significant. This is why strategy overfitting is the biggest trap in [algorithmic trading](algorithmic-trading-basics.md).

---

## Linear Regression

Regression models the relationship between variables:

$$
y_i = \beta_0 + \beta_1 x_i + \epsilon_i
$$

The **ordinary least squares (OLS)** solution minimises the sum of squared errors. In matrix form:

$$
\hat{\boldsymbol{\beta}} = (X^T X)^{-1} X^T \mathbf{y}
$$

This is [linear algebra](linear-algebra-for-quant-finance.md) in action.

### The CAPM as a Regression

The [Capital Asset Pricing Model](portfolio-theory-and-capm.md) says:

$$
R_i - R_f = \alpha_i + \beta_i (R_m - R_f) + \epsilon_i
$$

Running this regression gives you:

- **Alpha ($\alpha$):** excess return not explained by the market — the holy grail
- **Beta ($\beta$):** sensitivity to the market — how much the asset moves when the market moves

### Factor Models

Extending to multiple factors:

$$
R_i = \alpha + \beta_1 F_1 + \beta_2 F_2 + \cdots + \beta_k F_k + \epsilon
$$

The [Fama-French model](https://www.investopedia.com/terms/f/famaandfrenchthreefactormodel.asp) uses market, size, and value factors. Modern quant equity strategies use dozens or hundreds of factors.

---

## Key Diagnostics

A regression is only as good as its assumptions. The main things to check:

| Check | What It Means | If It Fails |
|----|----|----|
| R-squared | How much variance is explained | Model may be missing factors |
| Residual normality | Errors should be roughly normal | Inference may be unreliable |
| Autocorrelation | Residuals should not be correlated | Standard errors are wrong |
| Heteroscedasticity | Variance should be constant | Use robust standard errors |

In financial data, autocorrelation and [heteroscedasticity](heteroscedasticity-explained.md) (changing volatility) are the norm, not the exception. [Volatility clustering](greeks-and-volatility-in-options.md) — big moves follow big moves — is a well-documented stylistic fact of financial returns.

---

## Maximum Likelihood Estimation

Beyond OLS, **maximum likelihood estimation (MLE)** is the other workhorse. The idea: find the parameter values that make the observed data most probable.

For a normal distribution with unknown mean and variance:

$$
\hat{\mu}, \hat{\sigma}^2 = \arg\max \prod_{i=1}^{n} \frac{1}{\sqrt{2\pi\sigma^2}} \exp\left(-\frac{(r_i - \mu)^2}{2\sigma^2}\right)
$$

MLE is used to fit GARCH models for volatility, estimate distribution parameters, and calibrate pricing models. It is the backbone of statistical modelling in finance.

---

## Statistics in Python

[Pandas](pandas-for-financial-data-analysis.md) and statsmodels make statistical analysis straightforward:

``` python
import statsmodels.api as sm

# CAPM regression
X = sm.add_constant(market_excess_returns)
model = sm.OLS(stock_excess_returns, X).fit()

print(f"Alpha: {model.params[0]:.4f}")
print(f"Beta:  {model.params[1]:.4f}")
print(f"R-squared: {model.rsquared:.4f}")
```

---

## Going Further

Statistics connects [probability theory](probability-for-quant-finance.md) to real-world data analysis. It is the bridge between "here is how the model works" and "here is what the data says."

[Quantt](https://www.quantt.co.uk/) covers estimation, testing, and regression with financial datasets and interactive Python exercises — not abstract toy examples, but the actual calculations quant teams perform daily. The full curriculum builds from [mathematical foundations](mathematical-notation-for-quant-finance.md) through to applied portfolio analysis.

---

## Frequently Asked Questions

### What statistics do quants use most?

The most frequently used techniques are: **regression analysis** (linear, logistic, and ridge/lasso), **hypothesis testing** (t-tests, F-tests for model significance), **time series analysis** (autocorrelation, stationarity testing, GARCH volatility models), and **maximum likelihood estimation**. Factor modelling and PCA are also daily tools at many firms.

### How is statistics used in algorithmic trading?

Statistics underpins every stage of [algorithmic trading](algorithmic-trading-beginners-guide.md): signal research (testing whether a pattern is statistically significant), [strategy backtesting](quant-trading-strategies-guide.md) (evaluating performance metrics like Sharpe ratio), risk management (estimating volatility and correlations), and execution analysis (measuring slippage and market impact).

### What is the difference between statistics and machine learning in finance?

Classical statistics emphasises interpretability, confidence intervals, and hypothesis testing — understanding *why* a relationship exists. [Machine learning](machine-learning-finance-guide.md) prioritises prediction accuracy, often using more complex models. In practice, quant teams use both: statistics for understanding and ML for prediction. Many modern techniques (regularised regression, cross-validation) sit at the boundary.

### Do I need a statistics degree to become a quant?

No, but you need strong statistical skills regardless of your degree. Mathematics, physics, computer science, and engineering graduates all learn the necessary statistics through coursework and self-study. A dedicated statistics degree is one excellent path, but not the only one. See our guide on [how to become a quant](how-to-become-a-quant.md).
