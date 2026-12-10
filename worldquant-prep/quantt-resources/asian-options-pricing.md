# Asian Options Pricing: Geometric Formula and Monte Carlo

> Source: [https://www.quantt.co.uk/resources/asian-options-pricing](https://www.quantt.co.uk/resources/asian-options-pricing) · Published 2026-10-26 · Technical
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Price discrete geometric and arithmetic Asian options, derive schedule-aware moments, and implement a verified Kemna-Vorst control variate in Python._

In March 1990 Angelien Kemna and Ton Vorst published [*A Pricing Method for Options Based on Average Asset Values*](https://doi.org/10.1016/0378-4266(90)90039-5). Their practical trick still anchors Asian-option Monte Carlo: price the geometric average exactly, then use it to control the arithmetic average that the contract actually pays.

An Asian option is defined by its fixing schedule as much as by strike and expiry. Twelve month-end closes and 252 daily closes are different underlyings. Replacing either with “continuous averaging” without quantifying the error is a model change.

The necessary tools are covered in our [Black-Scholes](black-scholes-model-explained.md) and [Monte Carlo](monte-carlo-simulation-finance.md) guides.

## Payoff conventions

At fixing dates $0<t_1<\cdots<t_n\leq T$, define

$$
A_{\mathrm{arith}}=\frac1n\sum_{i=1}^{n}S_{t_i}, \qquad A_{\mathrm{geo}}= \exp\!\left(\frac1n\sum_{i=1}^{n}\log S_{t_i}\right).
$$

A fixed-strike average-price call pays $(A-K)^+$. A floating-strike call pays $(S_T-A)^+$. The formulae below concern a fixed-strike call, with equal fixing weights and payment at $T$. Unequal weights, delayed payment, caps and currency conversion all change the valuation.

Under risk-neutral geometric Brownian motion,

$$
\frac{dS_t}{S_t}=(r-q)dt+\sigma\,dW_t.
$$

The arithmetic average is a sum of correlated lognormal variables and is not lognormal. The geometric average is lognormal because its logarithm is a linear combination of jointly Gaussian variables.

## Exact geometric price

Let $L=\log A_{\mathrm{geo}}$. Its mean and variance are

$$
m_L=\log S_0+ \left(r-q-\frac12\sigma^2\right) \frac1n\sum_{i=1}^{n}t_i,
$$

$$
v_L=\frac{\sigma^2}{n^2} \sum_{i=1}^{n}\sum_{j=1}^{n}\min(t_i,t_j).
$$

Since $A_{\mathrm{geo}}=e^L$,

$$
\mathbb E[A_{\mathrm{geo}}]=e^{m_L+v_L/2}.
$$

The call price is

$$
\boxed{ C_{\mathrm{geo}} =e^{-rT} \left[ e^{m_L+v_L/2}N(d_1)-KN(d_2) \right] },
$$

where

$$
d_1=\frac{m_L-\log K+v_L}{\sqrt{v_L}}, \qquad d_2=d_1-\sqrt{v_L}.
$$

This schedule-level form is safer than memorising an “effective maturity”. For equally spaced $t_i=iT/n$,

$$
\frac1n\sum_i t_i=\frac{T(n+1)}{2n}, \qquad v_L=\sigma^2T\frac{(n+1)(2n+1)}{6n^2}.
$$

If one writes $v_L=\sigma_G^2T$, the matching cost of carry is

$$
b_G= \left(r-q-\frac12\sigma^2\right)\frac{n+1}{2n} +\frac12\sigma_G^2.
$$

Using the continuous-average expression $b_G=(r-q-\sigma^2/6)/2$ with a finite $n$ is inconsistent. It is only the $n\to\infty$ limit.

## Arithmetic moments

Moment matching gives a fast approximation and a useful Monte Carlo check. For the discrete schedule,

$$
M_1=\mathbb E[A_{\mathrm{arith}}] =\frac{S_0}{n}\sum_i e^{(r-q)t_i},
$$

$$
M_2=\mathbb E[A_{\mathrm{arith}}^2] =\frac{S_0^2}{n^2} \sum_i\sum_j e^{(r-q)(t_i+t_j)+\sigma^2\min(t_i,t_j)}.
$$

Fit a lognormal variable with

$$
v_A=\log\!\left(\frac{M_2}{M_1^2}\right), \qquad m_A=\log M_1-\frac12v_A,
$$

then use the same lognormal call formula with $(m_A,v_A)$. Turnbull and Wakeman's [1991 algorithm](https://doi.org/10.2307/2331213) applies this idea to continuous arithmetic averages with accrued-average adjustments.

Moment matching is an approximation, not a bound. Its error depends on strike, fixing pattern, volatility and elapsed averaging. A blanket “within 1%” or “within 2%” claim is not defensible without a stated parameter region and benchmark.

## Kemna-Vorst control variate

On each simulated path, form discounted arithmetic and geometric payoffs $X$ and $Y$. Since $\mathbb E[Y]=C_{\mathrm{geo}}$ is known, use

$$
X_{\mathrm{cv}}=X-\beta(Y-C_{\mathrm{geo}}), \qquad \beta^*=\frac{\operatorname{Cov}(X,Y)} {\operatorname{Var}(Y)}.
$$

The estimator remains unbiased if $\beta$ is fixed independently; estimating it on the same large simulation introduces only a small finite-sample effect. For exact error accounting, estimate $\beta$ on a pilot sample and price on fresh paths.

``` python
import numpy as np
from scipy.stats import norm

def geometric_asian_call(S0, K, T, r, q, vol, times):
    t = np.asarray(times, dtype=float)
    if t.size == 0 or np.any(np.diff(t) <= 0) or t[0] <= 0 or t[-1] > T:
        raise ValueError("Fixing times must increase in (0, T]")
    mean = np.log(S0) + (r - q - 0.5*vol**2)*t.mean()
    var = vol**2 * np.minimum.outer(t, t).mean()
    if var == 0:
        return np.exp(-r*T) * max(np.exp(mean) - K, 0.0)
    root_var = np.sqrt(var)
    d1 = (mean - np.log(K) + var) / root_var
    expected_average = np.exp(mean + 0.5*var)
    return np.exp(-r*T) * (expected_average*norm.cdf(d1)
                            - K*norm.cdf(d1 - root_var))

def arithmetic_asian_mc(S0, K, T, r, q, vol, times,
                        n_paths=1_000_000, seed=42):
    t = np.asarray(times, dtype=float)
    if t.size == 0 or np.any(np.diff(t) <= 0) or t[0] <= 0 or t[-1] > T:
        raise ValueError("Fixing times must increase in (0, T]")
    dt = np.diff(np.r_[0.0, t])
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths, len(t)))
    dx = (r - q - 0.5*vol**2)*dt + vol*np.sqrt(dt)*z
    log_paths = np.log(S0) + np.cumsum(dx, axis=1)
    arithmetic = np.exp(log_paths).mean(axis=1)
    geometric = np.exp(log_paths.mean(axis=1))
    x = np.exp(-r*T) * np.maximum(arithmetic - K, 0.0)
    y = np.exp(-r*T) * np.maximum(geometric - K, 0.0)
    geo_price = geometric_asian_call(S0, K, T, r, q, vol, t)
    var_y = np.var(y, ddof=1)
    beta = np.cov(x, y, ddof=1)[0, 1] / var_y if var_y > 0 else 0.0
    adjusted = x - beta*(y - geo_price)
    return adjusted.mean(), adjusted.std(ddof=1)/np.sqrt(n_paths), beta
```

The vectorised version is convenient for monthly fixings. One million paths with 252 daily fixings needs several gigabytes once paths and work arrays are included; process paths in batches and accumulate means, variances and covariances in production.

For $S_0=K=100$, $T=1$, $r=5\%$, $q=0$, $\sigma=20\%$ and monthly fixings $t_i=i/12$, the exact geometric call is $5.94020$. With one million paths and seed 42:

- plain arithmetic Monte Carlo gives $6.16003$ with standard error $0.00852$;
- the control variate gives $6.15628$ with standard error $0.000238$;
- the estimated $\beta$ is $1.03157$.

Here the standard error falls by a factor of about 36.

## Contract details that move the price

**Past fixings.** Suppose $f$ of $n$ fixings are known, with sum $H$, and $m=n-f$ remain. Then

$$
\left(\frac{H+\sum_{j=1}^{m}S_{t_j}}{n}-K\right)^+ =\frac{m}{n} \left( \frac1m\sum_{j=1}^{m}S_{t_j} -\frac{nK-H}{m} \right)^+.
$$

This adjusted strike can be negative, in which case the payoff has a largely deterministic component. Do not discard that case.

**Fixing weights and calendars.** Holiday rules, missing-price fallbacks and business-day shifts belong in the schedule. Daily observations are not interchangeable with equally spaced year fractions.

**Dividends and forwards.** Equity discrete dividends break constant-yield GBM. Commodity Asians require the relevant forward-curve and convenience-yield dynamics, not an equity spot model copied across.

**Smile dynamics.** The geometric formula is exact only within Black-Scholes. Under local or stochastic volatility, it can still be an effective approximate control, but its expectation is no longer the formula above. Using the wrong control mean creates bias.

**Early exercise and barriers.** Bermudan Asian exercise needs the running average in the regression state; our [Longstaff-Schwartz guide](longstaff-schwartz-american-options.md) explains why. Barrier Asians generally need path simulation or a specialised PDE.

Vecer's [one-dimensional PDE](https://doi.org/10.21314/JCF.2001.064) is an important alternative for arithmetic averages and covers continuous and discrete sampling. The transformed state, fixing convention and numerical boundaries still need care.

## European comparisons

For the stated one-year example, the corresponding $K=100$ European call costs $10.4506$, while the arithmetic Asian is about $6.1563$. Averaging reduces uncertainty here, but fixed-strike, floating-strike, forward-starting and partly fixed contracts do not share one universal percentage discount.

The Greeks are schedule dependent too. Before averaging begins, gamma and vega are often lower than for a matching European. Once fixings accrue, moneyness can become locked in and local sensitivities can change sharply. Finite-difference the complete contract, including past fixings and forward curve, rather than applying a fixed vega ratio.

## Frequently Asked Questions

### What is an Asian option?

It is an option whose payoff depends on an arithmetic or geometric average of specified underlying fixings. The schedule and weighting convention are contractual inputs.

### Which Asian option has an exact Black-Scholes price?

A geometric-average option does, because the logarithm of its average is Gaussian. The formula must use the actual fixing times.

### Why is an arithmetic Asian harder to price?

Its average is a sum of correlated lognormal prices, whose distribution is not lognormal. Monte Carlo, PDE methods or approximations are therefore needed.

### What does the Kemna-Vorst control variate do?

It subtracts simulation error in the highly correlated geometric payoff and adds back that payoff's known exact price, often reducing variance sharply.

### Can continuous averaging replace daily fixings?

Only as an approximation. The discrete schedule has different first and second moments, and the difference is largest with few fixings or a short averaging window.

### Which sources are authoritative?

Use Kemna and Vorst's [1990 paper](https://doi.org/10.1016/0378-4266(90)90039-5), Turnbull and Wakeman's [1991 paper](https://doi.org/10.2307/2331213) and Vecer's [PDE paper](https://doi.org/10.21314/JCF.2001.064). The average is simple. The contract around it rarely is.
