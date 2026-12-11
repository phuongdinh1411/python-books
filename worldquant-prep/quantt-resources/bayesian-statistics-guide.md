# Bayesian Statistics: A Practical Introduction 2026

> Source: [https://www.quantt.co.uk/resources/bayesian-statistics-guide](https://www.quantt.co.uk/resources/bayesian-statistics-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to Bayesian statistics - Bayes' theorem, prior and posterior distributions, conjugate priors, MCMC, and how Bayesian methods are used in quantitative finance._

## What Is Bayesian Statistics?

Bayesian statistics is an approach to statistical reasoning where you update your beliefs about unknown parameters by combining prior knowledge with observed data. Instead of treating parameters as fixed but unknown values, Bayesian methods treat them as random variables with probability distributions that reflect your current state of uncertainty.

The core loop is simple: you start with a prior belief about a parameter, collect data, and then compute a posterior distribution that blends the prior with the evidence. As more data arrives, the posterior shifts - your beliefs get updated. This makes Bayesian statistics particularly well suited to problems in quantitative finance, where you're constantly receiving new information and need to revise estimates of things like volatility, expected returns, or strategy performance.

The framework dates back to the Reverend Thomas Bayes, whose work was published posthumously in 1763, and Pierre-Simon Laplace, who independently developed and formalised many of the same ideas. For most of the 20th century, frequentist methods dominated academic statistics. But the explosion of computing power from the 1990s onward - particularly Markov chain Monte Carlo (MCMC) methods - made Bayesian inference computationally tractable for complex models. In 2026, Bayesian methods are standard tools in [machine learning](machine-learning-finance-guide.md), signal processing, medical trials, and quantitative finance.

---

## Bayes' Theorem Explained

Bayes' theorem is the mathematical engine behind all Bayesian inference. It tells you how to compute the probability of a hypothesis given observed data.

The formula is:

**P(θ \| D) = P(D \| θ) × P(θ) / P(D)**

Where:

- **P(θ \| D)** is the posterior - the probability of the parameter θ after seeing data D
- **P(D \| θ)** is the likelihood - the probability of observing the data given a particular value of θ
- **P(θ)** is the prior - your belief about θ before seeing the data
- **P(D)** is the evidence (or marginal likelihood) - the total probability of the data across all possible values of θ

The denominator P(D) acts as a normalising constant. It ensures the posterior integrates to 1, making it a proper probability distribution. In practice, you often work with the unnormalised form: **posterior ∝ likelihood × prior**.

### A Worked Example

Suppose you manage a trading strategy and want to estimate its true win rate - the probability that any given trade is profitable. You've read research on similar strategies and believe the win rate is around 55%, but you're not very certain. You model your prior as a Beta(11, 9) distribution, which has a mean of 0.55 and captures moderate uncertainty.

You then run the strategy for 100 trades and observe 62 wins and 38 losses. The likelihood of this data under a binomial model with win rate θ is proportional to θ^62 × (1-θ)^38.

Using Bayes' theorem with a Beta prior and binomial likelihood, the posterior is also a Beta distribution (this is a conjugate pair, which we'll cover shortly):

**Posterior: Beta(11 + 62, 9 + 38) = Beta(73, 47)**

The posterior mean is 73/120 = 0.608, and the 95% credible interval is roughly (0.52, 0.69). Your initial belief of 55% has been pulled upward by the data toward the observed rate of 62%, but tempered slightly by the prior. With 100 data points and a moderately informative prior, the data dominates - exactly what you'd expect.

---

## Prior, Likelihood, and Posterior

These three components form the backbone of every Bayesian analysis. Understanding each one clearly is essential before moving to more complex models.

### The Prior Distribution

The prior captures what you believe about a parameter before looking at the data. It can be informative (reflecting strong prior knowledge) or weakly informative (expressing broad uncertainty). The choice of prior is both a strength and a source of criticism for Bayesian methods.

Common types of priors include:

