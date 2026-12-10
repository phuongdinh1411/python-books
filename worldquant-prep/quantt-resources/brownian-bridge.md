# Brownian Bridge: Conditioned Paths and Barrier Pricing

> Source: [https://www.quantt.co.uk/resources/brownian-bridge](https://www.quantt.co.uk/resources/brownian-bridge) · Published 2026-11-08 · Technical
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Learn the Brownian bridge distribution, its exact simulation and the log-price barrier-crossing formula used to correct Monte Carlo monitoring bias._

## What Is a Brownian Bridge?

A **Brownian bridge** is the conditional law of a Brownian path after both endpoints have been fixed. If a Brownian motion with unit variance rate starts at $a$ at time zero and is conditioned to equal $b$ at time $T$, the bridge can be realised using a standard Brownian motion $W$ as

$$
X_t=a+\frac{t}{T}(b-a)+W_t-\frac{t}{T}W_T, \qquad 0\leq t\leq T.
$$

This formula is more precise than writing $W_t\mid W_T=b$, because the event $\{W_T=b\}$ has probability zero. The bridge is a version of the corresponding regular conditional distribution. The Gaussian-conditioning calculation is set out cleanly in these [IISc Brownian-motion notes](https://math.iisc.ac.in/~manju/MartBM/Brownianmotion_book.pdf).

In finance, its sharpest use is between two simulated observations. Under geometric Brownian motion, the **log-price** between those observations is a Brownian bridge. That distinction matters: applying the bridge formula directly to price levels produces the wrong barrier probability.

The bridge also appears in goodness-of-fit tests and in Monte Carlo dimension reduction. It sits naturally after [Brownian motion](brownian-motion-and-random-walks.md) and [geometric Brownian motion](geometric-brownian-motion.md), while [Feynman-Kac](feynman-kac-formula.md) explains why the resulting path expectation and pricing PDE describe the same value.

---

## Distribution and Covariance

The process $X$ is Gaussian, so its mean and covariance determine every finite-dimensional distribution:

$$
\mathbb E[X_t]=a+\frac{t}{T}(b-a),
$$

$$
\operatorname{Cov}(X_s,X_t)=\min(s,t)-\frac{st}{T}.
$$

In particular,

$$
X_t\sim N\!\left(a+\frac{t}{T}(b-a),\frac{t(T-t)}{T}\right).
$$

The variance is zero at both endpoints and largest at $t=T/2$, where it equals $T/4$. For $s\leq t$, the covariance simplifies to $s(T-t)/T$.

Subtracting $(t/T)W_T$ changes only a finite-variation function of time once the realised value of $W_T$ is fixed. The bridge therefore has quadratic variation

$$
[X]_t=t,\qquad 0\leq t<T,
$$

and total quadratic variation $T$ on the full interval. Its pinned endpoint does not make the path smooth.

The same law solves the time-inhomogeneous SDE

$$
dX_t=\frac{b-X_t}{T-t}\,dt+d\widetilde W_t,\qquad X_0=a,\quad t<T.
$$

The singular drift forces $X_t\to b$ almost surely as $t\uparrow T$. This SDE is useful conceptually, but stepping through its singularity with Euler-Maruyama is less attractive than sampling exact conditional normals.

---

## Exact Simulation

There are two exact finite-grid methods. The first simulates a Brownian path and applies the linear adjustment above. The second fills points recursively: conditional on $X_s=x_s$ and $X_u=x_u$, for $s<t<u$,

$$
X_t\mid X_s,X_u\sim N\!\left( x_s+\frac{t-s}{u-s}(x_u-x_s), \frac{(t-s)(u-t)}{u-s} \right).
$$

Recursive midpoint sampling is often called Brownian-bridge construction. It is useful with Sobol points because the first Gaussian coordinates determine coarse path features rather than the earliest tiny increments.

``` python
import numpy as np

def brownian_bridge(a, b, horizon, steps, paths, seed=42):
    """Exact bridge values on an equally spaced grid."""
    rng = np.random.default_rng(seed)
    dt = horizon / steps
    time = np.linspace(0.0, horizon, steps + 1)
    increments = np.sqrt(dt) * rng.standard_normal((paths, steps))
    w = np.column_stack((np.zeros(paths), np.cumsum(increments, axis=1)))
    bridge = a + (b - a) * time / horizon + w - time * w[:, [-1]] / horizon
    return time, bridge
```

At each grid time, the code has the stated mean and variance. It does not approximate the bridge distribution at those times. It does, of course, leave the path between grid points unobserved, which is exactly where the barrier calculation enters.

---

## Spectral Construction

A standard bridge $B$ from zero to zero on $[0,1]$ also has the Karhunen-Loeve expansion

$$
B_t=\sqrt{2}\sum_{n=1}^{\infty} \frac{Z_n}{n\pi}\sin(n\pi t), \qquad Z_n\overset{\text{iid}}{\sim}N(0,1).
$$

The sine functions vanish at both endpoints. Their variances $1/(n^2\pi^2)$ are the eigenvalues of the bridge covariance operator, whose kernel is $K(s,t)=\min(s,t)-st$. This is not merely a Fourier fit: the random series has exactly the finite-dimensional law of the bridge.

As a check, summing the component variances at time $t$ recovers

$$
2\sum_{n=1}^{\infty}\frac{\sin^2(n\pi t)}{n^2\pi^2} =t(1-t).
$$

That is the standard bridge variance on $[0,1]$. The equality also shows why independent coefficients and the precise $1/(n\pi)$ scaling are required.

Truncation after $N$ terms gives a smooth approximation,

$$
B_t^{(N)}=\sqrt{2}\sum_{n=1}^{N} \frac{Z_n}{n\pi}\sin(n\pi t).
$$

It captures large-scale path shape efficiently, but it removes the arbitrarily high frequencies responsible for non-zero quadratic variation. A truncated spectral path should therefore not be used as though it were an exact continuously monitored bridge. For pricing a barrier, the omitted high-frequency terms are precisely the ones that can create a crossing between plotted points.

The bridge's pull towards its endpoint can look like mean reversion, but it is not an Ornstein-Uhlenbeck process. The bridge drift $(b-X_t)/(T-t)$ depends explicitly on the remaining time and becomes singular at $T$; OU mean reversion has a finite, usually time-homogeneous speed and no pinned terminal value.

---

## Barrier Crossing in Log-Price

For a bridge with diffusion coefficient $\sigma$, endpoints $x_0,x_1<h$ and interval length $\Delta t$, the reflection principle gives

$$
\mathbb P\!\left(\max_{0\leq s\leq\Delta t}X_s\geq h \,\middle|\,X_0=x_0,X_{\Delta t}=x_1\right) =\exp\!\left[ -\frac{2(h-x_0)(h-x_1)}{\sigma^2\Delta t} \right].
$$

If either endpoint is at or above $h$, the crossing probability is one. The exponent is dimensionless: each log-distance is dimensionless, while $\sigma^2\Delta t$ is log-return variance.

Under Black-Scholes dynamics,

$$
d\log S_t=\left(r-q-\frac12\sigma^2\right)dt+\sigma\,dW_t.
$$

Conditional on two log-prices, the constant drift drops out. For an upper price barrier $H$, put $x_i=\log S_{t_i}$ and $h=\log H$:

$$
p_i=\exp\!\left[ -\frac{2\log(H/S_{t_i})\log(H/S_{t_{i+1}})} {\sigma^2(t_{i+1}-t_i)} \right].
$$

Suppose monthly endpoints are $S_0=100$ and $S_{1/12}=102$, the upper barrier is $105$, and annual volatility is $20\%$. Then

$$
p=\exp\!\left[ -\frac{2\log(1.05)\log(105/102)} {0.20^2/12} \right]\approx 0.4280.
$$

So a path that looks safely below the barrier at both month-ends still has a 42.80% conditional chance of having touched it. The figure follows from the stated inputs alone; it is not a general miss rate.

Beaglehole, Dybvig and Zhou's 1997 paper, [*Going to Extremes*](https://doi.org/10.2469/faj.v53.n1.2057), applies this conditional maximum distribution to exotic-option simulation. It should not be confused with the [Broadie, Glasserman and Kou continuity correction](https://doi.org/10.1111/1467-9965.00035), which approximates discrete monitoring by shifting a continuous barrier.

---

## Monte Carlo Implementation

For a continuously monitored knock-out under constant-volatility GBM:

1.  Simulate exact log-price endpoints on a time grid.
2.  Return zero immediately if an endpoint breaches the barrier.
3.  Compute $p_i$ for each surviving interval.
4.  Either sample a Bernoulli crossing with probability $p_i$, or multiply the payoff by the conditional survival probability $\prod_i(1-p_i)$.

The second method integrates out the bridge-crossing uniforms and is usually less noisy. Under the exact GBM model, this removes monitoring bias for a single constant barrier conditional on the simulated endpoints. It does **not** make a coarse simulation exact for a local-volatility or stochastic-volatility model. There, freezing coefficients within each interval is still an approximation.

``` python
def upper_crossing_probability(s0, s1, barrier, sigma, dt):
    if s0 >= barrier or s1 >= barrier:
        return 1.0
    a = np.log(barrier / s0)
    b = np.log(barrier / s1)
    return float(np.exp(-2.0 * a * b / (sigma * sigma * dt)))

def conditional_survival(prices, barrier, sigma, dt):
    probabilities = [
        upper_crossing_probability(x, y, barrier, sigma, dt)
        for x, y in zip(prices[:-1], prices[1:])
    ]
    return np.prod(1.0 - np.asarray(probabilities))
```

Curved barriers, two-sided barriers, jumps and state-dependent volatility need different calculations. A single-barrier Brownian formula should not be stretched beyond the process it describes.

---

## Statistical and Numerical Uses

Under a continuous null distribution $F$, the empirical process obeys

$$
\sqrt n\bigl(F_n(x)-F(x)\bigr) \Rightarrow B(F(x)),
$$

where $B$ is a standard bridge on $[0,1]$. The Kolmogorov-Smirnov statistic therefore converges to $\sup_{0\leq u\leq1}|B(u)|$. This is a distributional limit, not a claim that a finite-sample empirical CDF literally is a Brownian bridge.

Bridge ordering can also reduce the effective dimension of quasi-Monte Carlo. It does not guarantee lower variance for every payoff. The gain depends on whether the early Sobol coordinates now control the path features to which the payoff is most sensitive.

Using a bridge to fill missing market observations is more doubtful. It supplies a model-based conditional distribution, not reconstructed data, and ordinary Brownian motion ignores volatility clustering, jumps, microstructure noise and intraday seasonality. Simulated bridge points should never be presented as observations.

---

## Frequently Asked Questions

### What is the mean of a Brownian bridge?

For endpoints $a$ and $b$ over $[0,T]$, the mean is the straight line $a+t(b-a)/T$. Its variance is $t(T-t)/T$ for unit diffusion.

### Is a Brownian bridge a martingale?

Not in its own natural filtration. Since $\mathbb E[X_t\mid X_s]=X_s+(t-s)(b-X_s)/(T-s)$, the known endpoint creates a drift towards $b$.

### Why are log-prices used for a GBM barrier?

The logarithm of GBM is arithmetic Brownian motion with constant diffusion $\sigma$. Conditional on its endpoints it is exactly a scaled Brownian bridge; the price level itself is the exponential of that bridge and is not Gaussian.

### Does bridge correction remove all barrier-option bias?

It removes missed-crossing bias under the assumed within-step bridge law. Time discretisation of stochastic volatility, local volatility, rates or other state variables can still bias the price.

### How is the bridge connected to Girsanov's theorem?

They solve different conditional questions. A bridge conditions a path on an endpoint under one measure; [Girsanov's theorem](girsanov-theorem-explained.md) changes the probability measure and hence the drift law. Conditioning a constant-drift Brownian motion on both endpoints makes that constant drift cancel, but no measure change is required.

### Where can I read a rigorous treatment?

The linked IISc notes derive the conditional law. Karatzas and Shreve's *Brownian Motion and Stochastic Calculus* gives the measure-theoretic treatment, while Glasserman's *Monte Carlo Methods in Financial Engineering* develops bridge sampling for simulation.
