# Mathematical Notation Demystified

> Source: [https://www.quantt.co.uk/resources/mathematical-notation-for-quant-finance](https://www.quantt.co.uk/resources/mathematical-notation-for-quant-finance) · Published 2026-01-15 · Mathematics
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_Sigma notation, function composition, set theory shorthand — the symbolic language you actually need before tackling quant finance maths._

## The Language Before the Maths

Here is a confession that nobody in quantitative finance likes to make: a solid chunk of what makes academic papers and textbooks feel impenetrable is not the *ideas* — it is the *notation*. The concepts behind portfolio variance or option pricing are genuinely elegant. But they are written in a shorthand that assumes you already speak the language fluently.

If you have ever stared at a wall of sigmas, subscripts, and greek letters and thought "I am sure this means something, I just have no idea what," then this post is for you.

Mathematical notation is really just a compression algorithm. Instead of writing "add up the first hundred numbers," we write $\sum_{i=1}^{100} i$. Shorter, precise, and — once you know the convention — genuinely clearer. The trick is getting to that "once you know" part.

---

## Functions: The Building Blocks

A **function** takes an input and returns exactly one output. You have been using functions your entire life — a tax calculator, a recipe, a lookup table. In maths, we formalise it:

$$
f(x) = 2x + 3
$$

Put in 4, get 11. Simple enough. But in finance, functions get more interesting:

- **Payoff functions:** the value of an option at expiry is $\max(S - K, 0)$ for a call — a *piecewise* function that behaves differently above and below the strike price
- **Utility functions:** models of how investors feel about risk, often logarithmic or power functions
- **Pricing functions:** the [Black-Scholes formula](option-pricing-models-explained.md) is really just a (rather complicated) function of five inputs

The concept of **domain** and **range** matters too. A stock price model has domain $S > 0$ because prices cannot be negative. Get the domain wrong and your model will happily output nonsense.

---

## Sigma Notation — Your New Best Friend

You will see $\Sigma$ everywhere in quant finance. It means "add up":

$$
\sum_{i=1}^{n} x_i = x_1 + x_2 + \cdots + x_n
$$

**Portfolio value?** If you hold $w_i$ units of asset $i$ at price $P_i$:

$$
V = \sum_{i=1}^{n} w_i P_i
$$

**Average return?** Divide the sum by $n$:

$$
\bar{r} = \frac{1}{n} \sum_{i=1}^{n} r_i
$$

**Variance?** Measures how spread out returns are:

$$
s^2 = \frac{1}{n-1} \sum_{i=1}^{n} (r_i - \bar{r})^2
$$

Once sigma notation clicks, you will find that formulas that looked horrifying are actually quite readable. The [statistics module](statistics-for-quantitative-trading.md) builds heavily on this.

There is also **product notation** ($\Pi$), which multiplies instead of adds. Cumulative returns use this: $\prod_{i=1}^{n} (1 + r_i)$ gives you the total growth factor of an investment.

---

## Composition and Inverses

**Composition** is chaining functions. If $f(x) = x^2$ and $g(x) = x + 1$, then $f(g(x)) = (x+1)^2$. Order matters — $g(f(x)) = x^2 + 1$, which is different.

In finance, composition is everywhere. Suppose $r(t)$ gives the interest rate at time $t$, and $PV(r)$ gives the present value at rate $r$. Then $PV(r(t))$ chains them: get today's rate, then use it to discount. If you have come across [time value of money](time-value-of-money-explained.md) calculations, you have already been composing functions.

**Inverse functions** undo what the original did. The exponential and natural logarithm are inverses: $e^{\ln(x)} = x$. This is why [logarithms](exponentials-and-logarithms-in-finance.md) appear constantly in finance — they "undo" compound growth so you can work with additive returns instead.

---

## Greek Letters — A Quick Reference

Quant finance borrows heavily from the Greek alphabet. Here is a cheat sheet you will actually use:

| Symbol       | Name   | Typical Use                       |
|--------------|--------|-----------------------------------|
| $\alpha$ | Alpha  | Excess return, significance level |
| $\beta$ | Beta   | Market sensitivity (CAPM)         |
| $\gamma$ | Gamma  | Rate of change of delta (options) |
| $\delta, \Delta$ | Delta  | Change, option sensitivity        |
| $\sigma$ | Sigma  | Volatility, standard deviation    |
| $\mu$ | Mu     | Mean, expected return             |
| $\rho$ | Rho    | Correlation, rate sensitivity     |
| $\theta$ | Theta  | Time decay (options)              |
| $\lambda$ | Lambda | Hazard rate, decay factor         |

You will meet most of these again in the [Greeks](greeks-and-volatility-in-options.md) and [probability](probability-for-quant-finance.md) modules.

---

## Sets and Logical Shorthand

You will occasionally see set notation in formal definitions:

- $\in$ means "is a member of" — $x \in \mathbb{R}$ means $x$ is a real number
- $\forall$ means "for all" — $\forall x > 0$ means "this holds for every positive $x$"
- $\exists$ means "there exists" — used in existence theorems

You do not need to become a set theory expert, but recognising these symbols will stop you from bouncing off academic papers. The [Investopedia glossary](https://www.investopedia.com/terms/) is genuinely handy for looking up financial terms alongside the maths.

---

## If-Then Reasoning and Counterexamples

Most mathematical results in finance take the form: "If \[conditions hold\], then \[conclusion follows\]."

The [Black-Scholes model](option-pricing-models-explained.md) is a perfect example: **if** stock returns are lognormally distributed, volatility is constant, and markets are frictionless, **then** the option price is given by the formula. The conditions rarely hold perfectly in practice — which is why understanding assumptions matters as much as memorising formulas.

A **counterexample** disproves a universal claim. "All stock returns are normally distributed" — find a single stock with skewed returns and you have disproved it. This kind of critical thinking is what separates good quants from formula-memorisers.

---

## Where to Go From Here

This notation is the alphabet. The next step is learning to read sentences — which means [exponentials and logarithms](exponentials-and-logarithms-in-finance.md), then [calculus](calculus-for-quantitative-finance.md), and eventually [probability](probability-for-quant-finance.md).

If you want to go deeper with interactive examples and coding exercises that bring these concepts to life, [Quantt](https://www.quantt.co.uk/) covers all of this — and a lot more — in structured, bite-sized modules designed for people who want to break into quant finance without drowning in textbooks.

The notation might feel like a barrier now, but it is genuinely a superpower once it clicks. And it clicks faster than you think.