- **Flat (uniform) priors** - assign equal probability to all values. These are technically "uninformative" but can be improper (not integrating to a finite value) for unbounded parameters
- **Weakly informative priors** - gently constrain the parameter to plausible ranges without strongly influencing the posterior. For example, a Normal(0, 10) prior on a regression coefficient says "we think the coefficient is probably somewhere between -20 and 20"
- **Informative priors** - encode specific domain knowledge. If you know from previous studies that a stock's daily volatility is typically between 1% and 3%, you'd encode that
- **Hierarchical priors** - parameters of the prior are themselves given priors, allowing learning across groups

In practice, the prior matters most when data is scarce. With enough data, the likelihood dominates and reasonable priors converge to the same posterior.

### The Likelihood Function

The likelihood is the probability of the observed data given a specific value of the parameter. It's not a probability distribution over the parameter - it's a function of the parameter that scores how well each possible value explains the data you actually saw.

For a set of independent observations x₁, x₂, ..., xₙ from a Normal distribution with unknown mean μ and known variance σ², the likelihood is:

**L(μ) = ∏ Normal(xᵢ \| μ, σ²)**

The likelihood function is the same mathematical object used in frequentist maximum likelihood estimation (MLE). The difference is what you do with it. Frequentists find the single value of μ that maximises L. Bayesians multiply L by the prior and compute the full posterior distribution.

### The Posterior Distribution

The posterior is the result - your updated belief about the parameter after combining the prior with the data. It's a full probability distribution, not a single number. This means you can make rich probabilistic statements: "there's a 90% probability that the strategy's Sharpe ratio is between 0.8 and 1.4" or "the probability that this coefficient is positive is 97%."

As you collect more data, the posterior becomes narrower (more certain) and increasingly dominated by the likelihood rather than the prior. This is sometimes called "washing out the prior" and it's a key property that makes Bayesian methods attractive - even if your prior was somewhat wrong, enough data will correct it.

---

## Bayesian vs Frequentist Statistics

The philosophical and practical differences between Bayesian and frequentist approaches are among the longest-running debates in statistics. Both frameworks can answer similar questions, but they think about probability and inference in fundamentally different ways.

| Aspect | Bayesian | Frequentist |
|----|----|----|
| What is probability? | Degree of belief about a parameter | Long-run frequency of an event |
| Parameters are... | Random variables with distributions | Fixed but unknown constants |
| Prior information | Explicitly incorporated via prior | Not formally included |
| Main output | Posterior distribution | Point estimates and confidence intervals |
| Interval interpretation | "95% probability the parameter is in this interval" | "95% of such intervals would contain the true parameter" |
| Hypothesis testing | Posterior probability, Bayes factors | p-values, significance levels |
| Small samples | Works well (prior helps regularise) | Can be unreliable |
| Computational cost | Higher (MCMC, variational inference) | Usually lower |
| Subjectivity concern | Choice of prior is subjective | Choice of test/model is also subjective |
| Multiple comparisons | Handled naturally via hierarchical models | Requires explicit correction (Bonferroni, etc.) |

For [quantitative finance practitioners](statistics-for-quantitative-trading.md), the practical differences often matter more than the philosophical ones. Bayesian methods shine when:

- You have strong prior information (e.g., from economic theory or previous studies) that you want to formally incorporate
- Your data set is small and you need regularisation to avoid overfitting
- You want full uncertainty quantification - not just a point estimate but a distribution over possible values
- You're building hierarchical models where information is shared across related groups (e.g., estimating parameters for multiple strategies simultaneously)

Frequentist methods are often preferred when computational speed matters, the sample size is large enough that priors are irrelevant, or you need results that are easier to explain to non-technical stakeholders.

In 2026, the boundary has blurred considerably. Many practical statisticians use both approaches, choosing whichever is more appropriate for the problem at hand.

---

## Conjugate Priors

A conjugate prior is a prior distribution that, when combined with a particular likelihood function, produces a posterior distribution from the same family as the prior. This is mathematically convenient because it gives you a closed-form posterior without needing numerical methods.

### Why They Matter

Before MCMC methods became widely available, conjugate priors were one of the few ways to do Bayesian analysis analytically. Even now, they're useful for building intuition, for quick calculations, and as building blocks in more complex models.

### Common Conjugate Pairs

