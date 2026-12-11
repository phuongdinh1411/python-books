# VWAP Explained: Formula, Uses & VWAP vs TWAP 2026

> Source: [https://www.quantt.co.uk/resources/vwap-explained](https://www.quantt.co.uk/resources/vwap-explained) · Published 2026-07-31 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_What VWAP is, how to compute it with a worked example, why institutions benchmark to it, VWAP execution algorithms, VWAP vs TWAP, and where it fails._

## The Benchmark That Took Over Institutional Trading

The volume-weighted average price has a precise birthday. In 1988, Stephen Berkowitz, Dennis Logue and Eugene Noser published "The Total Cost of Transactions on the NYSE" in the Journal of Finance, and argued that an institution's execution quality should be judged against the average price the whole market paid that day, weighted by volume. Before that paper, most desks compared their fills to the closing price, which is a bit like marking an exam against an answer sheet written after the exam finished.

The idea stuck. Nearly four decades later, VWAP is the default execution benchmark for institutional equity trading, and VWAP algorithms consistently rank among the most heavily used order types in broker algorithm surveys. When a pension fund hands a broker an order for 500,000 shares, the instruction is very often some variant of "work it against VWAP".

At the same time, a completely different crowd uses VWAP for a completely different purpose. Retail and prop day traders treat it as an intraday indicator, a fair-value line that price bounces off or breaks through. Same formula, different job. This guide covers both, but it is worth being clear from the start which one you are dealing with.

---

## What VWAP Actually Is

VWAP is the average price at which an instrument traded over a window, weighting each trade by its size. For a session with trades at prices P and sizes V:

VWAP = sum(P_i \* V_i) / sum(V_i)

That is the whole formula. A 100,000 share trade at 50.00 pulls the average toward 50.00 a thousand times harder than a 100 share trade at the same price. VWAP answers the question "what did the average pound actually pay today?", not "what was the average quoted price?".

Two practical details matter. First, VWAP is almost always anchored to the trading session. It resets at the open and accumulates through the day, which is why an intraday VWAP line starts volatile in the first few minutes and settles down as volume accumulates. Second, when you compute it from bar data rather than individual trades, you approximate each bar's trade price with a typical price, usually (high + low + close) / 3, and weight by the bar's volume. This is an approximation, but with one-minute bars it is normally within a fraction of a basis point of the tick-level figure.

VWAP is a backward-looking, realised quantity. At 2pm you know the session VWAP so far, but the full-day VWAP is not knowable until the close. That single fact drives most of the behaviour of the execution algorithms described below.

---

## A Worked Example

Take a quiet mid-cap stock and five 30-minute bars. The typical prices and volumes are:

| Bar       | Typical price | Volume     | Price x Volume |
|-----------|---------------|------------|----------------|
| 09:30     | 100.00        | 20,000     | 2,000,000      |
| 10:00     | 100.50        | 12,000     | 1,206,000      |
| 10:30     | 100.25        | 8,000      | 802,000        |
| 11:00     | 99.80         | 5,000      | 499,000        |
| 11:30     | 100.10        | 15,000     | 1,501,500      |
| **Total** |               | **60,000** | **6,008,500**  |

VWAP = 6,008,500 / 60,000 = **100.14**.

Note what the weighting did. The simple average of the five prices is 100.13, but the two heaviest bars (the open and the 11:30 bar) traded at 100.00 and 100.10, so the volume-weighted figure is dragged toward where the size actually printed. On a day with a busy open and a heavy close, which is the normal U-shaped intraday volume pattern in equities, VWAP is dominated by those two periods regardless of what price did over lunch.

If you bought 30,000 shares that morning at an average price of 100.05, you beat VWAP by 9 basis points. That number, fill price versus VWAP, is the headline line item on most institutional execution reports.

---

## Why Institutions Benchmark to VWAP

An asset manager who decides to buy a stock has already made the investment decision. The trading desk's job is purely to acquire the position without giving performance away, and someone has to define what "giving performance away" means. VWAP is attractive as that definition for three reasons.

It is fair in an averaging sense. If your fills match VWAP, you paid what the market as a whole paid. No counterparty systematically picked you off, and no trader on your desk gambled on intraday timing with the client's money.

It is hard to manipulate after the fact. Unlike "the price at 3:47pm when we felt the market looked good", VWAP is a mechanical, auditable number computed from the public tape.

And it maps cleanly onto how large orders must be traded anyway. An order for 5% of a day's volume cannot be executed in one print without severe [market impact](market-microstructure-guide.md), so it has to be sliced across the day. If you are slicing across the day regardless, the volume-weighted average is the natural yardstick.

The main rival benchmark is implementation shortfall, proposed by Andre Perold in 1988, the same year as the Berkowitz paper. Shortfall measures slippage against the price at the moment the order was created, which better captures the true cost of delay. Many quantitative desks prefer it. But VWAP survives because it is simple to compute, simple to explain to a client, and simple to write into a broker agreement.

---

## VWAP Execution Algorithms

A VWAP algorithm's task is to make a large parent order's average fill price land as close to the session VWAP as possible. Since VWAP is volume-weighted, the strategy is to trade in proportion to volume: if 8% of the day's volume normally prints in the first half hour, execute roughly 8% of your order in the first half hour.

The core input is a volume curve, an estimate of how the day's volume distributes across time, usually built from 20 to 60 days of history for that specific stock. Equity volume curves are reliably U-shaped: heavy at the open, quiet through the middle, heavy into the close. The algorithm slices the parent order along this curve into child orders, then works each child order over its interval, typically posting passively to earn the [bid-ask spread](bid-ask-spread-explained.md) where possible and crossing it when the schedule falls behind.

Modern implementations add three refinements. They update the schedule intraday, so if actual volume is running 40% above forecast, the algorithm speeds up rather than finishing early relative to the market. They randomise child order timing and size, because a perfectly periodic slicer is trivially detectable by predatory strategies. And they hand the micro-level decisions, which venue, which order type, at what limit price, to a [smart order router](smart-order-routing-guide.md) underneath.

The residual risk is tracking error. A VWAP algorithm following a historical curve on a day when an unexpected 2pm news event concentrates half the volume in one hour will miss the benchmark, sometimes badly. The algorithm guarantees the process, not the outcome.

---

## VWAP vs TWAP

TWAP, the time-weighted average price, is VWAP's simpler sibling. It ignores volume entirely: split the window into equal time slices and trade the same quantity in each. A six-hour TWAP order for 60,000 shares trades roughly 10,000 shares per hour, flat, regardless of what the market is doing.

| Feature | VWAP | TWAP |
|----|----|----|
| Weighting | By traded volume | By time only |
| Schedule shape | Follows the volume curve (U-shaped in equities) | Flat |
| Data needed | Historical and live volume | A clock |
| Best suited to | Liquid instruments with stable volume patterns | Illiquid names, 24-hour markets, spread legs |
| Failure mode | Volume forecast wrong on event days | Trades heavily when the market is empty |
| Detectability | Moderate, mitigated by randomisation | High if slices are not randomised |

The rule of thumb: use VWAP where volume patterns are informative, use TWAP where they are not. A FTSE 100 stock has a dependable intraday volume shape, so following it reduces impact. A small-cap that trades by appointment, or a crypto pair trading around the clock with no meaningful session structure, has no stable curve worth following, and a flat schedule is more honest.

TWAP also appears where predictability across legs matters more than impact on each leg, for example when two legs of a spread must execute at matched rates. Its weakness is symmetrical: because it ignores volume, a TWAP order in a quiet period can briefly become most of the market, exactly the situation slicing was meant to avoid.

---

## Indicator or Benchmark: Two Different Jobs

The institutional use of VWAP is measurement. Nobody at a long-only fund believes VWAP predicts anything; it is a ruler for grading execution after the fact.

The retail day-trading use is different in kind. There, VWAP is drawn on the chart as a live line and treated as intraday fair value: price above VWAP reads as buyers in control, price below as sellers in control, and the line itself as support or resistance. Some traders add bands at one or two standard deviations of price around VWAP and trade [mean reversion](mean-reversion-trading-guide.md) back toward the line.

There is a real mechanism underneath the folklore, and it is the institutional flow itself. Because billions of pounds of orders are benchmarked to VWAP, execution algorithms genuinely do adjust behaviour relative to it, buying more willingly below the line and easing off above it. That makes VWAP one of the few technical levels with an identifiable economic reason to matter. It does not make touching the line a trading signal on its own. Backtests of naive VWAP-bounce rules degrade quickly once realistic costs are applied, and the level means little in names where institutional participation is thin.

Keep the two uses separate. When an execution trader says "we beat VWAP by 4 basis points" and a day trader says "it reclaimed VWAP", they are using one acronym for two unrelated claims.

---

## Computing VWAP in Python

From minute-bar OHLCV data, a session-anchored VWAP is a few lines of pandas. The essential detail is grouping by date so the accumulation resets each session.

``` python
import pandas as pd

def add_vwap(bars: pd.DataFrame) -> pd.DataFrame:
    """Add a running session VWAP column to minute-bar OHLCV data.

    Expects a DatetimeIndex and columns: high, low, close, volume.
    """
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3
    pv = typical * bars["volume"]

    session = bars.index.date  # reset the accumulation daily
    bars["vwap"] = (
        pv.groupby(session).cumsum()
        / bars["volume"].groupby(session).cumsum()
    )
    return bars

bars = pd.read_csv("stock_1min.csv", index_col=0, parse_dates=True)
bars = add_vwap(bars)
print(bars[["close", "vwap"]].tail())
```

Watch two traps. Zero-volume bars make the early denominator fragile in thin names, so drop them or forward-fill carefully. And decide explicitly whether pre-market prints belong in the session; most equity conventions anchor VWAP at the regular-hours open, and mixing conventions makes your numbers incomparable with everyone else's. The broader toolkit for this kind of work is covered in our [Python for finance guide](python-for-finance-guide.md).

---

## Where VWAP Breaks Down

VWAP has well-known failure modes, and every serious desk designs around them.

**It can be gamed by the people it measures.** A broker guaranteed to beat VWAP has an incentive to trade ahead of the benchmark rather than in the client's interest: front-load the order, and if the price then rises, the remaining schedule drags VWAP up past your early fills. The order "beat VWAP" while moving the market against the client. This is why sophisticated clients monitor reversion after their orders complete, not just the headline VWAP slippage.

**It is self-referential for large orders.** If your order is 30% of the day's volume, you are a large part of the VWAP you are being measured against. Matching the benchmark becomes nearly automatic and tells you almost nothing about the impact you caused. Implementation shortfall is the better lens at that size.

**Low-volume names break the machinery.** The volume curve of a stock that trades 40,000 shares a day is statistical noise, and a handful of prints can swing the session VWAP by tens of basis points. Slicing along a fictional curve adds cost rather than removing it.

**The closing auction is a structural hole.** In European and US equities, the closing auction routinely accounts for 10% or more of daily volume, printed at a single price at a single moment. A VWAP algorithm must decide how much of the order to hold back for the auction: too little and it misses a huge chunk of the volume weight, too much and it carries hours of price risk waiting for one print. On index rebalance days, when the auction share is far higher, the "average price over the day" framing quietly stops describing how the market actually trades.

None of this makes VWAP useless. It makes it a benchmark with a domain of validity: liquid instruments, moderate order sizes, ordinary days. Inside that domain it remains the common language of execution quality. Outside it, treat the number with suspicion.

The formula is one line. Knowing when the number means something is the actual skill.
