# Order Flow Trading: How It Works & Why Quants Use It 2026

> Source: [https://www.quantt.co.uk/resources/order-flow-trading-guide](https://www.quantt.co.uk/resources/order-flow-trading-guide) · Published 2026-08-06 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_What order flow trading is, how book imbalance and toxicity measures predict short-term moves, the quant vs retail versions, and where the edge breaks down._

## The Tape Knew First

At around 2:32pm on 6 May 2010, a large sell algorithm began working an order for 75,000 E-mini S&P 500 futures contracts, roughly \$4.1 billion of notional. Within 20 minutes the Dow had fallen nearly 1,000 points and snapped most of the way back. The [Flash Crash](flash-crash-of-2010-explained.md) became the most studied half hour in market history, and one finding stood out. David Easley, Marcos Lopez de Prado and Maureen O'Hara showed that their order flow toxicity measure, VPIN, had been climbing for hours before prices broke.

Price told you nothing until it was too late. The composition of the trading, who was hitting bids, who was lifting offers, how one-sided the flow had become, was carrying information all morning.

That is the core claim of order flow trading: the sequence and aggressiveness of orders contains information that the price chart alone does not. It is an old idea, tape reading with better mathematics, and it now sits at the centre of how market makers, high-frequency firms and short-horizon quants see markets.

---

## What Order Flow Actually Is

Modern markets run on limit order books. Passive traders post limit orders that rest in the book; aggressive traders send marketable orders that consume them. Every trade therefore has an aggressor side. If a trade prints at the ask, a buyer crossed the spread to get filled: aggressive buying. At the bid, aggressive selling. Classifying prints this way and summing them gives signed order flow, and the running total of buy volume minus sell volume is often called delta.

The second raw ingredient is the state of the book itself: how much resting size sits at and near the best bid versus the best ask. The normalised version is book imbalance:

I = (Q_bid - Q_ask) / (Q_bid + Q_ask)

where Q_bid and Q_ask are the resting quantities at the top of the book. I runs from -1 (all the size on the offer) to +1 (all the size on the bid).

Order flow analysis is the study of these two streams, the trades and the book, and of the mechanical link between them: prices move when one side's aggression eats through the other side's resting liquidity. That link is the subject of [market microstructure](market-microstructure-guide.md), and order flow trading is essentially applied microstructure.

---

## Order Flow vs Price Action

Price action analysis works from the output: candles, levels, patterns in the price series. Order flow works from the input, the buying and selling that produced the price. The distinction matters because very different flows can produce the same candle.

A stock closes flat on heavy volume. The chart shows a doji. The tape might show 70% of that volume as aggressive buying that was absorbed by one enormous passive seller at the offer, which is not neutral at all: when that seller finishes or pulls the order, the path of least resistance is up. Price action compresses this information away; order flow keeps it.

The cost of the extra information is data and horizon. Bar data is enough for price action, while order flow needs trades with aggressor classification and ideally full depth-of-book data, and its predictive content decays over seconds to minutes, occasionally hours, rather than days. Order flow is not a rival theory of markets to price action. It is a higher-resolution instrument with a shorter range.

---

## The Quant Version

Institutional order flow work is statistical. Three families of tools dominate.

**Order flow imbalance signals.** Rama Cont, Arseniy Kukanov and Sasha Stoikov showed in a 2014 paper that short-horizon price changes are, to a good approximation, a linear function of order flow imbalance: the net of arriving buy-side liquidity demand and supply at the top of the book. The relationship is one of the most reproducible in microstructure, and OFI-style features remain bread-and-butter inputs to short-horizon prediction models at trading firms.

**Toxicity measures.** VPIN (volume-synchronised probability of informed trading) buckets volume rather than time and measures how one-sided each bucket is. Persistent one-sidedness suggests informed traders are active, which is exactly when providing liquidity is dangerous. Market makers use toxicity estimates to widen quotes or reduce size before they get run over.

**Queue position.** For a passive order at a given price, the expected value of a fill depends heavily on where it sits in the FIFO queue. Front-of-queue fills happen because normal two-way flow reached you; back-of-queue fills disproportionately happen because the level is being swept, meaning you were filled precisely when you did not want to be. Sophisticated passive execution is substantially queue management, and it is a large part of why [high-frequency trading](high-frequency-trading-guide.md) firms invest so much in speed.

The retail version of order flow lives in footprint charts, cumulative delta and volume profile. The underlying quantities are the same, aggressor-signed volume aggregated in various ways, and the good retail tools are genuinely measuring them. The difference is method: a footprint chart is read by eye, one instrument at a time, while a quant desk fits the same signal statistically across thousands of instruments with explicit cost models. The retail reading is not wrong; it is unquantified.

---

## A Worked Example: Book Imbalance and Drift

Suppose the top of the book in a liquid future shows 900 contracts bid at 4500.00 and 300 offered at 4500.25:

I = (900 - 300) / (900 + 300) = +0.50

The intuition for why this predicts anything: for the price to tick down, someone must trade through or cancel 900 contracts of bids; for it to tick up, only 300 contracts of offers need to go. If arriving aggression is even roughly symmetric, the ask side exhausts first. The next mid-price move is more likely up than down, and empirically the relationship between imbalance and the direction of the next move is strong, monotonic and present in essentially every liquid order-driven market.

Put concrete numbers on it. Suppose that, unconditionally, the next mid move in this contract is up 50% of the time, and that conditioning on I \> 0.5 shifts that to 58%. An eight-point edge on a move worth one tick of 0.25, or \$12.50 in the E-mini, sounds enormous. Now subtract reality: to monetise it aggressively you cross a spread costing half a tick plus fees, which consumes the entire edge and more. To monetise it passively you must already be near the front of the bid queue, which is a speed and queue-position game, not an analysis game.

This is the recurring shape of order flow signals: statistically real, economically thin, and captured mostly by whoever has the best costs and the best queue position. The signal is genuinely there. The margin is in the plumbing.

---

## Why Market Makers Care: Adverse Selection

A [market maker](market-making-guide.md) earns the [bid-ask spread](bid-ask-spread-explained.md) on balanced, uninformed flow and loses on informed flow: every fill from a trader who knows something is a position taken at exactly the wrong moment. This is adverse selection, and managing it is most of the job.

Order flow measures are the market maker's early-warning system. If flow in a name turns persistently one-sided, if trade sizes creep up, if fills keep arriving just before the price moves against the inventory, the rational responses are to widen the quote, shrink displayed size, or skew prices to lean away from the toxic side. Glosten and Milgrom formalised this logic back in 1985: the spread exists in large part because some counterparties are informed, and the more informed the flow, the wider the spread must be.

This is why order flow analysis is not optional for liquidity providers. Directional traders use order flow to find edge; market makers use it to avoid being the edge.

---

## Tools and Data

The minimum viable stack is a trades feed with aggressor classification, which most modern venues provide directly (where they do not, the standard fallback is the tick rule: a trade at or above the ask is a buy, at or below the bid a sell). Level 2 data, the visible depth of the order book, unlocks imbalance and queue features. The gold standard is full order-by-order data such as Nasdaq TotalView-ITCH, from which you can reconstruct the book exactly and track individual orders through the queue.

A simple and surprisingly strong feature is the Cont-Kukanov-Stoikov order flow imbalance built from level 1 quote updates alone:

``` python
import numpy as np
import pandas as pd

def order_flow_imbalance(q: pd.DataFrame) -> pd.Series:
    """OFI of Cont, Kukanov and Stoikov (2014) from L1 quotes.

    Expects columns: bid, ask, bid_size, ask_size, one row per
    quote update. Positive OFI = net buying pressure.
    """
    db, da = q["bid"].diff(), q["ask"].diff()

    bid_flow = np.where(db > 0, q["bid_size"],
               np.where(db < 0, -q["bid_size"].shift(),
                        q["bid_size"].diff()))
    ask_flow = np.where(da < 0, -q["ask_size"],
               np.where(da > 0, q["ask_size"].shift(),
                        -q["ask_size"].diff()))

    return pd.Series(bid_flow + ask_flow, index=q.index).fillna(0.0)

ofi = order_flow_imbalance(quotes).resample("10s").sum()
# Regress next-interval mid returns on ofi to estimate price impact
```

Aggregated over 10-second buckets and regressed against contemporaneous mid-price changes, this single feature typically explains a large share of short-horizon price variance in liquid names. Few features in finance give you that much from four columns of data.

---

## Where Order Flow Trading Breaks Down

The honest caveats section, because order flow attracts more mythology than almost any other trading topic.

**The edge is crowded at the fast end.** Every serious market-making and HFT firm computes imbalance, signed flow and toxicity. At the sub-second horizon you are competing on [latency](latency-arbitrage-explained.md), co-location and queue position against firms that have spent a decade and nine figures on exactly that. A retail trader with a footprint chart is not competing in that race, and should not pretend the same signals carry the same tradeable meaning at their costs and speeds.

**The book can lie.** Displayed liquidity is a set of cancellable promises. Resting orders vanish before they can be hit, and depth at distant levels is often decorative. The manipulative extreme, spoofing, placing orders you intend to cancel to fake imbalance, is now aggressively prosecuted: Navinder Sarao's layering of the E-mini book, spanning years around the 2010 Flash Crash, ended in US criminal charges, and Michael Coscia's spoofing conviction in 2015 was the first under the Dodd-Frank provisions. Enforcement has cleaned things up, but the deeper lesson stands: naive imbalance features are built from cancellable state, and anyone whose signal can be painted by others will occasionally trade on fiction.

**Signals decay, and regime matters.** Order flow relationships are strong on average and unstable in the particular. Impact coefficients drift with volatility and liquidity regimes, imbalance means something different in the last ten minutes of the day than at lunch, and a model fitted on calm markets will mis-size everything on the next event day. VPIN itself remains academically contested, with critics arguing its Flash Crash warning depends on parameter choices.

**It says little about tomorrow.** Order flow is a microscope. It is the right tool for execution, market making and intraday alpha measured in seconds to hours. It contributes almost nothing to a monthly-horizon investment decision except better entry prices, which, to be fair, compound nicely.

Order flow is the closest thing markets have to ground truth: it is what actually happened, trade by trade, rather than a summary drawn afterwards. Just remember that everyone fast can see it too.