| Likelihood | Conjugate Prior | Posterior | Use Case |
|----|----|----|----|
| Binomial | Beta(α, β) | Beta(α + successes, β + failures) | Estimating probabilities (win rates, conversion rates) |
| Poisson | Gamma(α, β) | Gamma(α + sum of counts, β + n) | Modelling event counts (trades per hour, defaults per year) |
| Normal (known variance) | Normal(μ₀, σ₀²) | Normal(weighted mean, combined precision) | Estimating means (average returns, signal strength) |
| Normal (known mean) | Inverse-Gamma(α, β) | Inverse-Gamma(α + n/2, β + SS/2) | Estimating variance (volatility estimation) |
| Multinomial | Dirichlet(α₁, ..., αₖ) | Dirichlet(α₁ + n₁, ..., αₖ + nₖ) | Category probabilities (regime classification) |

### Beta-Binomial Example

The Beta-Binomial is probably the most intuitive conjugate pair. Suppose you're estimating the probability θ that a mean-reversion signal correctly predicts direction. Your prior is Beta(5, 5) - symmetric around 0.5, reflecting mild uncertainty. You observe 30 correct predictions out of 40 signals. The posterior is Beta(5 + 30, 5 + 10) = Beta(35, 15), with a posterior mean of 0.70.

You can interpret the prior parameters as "pseudo-observations" - starting with 5 imaginary successes and 5 imaginary failures, then adding the real data on top.

### Normal-Normal Example

If your data comes from a Normal distribution with known variance σ² and you place a Normal prior on the mean μ, the posterior for μ is also Normal. The posterior mean is a precision-weighted average of the prior mean and the sample mean, where precision is the inverse of variance. As the sample size grows, the posterior mean approaches the sample mean and the prior becomes irrelevant.

---

## Bayesian Inference in Python

Here's a practical example using Python's PyMC library (version 5, the standard in 2026) to estimate the mean return of a trading strategy from observed data.

``` python
import numpy as np
import pymc as pm
import arviz as az

# Simulated daily returns (in percent) for a strategy
np.random.seed(42)
observed_returns = np.random.normal(loc=0.05, scale=1.2, size=250)

# Build a Bayesian model
with pm.Model() as return_model:
    # Weakly informative priors
    mu = pm.Normal("mu", mu=0, sigma=1)
    sigma = pm.HalfNormal("sigma", sigma=2)

    # Likelihood
    returns = pm.Normal("returns", mu=mu, sigma=sigma, observed=observed_returns)

    # Run MCMC sampling
    trace = pm.sample(2000, tune=1000, cores=2, random_seed=42)

# Summarise the posterior
summary = az.summary(trace, var_names=["mu", "sigma"], hdi_prob=0.95)
print(summary)

# Posterior probability that mean return is positive
mu_samples = trace.posterior["mu"].values.flatten()
prob_positive = (mu_samples > 0).mean()
print(f"P(mu > 0) = {prob_positive:.3f}")
```

This code defines a model with two parameters: the mean daily return (mu) and the standard deviation (sigma). The priors are weakly informative - they allow a wide range of values but gently shrink extreme estimates. The `pm.sample` call runs MCMC (specifically, the No-U-Turn Sampler, a variant of Hamiltonian Monte Carlo) to generate samples from the posterior distribution.

The output gives you the full posterior for both parameters, including credible intervals and diagnostics. You can directly compute quantities like "what's the probability the strategy's mean return is positive?" by counting the fraction of posterior samples above zero. This kind of direct probabilistic statement is something frequentist methods can't provide without additional assumptions.

For simpler problems where you don't need MCMC, SciPy's `scipy.stats` module supports Beta, Gamma, and Normal distributions that let you compute conjugate posteriors analytically:

``` python
from scipy import stats

# Beta-Binomial conjugate update
prior_alpha, prior_beta = 5, 5
wins, losses = 62, 38

posterior_alpha = prior_alpha + wins
posterior_beta = prior_beta + losses

posterior = stats.beta(posterior_alpha, posterior_beta)
print(f"Posterior mean: {posterior.mean():.4f}")
print(f"95% credible interval: ({posterior.ppf(0.025):.4f}, {posterior.ppf(0.975):.4f})")
```

---

## MCMC Methods

