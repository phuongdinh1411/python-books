# Covered Call Strategy: How It Works & When to Use It 2026

> Source: [https://www.quantt.co.uk/resources/covered-call-strategy-guide](https://www.quantt.co.uk/resources/covered-call-strategy-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to the covered call strategy - how it works, when to use it, the payoff profile, strike selection, and a Python implementation for analysing covered call positions._

## What Is a Covered Call?

A covered call is an options strategy where you own shares of an underlying asset and sell (write) a call option against those shares to collect premium income. It's one of the most widely used income-generating strategies in options trading, favoured by investors who hold a neutral to mildly bullish view on a stock they already own.

The mechanics are straightforward. You hold at least 100 shares of a stock (one standard options contract covers 100 shares), and you sell one call option at a strike price above the current market price. In return, you receive the option premium upfront. If the stock stays below the strike price at expiry, the call expires worthless, you keep the premium, and you still own your shares. If the stock rises above the strike, the call buyer exercises the option, and you sell your shares at the strike price - keeping the premium but giving up any gains beyond that level.

The "covered" part of the name is important. Because you already own the underlying shares, your obligation to deliver them if the option is exercised is fully backed. This distinguishes the covered call from a naked call, where you sell a call without owning the shares and face theoretically unlimited risk if the stock rallies. Writing covered calls is considered a conservative strategy, and most brokerages approve it even for accounts with basic options permissions.

In 2026, covered calls remain one of the most popular strategies for retail investors and institutional portfolio managers alike. Pension funds, endowments, and income-focused ETFs all use systematic covered call writing as a way to generate yield on equity holdings.

---

## The Covered Call Payoff

The covered call payoff profile has capped upside, full downside exposure (offset slightly by the premium received), and a breakeven point below the stock's purchase price. It behaves like a short put at expiry - a fact that follows directly from put-call parity.

At expiry, the position's value depends on where the stock finishes relative to the strike price:

- **Stock below the strike:** The call expires worthless. You keep the premium and still own the shares. Your profit or loss depends on the stock's price relative to your purchase price, plus the premium received.
- **Stock at the strike:** Same outcome - the call expires worthless (or is exercised for zero intrinsic value). You keep both the shares and the premium.
- **Stock above the strike:** The call is exercised. You sell your shares at the strike price. Your total return is capped at the strike price minus your purchase price, plus the premium received.

The payoff at expiry for a covered call where you bought the stock at price $S_0$, sold a call with strike $K$, and received premium $C$ is:

$$
\text{Profit} = \min(S_T, K) - S_0 + C
$$

Where $S_T$ is the stock price at expiry. The $\min(S_T, K)$ term captures the capped upside - you receive either the stock's value or the strike price, whichever is lower.

The breakeven price is:

$$
\text{Breakeven} = S_0 - C
$$

Below this level, the position loses money. The premium received acts as a small cushion - it lowers your effective cost basis but doesn't protect you against a significant decline.

| Scenario | Stock at Expiry | Call Outcome | Net Profit |
|----|----|----|----|
| Stock drops significantly | Well below strike | Expires worthless | Loss on shares, partially offset by premium |
| Stock drops slightly | Below strike | Expires worthless | Small loss or breakeven, premium helps |
| Stock stays flat | Near purchase price | Expires worthless | Profit equal to premium received |
| Stock rises to strike | At strike | Expires worthless | Premium + appreciation to strike |
| Stock rallies past strike | Above strike | Exercised | Capped at strike - purchase price + premium |

The payoff diagram looks like a diagonal line rising from the lower left, which then flattens into a horizontal line at the maximum profit level once the stock price exceeds the strike. For more on how the [Greeks affect option positions](greeks-and-volatility-in-options.md) like these, see our dedicated guide.

---

## When to Use Covered Calls

Use covered calls when you have a neutral to mildly bullish outlook on a stock you already own and want to generate income while you wait. The strategy works best in low-to-moderate volatility environments where the stock is unlikely to make a large move in either direction.

**Income generation on existing holdings.** The primary use case. If you hold shares in a stable, dividend-paying company and don't expect significant price appreciation in the near term, writing calls against those shares generates additional yield. The premium income supplements dividends and can meaningfully improve total returns over time.

**Reducing cost basis.** Every premium you collect effectively lowers the price you paid for the stock. If you bought shares at \$50 and collect \$2 in premium each month by writing covered calls, after six months you've reduced your effective cost basis to \$38 - even if the stock hasn't moved. This makes the position more resilient to declines.

**Mild bullish view.** Covered calls work best when you think the stock will drift sideways or rise gently. If you're strongly bullish, the strategy penalises you by capping your upside. If you're bearish, you should be reducing the position rather than writing calls against it. The sweet spot is that middle ground where you're happy to hold the stock but don't expect fireworks.

**High implied volatility.** When [implied volatility](implied-volatility-explained.md) is elevated, call premiums are richer. This means you collect more income for the same obligation. Periods of market uncertainty often create attractive covered call opportunities because the fear premium inflates option prices beyond what realised volatility is likely to deliver.

**Willingness to sell at the strike.** This is the psychological check. Before writing a covered call, ask yourself: "Am I genuinely comfortable selling these shares at this strike price?" If the answer is no, pick a higher strike or skip the trade entirely. The worst outcome emotionally is watching a stock you love rally 30% after you capped your upside at 5%.

---

## Step-by-Step Covered Call Example

Here's a concrete covered call example that walks through every scenario. This is the classic textbook setup using round numbers.

**The setup:**

- Buy 100 shares of XYZ at \$50 per share (total cost: \$5,000)
- Sell 1 call option with a \$55 strike, 30 days to expiry, for \$2.00 per share (\$200 total premium received)

**Key levels:**

- Maximum profit: (\$55 - \$50) + \$2 = **\$7 per share (\$700 total)** - occurs at any price at or above \$55
- Breakeven: \$50 - \$2 = **\$48 per share** - the premium lowers your effective purchase price
- Maximum loss: Theoretically \$48 per share if the stock goes to zero (your \$50 cost minus the \$2 premium)

**Scenario 1: Stock finishes at \$45 (below breakeven)**

The call expires worthless. You keep the \$200 premium. But the shares are now worth \$4,500, a \$500 unrealised loss. Net position: -\$500 + \$200 = **-\$300 loss.** Without the covered call, you'd be down \$500 - the premium reduced the damage by \$200.

**Scenario 2: Stock finishes at \$50 (unchanged)**

The call expires worthless. You keep the \$200 premium. The shares are worth exactly what you paid. Net position: **+\$200 profit.** This is the covered call doing exactly what it's designed to do - generating income on a flat stock.

**Scenario 3: Stock finishes at \$53 (between purchase price and strike)**

The call expires worthless (the stock is below the \$55 strike). You keep the \$200 premium. The shares have appreciated by \$300. Net position: \$300 + \$200 = **+\$500 profit.** This is the ideal outcome - appreciation plus premium income.

**Scenario 4: Stock finishes at \$55 (at the strike)**

The call expires at-the-money (technically it could go either way, but assume it expires worthless or is exercised for zero intrinsic value). You keep the premium and the shares. Net position: \$500 appreciation + \$200 premium = **+\$700 profit.** This is the maximum profit level.

**Scenario 5: Stock finishes at \$65 (well above the strike)**

The call is exercised. You sell your shares at \$55, regardless of the market price. You keep the \$200 premium. Net position: (\$55 - \$50) + \$2 = **+\$700 profit.** But if you hadn't written the call, you'd have made \$1,500 (a \$15 gain on 100 shares). The opportunity cost is \$800 - the price of the income strategy.

| Stock at Expiry | Share P&L | Premium | Call Outcome | Net Profit | Without Call |
|-----------------|-----------|---------|--------------|------------|--------------|
| \$40            | -\$1,000  | +\$200  | Worthless    | -\$800     | -\$1,000     |
| \$45            | -\$500    | +\$200  | Worthless    | -\$300     | -\$500       |
| \$48            | -\$200    | +\$200  | Worthless    | \$0        | -\$200       |
| \$50            | \$0       | +\$200  | Worthless    | +\$200     | \$0          |
| \$53            | +\$300    | +\$200  | Worthless    | +\$500     | +\$300       |
| \$55            | +\$500    | +\$200  | Exercised    | +\$700     | +\$500       |
| \$60            | +\$500    | +\$200  | Exercised    | +\$700     | +\$1,000     |
| \$65            | +\$500    | +\$200  | Exercised    | +\$700     | +\$1,500     |

The table makes the trade-off clear. The covered call outperforms the naked stock position when the stock drops, stays flat, or rises modestly. It underperforms when the stock rallies strongly past the strike.

---

## Strike Selection: ATM vs OTM

Strike selection is the most important decision in covered call writing. It determines the balance between premium income (downside protection) and upside participation. There's no universally correct answer - it depends on your outlook, risk tolerance, and income goals.

**At-the-money (ATM) strikes** offer the highest premium but cap your upside at the current price. An ATM covered call on a \$50 stock might collect \$3.50 in premium but means you're agreeing to sell at \$50. You're essentially saying: "I don't expect this stock to go up, and I'd like to get paid for holding it." ATM calls provide the most downside cushion but zero room for appreciation.

**Slightly out-of-the-money (OTM) strikes** are the most common choice. A \$55 call on a \$50 stock gives you room for 10% appreciation while still collecting meaningful premium. This is the standard covered call trade-off: some income, some upside room, some protection. Most systematic covered call strategies write calls 2-5% out of the money.

**Deep out-of-the-money strikes** collect less premium but allow for significant upside participation. A \$60 call on a \$50 stock might only generate \$0.80 in premium, but the stock can rally 20% before your gains are capped. This approach suits investors who are genuinely bullish but want a small income kicker.

| Strike Choice | Premium | Upside Cap | Downside Protection | Best For |
|----|----|----|----|----|
| ATM (\$50 on \$50 stock) | Highest | None | Most | Income maximisation, flat outlook |
| Near OTM (\$55 on \$50 stock) | Moderate | 10% upside | Moderate | Balanced approach, mild bull view |
| Far OTM (\$60 on \$50 stock) | Lowest | 20% upside | Least | Bullish holders wanting small income boost |

**Delta as a guide.** Many professional covered call writers use option delta to select strikes. A 30-delta call (roughly 30% probability of finishing in-the-money) is a popular choice - it balances premium and upside. Lower delta (15-20) gives more upside room; higher delta (40-50) generates more premium. The delta represents the market's implied probability that the option will be exercised, so it's a useful shorthand for how aggressively you're capping your gains.

**Expiry selection also matters.** Shorter-dated options (weekly or monthly) have faster time decay, which benefits the call seller. However, they require more frequent management and incur more transaction costs. Longer-dated options (45-60 days) collect more total premium per trade but have slower daily theta decay. Many systematic strategies use 30-45 day cycles, rolling the position each month. For more on how these pricing dynamics work, see our guide to [option pricing models](option-pricing-models-explained.md).

---

## Covered Call in Python

Here's a Python implementation that calculates the covered call payoff, plots the diagram, and compares different strike choices side by side.

``` python
import numpy as np
import matplotlib.pyplot as plt

def covered_call_profit(S_T, S_0, K, premium):
    """Calculate profit/loss for a covered call position."""
    stock_pnl = S_T - S_0
    call_pnl = np.where(S_T > K, -(S_T - K), 0) + premium
    return stock_pnl + call_pnl

# --- Trade parameters ---
S_0 = 50        # purchase price
K = 55          # strike price
premium = 2.00  # premium received per share

# --- Price range for analysis ---
stock_prices = np.linspace(30, 75, 500)

# --- Calculate payoffs ---
cc_profit = covered_call_profit(stock_prices, S_0, K, premium)
stock_only = stock_prices - S_0

# --- Key metrics ---
max_profit = (K - S_0) + premium
breakeven = S_0 - premium

print(f"Stock purchase price:  ${S_0:.2f}")
print(f"Strike price:          ${K:.2f}")
print(f"Premium received:      ${premium:.2f}")
print(f"Maximum profit:        ${max_profit:.2f} per share")
print(f"Breakeven:             ${breakeven:.2f}")
print(f"Upside cap:            {((K - S_0) / S_0) * 100:.1f}%")
print(f"Downside cushion:      {(premium / S_0) * 100:.1f}%")

# --- Payoff table ---
check_prices = [40, 45, 48, 50, 52, 53, 55, 58, 60, 65, 70]
print("\nStock Price | CC Profit | Stock Only | Difference")
print("-" * 52)
for p in check_prices:
    cc = covered_call_profit(np.array([p]), S_0, K, premium)[0]
    so = p - S_0
    diff = cc - so
    print(f"  ${p:>5.2f}    |  {cc:>+7.2f}  |  {so:>+7.2f}  |  {diff:>+7.2f}")

# --- Plot: covered call vs stock only ---
fig, axes = plt.subplots(1, 2, figsize=(14, 6))

ax1 = axes[0]
ax1.plot(stock_prices, cc_profit, color="#2563eb", linewidth=2,
         label="Covered Call")
ax1.plot(stock_prices, stock_only, color="#9ca3af", linewidth=1.5,
         linestyle="--", label="Stock Only")
ax1.axhline(y=0, color="grey", linestyle="-", alpha=0.3)
ax1.axvline(x=K, color="#ef4444", linestyle="--", alpha=0.4,
            label=f"Strike = ${K}")
ax1.axvline(x=breakeven, color="#f59e0b", linestyle="--", alpha=0.4,
            label=f"Breakeven = ${breakeven}")
ax1.fill_between(stock_prices, cc_profit, 0,
                 where=(cc_profit > 0), alpha=0.1, color="#2563eb")
ax1.set_xlabel("Stock Price at Expiry", fontsize=12)
ax1.set_ylabel("Profit / Loss per Share ($)", fontsize=12)
ax1.set_title("Covered Call Payoff Diagram", fontsize=14)
ax1.legend(fontsize=10)
ax1.grid(True, alpha=0.3)

# --- Plot: compare three strike choices ---
strikes = [50, 55, 60]
premiums = [3.50, 2.00, 0.80]
colours = ["#ef4444", "#2563eb", "#22c55e"]
labels = [f"ATM K=${k} (prem=${p})" for k, p in zip(strikes, premiums)]

ax2 = axes[1]
for k, p, c, lbl in zip(strikes, premiums, colours, labels):
    profit = covered_call_profit(stock_prices, S_0, k, p)
    ax2.plot(stock_prices, profit, color=c, linewidth=2, label=lbl)

ax2.plot(stock_prices, stock_only, color="#9ca3af", linewidth=1.5,
         linestyle="--", label="Stock Only")
ax2.axhline(y=0, color="grey", linestyle="-", alpha=0.3)
ax2.set_xlabel("Stock Price at Expiry", fontsize=12)
ax2.set_ylabel("Profit / Loss per Share ($)", fontsize=12)
ax2.set_title("Strike Comparison: ATM vs OTM", fontsize=14)
ax2.legend(fontsize=10)
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("covered_call_payoff.png", dpi=150)
plt.show()
```

The left panel shows the classic covered call payoff versus holding the stock alone. The right panel compares three different strike choices on the same stock - you can see how the ATM call (red) provides the most downside cushion but caps gains immediately, while the far OTM call (green) barely adjusts the stock-only curve but adds a small income buffer.

Try adjusting the premium values to match real market quotes for your target stock. The `covered_call_profit` function is vectorised with NumPy, so it handles arrays of prices efficiently for backtesting or scenario analysis.

---

## Covered Calls on ETFs

Covered calls on broad market ETFs like SPY (S&P 500) and QQQ (Nasdaq 100) are among the most popular applications of the strategy. ETFs offer high liquidity, tight option spreads, and diversified exposure - all of which reduce the individual stock risks that can make single-name covered calls tricky.

The CBOE S&P 500 BuyWrite Index (BXM) tracks the performance of a systematic covered call strategy on the S&P 500 - buying the index and writing monthly at-the-money call options. Since its inception, the BXM has delivered lower returns than the S&P 500 during strong bull markets but has shown lower volatility and smaller drawdowns. Over full market cycles that include both rallies and pullbacks, the risk-adjusted returns have been competitive.

**Why ETFs work well for covered calls:**

- **Diversification** removes single-stock event risk (earnings surprises, management changes, lawsuits)
- **High options liquidity** means tight bid-ask spreads, reducing execution costs
- **Weekly options availability** allows flexible expiry selection
- **Lower volatility** than individual stocks means less chance of being called away on a sudden spike

In 2026, popular ETF covered call targets include SPY, QQQ, IWM (Russell 2000), EFA (international developed markets), and sector-specific ETFs like XLF (financials) and XLE (energy). UK investors may prefer writing covered calls on FTSE 100 index options or ETFs tracking UK equities, where the strategy can supplement dividend income.

---

## Covered Call ETFs

For investors who want covered call exposure without managing the positions themselves, several ETFs run systematic covered call strategies. These funds hold the underlying shares and continuously write options, distributing the premium income as yield.

| ETF | Underlying | Strategy | Approximate Yield (2026) | Expense Ratio |
|----|----|----|----|----|
| QYLD | Nasdaq 100 (QQQ) | Monthly ATM calls | 10-12% | 0.60% |
| JEPI | S&P 500 (diversified) | ELNs + OTM calls | 7-9% | 0.35% |
| XYLD | S&P 500 (SPY) | Monthly ATM calls | 9-11% | 0.60% |
| DIVO | Large-cap US equities | Selective OTM calls | 4-5% | 0.55% |
| JEPQ | Nasdaq 100 | ELNs + OTM calls | 8-10% | 0.35% |

**QYLD** writes at-the-money calls on the Nasdaq 100 every month. It generates the highest yield but sacrifices virtually all upside - if the Nasdaq rallies, QYLD captures almost none of it. Over long periods, total returns have lagged the index significantly despite the high income.

**JEPI** takes a different approach, using equity-linked notes (ELNs) and out-of-the-money calls on the S&P 500. It retains more upside potential than QYLD while still generating substantial yield. JEPI has become one of the most popular income ETFs in 2026 due to this balance.

**DIVO** is the most selective - it only writes calls on individual stocks within its portfolio when the managers see attractive premium, rather than systematically writing every month. This means lower yield but better total return potential over full cycles.

The key trade-off across all covered call ETFs is the same: higher yield means more capped upside. Investors should look at total return (price appreciation plus distributions) rather than yield alone when evaluating these products.

---

## Risks and Limitations

The covered call is often described as conservative, and while it's certainly less risky than many options strategies, it carries real trade-offs that you should understand before writing your first call.

**Opportunity cost is the biggest risk.** If you write a \$55 call and the stock jumps to \$80, you still sell at \$55. The \$25 per share you missed dwarfs the \$2 premium you collected. This isn't a theoretical concern - in strong bull markets, systematic covered call strategies consistently underperform buy-and-hold. The BXM index has trailed the S&P 500 in most years where the index returned more than 15%.

**Full downside exposure remains.** The premium provides a small cushion, but if the stock drops 40%, you're down roughly 36% (after netting the premium). The covered call does not protect against crashes - it's an income strategy, not a hedging strategy. If you want actual downside protection, you need to buy puts (a collar strategy) or reduce your position size.

**Assignment risk.** American-style options can be exercised at any time before expiry. If your stock goes ex-dividend and the call you sold is in-the-money, the call buyer may exercise early to capture the dividend. This forces you to sell your shares, potentially at an inconvenient time. While early assignment is rare when there's significant time value remaining in the option, it becomes more common as expiry approaches and time value erodes.

**Tax complications.** Getting called away (having your shares assigned) triggers a taxable event. If you've held the shares for years with significant unrealised gains, assignment forces you to realise those gains and pay capital gains tax. This is a real cost that's easy to overlook when calculating covered call returns.

**Psychological difficulty.** Watching a stock rally past your strike is painful, even though you knew it was possible when you entered the trade. Many investors find it harder to cope with "missed gains" than with actual losses. If this describes you, covered calls might cause more stress than they're worth.

---

## Covered Calls vs Other Income Strategies

The covered call isn't the only way to generate income from options. Here's how it compares to other popular approaches, each of which represents a different way to [sell volatility premium](selling-volatility-premium.md).

| Feature | Covered Call | Cash-Secured Put | Iron Condor |
|----|----|----|----|
| Market view | Neutral to mildly bullish | Bullish (want to buy lower) | Range-bound |
| Capital required | Full share purchase | Cash to buy shares if assigned | Margin for spread width |
| Max profit | Strike - purchase + premium | Premium received | Net credit received |
| Max loss | Purchase price - premium (stock to zero) | Strike price - premium (stock to zero) | Spread width - credit |
| Upside participation | Capped at strike | None (no shares held) | None |
| Downside risk | Full (minus premium) | Full (minus premium) | Limited to spread width |
| Complexity | Low | Low | Medium |
| Best for | Existing shareholders | Investors wanting to buy at a discount | Active options traders |

**Covered call vs cash-secured put.** These are synthetically equivalent positions (put-call parity again). Selling a cash-secured put at a \$55 strike produces the same payoff profile as a covered call with a \$55 strike on a stock purchased at \$55. The difference is practical: covered calls start with share ownership, while cash-secured puts start with cash. Many income investors rotate between the two - writing puts when they want to acquire shares at a lower price, then switching to covered calls once they own the shares.

**Covered call vs iron condor.** An iron condor sells both a put spread and a call spread, creating a range-bound income strategy with limited risk on both sides. Unlike the covered call, the iron condor doesn't require share ownership and has defined maximum loss. It's a more capital-efficient income strategy but requires active management and more options knowledge. For more on multi-leg structures, see our guide to the [butterfly spread](butterfly-spread-explained.md), which shares some structural similarities.

**Covered call vs collar.** A collar adds a protective put below the stock price to the covered call structure. You own the stock, sell a call for income, and buy a put for protection. The put costs money, which reduces or eliminates the net premium received, but you get genuine downside protection. Collars are popular among executives hedging concentrated stock positions or investors protecting large unrealised gains.

---

## Tax Implications

Tax treatment of covered calls varies by jurisdiction and the specific circumstances of the trade. This is a summary of the general principles - consult a tax adviser for your specific situation.

**Premium income.** When you sell a call option, the premium is not immediately taxable in most jurisdictions. It becomes a short-term capital gain if the option expires worthless. If the option is exercised, the premium is added to the sale proceeds of the shares.

**Assignment and capital gains.** If your covered call is exercised, you sell your shares at the strike price. The gain or loss is calculated as: strike price + premium received - cost basis of the shares. In the UK, this would be subject to Capital Gains Tax at the applicable rate (as of 2026, 18% for basic-rate taxpayers and 24% for higher-rate taxpayers on gains above the annual exempt amount).

**Holding period considerations.** In some tax regimes (notably the US), writing an in-the-money covered call can suspend the holding period for the underlying shares, potentially converting a long-term capital gain into a short-term one. This matters because short-term gains are taxed at higher rates.

**Rolling positions.** Closing one covered call and opening another (rolling) creates a separate taxable event for each leg. The closed call generates a short-term gain or loss, and the new call starts a fresh position.

The tax efficiency of covered calls depends heavily on your individual circumstances. For strategies focused on [selling premium](selling-volatility-premium.md) systematically, understanding the tax treatment is essential to calculating true after-tax returns.

---

## Frequently Asked Questions

### Is a covered call a bullish or bearish strategy?

A covered call is a neutral to mildly bullish strategy. You want the stock to stay flat or rise gently toward the strike price, but not blast through it. If you're strongly bullish, the covered call's capped upside works against you. If you're bearish, you shouldn't be holding the stock in the first place - the small premium won't offset a large decline. The ideal scenario is a stock that inches up to the strike by expiry, giving you both price appreciation and premium income.

### How much can you lose on a covered call?

Your maximum loss on a covered call is the stock's purchase price minus the premium received - which would occur if the stock dropped to zero. In practice, this means you're exposed to the full downside of owning the stock, with only a small cushion from the premium. For example, if you buy shares at \$50 and receive \$2 in premium, your worst-case loss is \$48 per share. The covered call does not protect against significant declines.

### What happens if the stock price goes above the strike?

If the stock finishes above the strike price at expiry, the call option is exercised and you sell your shares at the strike price. You keep the premium regardless. Your total profit is capped at the strike price minus your purchase price plus the premium received. You miss out on any appreciation above the strike - this is the opportunity cost of the strategy. For example, if you sold a \$55 call and the stock finishes at \$70, you sell at \$55 and miss the extra \$15 per share.

### Can you write covered calls on shares you already own?

Yes, and this is actually the most common use case. Most covered call writing is done by investors who already hold shares and want to generate additional income from those holdings. You don't need to buy the shares specifically to write covered calls - any shares you own in sufficient quantity (at least 100 shares per contract) can serve as the cover for the short call. Just ensure you're comfortable potentially selling at the strike price.

### How often should you write covered calls?

Most systematic covered call strategies write new calls on a monthly cycle - selling 30-day options and letting them expire or rolling them before expiry. Some traders prefer weekly options for faster theta decay, while others use 45-60 day options for higher total premium per trade. The right frequency depends on your transaction costs, tax situation, and how actively you want to manage the position. Monthly cycles offer a good balance of income and manageable workload for most investors in 2026.

### What is the difference between a covered call and a buy-write?

A buy-write is a covered call initiated simultaneously - you buy the shares and sell the call in a single combined order. A covered call, in general usage, refers to selling a call against shares you already own. The payoff is identical; the difference is just the timing and execution. The CBOE BuyWrite Index (BXM) tracks the performance of simultaneously purchasing S&P 500 stocks and writing monthly at-the-money calls. In practice, "covered call" and "buy-write" are often used interchangeably.
