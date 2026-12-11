# Derivatives Pricing: Methods, Models & Python Code 2026

> Source: [https://www.quantt.co.uk/resources/derivatives-pricing-guide](https://www.quantt.co.uk/resources/derivatives-pricing-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to derivatives pricing - the key methods (closed-form, trees, Monte Carlo, PDE), major models, and Python implementations for pricing options and other derivatives._

## What Is Derivatives Pricing?

Derivatives pricing is the process of determining the fair value of a financial contract whose payoff depends on the price of an underlying asset. It's one of the central problems in quantitative finance, and the methods developed to solve it - from the Black-Scholes formula to Monte Carlo simulation - form the backbone of modern trading and risk management in 2026.

A derivative's value isn't a matter of opinion or supply-and-demand guesswork. It's pinned down by a rigorous economic argument: the no-arbitrage principle. If a derivative is priced incorrectly relative to its underlying, someone can construct a risk-free profit. In liquid markets, that possibility is competed away almost instantly, so derivative prices must satisfy strict mathematical constraints.

This guide covers the four main methods for pricing financial derivatives - closed-form solutions, tree-based methods, Monte Carlo simulation, and PDE/finite difference approaches - with Python implementations for each. Whether you're pricing vanilla European options or complex path-dependent exotics, one of these methods will be the right tool for the job.

---

## Foundations: No-Arbitrage and Risk-Neutral Pricing

Every derivative pricing method rests on two connected ideas: no-arbitrage and risk-neutral valuation. Understanding these foundations matters more than memorising any specific formula.

**The no-arbitrage principle** states that in an efficient market, there is no way to construct a portfolio that costs nothing today and produces a guaranteed positive payoff in the future. If such a strategy existed, every rational participant would pile in, and prices would adjust until the opportunity vanished. This principle constrains how derivatives can be priced relative to their underlyings.

**Risk-neutral pricing** is the practical consequence of no-arbitrage in a complete market. The Fundamental Theorem of Asset Pricing tells us that, under certain conditions, the fair price of any derivative equals the expected value of its discounted payoff under a special probability measure - the risk-neutral measure. Under this measure, all assets earn the risk-free rate on average.

The pricing formula for any derivative V is:

V = exp(-rT) \* E_Q\[Payoff(S_T)\]

where r is the risk-free rate, T is the time to maturity, and E_Q denotes expectation under the risk-neutral measure Q.

This isn't saying the stock actually grows at the risk-free rate. The real-world drift is irrelevant for pricing. This is a powerful and counterintuitive result: you don't need to forecast whether a stock will go up or down to price an option on it. You only need to know the volatility.

**Replication** is the mechanism that ties everything together. If you can construct a portfolio of the underlying asset and a risk-free bond that perfectly replicates the derivative's payoff in every state of the world, the derivative must cost exactly what the replicating portfolio costs. Any other price creates an arbitrage opportunity. The [Black-Scholes formula](black-scholes-formula-explained.md) is derived precisely by constructing this replicating portfolio and applying the no-arbitrage condition.

---

## The Four Main Pricing Methods

Derivatives pricing methods fall into four broad categories. Each has different strengths, and choosing the right one depends on the derivative you're pricing, the model you're working with, and your computational budget.

| Method | Best For | Speed | Flexibility | Accuracy |
|----|----|----|----|----|
| Closed-form solutions | European vanilla options | Very fast | Low - only specific payoffs | Exact (given the model) |
| Binomial/trinomial trees | American options, simple exotics | Moderate | Medium | Good with enough steps |
| Monte Carlo simulation | Path-dependent and multi-asset exotics | Slow | Very high | Good with enough paths |
| PDE / finite differences | American options, barrier options | Fast to moderate | Medium-high | Very good with fine grids |

**Closed-form solutions** give you an explicit formula for the option price. The Black-Scholes formula is the most famous example. When they exist, they're unbeatable - instant computation with no numerical error. But they only work for specific combinations of models and payoffs.

**Tree methods** discretise the stock price evolution into an up-down lattice. They're intuitive, handle American-style early exercise naturally, and are easy to implement. The binomial model (Cox, Ross, and Rubinstein, 1979) is the classic example.

**Monte Carlo simulation** generates thousands or millions of random price paths, computes the payoff along each path, and averages the discounted results. It's the most flexible method - you can price virtually any derivative with it - but it's computationally expensive and doesn't handle early exercise easily without modification.

**PDE methods** reformulate the pricing problem as a partial differential equation and solve it numerically on a grid. They're fast and accurate for low-dimensional problems (one or two underlyings) and handle early exercise constraints and barriers efficiently.

---

## Closed-Form: The Black-Scholes Formula

The [Black-Scholes formula](black-scholes-formula-explained.md) is the prototype for closed-form derivatives pricing. It gives the exact price of a European call or put under the assumption that the underlying follows geometric Brownian motion with constant volatility.

For a European call:

C = S \* N(d1) - K \* exp(-rT) \* N(d2)

where d1 = (ln(S/K) + (r + sigma^2/2) \* T) / (sigma \* sqrt(T)) and d2 = d1 - sigma \* sqrt(T).

When it works, nothing beats it. Computation is instantaneous, the Greeks have analytical expressions, and there's no numerical error. The formula is also the standard language of options markets - traders quote prices in terms of Black-Scholes implied volatility, even when they use more complex models internally.

The limitations are equally clear. Constant volatility is unrealistic - the existence of the volatility smile proves it. The model assumes no jumps, continuous trading, and European exercise only. For anything beyond plain vanilla Europeans, you need other methods. But Black-Scholes remains the starting point from which all derivative pricing methods are measured.

---

## Trees: The Binomial Model

The binomial model prices derivatives by building a discrete lattice of possible future stock prices and working backwards from the payoff at maturity. It's one of the most intuitive derivative pricing methods and handles American-style early exercise naturally.

**How the CRR tree works.** At each time step, the stock price either moves up by a factor u or down by a factor d. In the Cox-Ross-Rubinstein (CRR) parameterisation:

u = exp(sigma \* sqrt(dt)), d = 1/u, p = (exp(r \* dt) - d) / (u - d)

where dt = T/N is the length of each step, and p is the risk-neutral probability of an up move.

Starting from the terminal payoffs, you work backwards through the tree. At each node, the option value is the discounted expected value using risk-neutral probabilities. For American options, you compare this continuation value with the intrinsic value (the payoff from immediate exercise) and take the maximum.

Here's a Python implementation that prices both European and American options:

``` python
import numpy as np

def binomial_tree(S, K, T, r, sigma, N, option_type="call", american=False):
    """
    Price an option using the CRR binomial tree.

    Parameters
    ----------
    S      : Spot price
    K      : Strike price
    T      : Time to expiry (years)
    r      : Risk-free rate
    sigma  : Volatility
    N      : Number of tree steps
    option_type : "call" or "put"
    american    : If True, allow early exercise

    Returns
    -------
    Option price (float)
    """
    dt = T / N
    u = np.exp(sigma * np.sqrt(dt))
    d = 1.0 / u
    p = (np.exp(r * dt) - d) / (u - d)
    disc = np.exp(-r * dt)

    # Terminal stock prices at step N
    stock = S * u ** np.arange(N, -1, -1) * d ** np.arange(0, N + 1, 1)

    if option_type == "call":
        values = np.maximum(stock - K, 0.0)
    else:
        values = np.maximum(K - stock, 0.0)

    # Step backwards through the tree
    for step in range(N - 1, -1, -1):
        stock_at_step = S * u ** np.arange(step, -1, -1) * d ** np.arange(0, step + 1, 1)
        values = disc * (p * values[:-1] + (1 - p) * values[1:])

        if american:
            if option_type == "call":
                intrinsic = np.maximum(stock_at_step - K, 0.0)
            else:
                intrinsic = np.maximum(K - stock_at_step, 0.0)
            values = np.maximum(values, intrinsic)

    return values[0]

# --- Price European and American puts ---
S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.20

euro_put = binomial_tree(S, K, T, r, sigma, N=500, option_type="put", american=False)
amer_put = binomial_tree(S, K, T, r, sigma, N=500, option_type="put", american=True)

print(f"European put: {euro_put:.4f}")
print(f"American put: {amer_put:.4f}")
print(f"Early exercise premium: {amer_put - euro_put:.4f}")
```

With 500 steps, the binomial tree converges closely to the Black-Scholes price for European options. The early exercise premium for the American put is small but positive - typically 0.10 to 0.30 for at-the-money options at moderate volatility.

---

## Monte Carlo Simulation

[Monte Carlo simulation](monte-carlo-simulation-finance.md) is the most versatile derivative pricing method. You simulate random price paths under the risk-neutral measure, compute the payoff along each path, and take the discounted average. It can price virtually any derivative, including path-dependent exotics that have no closed-form solution.

**Generating paths.** Under geometric Brownian motion, the stock price at time t + dt is:

S(t + dt) = S(t) \* exp((r - sigma^2/2) \* dt + sigma \* sqrt(dt) \* Z)

where Z is a standard normal random variable. By chaining these increments, you generate a complete price path from t = 0 to t = T.

**Pricing path-dependent options.** Monte Carlo really earns its keep on derivatives where the payoff depends on the entire path, not just the terminal price. Asian options (whose payoff depends on the average price), lookback options (whose payoff depends on the maximum or minimum), and barrier options (which activate or deactivate when the price hits a threshold) are all natural fits.

Here's a Python implementation that prices an Asian call option (arithmetic average) alongside a European call for comparison:

``` python
import numpy as np

def monte_carlo_price(S, K, T, r, sigma, n_paths=100_000, n_steps=252,
                      option_type="call", payoff_style="european"):
    """
    Monte Carlo pricing for European and Asian options.

    Parameters
    ----------
    S, K, T, r, sigma : standard option parameters
    n_paths   : number of simulated paths
    n_steps   : time steps per path
    option_type  : "call" or "put"
    payoff_style : "european" (terminal) or "asian" (arithmetic average)

    Returns
    -------
    dict with price and standard error
    """
    dt = T / n_steps
    nudt = (r - 0.5 * sigma**2) * dt
    sigdt = sigma * np.sqrt(dt)

    np.random.seed(42)
    Z = np.random.standard_normal((n_paths, n_steps))
    log_returns = nudt + sigdt * Z
    log_paths = np.cumsum(log_returns, axis=1)

    # Full price paths including S at time 0
    S_paths = S * np.exp(log_paths)

    if payoff_style == "asian":
        # Include S_0 in the average
        S_with_start = np.column_stack([np.full(n_paths, S), S_paths])
        avg_price = np.mean(S_with_start, axis=1)
        if option_type == "call":
            payoffs = np.maximum(avg_price - K, 0.0)
        else:
            payoffs = np.maximum(K - avg_price, 0.0)
    else:
        S_T = S_paths[:, -1]
        if option_type == "call":
            payoffs = np.maximum(S_T - K, 0.0)
        else:
            payoffs = np.maximum(K - S_T, 0.0)

    disc_payoffs = np.exp(-r * T) * payoffs
    price = np.mean(disc_payoffs)
    se = np.std(disc_payoffs) / np.sqrt(n_paths)

    return {"price": round(price, 4), "std_error": round(se, 4)}

# --- European call vs Asian call ---
S, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.20

euro = monte_carlo_price(S, K, T, r, sigma, payoff_style="european")
asian = monte_carlo_price(S, K, T, r, sigma, payoff_style="asian")

print(f"European call: {euro['price']:.4f}  (SE: {euro['std_error']:.4f})")
print(f"Asian call:    {asian['price']:.4f}  (SE: {asian['std_error']:.4f})")
print(f"Asian discount: {euro['price'] - asian['price']:.4f}")
```

The Asian call is cheaper than the European call because averaging reduces the effective volatility of the payoff - the average is less volatile than the terminal price alone.

Monte Carlo's main weakness is speed. Pricing a single European option takes millions of path evaluations to match the precision of a closed-form solution. Variance reduction techniques - antithetic variates, control variates, importance sampling - can dramatically improve efficiency. Its other weakness is that pricing American options requires special treatment (Longstaff-Schwartz regression or similar), since you can't just work backwards through random paths the way you can through a tree.

---

## PDE Methods: Finite Differences

The Black-Scholes PDE provides a deterministic equation that any derivative's price must satisfy:

dV/dt + (1/2) \* sigma^2 \* S^2 \* d^2V/dS^2 + r \* S \* dV/dS - r \* V = 0

Finite difference methods solve this PDE numerically by discretising time and the stock price onto a grid, then stepping backwards from the known terminal payoff.

**Explicit vs implicit schemes.** The explicit scheme is the simplest - it evaluates the spatial derivatives at the current time level and steps forward directly. It's easy to code but can be numerically unstable unless the time step is sufficiently small relative to the spatial step (the CFL condition). The implicit (Crank-Nicolson) scheme is unconditionally stable and more accurate, but requires solving a tridiagonal system of equations at each time step.

Here's a Python implementation using the explicit finite difference scheme:

``` python
import numpy as np

def fd_explicit_bs(S0, K, T, r, sigma, S_max=300, M=200, N=5000,
                   option_type="put", american=False):
    """
    Explicit finite difference for the Black-Scholes PDE.

    Parameters
    ----------
    S0     : Spot price
    K      : Strike price
    T      : Time to expiry (years)
    r      : Risk-free rate
    sigma  : Volatility
    S_max  : Upper bound for the stock price grid
    M      : Number of stock price steps
    N      : Number of time steps
    option_type : "call" or "put"
    american    : If True, enforce early exercise

    Returns
    -------
    Option price at S0 (float)
    """
    dS = S_max / M
    dt = T / N
    S = np.linspace(0, S_max, M + 1)
    j = np.arange(1, M)  # interior nodes

    # Coefficients for the explicit scheme
    alpha = 0.5 * dt * (sigma**2 * j**2 - r * j)
    beta = 1.0 - dt * (sigma**2 * j**2 + r)
    gamma = 0.5 * dt * (sigma**2 * j**2 + r * j)

    # Terminal condition
    if option_type == "call":
        V = np.maximum(S - K, 0.0)
    else:
        V = np.maximum(K - S, 0.0)

    # Boundary conditions at each time step
    for n in range(N):
        V_new = np.copy(V)
        V_new[1:M] = alpha * V[0:M-1] + beta * V[1:M] + gamma * V[2:M+1]

        # Boundary: V(0,t) and V(S_max,t)
        tau = (N - n - 1) * dt
        if option_type == "call":
            V_new[0] = 0.0
            V_new[M] = S_max - K * np.exp(-r * tau)
        else:
            V_new[0] = K * np.exp(-r * tau)
            V_new[M] = 0.0

        if american:
            if option_type == "call":
                intrinsic = np.maximum(S - K, 0.0)
            else:
                intrinsic = np.maximum(K - S, 0.0)
            V_new = np.maximum(V_new, intrinsic)

        V = V_new

    # Interpolate to get the price at S0
    idx = int(S0 / dS)
    if idx >= M:
        return V[M]
    frac = (S0 - S[idx]) / dS
    return V[idx] + frac * (V[idx + 1] - V[idx])

# --- Price European and American puts ---
S0, K, T, r, sigma = 100, 100, 1.0, 0.05, 0.20

euro_fd = fd_explicit_bs(S0, K, T, r, sigma, american=False)
amer_fd = fd_explicit_bs(S0, K, T, r, sigma, american=True)

print(f"European put (FD): {euro_fd:.4f}")
print(f"American put (FD): {amer_fd:.4f}")
print(f"Early exercise premium: {amer_fd - euro_fd:.4f}")
```

PDE methods are fast for problems with one or two underlying assets. They handle American exercise and barrier conditions naturally - you simply impose constraints on the grid at each time step. For higher dimensions (three or more underlyings), the grid explodes in size and Monte Carlo becomes the better choice.

---

## Pricing Different Derivatives: Which Method Fits?

Different derivative types suit different pricing methods. Here's a practical comparison for the most common products.

| Derivative | Recommended Method | Why |
|----|----|----|
| European vanilla (call/put) | Closed-form (Black-Scholes) | Exact, instant computation |
| American option | Binomial tree or FD | Handles early exercise naturally |
| Asian option (average price) | Monte Carlo | Path-dependent payoff |
| Barrier option (knock-in/out) | PDE (finite difference) or Monte Carlo | Barrier handling needs care; PDE is efficient for single underlying |
| Lookback option | Monte Carlo | Payoff depends on path extremum |
| Basket option (multi-asset) | Monte Carlo | High-dimensional problem |
| Interest rate derivative (swaption, cap) | Closed-form (Black's formula) or tree | Depends on the rate model used |
| Exotic with early exercise | Longstaff-Schwartz Monte Carlo or tree | Combines path dependence with exercise decisions |

**European options** are the simplest case. Use Black-Scholes when the model assumptions are acceptable. If you're working with a stochastic volatility model like [Heston](heston-model-explained.md), use the model's semi-analytical formula (Fourier inversion of the characteristic function) rather than Monte Carlo - it's far faster.

**American options** require methods that can step backwards through time and check the early exercise condition. Binomial trees and finite difference methods both do this naturally. For a quick implementation, the binomial tree is hard to beat. For production-grade pricing with a fine grid, finite differences are more efficient.

**Asian options** have payoffs that depend on the average price over the option's life. There's no closed-form solution for arithmetic Asian options, so Monte Carlo is the standard approach. Control variates using the geometric Asian (which does have a closed-form approximation) significantly improve efficiency.

**Barrier options** can be priced with either PDE methods or Monte Carlo. PDE methods handle barriers cleanly by imposing boundary conditions, but you need to ensure the barrier sits exactly on a grid line. Monte Carlo works too, but naive implementations suffer from discretisation bias - the simulated paths might skip over the barrier between time steps. Brownian bridge corrections address this.

**Interest rate derivatives** require a term structure model rather than a simple stock price model. For simple products like caps and floors, Black's formula (a variant of Black-Scholes applied to forward rates) gives closed-form prices. For more complex products like Bermudan swaptions, tree-based methods built on short-rate models (Hull-White, for instance) are common. If you're new to the topic, our [introduction to derivatives](introduction-to-derivatives.md) covers the basic product types.

---

## Calibrating Models to Market Data

A pricing model is only useful if its parameters are consistent with observed market prices. Calibration is the process of finding model parameters that best fit the market's quoted option prices - or, equivalently, the market's implied volatility surface.

**The implied volatility surface** is the starting point. For each listed strike K and expiry T, you observe a market price and can invert Black-Scholes to get the implied volatility sigma(K, T). This surface captures everything the market "knows" about the future distribution of the underlying. Any model you use must reproduce this surface as closely as possible.

**Calibrating the Heston model** is a typical example. The model has five parameters (initial variance v0, long-run variance theta, mean-reversion speed kappa, vol of vol xi, and correlation rho). You choose the parameters that minimise the sum of squared differences between the model's implied volatilities and the market's implied volatilities across a grid of strikes and expiries.

This is a non-linear optimisation problem. In practice, the objective function has local minima, so you need careful initialisation or a global optimiser. Differential evolution, particle swarm, and Levenberg-Marquardt (started from multiple initial points) are all used on trading desks in 2026.

Calibration quality matters because it determines whether your model will give reasonable prices for derivatives that aren't directly quoted in the market - the exotics you're actually trying to price. A model that fits the vanilla surface poorly will produce unreliable exotic prices.

---

## Modern Developments in Derivatives Pricing

The field of derivatives pricing continues to evolve. Several strands of research and practice are shaping how quants approach the problem in 2026.

**Local volatility (Dupire, 1994).** The local volatility surface sigma(S, t) can be uniquely extracted from the market's vanilla option prices, giving a model that perfectly calibrates to every observed strike and expiry. It's widely used as a benchmark, but its dynamics are unrealistic - it predicts that the smile flattens as you look further forward in time, which isn't what markets do.

**Stochastic volatility.** Models like [Heston](heston-model-explained.md) treat volatility as its own random process. They produce more realistic dynamics and better pricing of forward-starting and compound exotics. The SABR model (Hagan et al., 2002) is the dominant stochastic volatility model in interest rate markets.

**Rough volatility.** A more recent development, pioneered by Jim Gatheral and collaborators around 2014, rough volatility models replace the standard Brownian motion driving volatility with a fractional Brownian motion having Hurst parameter H around 0.1. This produces volatility paths that are much "rougher" - less smooth - than in classical models. The rough Bergomi model can reproduce the term structure of at-the-money skew across maturities with remarkable accuracy, something that smooth stochastic volatility models struggle with. As of 2026, rough volatility is increasingly used in production at sophisticated desks, though calibration remains computationally demanding.

**Local-stochastic volatility (LSV) hybrids.** These combine local volatility for exact calibration to vanillas with a stochastic volatility component for realistic forward dynamics. They're the current standard for exotic derivatives pricing on many equity and FX desks. The calibration involves solving a forward Kolmogorov PDE, which adds complexity but produces a model that's both market-consistent and dynamically realistic.

**Machine learning approaches.** Neural networks are being used in two main ways for derivatives pricing. First, as fast approximators - you train a network on a large set of model-computed prices, then use the network as a near-instant lookup table. This is particularly useful for real-time pricing of exotics where the full model evaluation takes seconds. Second, for calibration - neural networks can learn the mapping from market data directly to model parameters, avoiding the repeated model evaluations of traditional optimisation.

Deep hedging, introduced by Buehler et al. (2019), takes this further by training a neural network to find optimal hedging strategies directly from market data, without assuming a specific pricing model. This is an active area of research and increasingly relevant for desks dealing with illiquid or hard-to-model products.

---

## Putting It Together: A Practical Workflow

If you're pricing a derivative from scratch, here's a practical sequence:

1.  **Identify the product.** What's the payoff? Is it path-dependent? Does it have early exercise features? How many underlyings?
2.  **Choose the model.** For equity vanillas, start with Black-Scholes. For smile-sensitive products, use Heston or local volatility. For rate products, choose an appropriate term structure model.
3.  **Calibrate.** Fit your model to the relevant portion of the implied volatility surface (or swaption cube for rates).
4.  **Select the pricing method.** Use the comparison table above. Closed-form if available, trees or FD for low-dimensional problems with early exercise, Monte Carlo for high-dimensional or path-dependent payoffs.
5.  **Validate.** Check against known benchmarks. Does your European option price match Black-Scholes? Does put-call parity hold? Do your Greeks have the right signs and magnitudes?

The choice of model matters more than the choice of numerical method. A perfectly implemented Monte Carlo simulation of the wrong model will give worse prices than a crude binomial tree of the right model. Always start with the economics of the problem - what risks does this derivative carry, and which model captures those risks?

---

## Frequently Asked Questions

### What is derivatives pricing and why does it matter?

Derivatives pricing is the calculation of the fair value of financial contracts - options, futures, swaps, and structured products - whose payoff depends on the price of an underlying asset. It matters because it underpins virtually all trading, hedging, and risk management activity in modern finance. Without accurate pricing, firms can't know their true exposure or whether they're being fairly compensated for the risks they take. In 2026, derivatives markets represent hundreds of trillions of pounds in notional value globally, and every one of those contracts needs a price.

### What are the main methods used for pricing derivatives?

The four main methods are closed-form solutions (like the Black-Scholes formula), binomial and trinomial trees, Monte Carlo simulation, and PDE/finite difference methods. Closed-form solutions are fastest but only exist for specific payoffs and models. Trees handle early exercise well and are intuitive to implement. Monte Carlo is the most flexible and can price almost anything, but is computationally expensive. PDE methods are fast and accurate for low-dimensional problems. Most desks use a combination of all four depending on the product.

### When should I use Monte Carlo vs a binomial tree?

Use Monte Carlo when the derivative is path-dependent (Asian options, lookbacks, barriers), involves multiple underlyings (basket options, rainbow options), or when you're working with a complex model that doesn't lend itself to tree construction. Use a binomial tree when you need to price American-style options on a single underlying with simple early exercise rules - the tree handles this naturally and is typically faster than Monte Carlo for this case. For European options, use a closed-form formula if one exists.

### How does the Black-Scholes PDE relate to derivatives pricing?

The Black-Scholes PDE is a partial differential equation that any derivative's price must satisfy when the underlying follows geometric Brownian motion. It's derived from the no-arbitrage condition - by constructing a portfolio that's instantaneously risk-free, you arrive at the PDE. For a European call or put, solving this PDE with the appropriate boundary condition gives you the [Black-Scholes formula](black-scholes-formula-explained.md). For other payoffs (barrier options, American options), you solve the same PDE numerically using finite difference methods, with modified boundary or constraint conditions.

### What is model calibration in derivatives pricing?

Model calibration is the process of selecting model parameters so that the model reproduces observed market prices as closely as possible. For example, calibrating the Heston stochastic volatility model means finding the five parameters (initial variance, long-run variance, mean-reversion speed, vol of vol, and correlation) that minimise the pricing error across a set of market-quoted vanilla options. Good calibration is essential because a mispriced vanilla surface will propagate errors into the prices of exotics. Most desks recalibrate daily or more frequently.

### Are machine learning methods replacing traditional derivatives pricing?

Not replacing, but supplementing. In 2026, the core pricing theory - risk-neutral valuation, no-arbitrage, replication - hasn't changed. What machine learning does well is speed up computation. Neural networks trained on model outputs can approximate option prices in microseconds rather than the seconds needed for full Monte Carlo simulation. This is valuable for real-time risk management and pricing of complex products. Deep hedging is a more fundamental contribution, learning optimal hedging strategies without assuming a specific model. But for regulatory purposes and model validation, traditional methods remain the standard. The maths hasn't been replaced - it's been accelerated.