Most real-world Bayesian models don't have conjugate priors, and the posterior distribution can't be computed in closed form. This is where Markov chain Monte Carlo (MCMC) methods come in. They let you draw samples from the posterior even when you can't write it down analytically.

### Why MCMC Is Necessary

The denominator in Bayes' theorem - P(D), the marginal likelihood - requires integrating the product of the likelihood and prior over all possible parameter values. For models with more than a handful of parameters, this integral is intractable. MCMC sidesteps the problem entirely by constructing a Markov chain whose stationary distribution is the posterior. Run the chain long enough, and the samples it generates are effectively draws from the posterior.

### Metropolis-Hastings

The Metropolis-Hastings algorithm is the original MCMC workhorse. At each step, it proposes a new parameter value from some proposal distribution, then accepts or rejects it based on the ratio of posterior densities. If the proposed value has higher posterior density, it's always accepted. If it's lower, it's accepted with a probability proportional to the density ratio.

The algorithm is general - it works for any posterior you can evaluate up to a proportionality constant - but it can be slow. In high-dimensional parameter spaces, random walk proposals explore inefficiently, and the chain may take millions of steps to cover the posterior adequately.

### Hamiltonian Monte Carlo (HMC)

HMC treats the parameter space as a physical system. It introduces auxiliary "momentum" variables and simulates Hamiltonian dynamics to propose new states. By following the gradient of the log-posterior, HMC makes proposals that travel far from the current point while maintaining high acceptance rates.

The No-U-Turn Sampler (NUTS), developed by Matthew Hoffman and Andrew Gelman in 2014, adapts HMC automatically by determining how far to simulate the trajectory. NUTS is the default sampler in PyMC, Stan, and most modern probabilistic programming frameworks. It's dramatically more efficient than basic Metropolis-Hastings for the models that quant finance practitioners typically work with.

### Practical Diagnostics

After running MCMC, you need to verify that the chain has converged to the posterior. Key diagnostics include:

- **R-hat (Gelman-Rubin statistic)** - compares variance within and between multiple chains. Values close to 1.0 (below 1.01) indicate convergence
- **Effective sample size (ESS)** - estimates how many independent samples the chain produced. Low ESS relative to the total number of samples indicates high autocorrelation
- **Trace plots** - visual inspection of the parameter values over MCMC iterations. A well-mixed chain looks like random noise around a stable mean. Trends, drifts, or stuck periods indicate problems
- **Divergences** - in HMC/NUTS, divergent transitions indicate the sampler hit regions of high curvature in the posterior. These are red flags that require model reparameterisation

---

## Applications in Quantitative Finance

Bayesian methods appear throughout quantitative finance, from portfolio construction to strategy evaluation. Their ability to incorporate prior knowledge and quantify uncertainty makes them particularly valuable in a field where data is often limited and decisions carry real financial risk.

### Black-Litterman Portfolio Allocation

The Black-Litterman model, developed at Goldman Sachs in 1990, is arguably the most famous application of Bayesian thinking in finance. It solves a well-known problem: classical mean-variance optimisation (Markowitz) produces extreme, unstable portfolio weights because it's highly sensitive to estimated expected returns.

Black-Litterman starts with a "prior" for expected returns derived from market equilibrium - essentially, the returns implied by current market capitalisation weights and the CAPM. The investor then expresses subjective "views" about relative or absolute expected returns, along with confidence levels for each view. Bayes' theorem combines the equilibrium prior with the investor's views to produce a posterior distribution over expected returns. Plugging this posterior into the mean-variance optimiser yields much more sensible, diversified portfolios.

In 2026, Black-Litterman and its extensions remain standard tools at asset management firms and are a core topic in [quantitative finance programmes](probability-for-quant-finance.md).

### Estimating Strategy Parameters

When you backtest a trading strategy, you get point estimates of parameters like the Sharpe ratio, maximum drawdown, or mean return. But how uncertain are these estimates? Bayesian inference lets you compute full posterior distributions for strategy performance metrics, accounting for the limited length of your backtest.

For instance, a strategy with a backtest Sharpe ratio of 1.5 over two years might have a posterior 95% credible interval of (0.4, 2.6). This honest assessment of uncertainty is far more useful for capital allocation than a single number.

### Regime Detection

