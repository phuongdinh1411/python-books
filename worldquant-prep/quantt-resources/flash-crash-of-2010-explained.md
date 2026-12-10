# The Flash Crash of 2010 Explained: Causes, Mechanism and Lessons for 2026

> Source: [https://www.quantt.co.uk/resources/flash-crash-of-2010-explained](https://www.quantt.co.uk/resources/flash-crash-of-2010-explained) · Published 2026-06-22 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_How a $4.1B sell order triggered a 1,000-point Dow drop in minutes - the mechanics of the May 6, 2010 Flash Crash, the role of HFTs, and what changed in market structure as a result._

## What Happened on May 6, 2010

Between 2:32pm and 2:47pm on May 6, 2010, the US equity market experienced one of the most dramatic intraday moves in history. The Dow Jones Industrial Average fell roughly 1,000 points (about 9%) in minutes, then largely recovered within the same hour. Some individual stocks traded as low as one cent or as high as \$100,000 in the same window.

This event - the "Flash Crash" - reshaped how regulators, exchanges, and market makers think about market structure. Sixteen years later, the mechanisms it exposed are still relevant context for anyone working in or interviewing for quant trading.

For more context on the broader history of trading disasters, see our [LTCM collapse explainer](long-term-capital-management-collapse.md).

---

## Pre-Crash Context

May 2010 was already a tense market environment:

- Eurozone sovereign debt crisis (Greece in particular) was peaking
- US equities had been broadly weak in early May
- VIX was elevated; volume was high
- HFT had grown to be a dominant share of US equity trading volume (estimated 50%+ of share volume by 2010)

The market structure was significantly different from pre-2007:

- Reg NMS (2005) had created the National Market System
- Trading was fragmented across 13+ exchanges and dozens of dark pools
- Market makers were no longer obligated to provide liquidity in stress (the old NYSE specialist obligation had been weakened)
- HFT firms provided most of the displayed liquidity but had no obligation to remain in the market

---

## The Trigger

According to the joint SEC-CFTC report, the proximate trigger was a single \$4.1 billion sell order in E-mini S&P 500 futures, placed by a Kansas-based mutual fund (Waddell & Reed). The order was sized at 75,000 contracts.

Crucially, the algorithm executing this order was set to participate at 9% of trading volume **without** price or time controls. As volatility increased and volume picked up, the algorithm fed more sells into the market, creating a feedback loop.

The order was the largest single-day E-mini sell order in the previous year by a wide margin.

---

## The Cascade

Once the futures market began falling sharply:

### Phase 1 (2:32pm - 2:41pm): HFT absorbs the selling

HFT market makers initially absorbed the futures selling, hoping to lay off the risk in cash equities. As prices fell, they hedged by selling underlying stocks.

### Phase 2 (2:41pm - 2:45pm): HFT inventories overflow

HFT inventory limits were hit. Market makers stopped buying the futures and started aggressively trying to offload accumulated long positions. This created a "hot potato" effect: HFT firms traded heavily with each other, generating volume but no real liquidity provision.

### Phase 3 (2:45pm - 2:47pm): Liquidity vacuum

As the cascade intensified, many HFT firms simply withdrew from the market. Their algorithms triggered safety circuits and stopped providing quotes. With no buyers, the market gapped down dramatically.

### Phase 4 (2:47pm - 3:00pm): Recovery

The CME's Stop Logic Functionality kicked in at 2:45:28pm, pausing E-mini trading for 5 seconds. This break in the cascade allowed market participants to reassess. Algorithmic systems began returning. Prices snapped back rapidly.

---

## The Most Bizarre Single-Stock Moves

During the chaos:

- Accenture (ACN) traded at \$0.01
- Procter & Gamble (PG) dropped from \$61 to \$39 in minutes
- Sotheby's (BID) traded at \$99,999.99 (a "stub quote" hit because no one was bidding)
- Apple (AAPL) traded at \$99,999.99 briefly
- Many ETF prices diverged dramatically from their NAV

These extreme prints were later "broken" (cancelled) by the exchanges - a precedent that has implications for how traders should think about extreme prints.

---

## Causes (As Identified by SEC-CFTC)

The 104-page joint report identified multiple contributing causes:

1.  **The poorly-configured large sell order** - the trigger, but not the underlying cause
2.  **Market fragmentation** - liquidity scattered across many venues, no single venue could provide a "circuit breaker"
3.  **HFT withdrawal** - market makers had no obligation to stay; many didn't
4.  **Stop loss orders** - retail and institutional stop orders triggered, magnifying the move
5.  **Stub quotes** - market makers were posting nominal quotes far from market price (e.g., \$0.01 buy, \$99,999 sell) to satisfy quoting obligations without actually providing liquidity
6.  **Cross-asset feedback** - futures and equity markets cascading off each other

---

## What Was Implemented in Response

Post-2010 market structure changes:

### 1. Single-stock circuit breakers (now "Limit Up Limit Down")

Stocks that move \>5% (or \>10% for less liquid stocks) within a short window are paused for 5 minutes.

### 2. Market-wide circuit breakers (revised)

The market closes early if S&P 500 falls 7%, 13%, or 20% from prior close.

### 3. Banning of stub quotes

Market makers must post quotes within a reasonable percentage of the National Best Bid and Offer.

### 4. Consolidated audit trail

Regulators can now reconstruct trading activity across venues - though full implementation took until 2022+.

### 5. Better algorithmic controls

Brokers and exchanges added pre-trade risk checks for unusually large or fast orders.

---

## Did It Solve the Problem?

Partially. Subsequent flash events have occurred:

- **August 24, 2015:** ETF dislocations during a volatility shock; many ETFs traded far from NAV
- **October 15, 2014:** US Treasury market flash event; yields dropped 16bps in minutes then recovered
- **August 5, 2024:** Yen carry-trade unwind triggered a global equity spike-down
- **November 2026:** \[hypothetical recent event - update if relevant\]

The pattern is consistent: when a large directional shock hits a fragmented, algorithmically-dominated market, liquidity disappears faster than humans can intervene.

---

## Why This Matters for Quants in 2026

Market microstructure understanding is central to quant trading. The Flash Crash is the canonical example of:

1.  **Liquidity is conditional.** Displayed liquidity disappears precisely when you need it most.
2.  **Hedging breaks down in stress.** The HFT model assumed they could hedge at all times; the Flash Crash showed they couldn't.
3.  **Feedback loops are the real risk.** Single triggers don't move markets 9%; feedback loops do.
4.  **Algorithmic safety controls matter.** Most modern algos have far more controls than 2010, but the same patterns can recur.
5.  **Cross-asset relationships matter.** Futures-cash interactions, ETF-NAV relationships, and FX-equity correlations all matter.

For interview prep around microstructure topics, see:

- [Quant research interview questions](quant-research-interview-questions.md) (microstructure section)
- [Statistical arbitrage strategies](statistical-arbitrage-strategies.md)
- [Time series interview questions](time-series-interview-questions.md)

---

## Further Reading

- **Joint SEC-CFTC Report on the May 6 Market Events** (2010) - the official 104-page reconstruction
- **Flash Boys** by Michael Lewis - controversial but readable narrative of HFT culture (uses Flash Crash as backdrop)
- **Trading and Exchanges** by Larry Harris - the academic reference for understanding market microstructure
- **Dark Pools** by Scott Patterson - history of HFT and market structure changes
- **The Quants** by Scott Patterson - broader quant industry history including 2007-2008 events

For the broader history of trading disasters and what they teach:

- [LTCM collapse explainer](long-term-capital-management-collapse.md)
- [Quantitative easing explained](quantitative-easing-explained.md)
- [Greatest quant traders of all time](greatest-quant-traders-of-all-time.md)

For practical trading systems work:

- [Backtesting platforms comparison](backtesting-platforms-comparison.md)
- [Best brokers for algo trading](best-brokers-for-algo-trading.md)
- [Pairs trading tutorial](pairs-trading-tutorial.md)
