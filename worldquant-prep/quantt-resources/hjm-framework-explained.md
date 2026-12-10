# HJM Interest Rate Framework Explained (2026)

> Source: [https://www.quantt.co.uk/resources/hjm-framework-explained](https://www.quantt.co.uk/resources/hjm-framework-explained) · Published 2026-10-30 · Technical
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Learn the HJM interest rate framework, its risk-neutral drift restriction, bond dynamics, measure conventions, calibration and practical limitations._

## Volatility first, drift second

David Heath, Robert Jarrow and Andrew Morton's January 1992 paper, [*Bond Pricing and the Term Structure of Interest Rates*](https://doi.org/10.2307/2951677), began with the observed forward curve rather than one latent short rate. Its central result is easy to state and easy to misuse: under the risk-neutral measure, forward-rate volatility determines forward-rate drift.

Let $P(t,T)$ be the time-$t$ price of a zero-coupon bond and define the instantaneous forward rate by

$$
f(t,T)=-\frac{\partial}{\partial T}\log P(t,T).
$$

Equivalently,

$$
P(t,T)=\exp\left[-\int_t^T f(t,u)\,du\right], \qquad r_t=f(t,t).
$$

HJM is a framework, not one model. A volatility specification, factor structure and initial curve turn it into a model. That makes HJM useful when the shape of curve volatility matters. It also means that "using HJM" says less than naming the actual volatility and state variables.

The framework sits naturally beside the [Hull-White model](hull-white-model-explained.md), which is one finite-dimensional Gaussian case. [Nelson-Siegel](nelson-siegel-yield-curve.md) is different: it parameterises a curve at a date but does not supply HJM's pricing dynamics.

---

## The HJM drift condition

Under the money-market-numeraire measure $\mathbb Q$, suppose

$$
df(t,T)=\alpha(t,T)dt +\boldsymbol\sigma(t,T)\cdot d\mathbf W_t^{\mathbb Q},
$$

where $\mathbf W^{\mathbb Q}$ has independent components. Correlated economic factors can be represented by the components of the loading vector $\boldsymbol\sigma$. Define the bond-volatility loading

$$
\boldsymbol\Sigma(t,T) =\int_t^T\boldsymbol\sigma(t,u)\,du.
$$

Provided the required measurability, integrability and equivalent-measure conditions hold, no arbitrage requires

$$
\boxed{ \alpha(t,T) =\boldsymbol\sigma(t,T)\cdot\boldsymbol\Sigma(t,T) }.
$$

The corresponding bond dynamics are

$$
\frac{dP(t,T)}{P(t,T)} =r_tdt-\boldsymbol\Sigma(t,T)\cdot d\mathbf W_t^{\mathbb Q}.
$$

Discounting by the money-market account removes the $r_tdt$ term. This is the cleanest check on the signs. A plus sign in the forward drift and a minus sign in the bond diffusion are consistent with the definition $f=-\partial_T\log P$.

The condition is measure-specific. Under a physical measure $\mathbb P$, expected forward-rate changes also contain a market-price-of-risk term. With the convention $d\mathbf W^{\mathbb Q}=d\mathbf W^{\mathbb P}+\boldsymbol\lambda_tdt$,

$$
\alpha^{\mathbb P}(t,T) =\alpha^{\mathbb Q}(t,T) +\boldsymbol\sigma(t,T)\cdot\boldsymbol\lambda_t.
$$

Changing the sign convention for $\boldsymbol\lambda$ changes the displayed sign. Stating the Brownian relation avoids an argument conducted entirely in notation. The [risk-neutral pricing guide](risk-neutral-pricing.md) develops the numeraire logic, and [Ito's lemma](itos-lemma-explained.md) supplies the bond calculation.

---

## Gaussian examples and dimensions

In a one-factor Ho-Lee specification, $\sigma(t,T)=\sigma$ is constant. The HJM condition gives

$$
\alpha(t,T)=\sigma^2(T-t),
$$

so

$$
df(t,T)=\sigma^2(T-t)dt+\sigma dW_t^{\mathbb Q}.
$$

If $\sigma=1\%$ of absolute rate per square-root year and $T-t=5$ years, the instantaneous risk-neutral drift is $0.0005$ rate units per year, or five basis points over a one-year interval if the loading stayed fixed. The bond's instantaneous volatility magnitude is $\Sigma=\sigma(T-t)=5\%$ per square-root year. Keeping rate units, time units and basis points separate catches many HJM spreadsheet errors.

For one-factor Hull-White,

$$
\sigma(t,T)=\sigma e^{-a(T-t)}.
$$

Therefore

$$
\alpha(t,T)= \frac{\sigma^2}{a}e^{-a(T-t)} [1-e^{-a(T-t)}].
$$

This exponentially decaying loading admits a one-state Markov representation and produces the fitted-drift Hull-White short-rate SDE. The [CIR model](cox-ingersoll-ross-model.md) does not arise from this deterministic Gaussian volatility because its diffusion depends on the state.

With two independent factors,

$$
\sigma_k(t,T)=\sigma_ke^{-a_k(T-t)}, \qquad k=1,2,
$$

the HJM drift is the sum of the two factor contributions. Correlation can instead be encoded with correlated Brownian motions and the covariance matrix must then appear between the loadings. Writing a simple sum while also declaring correlated Brownian components double-counts or misses correlation.

Not every apparently factorised function of $T-t$ makes the short rate Markov. Finite-dimensional realisations require special finite-rank structure. Exponentials and sums of exponentials are convenient because maturity shifts preserve their span. General state-dependent HJM volatility is an infinite-dimensional problem.

---

## Simulation and calibration

A fixed-maturity Euler grid can be useful for checking a deterministic Gaussian HJM implementation. The code below computes the drift analytically for exponential factor loadings and updates only forwards whose maturity is still in the future.

``` python
import numpy as np

def gaussian_hjm_step(fwd, maturities, t, dt, vols, decays, rng):
    active = maturities > t
    tau = maturities[active] - t
    load = vols[:, None] * np.exp(-decays[:, None] * tau)
    integ = (vols / decays)[:, None] * (
        1.0 - np.exp(-decays[:, None] * tau)
    )
    drift = np.sum(load * integ, axis=0)
    shock = load.T @ rng.standard_normal(len(vols))

    out = fwd.copy()
    out[active] += drift * dt + shock * np.sqrt(dt)
    return out
```

Here each factor Brownian motion is independent and each decay is strictly positive. A zero decay needs the Ho-Lee limit $\sigma_k(T-t)$. A production engine must also interpolate the curve, integrate forwards into discount factors, respect fixing dates and test convergence in both time and maturity. Advancing a rectangular matrix without treating the moving boundary $T=t$ is not enough.

Musiela parameterisation uses time to maturity $x=T-t$ and writes $g_t(x)=f(t,t+x)$. The curve then satisfies an SPDE with a shift term $\partial_xg_t(x)$ in addition to the HJM drift and diffusion. That shift is not optional: it records every instrument becoming one time step shorter.

Calibration starts with the initial discount curve, then selects volatility loadings and factor correlations. Gaussian two- or three-factor specifications are usually fitted to selected ATM swaptions or caps with price or vega weights. An exact fit to a full cube is not guaranteed. A small factor set constrains correlations, while a Gaussian model cannot reproduce strike smile without local or stochastic volatility, jumps or another extension.

Historical principal components are useful for choosing factor shapes and starting values. They do not replace risk-neutral calibration. Historical covariance belongs to $\mathbb P$; option prices constrain $\mathbb Q$.

---

## Where HJM is and is not useful

HJM is useful when a desk wants direct control of forward-curve volatility, several curve factors or consistent joint dynamics across many bonds. It gives a precise no-arbitrage restriction and accepts today's whole initial curve as an input. Monte Carlo then handles path-dependent cash flows without pretending one short rate explains every curve movement.

The price is state dimension. General HJM is not Markov in $r_t$ alone. Early exercise still needs regression, a low-dimensional Markov representation or another approximation; it does not become easy simply because the whole curve is simulated. Likewise, existence and integrability conditions still matter. The drift formula by itself is not a licence to choose an explosive volatility.

Short-rate models remain attractive for low-dimensional PDEs and lattices. HJM becomes attractive when their imposed curve dynamics are the larger error. The boundary is commercial as much as mathematical: use the smallest model that captures the risks the payoff can actually see.

---

## References

- Heath, D., Jarrow, R. and Morton, A. (1992), [*Bond Pricing and the Term Structure of Interest Rates: A New Methodology for Contingent Claims Valuation*](https://doi.org/10.2307/2951677), *Econometrica* 60(1), 77-105.
- Brace, A. and Musiela, M. (1994), [*A Multifactor Gauss Markov Implementation of Heath, Jarrow, and Morton*](https://doi.org/10.1111/j.1467-9965.1994.tb00095.x), *Mathematical Finance* 4(3), 259-283.
- Björk, T. and Svensson, L. (2001), [*On the Existence of Finite-Dimensional Realizations for Nonlinear Forward Rate Models*](https://doi.org/10.1111/1467-9965.00113), *Mathematical Finance* 11(2), 205-243.

---

## Frequently Asked Questions

### What does HJM model?

It models the evolution of the entire instantaneous forward-rate curve. A chosen volatility structure and the HJM drift restriction define a particular model within the framework.

### What is the HJM drift condition?

Under the money-market risk-neutral measure, the forward drift is $\boldsymbol\sigma(t,T)\cdot\int_t^T\boldsymbol\sigma(t,u)du$. Under another measure, a measure-change term must be added.

### Is HJM automatically arbitrage-free?

Not from a formula pasted into code. With a valid initial curve, an equivalent martingale measure and sufficient regularity and integrability, the HJM drift restriction enforces the bond-market no-arbitrage condition.

### Is Hull-White a special case?

Yes. One-factor Hull-White corresponds to exponentially decaying deterministic forward volatility. That special shape permits a one-dimensional Markov short-rate representation.

### Why use Musiela parameterisation?

It indexes the curve by time to maturity rather than calendar maturity. This fixes the curve domain, but introduces the maturity-shift derivative in the SPDE.

### Can Gaussian HJM fit a volatility smile?

Not by itself. Deterministic Gaussian HJM generates Gaussian rate distributions. Smile calibration needs an extension such as local volatility, stochastic volatility or non-Gaussian drivers.
