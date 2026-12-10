# Almgren-Chriss Optimal Execution Explained (2026)

> Source: [https://www.quantt.co.uk/resources/almgren-chriss-optimal-execution](https://www.quantt.co.uk/resources/almgren-chriss-optimal-execution) · Published 2026-11-02 · Technical
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Derive the discrete Almgren-Chriss execution schedule, impact costs and risk term with consistent units, checked limits and a reproducible Python example._

## The execution problem

In December 2000, Robert Almgren and Neil Chriss circulated [*Optimal Execution of Portfolio Transactions*](https://www.smallake.kr/wp-content/uploads/2016/03/optliq.pdf). It appeared in volume 3, issue 2 of the *Journal of Risk* and is often catalogued as 2001; the [journal DOI record](https://doi.org/10.21314/JOR.2001.041) uses 2001. Both citation years occur, so the safest reference includes the volume, issue and DOI.

The paper turns one desk problem into a quadratic optimisation. Selling quickly reduces exposure to market moves but demands more liquidity per minute. Selling slowly reduces temporary impact but leaves more inventory exposed to volatility. Almgren-Chriss chooses the holdings path that minimises expected implementation shortfall plus a penalty for its variance.

It does not derive VWAP, and TWAP, VWAP and percentage-of-volume are not all descendants in a strict mathematical sense. Under linear impact and zero risk aversion, however, the model does produce equal-sized trades in equal time intervals: TWAP. That benchmark makes it a useful foundation for [algorithmic execution](algorithmic-trading-basics.md).

## Cost, risk and units

Start with $X$ shares to sell by time $T$. Split the horizon into $N$ intervals of length $\tau=T/N$. Let $x_k$ be shares remaining after trade $k$, with $x_0=X$ and $x_N=0$, and let

$$
n_k=x_{k-1}-x_k
$$

be shares sold in interval $k$. The unaffected arithmetic price has absolute volatility $\sigma$, measured in price per share per square-root unit of time. With independent standard-normal shocks $\xi_k$, the impacted reference price follows

$$
S_k=S_{k-1}+\sigma\sqrt{\tau}\,\xi_k -\tau g\!\left(\frac{n_k}{\tau}\right).
$$

For a sale, the average execution price is

$$
\widetilde S_k =S_{k-1}-h\!\left(\frac{n_k}{\tau}\right).
$$

The first function is permanent impact: it moves subsequent reference prices. The second is temporary impact: it is the concession on the current fill. The linear specification is

$$
g(v)=\gamma v, \qquad h(v)=\epsilon\,\operatorname{sgn}(v)+\eta v.
$$

With price in dollars per share, shares as the quantity unit and days as time, $\gamma$ has units of dollars per share squared, $\eta$ has units of dollar-days per share squared, and $\epsilon$ is dollars per share. The notation is easy to misuse because $v$ is a trading rate, not volatility.

Define implementation shortfall for the sale as the initial mark less realised proceeds:

$$
C=XS_0-\sum_{k=1}^{N}n_k\widetilde S_k.
$$

Under the linear model,

$$
\boxed{ \mathbb{E}[C] =\frac{1}{2}\gamma X^2 +\epsilon X +\frac{\widetilde\eta}{\tau} \sum_{k=1}^{N}n_k^2 },
$$

$$
\boxed{ \operatorname{Var}(C) =\sigma^2\tau\sum_{k=1}^{N}x_k^2 }, \qquad \widetilde\eta=\eta-\frac{1}{2}\gamma\tau.
$$

The fixed $\epsilon X$ term assumes a monotone sale programme. The permanent term $\gamma X^2/2$ is path-independent. Scheduling is therefore a contest between the temporary quadratic term, which favours even trades, and inventory variance, which favours early trades. A valid calibration needs $\widetilde\eta>0$.

The path independence is not hand-waving. Using $n_k=x_{k-1}-x_k$,

$$
\sum_{k=1}^{N}n_kx_{k-1} =\frac{1}{2}X^2 +\frac{1}{2}\sum_{k=1}^{N}n_k^2.
$$

When permanent impact accumulated before each fill is combined with the temporary term, that second sum creates the $-\gamma\tau/2$ adjustment inside $\widetilde\eta$. The remaining $\gamma X^2/2$ depends only on total quantity. An implementation that instead adds $\gamma n_k^2/(2\tau)$ period by period changes both the dimensions and the optimum.

The variance expression has a similarly practical reading. The shock over interval $k$ is multiplied by the shares left after that interval's trade, $x_k$. A schedule holding 80,000 shares through a volatile interval takes four times the variance contribution of one holding 40,000, because exposure enters squared.

The objective is

$$
U=\mathbb{E}[C]+\lambda\operatorname{Var}(C),
$$

where $\lambda\geq0$ has units of inverse dollars so both terms are monetary. This $\lambda$ is risk aversion; it is unrelated to [Kyle's lambda](kyle-model-and-kyles-lambda.md).

## The optimal schedule

Differentiating $U$ with respect to each interior holding $x_j$ yields

$$
\frac{x_{j-1}-2x_j+x_{j+1}}{\tau^2} =\widetilde\kappa^2x_j, \qquad \widetilde\kappa^2 =\frac{\lambda\sigma^2}{\widetilde\eta}.
$$

The exact discrete decay rate is

$$
\kappa =\frac{1}{\tau} \operatorname{arcosh}\!\left( 1+\frac{\widetilde\kappa^2\tau^2}{2} \right).
$$

With $t_k=k\tau$, the holdings and child orders are

$$
\boxed{ x_k =X\frac{\sinh(\kappa(T-t_k))} {\sinh(\kappa T)} },
$$

$$
n_k =\frac{2X\sinh(\kappa\tau/2)} {\sinh(\kappa T)} \cosh\!\left(\kappa(T-t_{k-1/2})\right).
$$

For small $\tau$, $\kappa\approx\sqrt{\lambda\sigma^2/\eta}$. Its units are inverse time, so $1/\kappa$ is the programme's characteristic timescale.

The limits are useful unit tests. As $\lambda\to0$, $\kappa\to0$ and

$$
x_k\to X\left(1-\frac{k}{N}\right),
$$

which means $n_k=X/N$: TWAP. As $\lambda\to\infty$, $x_k\to0$ for every $k>0$, so the programme sells in the first interval. High risk aversion means earlier execution, not passive execution.

Consider $X=100{,}000$ shares, $T=1$ day, $N=10$, $\sigma=2$ dollars per share per $\sqrt{\text{day}}$, $\gamma=10^{-6}$ dollars per share squared, $\eta=2\times10^{-6}$ dollar-days per share squared, $\epsilon=0$ and $\lambda=10^{-6}$ per dollar. Then

$$
\widetilde\eta=1.95\times10^{-6}, \qquad \kappa=1.431\text{ day}^{-1}.
$$

Rounded optimal holdings are 100,000, 84,926, 71,594, 59,730, 49,092, 39,461, 30,639, 22,446, 14,713, 7,282 and zero shares. The programme sells 15,074 shares first and 7,282 last. Recomputing the objective gives an expected cost of 25,761 dollars and a shortfall standard deviation of 92,919 dollars. TWAP costs 24,500 dollars in expectation but has a 106,771-dollar standard deviation. At this chosen $\lambda$, the model pays about 1,261 dollars of expected cost to remove about 13,852 dollars of one-standard-deviation risk.

This implementation reproduces those numbers and handles $\lambda=0$ explicitly:

``` python
import numpy as np

def ac_schedule(X, T, N, sigma, eta, gamma, risk_aversion):
    tau = T / N
    eta_tilde = eta - 0.5 * gamma * tau
    if eta_tilde <= 0:
        raise ValueError("eta - gamma*tau/2 must be positive")

    if risk_aversion == 0:
        holdings = X * (1 - np.arange(N + 1) / N)
    else:
        kappa_tilde_sq = risk_aversion * sigma**2 / eta_tilde
        kappa = np.arccosh(1 + 0.5 * kappa_tilde_sq * tau**2) / tau
        times = np.arange(N + 1) * tau
        holdings = X * np.sinh(kappa * (T - times)) / np.sinh(kappa * T)

    trades = holdings[:-1] - holdings[1:]
    expected = 0.5 * gamma * X**2 + eta_tilde / tau * np.sum(trades**2)
    variance = sigma**2 * tau * np.sum(holdings[1:]**2)
    return holdings, trades, expected, variance
```

Sweeping $\lambda$ traces the efficient frontier. The low-$\lambda$ end has low expected cost and high variance; the high-$\lambda$ end has higher impact cost and lower variance. Describing those ends the other way round reverses the model.

Choosing $\lambda$ by intuition is rarely stable because its numerical value changes with currency and quantity units. A desk can instead set a shortfall-risk budget, solve for the lowest expected-cost path that meets it and read the corresponding $\lambda$ as a Lagrange multiplier. Another option is to specify the dimensionless urgency $\kappa T$. Values near zero look like TWAP; larger values front-load progressively. Both approaches make the decision easier to explain than saying a trader is "moderately risk-averse".

The frontier is a model output, not evidence that every point is executable. Participation caps, minimum child sizes, auction windows and venue constraints turn the closed form into a constrained quadratic programme. The unconstrained trajectory is still valuable: it is a benchmark for checking whether those operational constraints, rather than a coding error, are driving the final schedule.

Benchmark choice matters too. Implementation shortfall marks the order at the decision or arrival price, so waiting risk remains visible. VWAP compares fills with the market's volume-weighted price during the execution window and can reward a schedule for following volume even when the asset moves sharply against the original decision. Optimising one benchmark and reporting another can make an economically poor schedule look successful.

A buy programme uses the same machinery with signs reversed, provided costs are defined as paid price minus the initial mark. Mixing sale sign conventions into a buy implementation can make impact appear to improve proceeds. Unit tests should check both directions, the zero-risk-aversion TWAP limit, exact completion at $T$ and monotonic holdings.

## Calibration and failure modes

The closed form is the easy part. Calibration is where the model earns or loses credibility.

Estimate $\sigma$ from mid-prices at a frequency that avoids excessive bid-ask bounce. Estimate temporary impact from execution shortfall against an arrival or contemporaneous benchmark, controlling for participation, spread and volatility. Estimate permanent impact from later mid-price changes, but acknowledge that order flow is selected on signals. A naive signed-flow regression mixes impact with alpha and adverse selection.

Calibration must preserve units across the whole pipeline. If volatility is estimated per square-root year but $T$ and $\tau$ are measured in days, divide annual absolute volatility by the square root of the trading-day convention before calculating $\kappa$. If impact is fitted against participation rate rather than shares per day, convert with expected market volume. Silent annual-versus-daily and shares-versus-percent-of-volume mismatches can alter urgency by orders of magnitude while still producing a smooth-looking curve.

Recalibration frequency should match parameter stability. Volatility may update daily or intraday, while impact coefficients need enough parent orders to estimate and can lag sudden liquidity breaks. Stressing $\sigma$, $\eta$ and available volume separately is more informative than applying one blanket cost multiplier, because each input changes the schedule through a different channel.

Back-tests should use information available at the decision time and compare predicted with realised shortfall by urgency bucket. Fitting impact on the same orders used to judge schedule quality gives a reassuring frontier but no evidence that it will survive the next liquidity regime.

Robert Almgren, Chee Thum, Emmanuel Hauptmann and Hong Li's [2005 institutional-order study](https://www.cis.upenn.edu/~mkearns/finread/costestim.pdf) rejected square-root temporary impact in favour of an exponent of $0.600\pm0.038$ over its sample. That is evidence for concavity, not a universal constant. Venue, asset class, participation and horizon all matter.

The model also assumes deterministic completion, instant temporary-impact decay, independent price shocks, constant coefficients and no volume curve. Real schedules face random fills, time-varying depth, signals and leakage to other traders. Linear permanent impact is defensible against price-manipulation problems in this model class, but real impact decays over several timescales.

Finally, mean-variance is a preference choice. Two shortfall distributions with the same mean and variance can have very different tails. A desk worried about completion or loss limits should compare the quadratic solution with scenario and [risk-management](risk-management-in-quantitative-finance.md) constraints.

Almgren-Chriss does not supply a production algorithm by itself. It supplies a benchmark whose assumptions, dimensions and limits are unusually easy to inspect.

## Frequently Asked Questions

### What does Almgren-Chriss optimise?

It minimises expected implementation shortfall plus risk aversion times shortfall variance, subject to liquidating a fixed quantity by a deadline.

### Does permanent impact change the optimal schedule?

Linear permanent impact is path-independent apart from the discrete correction $\widetilde\eta=\eta-\gamma\tau/2$. The main scheduling trade-off is temporary impact against inventory risk.

### Why is the optimal schedule front-loaded?

Every share held after a trade contributes to future price risk. Positive risk aversion pays extra temporary impact to remove some of that inventory earlier.

### Is risk-neutral Almgren-Chriss VWAP?

No. With equal time intervals and constant linear impact, the risk-neutral limit is TWAP. VWAP requires an intraday volume curve or time-varying liquidity inputs.

### What are the units of risk aversion?

If expected cost is in dollars and variance in dollars squared, $\lambda$ is inverse dollars. Changing currency units without rescaling $\lambda$ changes the stated optimisation.

### Which paper should I cite?

Cite Almgren and Chriss, *Optimal Execution of Portfolio Transactions*, *Journal of Risk* 3(2), 5 to 39, [DOI 10.21314/JOR.2001.041](https://doi.org/10.21314/JOR.2001.041). Note that the manuscript is dated December 2000 while many databases cite the journal issue as 2001.
