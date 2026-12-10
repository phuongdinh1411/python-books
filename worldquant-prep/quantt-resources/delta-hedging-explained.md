# Delta Hedging: How It Works & When to Use It 2026

> Source: [https://www.quantt.co.uk/resources/delta-hedging-explained](https://www.quantt.co.uk/resources/delta-hedging-explained) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to delta hedging - how to construct delta-neutral positions, when to rebalance, the costs involved, and a Python simulation showing dynamic hedging in action._

## What Is Delta Hedging?

Delta hedging is the practice of adjusting your position in the underlying asset to offset the delta exposure of an options position, making the combined portfolio insensitive to small price moves. If you're short a call option with a delta of 0.55, you buy 55 shares of the underlying stock per contract. The stock position gains or loses in step with the option's directional exposure, and the two cancel out.

The result is a **delta-neutral** position - one where the first-order sensitivity to the underlying's price is approximately zero. The word "approximately" matters: delta neutrality holds only for small moves and only at the instant you set the hedge. As the underlying price changes, so does the option's delta, and you must rebalance. This continuous rebalancing is what traders call **dynamic hedging**.

Delta hedging is central to modern options trading. [Options market makers](options-market-making-guide.md) use it on every position they hold. Structured products desks, volatility funds, and anyone who trades options with the intent to isolate volatility exposure rather than make directional bets relies on delta hedging as the foundational risk management technique.

---

## Why Delta Hedge?

Delta hedging serves three distinct purposes, depending on who you are and what you're trying to achieve.

**Market makers need it to survive.** An options market maker quotes bids and asks on thousands of contracts. Every fill creates directional exposure. Without delta hedging, a market maker who sells 500 call contracts is effectively short a large stock position - one adverse move could wipe out months of spread income. By hedging delta immediately after each trade, the market maker strips out the directional risk and isolates the spread and volatility components of the P&L.

**Volatility traders use it to isolate vol exposure.** If you believe [implied volatility](implied-volatility-explained.md) is too high and want to sell it, you sell options and delta hedge. The hedge removes the directional component, leaving you with a position that profits or loses based on the relationship between implied and realised volatility. This is the core of volatility trading - you're not betting on which way the stock moves, you're betting on how much it moves.

**Portfolio managers use it to reduce directional risk.** A fund holding a portfolio of options - whether for hedging, income, or speculative reasons - can delta hedge to reduce exposure to the underlying's price while retaining other characteristics of the options position (such as convexity or theta income).

---

## How Delta Hedging Works Step by Step

Let's walk through a concrete example. You sell one European call option on a stock currently trading at £100, with a strike of £100 and 30 days to expiry. Using the [Black-Scholes formula](black-scholes-formula-explained.md) with 25% implied volatility and a 5% risk-free rate, the call has a delta of approximately 0.54.

**Step 1: Compute the delta of your options position.**

You're short one call. The call delta is +0.54, so your position delta is -0.54 (per share, or -54 shares per standard 100-share contract).

**Step 2: Buy shares to offset the delta.**

To make the total portfolio delta zero, you buy 54 shares. Your portfolio is now:

- Short 1 call option (position delta = -54)
- Long 54 shares (position delta = +54)
- Net delta = 0

**Step 3: The stock moves, and delta changes.**

Suppose the stock rises to £102. The call's delta increases to 0.60. Your short call now has a position delta of -60, but you only hold 54 shares (+54). The net delta is -6 - you're under-hedged.

**Step 4: Rebalance.**

You buy 6 more shares to bring the total to 60. Net delta is back to zero.

**Step 5: Repeat.**

Every time the stock moves enough to create a material delta imbalance, you rebalance. If the stock falls, delta decreases and you sell some shares. If it rises, delta increases and you buy more.

This is the mechanical heart of delta hedging. The complication - and the cost - comes from the fact that you're always buying after the price rises and selling after it falls. You're systematically buying high and selling low. This is the price of insurance against directional moves, and it's driven by gamma.

---

## Static vs Dynamic Hedging

**Static hedging** means setting up a hedge once and leaving it in place until expiry. You might sell a call and buy a fixed number of shares at inception, then do nothing further. This works adequately if the option is deep in the money or deep out of the money (where delta doesn't change much), but it's a poor hedge for at-the-money options where delta shifts significantly with every price move.

**Dynamic hedging** means continuously (or at least frequently) adjusting the hedge as delta changes. This is the standard approach for options market makers and volatility traders. The theoretical ideal is to rebalance continuously - which, in the [Black-Scholes model](black-scholes-formula-explained.md), perfectly replicates the option's payoff. In practice, you rebalance at discrete intervals, accepting some hedging error in exchange for manageable transaction costs.

| Approach | Hedge accuracy | Transaction costs | Practical use |
|----|----|----|----|
| Static hedge | Poor for ATM options | Minimal | Deep ITM/OTM options, long-dated hedges |
| Dynamic hedge (infrequent) | Moderate | Low | Cost-sensitive portfolios |
| Dynamic hedge (frequent) | High | High | Market makers, vol desks |
| Continuous (theoretical) | Perfect | Infinite | Black-Scholes derivation only |

Most practitioners land somewhere in the middle - hedging frequently enough to keep directional exposure small, but not so frequently that transaction costs consume the position's edge.

---

## The Cost of Delta Hedging

Delta hedging isn't free. Every rebalance incurs a transaction cost, and the systematic buying-high-selling-low pattern means the hedge has a structural cost driven by the option's gamma.

**Gamma cost.** The instantaneous cost of delta hedging over a small time interval is:

Cost ≈ 0.5 \* Gamma \* (dS)^2

where dS is the change in the underlying price. This tells you something important: the cost scales with the square of the price move. Large moves are disproportionately expensive to hedge. Gamma is highest for at-the-money options near expiry, which is exactly when hedging costs are most punishing.

**Transaction costs.** Each rebalance requires trading the underlying. You pay the bid-ask spread, any commissions, and potentially market impact if you're trading size. More frequent rebalancing means more trades and higher cumulative transaction costs.

**The trade-off.** Hedging more frequently gives a more accurate hedge (lower tracking error relative to the theoretical Black-Scholes value) but costs more in transactions. Hedging less frequently saves on transaction costs but leaves you exposed to larger delta swings between rebalances. The optimal hedging frequency balances these two forces and depends on:

- The option's gamma (higher gamma means delta changes faster, favouring more frequent hedging)
- Transaction costs in the underlying (higher costs favour less frequent hedging)
- The volatility of the underlying (higher vol means larger moves between rebalances)

In the Black-Scholes world, the premium collected from selling an option exactly compensates for the expected hedging cost. The option seller earns theta (time decay) and pays gamma (hedging cost), and the two offset at fair value. In practice, the relationship between theta earned and gamma paid is where profits and losses in volatility trading come from.

---

## Hedging Frequency and P&L

The P&L of a delta-hedged short option position over a small time interval dt is approximately:

P&L ≈ Theta \* dt + 0.5 \* Gamma \* S^2 \* (realised_vol^2 - implied_vol^2) \* dt

This is one of the most important equations in options trading. It says:

1.  **Theta** accrues in your favour (positive for a short option position).
2.  **Gamma P&L** depends on whether realised volatility exceeds or falls short of implied volatility.

If the stock realises less volatility than what was priced into the option (realised vol \< implied vol), the delta-hedged short option position is profitable. You collected premium for expected movement that didn't materialise. If realised vol exceeds implied vol, the hedging costs exceed the theta collected, and the position loses money.

This is the core principle behind [selling volatility premium](selling-volatility-premium.md): you sell options when you believe implied volatility overstates future realised volatility, delta hedge to remove direction, and profit from the difference.

The hedging frequency affects how closely your actual P&L tracks this theoretical relationship. With very frequent hedging, the realised P&L converges to the theoretical formula above. With infrequent hedging, individual paths can deviate significantly - you might get lucky or unlucky depending on the specific stock path between rebalances.

---

## Delta Hedging Simulation in Python

Here's a complete simulation that demonstrates dynamic hedging of a short call option. We simulate a stock price path using geometric Brownian motion, compute the Black-Scholes delta at each step, rebalance the hedge, and track the cumulative P&L.

``` python
import numpy as np
from scipy.stats import norm

def bs_call_delta(S, K, T, r, sigma):
    """Black-Scholes delta for a European call."""
    if T <= 0:
        return 1.0 if S > K else 0.0
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    return norm.cdf(d1)

def bs_call_price(S, K, T, r, sigma):
    """Black-Scholes price for a European call."""
    if T <= 0:
        return max(S - K, 0.0)
    d1 = (np.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)

def simulate_delta_hedge(
    S0=100, K=100, T=30/365, r=0.05, sigma=0.25,
    realised_vol=0.25, n_steps=100, seed=42
):
    """
    Simulate delta hedging a short call position.

    Parameters
    ----------
    S0          : initial stock price
    K           : strike price
    T           : time to expiry (years)
    r           : risk-free rate
    sigma       : implied vol used for pricing and hedging
    realised_vol: actual vol used to generate the stock path
    n_steps     : number of hedging intervals
    seed        : random seed for reproducibility
    """
    rng = np.random.default_rng(seed)
    dt = T / n_steps

    # Generate stock price path (geometric Brownian motion)
    prices = np.zeros(n_steps + 1)
    prices[0] = S0
    for i in range(1, n_steps + 1):
        z = rng.standard_normal()
        prices[i] = prices[i - 1] * np.exp(
            (r - 0.5 * realised_vol**2) * dt + realised_vol * np.sqrt(dt) * z
        )

    # Sell the call at inception and collect premium
    option_premium = bs_call_price(S0, K, T, r, sigma)

    # Track hedge P&L
    shares_held = 0.0
    cash = option_premium  # premium received
    hedge_pnl = np.zeros(n_steps + 1)
    deltas = np.zeros(n_steps + 1)

    for i in range(n_steps + 1):
        time_remaining = T - i * dt
        delta = bs_call_delta(prices[i], K, time_remaining, r, sigma)
        deltas[i] = delta

        if i < n_steps:
            # Rebalance: buy/sell shares to match delta
            trade = delta - shares_held
            cash -= trade * prices[i]
            shares_held = delta

        # Portfolio value: cash + shares - option liability
        option_value = bs_call_price(
            prices[i], K, max(time_remaining, 0), r, sigma
        )
        hedge_pnl[i] = cash + shares_held * prices[i] - option_value

    # Final settlement
    payoff = max(prices[-1] - K, 0)
    final_pnl = cash + shares_held * prices[-1] - payoff

    return {
        "prices": prices,
        "deltas": deltas,
        "hedge_pnl": hedge_pnl,
        "final_pnl": final_pnl,
        "option_premium": option_premium,
        "final_stock": prices[-1],
        "option_payoff": payoff,
    }

# --- Run the simulation ---
result = simulate_delta_hedge(
    S0=100, K=100, T=30/365, r=0.05, sigma=0.25,
    realised_vol=0.25, n_steps=100, seed=42
)

print("Delta Hedging Simulation Results")
print("=" * 45)
print(f"Option premium collected:  {result['option_premium']:.4f}")
print(f"Final stock price:         {result['final_stock']:.4f}")
print(f"Option payoff at expiry:   {result['option_payoff']:.4f}")
print(f"Hedging P&L:               {result['final_pnl']:.4f}")
print()

# --- Compare different hedging frequencies ---
print("Hedging Frequency Comparison (avg over 500 paths)")
print("-" * 55)
print(f"{'Steps':>8}  {'Mean P&L':>10}  {'Std P&L':>10}  {'Mean |P&L|':>12}")

for n_steps in [5, 10, 25, 50, 100, 250]:
    pnls = []
    for seed in range(500):
        res = simulate_delta_hedge(
            n_steps=n_steps, seed=seed,
            realised_vol=0.25, sigma=0.25
        )
        pnls.append(res["final_pnl"])
    pnls = np.array(pnls)
    print(f"{n_steps:>8}  {pnls.mean():>10.4f}  {pnls.std():>10.4f}  {np.abs(pnls).mean():>12.4f}")

# --- Implied vs realised vol: where profit comes from ---
print()
print("P&L by Realised Vol (implied=25%, 100 steps, 500 paths)")
print("-" * 55)
print(f"{'Realised':>10}  {'Mean P&L':>10}  {'Std P&L':>10}")

for rv in [0.15, 0.20, 0.25, 0.30, 0.35]:
    pnls = []
    for seed in range(500):
        res = simulate_delta_hedge(
            n_steps=100, seed=seed,
            realised_vol=rv, sigma=0.25
        )
        pnls.append(res["final_pnl"])
    pnls = np.array(pnls)
    print(f"{rv:>10.0%}  {pnls.mean():>10.4f}  {pnls.std():>10.4f}")
```

The output illustrates two key results:

1.  **More frequent hedging reduces P&L variance.** As you increase the number of hedging steps, the standard deviation of the hedging P&L shrinks. The mean P&L stays close to zero when implied and realised vol match, regardless of frequency - but the dispersion around that mean tightens with more rebalancing.

2.  **Profit depends on the implied-realised vol spread.** When realised vol (15% or 20%) is below implied vol (25%), the short option position is profitable on average. When realised vol exceeds implied vol (30% or 35%), the position loses. This is the fundamental driver of volatility trading P&L.

---

## Gamma Risk and Higher-Order Greeks

Delta hedging removes the first-order sensitivity to price, but it leaves you exposed to gamma - the rate at which delta changes. Gamma is the reason delta hedging has a cost, and it's the reason a delta-neutral position isn't truly risk-free.

**What gamma exposure means in practice.** If you're short gamma (short options, delta hedged), large sudden moves in the underlying hurt you. The stock jumps up, your delta goes from neutral to negative (you're under-hedged on the upside), and by the time you rebalance you've lost money. Conversely, if you're long gamma, large moves benefit you - your hedge naturally moves in the right direction.

**The gamma-theta trade-off.** Short gamma positions earn theta. Long gamma positions pay theta. At fair value (when implied vol equals expected realised vol), the theta earned by a short gamma position exactly compensates for the expected hedging cost over time. A market maker's profit comes from earning more theta than they pay in gamma costs - either through the bid-ask spread or by selling options at implied volatilities above what's actually realised.

**Higher-order Greeks.** Beyond gamma, there are additional sensitivities that affect hedging:

- **Vanna** (sensitivity of delta to changes in implied vol) - if implied vol shifts, your delta changes even without a move in the underlying. A delta hedge set with one vol assumption becomes wrong when vol moves.
- **Charm** (sensitivity of delta to time) - delta drifts as time passes, even with no move in the stock. Near-expiry at-the-money options have extreme charm, with delta swinging rapidly between 0 and 1.
- **Volga** (sensitivity of vega to vol) - matters for exotic options and for understanding how the P&L of a delta-hedged position responds to volatility-of-volatility.

For vanilla options, gamma is the dominant second-order risk. But for exotic derivatives or large portfolios with complex [Greek exposures](greeks-and-volatility-in-options.md), managing these higher-order terms becomes critical.

---

## Practical Considerations

The textbook version of delta hedging is clean. Real-world implementation introduces several complications that every practitioner must manage.

**Discrete hedging.** You can't hedge continuously. In practice, you rebalance at fixed time intervals (every minute, every five minutes, end of day) or when delta moves beyond a threshold. The choice depends on your gamma exposure, the cost of trading, and how much P&L variance you're willing to tolerate. Hedging at the end of each day is common for funds with lower turnover. Market makers on liquid underlyings might rebalance every few seconds.

**Transaction costs.** Every rebalance costs something. The bid-ask spread on the underlying, commissions, exchange fees, and market impact all eat into the P&L. For a market maker hedging with highly liquid index futures, these costs are tiny per trade but can be substantial in aggregate across thousands of daily rebalances. For someone hedging with a less liquid single stock, the costs per trade are larger and the optimal hedging frequency is correspondingly lower.

**Jumps and gaps.** The Black-Scholes model assumes the stock price moves continuously, but real stocks gap - at market open, around earnings announcements, on news events. A stock that gaps from £100 to £90 overnight leaves a delta hedger with a loss they couldn't have avoided through any rebalancing frequency. Jump risk is the residual risk that delta hedging cannot eliminate, and it's particularly dangerous for short gamma positions near expiry.

**Volatility uncertainty.** Delta depends on implied volatility. If you compute delta using 25% vol but the market's implied vol is actually 30%, your hedge ratio is wrong from the start. In practice, traders must decide which volatility to use for hedging - the current implied vol, their forecast of realised vol, or some blend. This choice affects hedging P&L and is itself a source of risk.

**Pin risk near expiry.** As expiry approaches, at-the-money options have delta close to 0.5, but gamma becomes enormous. A small move in the underlying can flip delta from near 0 to near 1 (or vice versa), requiring massive hedge adjustments. If the stock is pinned near the strike at expiry, the hedger faces wild swings in the required share position. Many traders reduce or close positions before this becomes unmanageable.

**Model risk.** Delta hedging assumes a particular model for computing delta. If the model is wrong - if the true dynamics involve stochastic volatility, jumps, or mean reversion that the model ignores - the computed delta won't perfectly offset the option's price sensitivity. This is model risk, and it's present in every real-world hedging programme.

---

## Who Uses Delta Hedging?

**Options market makers.** Every [options market making](options-market-making-guide.md) firm delta hedges its entire book, continuously, in real time. When a market maker sells a call to a customer, they immediately buy the appropriate number of shares (or futures). When they buy a put, they sell shares. The goal is to keep the book's net delta close to zero across every underlying, so that P&L comes from spread income and volatility trading rather than directional bets.

**Structured products desks.** Banks that issue structured products - autocallables, barrier options, capital-protected notes - have complex options exposures embedded in those products. They delta hedge the entire portfolio of outstanding products, often across multiple underlyings and currencies. The hedging is performed by dedicated risk management systems that compute the aggregate Greeks and execute rebalancing trades automatically.

**Volatility hedge funds.** Funds that trade volatility as an asset class - buying or selling options and hedging away the delta - use delta hedging as their primary risk management tool. The fund's returns come from the difference between implied and realised volatility, not from stock price direction. Funds like these often trade across dozens of underlyings simultaneously, managing a portfolio-level delta hedge.

**Corporate treasuries.** Companies with significant foreign exchange or commodity exposure sometimes use options to hedge those risks. A UK exporter might buy put options on GBP/USD to protect against sterling weakness. Delta hedging those options allows the treasury to manage the hedge ratio dynamically rather than simply buying and holding the options to expiry.

**Retail options traders.** While the tools and speed differ enormously from institutional practice, individual traders who sell options and want to manage directional risk can apply delta hedging principles. Selling covered calls or cash-secured puts and adjusting the stock position as delta changes is a simplified form of delta hedging - slower, less precise, and more costly per trade, but based on the same logic.

---

## Frequently Asked Questions

### What does it mean to be delta neutral?

A delta-neutral position has a net delta of zero - its value doesn't change (to a first approximation) for small moves in the underlying price. You achieve this by combining options positions with offsetting positions in the underlying asset. For example, if you're short calls with a total delta of -100, you buy 100 shares to reach delta neutrality. The position isn't risk-free: it's still exposed to gamma (large moves), theta (time decay), and vega (volatility changes). Delta neutrality simply removes the linear, directional component of risk.

### How often should you rebalance a delta hedge?

There's no single correct answer - it depends on your gamma exposure, transaction costs, and risk tolerance. In theory, continuous rebalancing gives a perfect hedge, but it's impossible in practice and would incur infinite transaction costs. Market makers on liquid underlyings typically rebalance every few seconds to minutes. Volatility funds might rebalance hourly or when delta drifts beyond a predefined threshold. The general principle is: higher gamma and lower transaction costs favour more frequent rebalancing. The simulation in this article shows how hedging frequency affects P&L variance - more frequent hedging reduces the dispersion of outcomes.

### Is delta hedging profitable?

Delta hedging itself isn't a profit source - it's a risk management tool. The profitability of a delta-hedged options position depends on the relationship between implied and realised volatility. If you sell an option at 25% implied vol and the stock realises only 20% vol, you profit because the premium you collected exceeds the hedging cost. If the stock realises 30% vol, you lose. Market makers also profit from the bid-ask spread on top of the volatility trade. So delta hedging enables profitability by isolating the volatility component, but it doesn't generate returns on its own.

### What is the difference between delta hedging and gamma hedging?

Delta hedging offsets the first-order price sensitivity (delta) by trading the underlying asset. Gamma hedging goes further - it offsets the second-order sensitivity (gamma) by trading other options. You can't gamma hedge with shares, because shares have zero gamma. To reduce gamma exposure, you'd buy or sell options at different strikes or expiries. In practice, most traders delta hedge continuously and manage gamma through position sizing and limits rather than explicit gamma hedging, because trading options to offset gamma introduces its own costs and complexity.

### Can you delta hedge with futures instead of shares?

Yes, and in practice this is common. Index options are almost always delta hedged with futures rather than the underlying basket of stocks, because futures are more liquid, cheaper to trade, and don't require dealing with dividends or borrowing costs. Single-stock options are sometimes hedged with the stock itself and sometimes with single-stock futures where they're available. The principle is identical - you hold a position whose delta offsets the option's delta. The choice between shares and futures comes down to liquidity, cost, and operational convenience.
