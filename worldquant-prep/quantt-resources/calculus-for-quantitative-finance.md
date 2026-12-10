# Calculus for Quant Finance: Differentiation

> Source: [https://www.quantt.co.uk/resources/calculus-for-quantitative-finance](https://www.quantt.co.uk/resources/calculus-for-quantitative-finance) · Published 2026-01-22 · Mathematics
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Rates of change, areas under curves, optimisation — calculus is the engine behind derivatives pricing, risk management, and portfolio construction._

## Why Calculus Keeps Showing Up

If you are wondering whether you *really* need calculus for quant finance, the short answer is yes. The slightly longer answer is that calculus is the language in which most of quantitative finance is written.

[Derivatives pricing](option-pricing-models-explained.md)? Calculus. The [Greeks](greeks-and-volatility-in-options.md)? Literally partial derivatives. [Portfolio optimisation](portfolio-theory-and-capm.md)? Finding the minimum of a function. Risk measures? Expected values, which are integrals. Even the name "derivatives" in finance comes from the mathematical concept — the value is *derived from* an underlying asset, and the pricing models use *derivatives* (rates of change).

The good news: you do not need to be able to prove the fundamental theorem of calculus from first principles. You need to understand what differentiation and integration *mean*, how they connect to finance, and how to use them. That is what this post covers.

---

## Differentiation: Measuring Sensitivity

A derivative (the calculus kind) measures how fast something changes:

$$
f'(x) = \lim_{h \to 0} \frac{f(x+h) - f(x)}{h}
$$

In plain terms: wiggle the input slightly, see how much the output moves.

### The Rules You Will Actually Use

| Rule | Formula | Example |
|----|----|----|
| Power rule | $\frac{d}{dx} x^n = nx^{n-1}$ | $\frac{d}{dx} x^3 = 3x^2$ |
| Chain rule | $\frac{d}{dx} f(g(x)) = f'(g(x)) \cdot g'(x)$ | $\frac{d}{dx} e^{2x} = 2e^{2x}$ |
| Product rule | $(fg)' = f'g + fg'$ | Pricing formulas with multiple terms |
| Exponential | $\frac{d}{dx} e^x = e^x$ | The reason [exponentials](exponentials-and-logarithms-in-finance.md) are so useful |

### Derivatives in Finance (the Sensitivity Kind)

When a trader calculates **delta** — how much an option price changes per £1 move in the stock — they are computing a partial derivative:

$$
\Delta = \frac{\partial C}{\partial S}
$$

**Gamma** is the derivative of delta itself — a second derivative:

$$
\Gamma = \frac{\partial^2 C}{\partial S^2}
$$

**Theta** (time decay), **vega** (volatility sensitivity), and **rho** (rate sensitivity) are all partial derivatives of the option price with respect to different inputs. The entire [Greeks framework](greeks-and-volatility-in-options.md) is calculus.

---

## Integration: Adding Things Up

Integration is the reverse of differentiation. If differentiation chops things into tiny pieces and measures the slope, integration assembles tiny pieces into a whole.

$$
\int_a^b f(x) \, dx
$$

This is the area under the curve $f(x)$ from $a$ to $b$.

### Where Integration Appears in Finance

**Expected values:** The expected payoff of an option is an integral over all possible stock prices, weighted by probability:

$$
E[\text{payoff}] = \int_0^{\infty} \max(S_T - K, 0) \cdot p(S_T) \, dS_T
$$

This is essentially what the [Black-Scholes formula](option-pricing-models-explained.md) computes analytically for a lognormal distribution.

**Present value of cash flows:** A bond paying continuous coupons has present value:

$$
PV = \int_0^T c \cdot e^{-rt} \, dt
$$

**Cumulative probability:** The probability that a stock return is less than some value $x$ is:

$$
P(R \leq x) = \int_{-\infty}^{x} \phi(t) \, dt
$$

where $\phi$ is the normal [probability](probability-for-quant-finance.md) density function.

---

## Partial Derivatives and Multivariable Calculus

In reality, financial quantities depend on *multiple* variables. An option price depends on the stock price, strike, time, volatility, and rates — five inputs simultaneously.

A **partial derivative** measures sensitivity to one variable while holding the others fixed:

$$
\frac{\partial C}{\partial \sigma} = \text{vega}
$$

"How much does the option price change if volatility increases, holding everything else constant?"

This is the key insight of the Greeks: each Greek isolates the sensitivity to one risk factor. Together, they give you a complete picture of how the option price responds to market changes.

The **gradient** collects all the partial derivatives into a vector — it points in the direction of steepest increase. This is crucial for [optimisation](optimisation-in-quantitative-finance.md).

---

## The Fundamental Theorem — Connecting It All

The fundamental theorem of calculus says that differentiation and integration are inverses:

$$
\frac{d}{dx} \int_a^x f(t) \, dt = f(x)
$$

In finance, this means: if you know the *rate* at which something accumulates (a continuous coupon, a hazard rate, a time-varying interest rate), you can integrate to find the *total*. And if you know the total, you can differentiate to find the rate. The two operations complement each other perfectly.

---

## Taylor Expansions — Approximating Locally

A Taylor expansion approximates a complicated function using simpler polynomial terms:

$$
f(x + h) \approx f(x) + f'(x) \cdot h + \frac{1}{2} f''(x) \cdot h^2 + \cdots
$$

In options:

- **Delta** is the first-order term: $\Delta C \approx \Delta \cdot \Delta S$
- **Gamma** is the second-order correction: $+ \frac{1}{2} \Gamma \cdot (\Delta S)^2$
- **P&L attribution** uses exactly this expansion to explain daily trading profits

A trader's daily P&L can be decomposed:

\Delta \text{P&L} \approx \Delta \cdot \Delta S + \frac{1}{2} \Gamma (\Delta S)^2 + \nu \Delta\sigma + \Theta \Delta t

That is a Taylor expansion applied to trading. Elegant, practical, and used every single day on every derivatives desk in the world.

---

## Calculus in Python

The beautiful thing about modern quant work is that you rarely need to solve integrals by hand. [NumPy](numpy-for-quantitative-finance.md) and SciPy do the heavy lifting:

``` python
import numpy as np
from scipy import integrate

# Numerical integration: area under a normal curve
result, error = integrate.quad(
    lambda x: np.exp(-0.5 * x**2) / np.sqrt(2 * np.pi),
    -np.inf, 1.96
)
print(f"P(Z < 1.96) = {result:.4f}")  # 0.9750
```

Understanding *what* an integral means lets you set up the problem correctly. The computer handles the computation. That said, for interview preparation and building genuine intuition, there is no substitute for working through the mechanics at least once.

---

## Going Deeper

Calculus is a vast subject, but the subset needed for quant finance is well-defined: differentiation rules, partial derivatives, basic integration, and Taylor expansions. [Linear algebra](linear-algebra-for-quant-finance.md) is the natural next step — matrices and vectors extend these ideas to multiple dimensions.

[Quantt](https://www.quantt.co.uk/) takes you through all of this in structured modules with interactive [Python exercises](python-fundamentals-for-quant-finance.md), quizzes, and clear explanations that connect every concept back to its financial application. No textbook wading required.

The [Khan Academy calculus course](https://www.khanacademy.org/math/calculus-1) is also excellent if you want additional free resources to supplement your learning.
