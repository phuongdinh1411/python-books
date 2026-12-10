# Ito's Lemma: Formula, Intuition & Worked Examples

> Source: [https://www.quantt.co.uk/resources/itos-lemma-explained](https://www.quantt.co.uk/resources/itos-lemma-explained) · Published 2026-08-06 · Mathematics
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Ito's lemma explained: the formula in one line, why stochastic calculus needs an extra second-order term, and worked examples for geometric Brownian motion and Black-Scholes._

## Ito's Lemma in One Line

**Ito's lemma is the chain rule for functions of a random process.** If a variable follows $dX_t = \mu\, dt + \sigma\, dW_t$ and $f(t, X_t)$ is smooth, then:

$$
df = \left( \frac{\partial f}{\partial t} + \mu \frac{\partial f}{\partial x} + \tfrac{1}{2} \sigma^2 \frac{\partial^2 f}{\partial x^2} \right) dt + \sigma \frac{\partial f}{\partial x}\, dW_t
$$

The extra $\tfrac{1}{2}\sigma^2 f''$ term is the whole point: because $(dW_t)^2 = dt$, second-order effects do not vanish as they do in ordinary calculus.

**Worked example.** For a stock following geometric Brownian motion, $dS = \mu S\, dt + \sigma S\, dW$, applying Ito's lemma to $f = \ln S$ gives $d(\ln S) = (\mu - \tfrac{1}{2}\sigma^2)\, dt + \sigma\, dW$. That $-\tfrac{1}{2}\sigma^2$ drift correction is why the median stock price grows more slowly than the mean, and it appears directly in the [Black-Scholes formula](black-scholes-formula-explained.md).

---

## Why Ito's Lemma Exists

In deterministic calculus, if $x(t)$ is a smooth function of time and $f$ is a smooth function of $x$, the chain rule gives:

**df/dt = f'(x) \* dx/dt**

Equivalently, $df = f'(x) dx$. Simple.

In stochastic calculus, the analogous statement is false. If $X_t$ is driven by a Brownian motion, then $X_t$ is nowhere differentiable in the classical sense — its paths are continuous but have infinite variation on every interval. Squared increments $(\Delta X_t)^2$ do not go to zero faster than $\Delta t$; they go to zero at exactly the same rate. This means second-order terms that would vanish in ordinary calculus **do not vanish** in the stochastic case.

Itô's lemma is the correction. It is the chain rule for functions of Itô processes and it introduces one extra term — the second derivative multiplied by the quadratic variation of the driving process. That single extra term is why the Black–Scholes PDE exists, why the drift of $\log S_t$ under [geometric Brownian motion](geometric-brownian-motion.md) is $\mu - \sigma^2 / 2$ rather than $\mu$, and why the entire modern derivatives-pricing literature is possible. The result originates in Itô (1951); textbook derivations are given in Øksendal (2003), Shreve (2004), and Steele (2001).

This article develops Itô's lemma from first principles, works through the canonical applications, and highlights the practical pitfalls that catch practitioners out.

---

## The Setting: Ito Processes

An **Itô process** is a stochastic process $X_t$ that solves an SDE of the form:

**dX_t = a(X_t, t) dt + b(X_t, t) dW_t**

where $W_t$ is a standard Brownian motion, $a$ is the drift, and $b$ is the diffusion coefficient. This class contains almost every model used in continuous-time finance: Brownian motion ($a = 0, b = 1$), geometric Brownian motion, Ornstein–Uhlenbeck, Vasicek, CIR, and multi-factor generalisations.

The key object needed for Itô's lemma is the **quadratic variation** of $X$:

**(dX_t)^2 = b(X_t, t)^2 dt**

Formally, $(dW_t)^2 = dt$, $(dt)^2 = 0$, and $dt \cdot dW_t = 0$. These identities — the **Itô table** — are what distinguishes stochastic from ordinary calculus.

---

## Itô's Lemma

Let $f(x, t)$ be a function that is twice continuously differentiable in $x$ and once in $t$. If $X_t$ is an Itô process, then $Y_t = f(X_t, t)$ is also an Itô process, and:

**df(X_t, t) = ( df/dt + a \* df/dx + (1/2) \* b^2 \* d^2f/dx^2 ) dt + b \* (df/dx) dW_t**

The three drift terms have distinct meanings:

- $\partial f / \partial t$ — the explicit time dependence of $f$.
- $a \cdot \partial f / \partial x$ — the ordinary chain-rule contribution from the drift of $X$.
- $(1/2) b^2 \cdot \partial^2 f / \partial x^2$ — the **Itô correction**, from the quadratic variation.

The diffusion term is simply the ordinary chain-rule contribution from the Brownian part of $X$.

### Where the Extra Term Comes From

Formally, expand $f(X_{t + \Delta t}, t + \Delta t)$ as a Taylor series in $X$ and $t$:

**Delta f = (df/dt) Delta t + (df/dx) Delta X + (1/2)(d^2f/dx^2) (Delta X)^2 + ...**

In ordinary calculus, $(\Delta X)^2 = O(\Delta t^2)$ and vanishes in the limit. For an Itô process, $(\Delta X)^2 \approx b^2 \Delta t$, which is of the **same order** as $\Delta t$. So the second-derivative term survives:

**df ≈ (df/dt) dt + (df/dx) dX + (1/2)(d^2f/dx^2) b^2 dt**

Substituting $dX = a dt + b dW$ and collecting drift and diffusion terms gives Itô's lemma. A rigorous proof requires martingale arguments and the isometry of the Itô integral, but the Taylor-expansion heuristic captures the essential idea.

---

## Worked Example 1: Log of Geometric Brownian Motion

Consider $dS_t = \mu S_t dt + \sigma S_t dW_t$ and let $f(S) = \log S$. Then:

- $\partial f / \partial t = 0$
- $\partial f / \partial S = 1/S$
- $\partial^2 f / \partial S^2 = -1/S^2$

Applying Itô's lemma with $a = \mu S$ and $b = \sigma S$:

**d(log S_t) = (0 + mu \* S_t \* (1/S_t) + (1/2) \* sigma^2 \* S_t^2 \* (-1/S_t^2)) dt + sigma \* S_t \* (1/S_t) dW_t**

Simplifying:

**d(log S_t) = (mu - sigma^2 / 2) dt + sigma dW_t**

This is the log-return SDE that produces the closed-form solution to GBM. The $-\sigma^2 / 2$ correction — invisible without Itô's lemma — is the volatility drag that makes the median long-run growth of a GBM lower than its expected growth.

---

## Worked Example 2: Squared Brownian Motion

Let $f(x) = x^2$ and $X_t = W_t$. Then:

- $\partial f / \partial t = 0$
- $\partial f / \partial x = 2x$
- $\partial^2 f / \partial x^2 = 2$

With $a = 0$ and $b = 1$:

**d(W_t^2) = (0 + 0 + (1/2) \* 1 \* 2) dt + 1 \* 2 W_t dW_t = dt + 2 W_t dW_t**

Integrating:

**W_t^2 = t + 2 \* integral_0^t W_s dW_s**

Rearranging gives the famous identity:

**integral_0^t W_s dW_s = (W_t^2 - t) / 2**

The $-t/2$ term is precisely what makes the Itô integral of $W_s$ different from the naive Riemann–Stieltjes answer of $W_t^2 / 2$. This is the cleanest demonstration that stochastic integration is not just ordinary integration in disguise.

---

## Worked Example 3: An Option Price as a Function of the Underlying

Let $V(S, t)$ be the price of a European option written on a GBM $S_t$. Applying Itô's lemma:

**dV = ( dV/dt + mu \* S \* dV/dS + (1/2) \* sigma^2 \* S^2 \* d^2V/dS^2 ) dt + sigma \* S \* dV/dS dW_t**

Now build a portfolio $\Pi = V - \Delta S$ with $\Delta = \partial V / \partial S$. The choice of $\Delta$ cancels the $dW$ term:

**d Pi = ( dV/dt + (1/2) \* sigma^2 \* S^2 \* d^2V/dS^2 ) dt**

The portfolio is instantaneously risk-free. No-arbitrage forces it to earn the risk-free rate $r$, which yields the **Black–Scholes PDE** (Black & Scholes, 1973; Hull, 2021, ch. 15):

**dV/dt + (1/2) \* sigma^2 \* S^2 \* d^2V/dS^2 + r \* S \* dV/dS - r \* V = 0**

Every step of this derivation depends on Itô's lemma. Take away the $\sigma^2 S^2 / 2 \cdot \partial^2 V / \partial S^2$ term and there is no Black-Scholes equation, no hedging identity, and no closed-form option price.

---

## Worked Example 4: The Ornstein-Uhlenbeck Solution

For $dX_t = \theta(\mu - X_t) dt + \sigma dW_t$, apply Itô's lemma to $f(x, t) = e^{\theta t}(x - \mu)$:

- $\partial f / \partial t = \theta e^{\theta t}(x - \mu)$
- $\partial f / \partial x = e^{\theta t}$
- $\partial^2 f / \partial x^2 = 0$

Substituting with drift $a = \theta(\mu - X_t)$ and diffusion $b = \sigma$:

**d(e^{theta t} (X_t - mu)) = theta e^{theta t}(X_t - mu) dt + e^{theta t} \* theta \* (mu - X_t) dt + e^{theta t} sigma dW_t**

The first two drift terms cancel, leaving:

**d(e^{theta t}(X_t - mu)) = e^{theta t} sigma dW_t**

Integrating yields the closed-form solution to the [OU process](ornstein-uhlenbeck-process.md). The Itô correction happens to vanish here because $f$ is linear in $x$; the whole trick is choosing an integrating factor to make the SDE linear in $dW$.

---

## Multi-Dimensional Itô's Lemma

For a vector Itô process $X_t \in \mathbb{R}^n$ driven by an $m$-dimensional Brownian motion:

**dX\_{i,t} = a_i(X_t, t) dt + sum\_{j=1..m} b\_{ij}(X_t, t) dW\_{j,t}**

and a scalar function $f: \mathbb{R}^n \times [0, T] \to \mathbb{R}$, Itô's lemma becomes:

**df = ( df/dt + sum_i a_i \* df/dx_i + (1/2) sum\_{i,k} (b b^T)*{ik} \* d^2f / (dx_i dx_k) ) dt + sum*{i,j} b\_{ij} (df/dx_i) dW\_{j,t}**

The key new object is the matrix $b b^T$, the **instantaneous covariance matrix** of the vector process. Cross-derivatives $\partial^2 f / (\partial x_i \partial x_k)$ pick up their own Itô corrections weighted by the off-diagonal covariance. This is what makes multi-asset option pricing (basket options, spread options, correlation products) require the joint dynamics rather than a factor at a time.

---

## Numerical Sanity Check

You can verify Itô's lemma by simulation: apply the SDE to $Y_t = f(X_t, t)$ directly and compare against the transformed SDE that Itô's lemma predicts.

``` python
import numpy as np

def simulate_gbm(mu, sigma, s0, n_paths, n_steps, dt, seed=0):
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((n_paths, n_steps))
    log_incr = (mu - 0.5 * sigma**2) * dt + sigma * np.sqrt(dt) * z
    log_s = np.log(s0) + np.cumsum(log_incr, axis=1)
    return np.exp(log_s), log_s

# GBM with mu = 0.10, sigma = 0.25 over 1 year
mu, sigma, s0 = 0.10, 0.25, 100.0
S, logS = simulate_gbm(mu, sigma, s0, n_paths=200_000, n_steps=252, dt=1 / 252)

log_return = logS[:, -1] - np.log(s0)
gross_return = S[:, -1] / s0 - 1

print("=== Numerical verification of Ito correction ===")
print(f"Mean log-return:              {log_return.mean():.4f}")
print(f"Theory (mu - sigma^2/2)*T:    {mu - 0.5 * sigma**2:.4f}")
print()
print(f"Mean simple return:           {gross_return.mean():.4f}")
print(f"Theory exp(mu*T) - 1:         {np.exp(mu) - 1:.4f}")
```

The mean log-return should match $\mu - \sigma^2 / 2 = 0.06875$; the mean simple return should match $e^\mu - 1 \approx 0.1052$. The gap between them is the Itô correction made concrete.

---

## Common Pitfalls

### Mistaking the Itô Integral for a Riemann Integral

The Itô integral $\int f(W_s) dW_s$ is **not** the same object as an ordinary integral. It is defined as an $L^2$ limit of forward-in-time step functions, which is why it depends on evaluating the integrand at the left endpoint of each interval. Different evaluation points (mid-point → Stratonovich integral) give different values.

### Forgetting the Second-Derivative Term

The single most common error in student work — and in production code — is to apply the ordinary chain rule to a stochastic process. If you find yourself deriving an SDE for $f(X_t)$ and there is no second-derivative term, either $f$ is linear in $X$ or you have forgotten Itô.

### Using Itô on Non-Itô Processes

Itô's lemma applies to Itô processes driven by Brownian motion. Jump-diffusion processes need an extended version with additional jump terms. Pure jump processes (compound Poisson, Lévy) require the Itô–Lévy formula, which is structurally different. Fractional Brownian motion is not a semimartingale and Itô calculus does not apply to it at all.

### Applying Ito's Lemma to Discretely Sampled Data

Itô's lemma is a **continuous-time** statement. If you observe $X_t$ at daily intervals and want to describe $f(X_t)$, you cannot simply apply Itô and treat the result as valid at the daily frequency. You need to derive the exact discrete transition of $f(X_t)$, which typically requires solving the SDE first.

---

## Applications in Quantitative Finance

- **Derivation of Black-Scholes** — as shown above.
- **Change of measure** — Girsanov's theorem uses Itô's lemma on the Radon-Nikodym derivative to derive the drift shift between physical and risk-neutral measures.
- **PDE representations of option prices** — the Feynman–Kac theorem uses Itô's lemma to connect option prices as conditional expectations to solutions of parabolic PDEs.
- **Volatility surface construction** — Dupire's formula, which extracts the local volatility from market option prices, is derived using Itô's lemma applied to option-price functionals.
- **Interest-rate modelling** — every affine term-structure model (Vasicek, CIR, Hull-White) uses Itô's lemma to obtain bond-price PDEs.
- **Risk-neutral pricing of exotic options** — Asian, barrier, and lookback option pricing all use Itô's lemma applied to auxiliary state variables (running average, running maximum) that summarise the path.

---

## References

- Black, F., & Scholes, M. (1973). The pricing of options and corporate liabilities. *Journal of Political Economy*, 81(3), 637–654.
- Hull, J. C. (2021). *Options, Futures, and Other Derivatives* (11th ed.). Pearson.
- Itô, K. (1951). On stochastic differential equations. *Memoirs of the American Mathematical Society*, 4, 1–51.
- Øksendal, B. (2003). *Stochastic Differential Equations: An Introduction with Applications* (6th ed.). Springer.
- Shreve, S. E. (2004). *Stochastic Calculus for Finance II: Continuous-Time Models*. Springer.
- Steele, J. M. (2001). *Stochastic Calculus and Financial Applications*. Springer.

---

## Frequently Asked Questions

### Why does (dW_t)^2 equal dt?

Formally, because the quadratic variation of Brownian motion over $[0, t]$ equals $t$ almost surely. Intuitively, Brownian increments over intervals of length $\Delta t$ have variance $\Delta t$; squaring them removes the sign and yields an accumulation that converges to $t$ rather than to zero. This is fundamentally different from the behaviour of smooth functions, whose squared increments vanish as $(\Delta t)^2$.

### Is there a Stratonovich version of Ito's lemma?

Yes. Stratonovich integration uses the mid-point rule, and Stratonovich calculus obeys the ordinary chain rule. The trade-off is that Stratonovich integrals are not martingales, which makes them less useful for pricing. Finance almost universally uses Itô calculus; physics often uses Stratonovich because it is invariant under smooth changes of variable. The two are related by an explicit conversion involving a drift adjustment.

### How does Ito's lemma extend to jumps?

For a process with continuous and jump parts, the extended Itô formula picks up an additional term of the form $f(X_t) - f(X_{t-}) - f'(X_{t-}) \Delta X_t$ summed over jumps. This handles the fact that jumps produce discrete rather than infinitesimal increments and cannot be captured by derivative terms alone. Merton's jump-diffusion option-pricing model relies on this extension.

### Does Ito's lemma tell me anything about my SDE's solution?

Yes — it is often the fastest route to a solution. For any SDE with a candidate closed-form solution, apply Itô's lemma to the candidate and check that the SDE is satisfied. This is how the GBM solution, the OU solution, and the CIR non-central chi-squared distribution are usually verified. Itô's lemma is also the workhorse in change-of-variable tricks like integrating factors.

### Is Ito's lemma exact or an approximation?

Exact. It is a rigorous theorem for Itô processes and twice-differentiable functions. The Taylor-expansion argument used to motivate it is heuristic, but the underlying result is a genuine equality, not an approximation.
