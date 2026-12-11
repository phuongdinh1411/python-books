# Options Market Making

> Source: [https://www.quantt.co.uk/resources/options-market-making-guide](https://www.quantt.co.uk/resources/options-market-making-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to options market making - how market makers quote prices, manage risk through delta hedging, profit from the spread._

## What Is Options Market Making?

Options market making is the business of continuously quoting bid and ask prices on options contracts, earning the spread between them while managing the risk that comes with holding inventory. Market makers don't bet on whether a stock will go up or down - they profit from the act of providing liquidity itself.

Here's how it works in practice. An options market maker posts a bid price (what they'll pay to buy an option) and an ask price (what they'll charge to sell it). If a market maker quotes a bid of £3.40 and an ask of £3.50 on a call option, and another trader buys at £3.50, the market maker is now short that call. If the same market maker then buys that call back from someone else at £3.40, they've pocketed £0.10 per contract. That £0.10 is the spread - the fundamental source of revenue.

In reality, it's never that clean. The market maker rarely gets to buy back the exact same option at their bid price moments later. Instead, they accumulate inventory - a portfolio of long and short options positions across different strikes and expiries - and must constantly hedge their exposure to prevent directional losses from overwhelming their spread income. This is where the complexity lives.

Options market making differs from equity market making in one critical way: options have non-linear payoffs. A share of stock moves pound-for-pound with the underlying. An option's value changes based on [the Greeks](greeks-and-volatility-in-options.md) - delta, gamma, theta, vega - and these sensitivities shift constantly as the underlying price, time, and [implied volatility](implied-volatility-explained.md) change. Managing this multi-dimensional risk is what makes options market making both intellectually demanding and potentially very profitable.

In 2026, the overwhelming majority of options market making is electronic. Firms like Citadel Securities, Optiver, IMC Trading, and Jane Street run automated systems that quote thousands of options contracts simultaneously, updating prices multiple times per second. Human traders still oversee risk and calibrate models, but the quoting itself is done by machines.

---

## How Options Market Makers Price Options

Options market makers price options by computing a theoretical fair value using a pricing model, then quoting a bid slightly below and an ask slightly above that value. The spread they quote is adjusted based on risk, inventory, and market conditions.

The starting point is a theoretical value. Every market maker runs an option pricing model - most commonly a variant of [Black-Scholes](black-scholes-model-explained.md) or a more sophisticated model that accounts for stochastic volatility and jumps. The model takes inputs including the current underlying price, strike price, time to expiry, interest rates, dividends, and the market maker's own estimate of implied volatility. Out comes a theoretical price - the market maker's best estimate of what the option is worth.

The market maker then quotes around this theoretical value. If the model says a call option is worth £5.00, the market maker might quote a bid of £4.95 and an ask of £5.05 - a 10-penny spread. The width of that spread depends on several factors:

**Liquidity of the underlying.** Options on highly liquid stocks or indices (S&P 500 options, for example) have tighter spreads because the market maker can hedge more cheaply. Options on illiquid small-cap stocks carry wider spreads because hedging is harder and more expensive.

**Time to expiry.** Near-term options with high gamma carry more risk per unit of underlying movement, so market makers often quote wider spreads. Longer-dated options are smoother in their behaviour but carry more vega risk.

**Inventory and position limits.** If a market maker is already heavily short a particular strike, they'll skew their quotes - raising the ask or lowering the bid - to discourage further accumulation of that position. This inventory management is continuous and automatic.

**Volatility regime.** When markets are calm, spreads tighten. When volatility spikes, spreads widen to compensate for the increased risk of holding inventory during fast moves. After events like flash crashes or surprise economic data, you'll see quoted spreads blow out dramatically.

**Competition.** More market makers quoting the same contract means tighter spreads. US equity options markets, where dozens of firms compete, have some of the tightest option spreads in the world.

The key insight is that options market makers don't need to predict the direction of the underlying. They need to estimate volatility more accurately than the competition and manage risk efficiently enough that the spread they earn outweighs the hedging costs they incur. A market maker who systematically misprices volatility will lose money regardless of how tight their spreads are.

---

## The Role of Delta Hedging in Market Making

Delta hedging is the primary tool options market makers use to remove directional exposure from their books. When a market maker sells a call option, they immediately buy shares of the underlying stock (or a correlated instrument) to offset the option's delta - neutralising exposure to small moves in the underlying price.

Delta measures how much an option's price changes for a one-unit move in the underlying. A call with a delta of 0.50 increases in value by roughly £0.50 for every £1 the stock rises. If a market maker sells that call, they're effectively short 0.50 shares' worth of exposure. To neutralise this, they buy 50 shares per contract (assuming a standard 100-share multiplier). Now, if the stock moves up by £1, they lose approximately £50 on the short call but gain £50 on the shares - the position is delta-neutral.

But delta changes as the underlying price moves. This is gamma - the rate at which delta changes. A delta-neutral position doesn't stay neutral for long. If the stock moves up, the call's delta increases, and the market maker needs to buy more shares. If the stock moves down, delta decreases, and shares must be sold. The market maker is constantly rebalancing - buying high and selling low - and this creates a cost known as the gamma cost or hedging cost.

Here's the fundamental trade-off in options market making:

| Greek | What Market Makers Earn | What Market Makers Pay |
|----|----|----|
| Theta | Time decay - options lose value daily, benefiting short positions | \- |
| Gamma | \- | Hedging cost from continuously rebalancing delta |
| Spread | Bid-ask spread income from providing liquidity | \- |

A short options position earns theta (time decay) but costs gamma (hedging). A long options position earns gamma but pays theta. The market maker's spread income sits on top, providing a buffer that makes the overall position profitable even when hedging costs are significant.

**Hedging frequency** matters a great deal. Hedging continuously in theory eliminates all risk, but in practice, continuous hedging is impossible and would generate excessive transaction costs. Hedge too rarely and you're exposed to large moves between rebalances. Hedge too frequently and you spend more on transaction costs than you save in risk reduction.

Most market makers use a combination of time-based and threshold-based hedging. They might rebalance every few seconds as a baseline, with additional rebalances triggered whenever their delta exposure breaches a defined threshold. The optimal hedging frequency depends on gamma, transaction costs, and the volatility of the underlying - and getting this right is one of the edges that distinguishes top firms.

For a deeper look at how delta, gamma, and the other Greeks interact, see our [guide to the Greeks](greeks-and-volatility-in-options.md).

---

## Managing the Greeks Across the Book

Successful options market makers don't manage risk option by option - they manage the aggregate Greek exposure of their entire book. At any given moment, a market maker might be quoting on thousands of contracts across dozens of underlyings, and the combined risk profile is what matters.

**Delta** is managed most actively because it represents directional exposure - the risk that the underlying price moves against you. As discussed above, market makers hedge delta continuously using the underlying stock, futures, or ETFs. The goal is to keep net delta as close to zero as possible across each underlying.

**Gamma** determines how quickly delta changes and, by extension, how expensive it is to maintain a delta-neutral position. A book with high positive gamma is long volatility - it profits when the underlying makes large moves, regardless of direction, but bleeds theta. A book with high negative gamma (the more common situation for market makers, since they tend to be net sellers of options) earns theta but faces large hedging losses during sudden moves. Market makers monitor gamma closely and set limits on how much net gamma exposure they're willing to carry.

**Theta** is the market maker's friend when they're short options. It represents the daily time decay that erodes the value of options in their book. A market maker with negative gamma is typically earning positive theta - the option premiums they collected are gradually decaying in their favour. The question is whether the theta earned exceeds the gamma cost of hedging. In calm markets, it usually does. In volatile markets, gamma costs can overwhelm theta.

**Vega** measures sensitivity to changes in [implied volatility](implied-volatility-explained.md). This is often the most important and hardest-to-manage risk. A market maker might be perfectly delta-hedged, but if implied volatility moves sharply, the entire book's value can shift by millions. Market makers hedge vega by trading options against each other - buying options at one strike or expiry to offset vega exposure from selling at another. The [volatility surface](volatility-smile-explained.md) plays a central role here, as it determines how implied volatility varies across strikes and expiries.

**Cross-Greeks and correlations** add another layer. A market maker quoting options on 50 different stocks has exposure to how those stocks move relative to each other. If they're short gamma on a basket of correlated tech stocks, a broad sector sell-off hits every position simultaneously. Sophisticated firms model these correlations and manage book-level exposure to sector moves, interest rate shifts, and other systemic factors.

The daily life of a risk manager on an options market making desk involves reviewing reports that show aggregate delta, gamma, theta, and vega across the book - broken down by underlying, sector, expiry, and strike. Positions that breach risk limits are flagged, and the team decides whether to hedge or reduce. It's a continuous process, not a one-off calculation.

---

## The Volatility Surface and Market Making

Options market makers don't quote absolute prices - they quote implied volatility. Every options market making desk maintains a volatility surface, and nearly all pricing and risk decisions flow from it.

The [volatility surface](volatility-smile-explained.md) is a three-dimensional object: implied volatility plotted against strike price (or moneyness) and time to expiry. It captures the market's view of how expected volatility varies for options at different strikes and tenors. At-the-money options might trade at 20% implied vol, while deep out-of-the-money puts trade at 28% and short-dated options trade at different levels from long-dated ones.

Market makers calibrate their volatility surface using observed market prices. They take every liquid option price available, extract its implied volatility, and fit a smooth surface through these data points. The fitting process uses parametric or semi-parametric models - common choices include SABR, SVI (stochastic volatility inspired), or proprietary models that firms develop in-house.

Once calibrated, the surface serves as the market maker's pricing engine. To quote a price on any option - even one with no recent trades - the market maker reads off the appropriate implied volatility from their surface, feeds it into the pricing model, and out comes a theoretical value. The bid and ask are set around this value.

The surface also reveals relative value. If a market maker believes that implied volatility at a particular strike is too high relative to the rest of the surface, they'll shade their quotes to sell that option aggressively - a lower ask to attract buyers. If a strike looks cheap, they'll shade towards buying. This is how market makers express views on the shape of the volatility surface without taking outright directional bets.

**Surface dynamics** matter enormously during events. When an earnings announcement approaches, the short-dated portion of the surface spikes as the market prices in the expected move. After the announcement, that portion collapses - the "vol crush" or IV crush. Market makers position their books around these events, adjusting their surface to reflect the term structure of expected volatility.

**Arbitrage constraints** shape the surface too. The surface can't violate basic no-arbitrage conditions: calendar spreads can't have negative value, butterfly spreads must be non-negative, and the surface must produce non-negative probability densities. Market makers' fitting algorithms enforce these constraints, and any observed violation in the market represents a potential arbitrage opportunity.

For market makers, the volatility surface is the single most important tool they use. Everything else - quoting, hedging, risk management - is downstream of getting the surface right. Firms invest heavily in the models, data pipelines, and calibration infrastructure that underpin it.

---

## Technology and Speed in Options Market Making

Modern options market making is fundamentally a technology business. The ability to quote accurate prices on thousands of contracts, update those quotes in milliseconds, and manage risk in real time requires infrastructure that costs tens of millions of pounds to build and maintain.

**Auto-quoters** are the core of the system. An auto-quoter is software that takes the market maker's volatility surface, runs it through the pricing model, applies risk adjustments and inventory skews, and generates bid-ask quotes for every contract the firm is obligated or willing to quote. These systems must update quotes whenever the underlying price changes, when risk parameters shift, or when market conditions warrant wider spreads. On a busy day, an auto-quoter might send millions of quote updates across thousands of option series.

**Risk engines** calculate the Greeks of the entire book in real time. Every time a trade executes or a market price changes, the risk engine recalculates delta, gamma, theta, and vega at the position level, the underlying level, and the book level. This has to happen in microseconds to be useful. If the risk engine is slow, the market maker is quoting stale prices while carrying risk they can't see.

**Real-time Greeks calculation** is computationally intensive. A firm quoting on 10,000 option series needs to compute all the Greeks for all of them, multiple times per second. The [Black-Scholes model](black-scholes-model-explained.md) is fast enough for European options, but American options, exotics, and more complex models require techniques like finite difference methods, Monte Carlo simulation, or GPU-accelerated computation. In 2026, firms increasingly use GPUs and custom hardware for this workload.

**Co-location** matters for options market making just as it does for [high-frequency trading](high-frequency-trading-guide.md). Market makers rent rack space inside exchange data centres to minimise the latency between receiving market data and sending quote updates. Microseconds matter: if your quote update arrives after a competitor's, you'll trade on stale prices and lose money.

**Latency** in options market making is typically measured in low single-digit milliseconds for the full cycle - receiving an underlying price change, recalculating the theoretical value for affected options, and sending updated quotes. The fastest firms operate in the high-microsecond range. This is slower than pure HFT equity market making, primarily because the computation per quote is more complex (you're running a pricing model, not just adjusting a single price).

**Market data handling** is another engineering challenge. Options market data is enormous. On a typical day, US equity options exchanges generate billions of quote messages across hundreds of thousands of individual option series. Processing this firehose of data in real time, extracting the relevant signals, and feeding them into pricing models requires purpose-built data infrastructure.

The technology arms race in options market making shows no signs of slowing. Firms are investing in FPGA-based pricing engines that run Black-Scholes in hardware, machine learning models for volatility surface calibration, and increasingly sophisticated risk engines that can model complex cross-asset dependencies in real time.

---

## Top Options Market Making Firms

A handful of firms dominate global options market making. They combine quantitative research, engineering talent, and massive capital deployment to provide liquidity across options markets worldwide. Here are the most significant players in 2026.

### Citadel Securities

Citadel Securities is the largest options market maker globally and handles a substantial share of US equity options volume. Founded by Ken Griffin as the market making arm of Citadel, the firm operates independently from Citadel's hedge fund. Citadel Securities makes markets across equities, options, fixed income, and ETFs. Their technology infrastructure is among the most sophisticated in the industry, and they consistently rank as a top liquidity provider on every major US options exchange. Headquartered in Miami with major offices in New York, Chicago, and London.

### Optiver

Optiver is a Dutch proprietary trading firm founded in Amsterdam in 1986 that has grown into one of the world's leading options market makers. The firm started as a pit trading operation on the European Options Exchange and transitioned fully to electronic trading. Optiver is particularly strong in equity index options, ETF options, and listed derivatives across European and Asia-Pacific exchanges. They're known for their quantitative culture, investing heavily in research and technology. They operate from Amsterdam, Chicago, Sydney, and Shanghai. For more on the firm, see our [Optiver guide](optiver-interview.md).

### IMC Trading

IMC Trading is another Amsterdam-based firm with deep roots in options market making. Founded in 1989, IMC has grown into a global operation with offices in Amsterdam, Chicago, and Sydney. The firm combines algorithmic trading with quantitative research and is one of the largest options market makers on both US and European exchanges. IMC is known for a relatively flat organisational structure and a strong emphasis on collaborative problem-solving. See our [IMC Trading overview](imc-trading-guide.md) for more detail.

### Jane Street

Jane Street is a quantitative trading firm based in New York that has become one of the most influential market makers in the world. While the firm is perhaps best known for ETF market making, they're also a major presence in options markets. Jane Street's approach is heavily research-driven, with a culture that attracts top talent from mathematics, physics, and computer science. The firm trades globally across equities, bonds, options, ETFs, and commodities. Their compensation packages are among the highest in the industry. Read more in our [Jane Street interview guide](jane-street-interview.md).

### Susquehanna International Group (SIG)

SIG is one of the largest and longest-established options market making firms, founded in 1987 by a group of traders who applied quantitative methods to options pricing before it was fashionable. Based in Bala Cynwyd, Pennsylvania, SIG is a significant market maker on every major US options exchange and trades globally. The firm is known for its emphasis on game theory, decision-making under uncertainty, and a training programme where new traders literally learn by playing poker. SIG also has a major venture capital arm and is one of the largest holders of ByteDance (TikTok's parent company).

These firms compete intensely on technology, talent, and pricing accuracy. The barriers to entry in options market making have risen dramatically - a new entrant would need to invest hundreds of millions in technology and recruit teams of PhD-level quantitative researchers and systems engineers just to be competitive.

---

## How to Get Into Options Market Making

Breaking into options market making requires a combination of quantitative ability, programming skills, and an understanding of financial markets. The field is competitive, but firms are always looking for exceptional talent.

**Educational background.** Most people who work in options market making have degrees in mathematics, physics, computer science, engineering, or quantitative finance. A strong foundation in probability, statistics, and stochastic processes is essential. Many roles require or prefer a master's degree or PhD, though some firms - particularly Optiver and Jane Street - hire talented undergraduates directly.

**Key skills for trading roles:**

- Probability and statistics - you'll be making decisions under uncertainty constantly
- Options pricing theory - understanding [Black-Scholes](black-scholes-model-explained.md), the Greeks, and [the volatility surface](volatility-smile-explained.md) is table stakes
- Programming - Python at minimum, C++ for performance-critical work
- Mental arithmetic and quick decision-making - many firms test this explicitly during interviews
- Game theory and strategic thinking - market making involves adversarial dynamics with informed traders

**Key skills for technology roles:**

- Systems programming in C++ or Rust
- Low-latency networking and Linux kernel tuning
- FPGA development (VHDL/Verilog) for the most latency-sensitive components
- Distributed systems and real-time data processing
- Financial knowledge is valued but not always required at entry level

**Typical career paths:**

- **Graduate trader programme.** Firms like Optiver, IMC, SIG, and Jane Street run structured graduate programmes where new joiners spend several months learning options theory, market microstructure, and the firm's systems. They then rotate through trading desks before specialising.
- **Quantitative researcher.** PhD graduates in maths, physics, or machine learning join as researchers working on volatility modelling, pricing model development, or signal research. These roles are deeply analytical and feed directly into the firm's trading strategies.
- **Software engineer.** Technologists build and maintain the auto-quoters, risk engines, market data systems, and infrastructure that the trading desks depend on. This is arguably the fastest-growing path, as the technology demands of options market making continue to escalate.

**Getting hired.** The interview process at most options market making firms is demanding. Expect multiple rounds of quantitative tests (mental arithmetic, probability puzzles, brainteasers), technical interviews (coding challenges, systems design), and fit interviews. Preparation matters enormously - our [guide to quant trading careers](quant-trader-career-guide.md) covers interview preparation in detail.

The economics of the industry work in candidates' favour. Options market making is highly profitable, which means firms can afford to pay generously. Graduate salaries at top firms typically range from £80,000 to £120,000 base, with total compensation (including bonuses) often exceeding £200,000 in the first year. Compensation scales rapidly with performance and seniority.

---

## Frequently Asked Questions

### How do options market makers make money?

Options market makers make money primarily from the bid-ask spread - buying options at the bid price and selling at the ask price. If a market maker quotes a spread of £4.95 bid and £5.05 ask, they earn £0.10 per contract when both sides trade. They also earn theta (time decay) on short options positions. However, they pay hedging costs (gamma cost) from continuously rebalancing their delta hedge. The net profit is the spread income plus theta earned, minus hedging costs and operational expenses. In calm markets, this is reliably positive. In volatile markets, hedging costs can temporarily exceed spread income.

### What is the difference between options market making and proprietary trading?

Options market making is a specific form of proprietary trading where the firm profits by providing liquidity - quoting two-sided markets and earning the spread. A proprietary trader might take directional views on volatility, the underlying, or relative value between assets. Market makers aim to be market-neutral, hedging away directional exposure, while prop traders may intentionally take on directional risk. In practice, the line blurs: market makers sometimes retain selective exposure when they believe their models give them an edge, and many prop trading firms also act as market makers. The regulatory distinction matters too - designated market makers receive certain obligations and privileges from exchanges.

### How much capital do you need to start an options market making firm?

Starting a competitive options market making firm in 2026 requires substantial capital. Technology infrastructure alone - co-located servers, network hardware, risk systems, and trading software - costs millions to build and maintain. You'd need regulatory licences, exchange memberships, and clearing arrangements. Realistically, you're looking at a minimum of £50 million to £100 million in combined technology investment and trading capital to be competitive on a single exchange. The largest firms like Citadel Securities and Optiver operate with billions in capital across global markets. This is why new entrants are rare - the barriers to entry are formidable.

### Can individual traders do options market making?

Individual traders can't compete with professional market makers on speed, technology, or capital. However, some retail options traders use market-making-inspired strategies - selling options to collect premium, delta hedging manually, and managing positions around the Greeks. The principles are the same (earn theta, manage gamma), but the execution is completely different. You won't be quoting continuously on an exchange, but you can apply the same risk management framework to a personal options portfolio. Expect wider spreads, slower execution, and higher per-trade costs than the professionals face.

### What qualifications do you need to become an options market maker?

Most options market makers hire people with degrees in mathematics, physics, computer science, or engineering. A strong grasp of probability, statistics, and [options pricing theory](black-scholes-model-explained.md) is essential. Programming skills in Python and C++ are expected for most roles. Some firms require or prefer postgraduate qualifications, while others - including Optiver and Jane Street - hire talented undergraduates. Beyond formal qualifications, firms look for quick quantitative thinking, the ability to make decisions under uncertainty, and intellectual curiosity. There's no single regulatory qualification required, though firms themselves hold the necessary exchange memberships and licences.