Financial markets shift between regimes - trending vs mean-reverting, high vs low volatility, risk-on vs risk-off. Bayesian hidden Markov models provide a natural framework for detecting these regimes. The model posits that an unobserved state variable switches between a finite number of regimes, each with its own distribution of returns. The posterior gives you the probability of being in each regime at each point in time, which you can use to adjust portfolio positioning or [risk management](risk-management-in-quantitative-finance.md) parameters.

### Risk Modelling

Bayesian approaches to risk modelling allow you to incorporate expert judgement alongside historical data. For estimating Value at Risk (VaR) or Expected Shortfall, a Bayesian model can use informative priors to stabilise tail risk estimates where data is inherently scarce. Hierarchical Bayesian models can share information across asset classes or time periods, improving estimates for assets with short histories.

### A/B Testing of Strategies

When comparing two trading strategies, Bayesian A/B testing directly answers the question "what's the probability that Strategy A outperforms Strategy B?" rather than the frequentist question "is the difference statistically significant at the 5% level?" You can also compute the expected magnitude of the difference and make decisions under a formal loss function, which maps more naturally to how portfolio managers think about capital allocation.

---

## Bayesian Linear Regression

Bayesian linear regression places prior distributions on the regression coefficients and computes their posterior distributions given the data. The predictions it produces are full distributions rather than point estimates, giving you a natural measure of prediction uncertainty.

### Comparison with OLS

| Aspect | Ordinary Least Squares (OLS) | Bayesian Linear Regression |
|----|----|----|
| Output | Point estimates of coefficients | Posterior distributions over coefficients |
| Uncertainty | Confidence intervals (frequentist) | Credible intervals (direct probability statements) |
| Regularisation | None (unless you add Ridge/Lasso) | Built in via priors |
| Overfitting risk | Higher with many predictors | Lower (priors act as regularisation) |
| Prior knowledge | Cannot formally incorporate | Explicitly included |
| Computational cost | Very fast (closed form) | Higher (MCMC or variational inference) |
| Prediction | Single predicted value + standard error | Full predictive distribution |

### Shrinkage Benefits

One of the most practical advantages of Bayesian regression is automatic shrinkage. By placing priors on coefficients - say, Normal(0, τ²) - you pull extreme coefficient estimates toward zero. This is mathematically equivalent to Ridge regression when the prior is Gaussian, and to Lasso regression when the prior is Laplace (double exponential).

In quantitative finance, where you're often trying to estimate the relationship between many potential predictors (factors) and returns using limited historical data, shrinkage is critical. Without it, OLS will overfit badly to noise. With sensible Bayesian priors, you get coefficient estimates that generalise better to out-of-sample data. This connects directly to the factor-based modelling used in [systematic investing](factor-investing-explained.md).

Horseshoe priors and the related Finnish horseshoe have become popular in high-dimensional settings because they strongly shrink small coefficients toward zero while leaving large, well-supported coefficients relatively unaffected. This gives you sparse, interpretable models even with hundreds of potential predictors.

---

## Practical Tips for Bayesian Analysis

### Choosing Priors

Start with weakly informative priors rather than flat priors. The Stan development team recommends this as a default approach - it stabilises computation and reflects the fact that you almost always know something about the plausible range of parameters. For regression coefficients, Normal(0, 2.5) on standardised predictors is a sensible default. For scale parameters, HalfNormal or HalfCauchy priors work well.

If you have genuine domain knowledge, use it. If you're estimating daily stock volatility, a prior centred around 1-2% with moderate spread is far more appropriate than a flat prior over all positive real numbers.

Always run a prior predictive check: simulate data from your priors alone (before conditioning on observed data) and verify that the simulated data looks plausible. If your priors generate wildly unrealistic data, they're too diffuse or incorrectly specified.

### Checking Convergence

Never trust MCMC output without checking diagnostics. Run at least four chains, check that R-hat is below 1.01 for all parameters, verify that effective sample sizes are in the hundreds or thousands, and inspect trace plots visually. If you're using HMC/NUTS, check for divergent transitions. The ArviZ library in Python provides all of these diagnostics in a single function call.

### Model Comparison

When you have multiple candidate models, Bayesian model comparison helps you choose. Two widely used approaches in 2026 are:

