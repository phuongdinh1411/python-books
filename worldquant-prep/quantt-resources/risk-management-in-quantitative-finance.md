# Risk Management in Quantitative Finance: VaR

> Source: [https://www.quantt.co.uk/resources/risk-management-in-quantitative-finance](https://www.quantt.co.uk/resources/risk-management-in-quantitative-finance) · Published 2026-02-10 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A comprehensive guide to quantitative risk management — Value at Risk, expected shortfall, credit risk, stress testing._

## The Job Nobody Notices Until It Goes Wrong

Risk management is the part of finance that most people ignore until a crisis hits. Then it becomes the most important function in the building. The role of quant risk is to measure, monitor, and manage the exposures that could cause serious damage — and to do it *before* the damage happens.

Quant risk teams sit in every major bank, hedge fund, and asset manager. The work is technically demanding ([probability](probability-for-quant-finance.md), [statistics](statistics-for-quantitative-trading.md), [linear algebra](linear-algebra-for-quant-finance.md)), consequential (bad risk models can bankrupt firms), and — in the author's opinion — underappreciated.

---

## Value at Risk (VaR)

**VaR** answers a deceptively simple question: "What is the most we could lose in a given time period, with a given confidence level?"

For example: "Our 1-day 99% VaR is £2 million" means "We are 99% confident that we will not lose more than £2 million tomorrow."

### Three Approaches

**1. Parametric (Variance-Covariance)**

Assumes returns are normally distributed:

$$
\text{VaR}_{\alpha} = \mu_p + z_{\alpha} \sigma_p
$$

where $z_{\alpha}$ is the normal quantile (e.g., -2.33 for 99%).

This requires the [covariance matrix](linear-algebra-for-quant-finance.md) and is fast to compute, but the normality assumption can severely underestimate tail risk.

**2. Historical Simulation**

Take the actual historical returns, rank them, and pick the appropriate percentile. No distributional assumptions, but implicitly assumes history will repeat itself.

**3. Monte Carlo Simulation**

Simulate thousands of possible future scenarios using [random walks](brownian-motion-and-random-walks.md) and statistical models. The most flexible approach but computationally expensive.

### VaR Limitations

VaR has well-known problems:

- It does not tell you *how much* you lose beyond the VaR level
- It is not [subadditive](https://en.wikipedia.org/wiki/Coherent_risk_measure) — two portfolios can individually have VaRs that sum to less than their combined VaR
- The 99% confidence level means the 1% tail is ignored — and that is where the nasty stuff lives

The [2008 financial crisis](https://en.wikipedia.org/wiki/Financial_crisis_of_2007%E2%80%932008) exposed many of these weaknesses. Banks were technically within VaR limits right up until they were not.

---

## Expected Shortfall (CVaR)

**Expected shortfall** (also called Conditional VaR) answers: "Given that we exceeded VaR, what is the average loss?"

$$
ES_\alpha = E[L \mid L > \text{VaR}_\alpha]
$$

ES is a more conservative measure that accounts for the shape of the tail. It is now the preferred risk measure under [Basel III regulations](https://www.bis.org/bcbs/basel3.htm) — the international framework for bank capital requirements.

---

## Credit Risk

**Credit risk** is the risk that a borrower defaults on their obligations. It is particularly important for banks (who lend money), bond investors, and anyone trading credit derivatives.

### Key Concepts

- **Probability of default (PD):** the likelihood of the borrower defaulting in a given period
- **Loss given default (LGD):** how much you lose if default occurs (typically 40-60% for corporate bonds)
- **Exposure at default (EAD):** how much is at risk
- **Expected loss:** $EL = PD \times LGD \times EAD$

### Credit Spreads

The extra yield on a corporate [bond](bonds-and-fixed-income-explained.md) over a government bond reflects credit risk. Wider spreads mean higher perceived risk of default.

### Credit Default Swaps (CDS)

A CDS is insurance against default. The buyer pays a regular premium; if the reference entity defaults, the seller pays out. CDS spreads are a real-time market measure of credit risk.

---

## The No-Arbitrage Framework

Stepping back from specific risk measures, the **no-arbitrage principle** is the conceptual foundation of everything:

> In a well-functioning market, there are no risk-free profits.

This sounds simple, but its consequences are profound. It implies:

- [Forward prices](introduction-to-derivatives.md) must equal the cost of carry
- [Put-call parity](introduction-to-derivatives.md) must hold
- Derivative prices can be computed as discounted expected values under the risk-neutral measure

### Risk-Neutral Pricing

Under the risk-neutral measure $Q$, all assets earn the risk-free rate on average. The fair price of any derivative is:

$$
V = e^{-rT} E^Q[\text{payoff}]
$$

This is not an assumption about investor preferences. It is a mathematical consequence of no-arbitrage, and it is the single most important idea in [derivatives pricing](option-pricing-models-explained.md).

The equivalence between no-arbitrage and the existence of a risk-neutral measure is formalised by the **Fundamental Theorem of Asset Pricing** — one of the deep results in financial mathematics.

---

## Market Microstructure and Execution Risk

At a more granular level, [algorithmic trading](algorithmic-trading-basics.md) introduces its own risk considerations:

- **Slippage:** the difference between the expected and actual execution price
- **Market impact:** large orders moving the price against you
- **Latency risk:** being too slow in a fast market
- **Model risk:** the possibility that your [trading model](statistics-for-quantitative-trading.md) is simply wrong

---

## Stress Testing

VaR and ES measure risk under "normal" conditions. **Stress testing** asks: what happens under extreme scenarios?

- What if the market drops 20% in a week?
- What if interest rates spike 300 basis points?
- What if correlations all go to 1 (as they tend to in crises)?

Regulators require banks to conduct regular stress tests. The scenarios are often based on historical crises or hypothetical extreme events.

---

## Risk Management in Python

``` python
import numpy as np

# Historical VaR
returns = np.random.normal(0.0005, 0.02, 1000)  # Simulated daily returns
var_99 = np.percentile(returns, 1)
es_99 = returns[returns <= var_99].mean()

print(f"99% VaR: {var_99:.4f}")
print(f"99% ES:  {es_99:.4f}")
```

---

## The Full Picture

Risk management pulls together [probability](probability-for-quant-finance.md), [statistics](statistics-for-quantitative-trading.md), [linear algebra](linear-algebra-for-quant-finance.md), and financial intuition. It is one of the most intellectually satisfying — and practically important — areas of quant finance.

[Quantt](https://www.quantt.co.uk/) covers VaR, expected shortfall, credit risk, and risk-neutral pricing as part of the integrated curriculum. The finance, maths, and technology streams all contribute, because real risk management requires all three.

For further reading, the [Bank for International Settlements (BIS)](https://www.bis.org/) publishes the regulatory frameworks, and [Risk.net](https://www.risk.net/) is the industry's go-to publication for quant risk topics.

---

## Frequently Asked Questions

### What is Value at Risk (VaR) in simple terms?

VaR answers the question: "What is the most I could lose, with a given level of confidence, over a specific time period?" For example, a 1-day 95% VaR of £1 million means there is only a 5% chance of losing more than £1 million in a single day. It is the industry-standard risk metric used by banks, regulators, and hedge funds.

### What are the main methods for calculating VaR?

The three main approaches are: **Historical simulation** (use actual past returns), **Parametric/variance-covariance** (assume returns are normally distributed), and **[Monte Carlo simulation](monte-carlo-simulation-finance.md)** (simulate thousands of scenarios). Each has trade-offs between accuracy, computational cost, and assumptions.

### What is the difference between VaR and Expected Shortfall (CVaR)?

VaR tells you the threshold loss at a confidence level but says nothing about how bad losses could be beyond that threshold. Expected Shortfall (also called Conditional VaR or CVaR) measures the average loss in the worst cases — it captures tail risk that VaR misses. Regulators are increasingly favouring Expected Shortfall for this reason.

### Is risk management a good career in quant finance?

Yes. Risk quant roles offer strong compensation, are less cyclical than trading roles, and provide broad exposure across asset classes and firm-wide operations. The regulatory environment (Basel III/IV, FRTB) ensures sustained demand. See our [career guide](how-to-become-a-quant.md) for more on different quant career paths.

### What qualifications do risk quants need?

Most risk quants hold a Master's or PhD in a quantitative field — mathematics, [statistics](statistics-for-quantitative-trading.md), physics, or [financial engineering](financial-engineering-degree-guide.md). Strong [Python](python-for-finance-guide.md) or C++ skills are essential. The FRM (Financial Risk Manager) certification is valued for risk-specific roles.
