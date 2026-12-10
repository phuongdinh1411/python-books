# Implied Volatility: How It Works & Why It Matters in 2026

> Source: [https://www.quantt.co.uk/resources/implied-volatility-explained](https://www.quantt.co.uk/resources/implied-volatility-explained) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to implied volatility - what it is, how to calculate it, IV rank vs IV percentile, the VIX, IV crush._

## What Is Implied Volatility?

Implied volatility (IV) is the market's forecast of an asset's future price movement, derived from current option prices rather than from past returns. It is the volatility input that makes a pricing model — almost always [Black-Scholes](black-scholes-model-explained.md) — match the observed option market price.

- **What it answers:** how much movement is the options market pricing in right now?
- **How it is quoted:** annualised percentage (e.g. IV of 25% ≈ expected ~25% annualised moves)
- **Why it matters:** IV drives option premiums, [the Greeks](greeks-and-volatility-in-options.md), and whether options look cheap or expensive

Think of it as reverse-engineering the model. Black-Scholes normally takes volatility as an input and produces a price. Implied volatility runs the process backwards: you give it the price, and it tells you what volatility the market is assuming.

One important caveat: IV is model-dependent. Different [option pricing models](option-pricing-models-explained.md) back out slightly different values from the same market price. When people say "implied volatility" without qualification, they almost always mean Black-Scholes IV — the figure on every options chain.

---

## Implied Volatility Meaning

Implied volatility meaning, in plain terms: it is the options market's consensus view of expected future volatility, expressed as an annualised percentage and inferred from option prices. It is not a prediction of direction — only of the size of moves the market is paying for.

- **Forward-looking:** unlike historical volatility, IV does not care what already happened
- **Risk-priced:** IV embeds both expected realised moves and a volatility risk premium
- **Instrument-specific:** each strike and expiry can have a different IV (smile / term structure)

If a stock option shows 25% IV, traders are collectively pricing roughly 25% annualised uncertainty into that contract today.

---

## Implied Volatility Options: How IV Shows Up on the Chain

Implied volatility on options is the IV attached to each listed contract — often highest for short-dated options into events and for out-of-the-money puts on equity indices (skew). Traders read the chain as a map of priced uncertainty across strikes and expiries.

- **ATM options:** usually the cleanest single IV reference for "the" stock's implied vol
- **OTM puts / calls:** IV differences create the [volatility smile / skew](volatility-smile-explained.md)
- **Across expiries:** IV differences create the term structure (see below)

Professional options trading is largely trading these IV surfaces — not just bullish or bearish stock calls.

---

## How to Calculate Implied Volatility

To calculate implied volatility, solve Black-Scholes in reverse: find the volatility σ that makes the model price equal the observed market price. There is no closed-form formula; you use a numerical root finder such as Newton-Raphson.

Given known S, K, r, T and market price C_market, solve:

C_market = BS(S, K, r, T, σ)

- **Newton-Raphson:** update σ using vega; usually converges in 3–6 iterations
- **Brent / bisection:** slower fallback when vega is tiny (deep ITM/OTM)
- **Production methods:** rational approximations (e.g. Jaeckel) for machine-precision IV at scale

Black-Scholes call price:

C = S \* N(d1) - K \* exp(-rT) \* N(d2)

d1 = (ln(S/K) + (r + σ²/2) \* T) / (σ \* sqrt(T))

d2 = d1 - σ \* sqrt(T)

vega = S \* sqrt(T) \* N'(d1)

Newton-Raphson steps:

1.  Start with an initial guess (often σ = 0.20)
2.  Compute model price at current σ
3.  Error = C_BS(σ) - C_market
4.  σ_new = σ_old - error / vega
5.  Repeat until \|error\| \< tolerance (e.g. 1e-8)

Deep ITM/OTM contracts are numerically unstable; practitioners often use put-call parity to flip to the more stable side. A full Python implementation is below.

---

## ATM Implied Volatility Meaning

ATM implied volatility is the IV of the at-the-money option (strike nearest the spot or forward). Traders treat ATM IV as the headline volatility level for an expiry because those contracts have the most time value and the cleanest vega.

- **ATM IV meaning:** the market's baseline priced volatility for that expiry
- **Why prefer ATM:** deep OTM IV is noisier and more skew-driven
- **Common use:** comparing IV vs historical vol, building expected-move estimates, marking vol surfaces

When someone quotes "the IV" of a stock without specifying strike, they usually mean near-dated ATM IV.

---

## Term Structure of Implied Volatility

The term structure of implied volatility is how IV changes across option expiries — typically upward-sloping in calm markets (contango) and inverted when near-term fear spikes. Calendar and diagonal spreads trade this structure directly.

- **Contango (common):** longer-dated IV \> shorter-dated IV
- **Backwardation / inversion:** near-term IV elevated around events or crises
- **Trading use:** sell rich near-term IV / buy cheap longer-dated IV when the curve looks stretched

Index products like VIX futures have their own term structure; long volatility ETPs often suffer roll decay when the curve is in contango.

---

## Implied Volatility vs Historical Volatility

Implied volatility looks forward while historical volatility looks backward. IV tells you what the market expects to happen; historical (or realised) volatility tells you what already happened. The gap between them is where many trading opportunities live.

Historical volatility (HV) is calculated directly from past price data. You take a series of returns - typically daily log returns over 20 or 30 trading days - compute the standard deviation, and annualise it. It's a statistical fact about what the asset has already done. There's no model involved, no opinion embedded - just a mathematical summary of past price movements.

Implied volatility, by contrast, is entirely forward-looking. It reflects the collective expectations, fears, and positioning of every participant in the options market. When traders are nervous about an upcoming earnings report, IV rises even if the stock has been perfectly calm. When an event passes without drama, IV can collapse even as the stock remains volatile.

The relationship between IV and HV contains valuable information:

| Metric | Implied Volatility (IV) | Historical Volatility (HV) |
|----|----|----|
| Direction | Forward-looking | Backward-looking |
| Source | Derived from option prices | Calculated from past returns |
| Model dependency | Yes (typically Black-Scholes) | No - purely statistical |
| Updates | Real-time, with every option trade | Only changes as new price data arrives |
| What it captures | Market expectations + risk premium | Actual realised price movement |
| Common period | Matches option expiry (e.g. 30-day) | 20 or 30 trading days |

**When IV exceeds HV** (the more common state), options are priced for more movement than the stock has recently delivered. This can mean the market expects something to change, or it can mean sellers are extracting a volatility risk premium. Research consistently shows that IV tends to overestimate future realised volatility on average - this is the structural premium that makes [selling volatility](selling-volatility-premium.md) profitable over time.

**When HV exceeds IV**, options are priced cheaply relative to recent movement. This is less common and may suggest complacency, or it may reflect a genuinely calming environment. Buying options when IV is low relative to HV is one way to enter long volatility positions at attractive prices.

The spread between IV and HV - sometimes called the variance risk premium - is one of the most studied quantities in academic finance. It's not constant: it expands during market stress and compresses during calm periods. Understanding this spread is fundamental to options trading in 2026.

---

## The VIX: The Market's Fear Gauge

The VIX is a real-time index that measures the market's expectation of 30-day forward volatility, derived from S&P 500 index option prices. Often called the "fear gauge", it rises when investors are anxious and falls when markets are calm.

Despite popular description, the VIX doesn't measure implied volatility in the Black-Scholes sense. It uses a model-free approach based on a theoretical result: the fair value of a variance swap can be replicated by a weighted portfolio of out-of-the-money options across all strikes. The VIX calculation aggregates prices of SPX puts and calls across a wide range of strikes, weights them by 1/K^2 (inversely proportional to the square of the strike), and produces an annualised volatility figure.

The formula in simplified form is:

VIX^2 = (2/T) \* sum(delta_K_i / K_i^2 \* exp(rT) \* Q(K_i)) - (1/T) \* (F/K_0 - 1)^2

where T is the time to expiry, K_i are the strike prices, delta_K_i is the interval between strikes, Q(K_i) is the midpoint of the bid-ask spread for each option, F is the forward index level, and K_0 is the first strike below the forward price.

In practice, the CBOE blends two near-term SPX option expirations to produce a constant 30-day measure. When one expiry passes, the calculation rolls to the next pair. The result is quoted as an annualised percentage - so a VIX reading of 20 implies the market expects the S&P 500 to move about 20% on an annualised basis, or roughly 1.26% per day (20 / sqrt(252)).

**Key VIX levels to understand in 2026:**

| VIX Range | Market Regime | What It Typically Means |
|----|----|----|
| Below 15 | Low volatility | Complacency, calm markets, relatively cheap options |
| 15 to 20 | Normal | Typical market conditions |
| 20 to 30 | Elevated | Increased uncertainty, event risk being priced |
| 30 to 40 | High | Significant market stress |
| Above 40 | Crisis | Extreme fear, historical spikes (COVID crash hit 82.69) |

The VIX has a well-documented **mean-reverting** property. Spikes tend to be sharp and short-lived - volatility clusters but eventually returns toward its long-run average. This mean reversion is the basis for many volatility trading strategies.

There's also an important structural feature: the VIX tends to move inversely with the S&P 500. When equities fall sharply, the VIX spikes because demand for put protection surges. This negative correlation isn't perfect - both can rise together during certain environments - but it's strong enough that VIX-based products are used as portfolio hedges.

The VIX itself isn't directly tradeable. You can't buy or sell the index. What you can trade are VIX futures, VIX options, and exchange-traded products linked to VIX futures. These instruments have their own term structure, which is usually in contango (longer-dated futures priced higher than shorter-dated ones), creating a persistent drag on long volatility positions. This term structure effect is critical to understand before trading any VIX product.

---

## IV Rank and IV Percentile

IV rank and IV percentile are two ways of contextualising current implied volatility relative to its own history. They answer the question: is today's IV high or low compared to where it's been? Both are essential tools, but they measure different things.

Raw implied volatility numbers are hard to interpret in isolation. If a stock's IV is 35%, is that high? It depends entirely on the stock. A biotech firm might have an average IV of 60%, making 35% low. A utility stock might average 15%, making 35% extremely high. You need a relative measure.

**IV Rank** tells you where today's IV sits within its historical range:

IV Rank = (Current IV - 52-week Low IV) / (52-week High IV - 52-week Low IV) \* 100

An IV rank of 80% means today's IV is 80% of the way from its lowest to its highest reading over the past year. An IV rank of 10% means it's near the bottom of its range.

**IV Percentile** tells you what percentage of trading days had lower IV than today:

IV Percentile = (Number of days with IV below current IV) / (Total number of trading days) \* 100

An IV percentile of 90% means that on 90% of trading days in the lookback period, IV was lower than it is today.

The distinction matters. IV rank is heavily influenced by outliers. If a stock's IV spiked to 100% during a single event but typically ranges between 20% and 30%, an IV of 28% would show a rank of only 10% - pulled down by that extreme high. The IV percentile for the same scenario might show 60% or higher, because most days were spent below 28%.

| Metric | What It Measures | Sensitivity to Outliers | Best For |
|----|----|----|----|
| IV Rank | Position within range (min to max) | Very sensitive | Quick assessment of relative level |
| IV Percentile | Proportion of days below current level | Resistant | More reliable comparison |

Most experienced options traders prefer IV percentile for making trading decisions because it's less distorted by one-off spikes. However, IV rank is simpler to compute and widely used on retail trading platforms.

A practical rule of thumb: when IV percentile is above 80%, options are relatively expensive and strategies that sell premium (iron condors, credit spreads, short strangles) have a statistical edge. When IV percentile is below 20%, options are relatively cheap, favouring long volatility strategies like straddles or calendar spreads. These aren't rigid thresholds - context always matters - but they provide a useful starting framework.

---

## IV Crush: What Happens After the Event

IV crush is the rapid drop in implied volatility that occurs once a known event - typically an earnings announcement, FDA decision, or major economic report - has passed. Options can lose significant value overnight even if the stock moves in the expected direction, because the removal of uncertainty deflates IV.

The mechanics are straightforward. Before an earnings report, nobody knows the result. This uncertainty gets priced into options as elevated IV. A stock might have a 30-day IV of 30% normally, but in the days before earnings it could climb to 60% or higher. Once the numbers are released and the uncertainty is resolved, IV drops sharply back toward its baseline. This is IV crush.

The speed of the drop is what catches many inexperienced traders off guard. A trader might buy calls before earnings, the stock might gap up 3% in their favour, and they still lose money because the IV collapse destroyed more option value than the directional move added. Vega - the option's sensitivity to volatility changes - worked against them harder than delta worked for them.

**Example of IV crush in practice:**

Suppose a stock trades at 100 GBP. A weekly at-the-money call is priced at 5.00 GBP with IV at 55%. After earnings, the stock rises to 103. But IV drops to 25%. Even though the stock moved in the right direction, the recalculated option price might only be 4.20 GBP because the massive IV contraction outweighed the favourable delta move. The call buyer lost 0.80 GBP per contract despite being right on direction.

This is why options strategies around earnings need careful analysis. You must estimate:

1.  **The expected move** - what magnitude of price change is already priced in. A common approximation: the expected move equals the at-the-money straddle price (call + put at the same strike). If the straddle costs 8.00, the market expects roughly an 8-point move.

2.  **The post-event IV level** - where IV will settle after the announcement. Looking at post-earnings IV from previous quarters gives a reasonable baseline.

3.  **Whether your edge is directional or volatility-based.** Buying options into earnings is a bet that the actual move exceeds the expected move. Selling options is a bet that it doesn't.

For options sellers, IV crush is the core profit mechanism. Strategies like short strangles or iron condors sold before earnings benefit directly from the IV collapse. The premium collected at high IV exceeds the payout at reduced IV, provided the stock doesn't move beyond the expected range. Consistent sellers of elevated pre-event IV are essentially harvesting the volatility risk premium in its most concentrated form.

---

## How Options Traders Use Implied Volatility

Options traders use IV as their primary tool for determining whether options are cheap or expensive, for selecting strategies, and for timing entries and exits. At the professional level, nearly every options trade is fundamentally a view on volatility.

**Selling high IV.** When IV rank or IV percentile is elevated, traders sell options to collect premium. The logic: if IV is historically high, it's likely to revert toward its average, and the time decay of sold options will be amplified by any IV decline. Common strategies include short strangles, iron condors, and credit spreads. [Selling volatility premium](selling-volatility-premium.md) consistently has been one of the most studied strategies in options research.

**Buying low IV.** When IV percentile is historically low, options are cheap. Traders buy straddles or strangles to profit from a volatility expansion, or use long options for directional bets where they're getting inexpensive exposure. Calendar spreads - selling a near-term option and buying a longer-term one - also benefit from environments where short-dated IV is depressed.

**Relative value across strikes.** IV varies across strike prices, producing the [volatility smile or skew](volatility-smile-explained.md). Traders exploit relative mispricings by going long options at one strike and short at another. A trader who believes the skew is too steep might sell OTM puts (high IV) and buy ATM options (lower IV), capturing the differential if skew flattens.

**Relative value across time.** IV also varies across expirations. The term structure of implied volatility tells you whether near-term or longer-term options are relatively cheap or expensive. Calendar and diagonal spreads trade the term structure directly.

**Event-driven positioning.** Before known events, traders assess whether the implied move (priced by the options market) is too high or too low relative to what they expect. If a stock's options imply a 5% earnings move but the trader expects only a 2% move, selling premium is attractive. If the trader expects a 10% move, buying is attractive.

**Portfolio hedging.** When IV is low, portfolio managers can buy protective puts cheaply. The cost of insurance - measured by IV - is the key input. Smart hedging involves buying protection when IV is low and reducing hedges when IV is elevated and protection is expensive.

The common thread is that professional options traders don't primarily think about direction. They think about volatility. Direction is just one component; the cost of the option relative to the expected movement - captured by IV - is what determines whether a trade has a positive edge.

---

## Calculating Implied Volatility in Python

Here's a complete Python implementation that calculates implied volatility using the Newton-Raphson method with scipy's optimisation tools. This code solves the [Black-Scholes equation](black-scholes-model-explained.md) for the volatility that matches a given market price.

``` python
import numpy as np
from scipy.stats import norm
from scipy.optimize import brentq

def black_scholes_call(S, K, T, r, sigma):
    """European call price under Black-Scholes."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)

def black_scholes_put(S, K, T, r, sigma):
    """European put price under Black-Scholes."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

def bs_vega(S, K, T, r, sigma):
    """Vega: sensitivity of option price to volatility."""
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    return S * np.sqrt(T) * norm.pdf(d1)

def implied_volatility_newton(
    market_price, S, K, T, r, option_type="call", tol=1e-8, max_iter=100
):
    """
    Solve for implied volatility using Newton-Raphson.
    Falls back to Brent's method if Newton-Raphson fails.
    """
    price_fn = black_scholes_call if option_type == "call" else black_scholes_put
    sigma = 0.20  # initial guess

    for i in range(max_iter):
        price = price_fn(S, K, T, r, sigma)
        diff = price - market_price
        if abs(diff) < tol:
            return sigma

        v = bs_vega(S, K, T, r, sigma)
        if v < 1e-12:
            break  # vega too small, switch to Brent's

        sigma = sigma - diff / v
        if sigma <= 0:
            break  # negative sigma, switch to Brent's

    # Fallback: Brent's method on a wide bracket
    def objective(sigma):
        return price_fn(S, K, T, r, sigma) - market_price

    return brentq(objective, 1e-6, 5.0)

def implied_volatility_brent(market_price, S, K, T, r, option_type="call"):
    """Solve for implied volatility using Brent's method directly."""
    price_fn = black_scholes_call if option_type == "call" else black_scholes_put

    def objective(sigma):
        return price_fn(S, K, T, r, sigma) - market_price

    return brentq(objective, 1e-6, 5.0)

# --- Example: compute implied volatility for a market-observed call ---
S = 100.0       # stock price
K = 105.0       # strike price
T = 30 / 365    # 30 days to expiry
r = 0.05        # risk-free rate
market_price = 2.50  # observed call price in the market

iv = implied_volatility_newton(market_price, S, K, T, r, option_type="call")

print(f"Market price:       {market_price:.2f}")
print(f"Implied volatility: {iv:.4f}  ({iv * 100:.2f}%)")

# Verify: reprice the call at the solved IV
repriced = black_scholes_call(S, K, T, r, iv)
print(f"Repriced call:      {repriced:.4f}")
print(f"Error:              {abs(repriced - market_price):.2e}")

# --- Build a simple IV smile across strikes ---
print("\nImplied Volatility Across Strikes")
print("-" * 40)
strikes = [85, 90, 95, 100, 105, 110, 115]

for strike in strikes:
    # Generate synthetic market prices with a smile
    true_vol = 0.20 + 0.0003 * (strike - S) ** 2
    synth_price = black_scholes_call(S, strike, T, r, true_vol)
    solved_iv = implied_volatility_newton(synth_price, S, strike, T, r)
    print(f"  K = {strike:>5}  |  IV = {solved_iv * 100:>6.2f}%")
```

This code demonstrates both the Newton-Raphson approach and Brent's method as a fallback. Newton-Raphson is faster when it works (quadratic convergence near the root), but it can fail for extreme cases - very deep OTM options where vega is negligible, or situations where the initial guess is far from the solution. Brent's method is slower but guaranteed to converge within the bracket.

The second part of the script builds a synthetic [volatility smile](volatility-smile-explained.md) by generating market prices from a known volatility function and then recovering them through the implied volatility solver. This verifies the implementation round-trips correctly and illustrates how IV varies across strikes.

In production systems, you'd typically use optimised libraries like py_vollib or QuantLib rather than rolling your own solver. But understanding the mechanics - especially the Newton-Raphson iteration with vega as the derivative - is essential for diagnosing issues when solvers fail or return unexpected results.

---

## Implied Volatility and the Greeks

Implied volatility is woven into every one of the [Greeks](greeks-and-volatility-in-options.md), but its most direct connection is through vega - the sensitivity of an option's price to changes in IV. Understanding how IV interacts with the other Greeks is critical for managing options positions.

**Vega** measures how much an option's price changes for a 1-percentage-point change in implied volatility. An option with a vega of 0.15 gains 0.15 in value when IV rises by 1%. Vega is highest for at-the-money options and increases with time to expiry. This means longer-dated ATM options have the greatest exposure to IV changes.

The relationship between vega and gamma is important and often underappreciated. Both are highest for ATM options and decrease as you move away from the money. For a market maker managing a book of options, gamma exposure (risk from the underlying moving) and vega exposure (risk from IV moving) tend to cluster together. A position that's long gamma is typically long vega, and vice versa. This creates a compounding effect during volatility events: when IV spikes, a long vega position profits, and the underlying often moves sharply too, which benefits long gamma.

**Delta** is affected by IV because the probability of an option finishing in-the-money changes with volatility. Higher IV pushes deep OTM call deltas higher (more chance of finishing ITM) and deep ITM call deltas lower (more chance of finishing OTM). At the extreme, very high IV makes all deltas drift toward 0.50 because uncertainty about the final outcome increases.

**Theta** - time decay - is also closely tied to IV. Options with higher IV have greater time value, which means more daily theta decay. This is why options sellers prefer high IV environments: the premium collected is larger and the daily decay is faster. The formula for theta of an ATM option is approximately:

Theta (ATM) approx = -S \* sigma \* N'(d1) / (2 \* sqrt(T))

Higher sigma (IV) directly increases the magnitude of theta.

**Charm** (delta decay, or the rate at which delta changes with time) is influenced by IV as well. In a low-IV environment, delta moves sharply as expiry approaches because the probability of finishing ITM shifts quickly. In a high-IV environment, delta evolves more gradually.

For practical risk management, the key takeaway is that IV changes affect your entire Greeks profile simultaneously. A sudden IV increase doesn't just change vega P&L - it shifts your delta, your theta, and your gamma risk. Traders who think of the Greeks as independent sensitivities miss these cross-effects. In 2026, any serious options risk system models these interdependencies explicitly.

---

## Frequently Asked Questions

### What is a good implied volatility for options?

There's no single "good" level - it depends entirely on the asset and the strategy. For the S&P 500 index, IV around 15-18% is historically normal, while individual stocks might have baseline IVs of 25-60% depending on sector and size. What matters is whether IV is high or low relative to its own history. Use IV rank or IV percentile to contextualise the number. An IV percentile above 80% suggests options are expensive relative to history (better for selling), while below 20% suggests they're cheap (better for buying). The right level depends on your strategy, not an absolute number.

### How does implied volatility differ from historical volatility?

Implied volatility is forward-looking and extracted from current option prices - it represents the market's expectation of future movement. Historical volatility is backward-looking and calculated from past price data - it describes what actually happened. IV tends to exceed HV on average because it includes a risk premium that compensates sellers for bearing uncertainty. The gap between them - the variance risk premium - is a key input for many trading strategies.

### Why does implied volatility increase before earnings?

Earnings announcements create binary uncertainty - the stock could gap up or down significantly based on the results. Options traders price in this expected jump by bidding up option prices, which translates to higher implied volatility. The magnitude of the IV increase reflects the market's collective estimate of how large the post-earnings move might be. Once the announcement is made and uncertainty resolves, IV drops sharply (IV crush), regardless of whether the stock moved up or down.

### Can implied volatility predict market direction?

Not directly. Implied volatility measures expected magnitude of movement, not direction. However, there are indirect signals. Extremely elevated IV (VIX above 35-40) often coincides with market bottoms because fear is at its peak. Extremely low IV (VIX below 12) sometimes precedes volatility expansions because complacency eventually gives way to surprise. The skew of IV across strikes contains some directional information - steep put skew suggests the market is pricing in more downside risk. But IV is fundamentally a measure of uncertainty, not a directional indicator.

### What causes implied volatility to change?

IV changes whenever the supply-demand balance for options shifts. Key drivers include: approaching events (earnings, economic data, central bank meetings), changes in realised volatility (if the stock starts moving more, IV tends to follow), shifts in hedging demand (institutional put buying increases IV), and changes in market sentiment (broad risk-off moves push IV higher across the board). IV also has a structural tendency to be mean-reverting - extreme readings tend to pull back toward the long-run average, while very low readings tend to eventually expand.

### How do you trade implied volatility directly?

You can express a view on IV through several approaches. Straddles and strangles are the simplest - buying them is a bet that IV (and realised movement) will increase, while selling them bets on IV decline. VIX futures and options let you trade the implied volatility of the S&P 500 directly. Variance swaps and volatility swaps are over-the-counter instruments that pay out based on realised vs implied volatility. For relative value, calendar spreads trade the term structure of IV, while vertical spreads across different strikes trade the volatility skew. The choice depends on whether your view is on the absolute level of IV, the shape of the smile, or the term structure.