- **LOO-CV (Leave-One-Out Cross-Validation)** - estimated efficiently using Pareto-smoothed importance sampling (PSIS-LOO). This is the default recommendation from the Stan team and is implemented in ArviZ via `az.loo()`
- **WAIC (Widely Applicable Information Criterion)** - an asymptotic approximation to LOO-CV. Slightly less reliable than PSIS-LOO but useful as a quick check

Both metrics estimate the out-of-sample predictive accuracy of a model. Lower values indicate better predictive performance. They naturally penalise model complexity, so they guard against overfitting without needing to specify a separate penalty term.

Avoid using Bayes factors for model comparison in practice - they're sensitive to prior specification in ways that can be misleading, and they don't measure predictive accuracy directly.

---

## Frequently Asked Questions

### What is Bayesian statistics in simple terms?

Bayesian statistics is a way of learning from data by updating your beliefs. You start with a prior belief about something (say, the probability a trading strategy is profitable), observe some data, and then use Bayes' theorem to compute an updated belief called the posterior. The posterior combines what you knew before with what the data tells you. As you get more data, your posterior becomes more precise and less influenced by your starting assumptions.

### How is Bayesian inference different from frequentist inference?

The core difference is in how probability is interpreted. Frequentists treat probability as the long-run frequency of events and parameters as fixed unknown values. Bayesians treat probability as a degree of belief and assign probability distributions to parameters. In practice, this means Bayesian methods produce full posterior distributions and let you say things like "there's a 90% probability the Sharpe ratio is above 0.5." Frequentist methods produce point estimates and confidence intervals, which technically describe the procedure rather than the parameter. Both approaches give similar answers when data is plentiful, but Bayesian methods tend to perform better with small samples and can formally incorporate prior knowledge.

### What is a conjugate prior and why does it matter?

A conjugate prior is a prior distribution that, when paired with a specific likelihood function, yields a posterior from the same distribution family. For example, a Beta prior combined with a Binomial likelihood gives a Beta posterior. This matters because it lets you compute the posterior analytically without any numerical methods - you just update the distribution's parameters. While modern MCMC makes conjugacy less essential than it once was, conjugate priors are still valuable for quick calculations, for building intuition, and as components in larger hierarchical models.

### Can I use Bayesian methods in Python without deep maths knowledge?

Yes. Libraries like PyMC, NumPyro, and Stan (via CmdStanPy) handle the mathematical and computational details. You specify your model - priors, likelihood, and observed data - and the library runs MCMC to produce posterior samples. You then use ArviZ to summarise results, check diagnostics, and compare models. You do need to understand what priors, likelihoods, and posteriors mean conceptually, and you need to check convergence diagnostics. But you don't need to derive MCMC algorithms from scratch or solve integrals by hand. The barrier to practical [Bayesian analysis in data science and finance](statistics-for-quantitative-trading.md) is lower in 2026 than it's ever been.

### How are Bayesian methods used in quantitative finance?

Bayesian methods appear throughout quant finance. The Black-Litterman model uses Bayesian updating to blend market equilibrium returns with investor views for portfolio construction. Bayesian estimation of strategy parameters gives you credible intervals on performance metrics rather than unreliable point estimates. Hidden Markov models with Bayesian inference detect market regimes. Bayesian linear regression with shrinkage priors builds more stable [factor models](factor-investing-explained.md) when the number of potential predictors is large relative to the data. Bayesian optimisation is increasingly used for hyperparameter tuning in machine learning-based trading models.

### What are the main drawbacks of Bayesian statistics?

The biggest practical drawback is computational cost. MCMC sampling for complex models can take minutes to hours, compared to milliseconds for frequentist point estimates. The choice of prior is another concern - while this is a strength when you have genuine domain knowledge, it introduces subjectivity, and results can be sensitive to prior choices when data is limited. Bayesian methods also have a steeper learning curve. Understanding posterior distributions, MCMC diagnostics, and model comparison requires more conceptual overhead than running a t-test or fitting an OLS regression. Finally, communicating Bayesian results to non-technical stakeholders can be harder, since terms like "posterior distribution" and "credible interval" are less familiar than "average" and "margin of error."
