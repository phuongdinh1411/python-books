# Quant Investing: How Quantitative Investing Works

> Source: [https://www.quantt.co.uk/resources/quantitative-investing-guide](https://www.quantt.co.uk/resources/quantitative-investing-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A clear guide to quantitative investing - how systematic, data-driven investment strategies work, the main approaches, top quant investment firms._

## What Is Quantitative Investing?

Quantitative investing is a rules-based way to build and manage portfolios using mathematical models and data — not discretionary stock-picking. Models score securities, forecast expected returns or risk, and rebalance according to documented rules. Humans design the system; the system makes the day-to-day calls.

- **Also searched as:** quant investing, quant investment, quantitative investment
- **Spectrum:** multi-factor ETFs at one end; ML hedge-fund strategies at the other
- **Vs trading:** investing usually means portfolio construction over days–years; [quant trading](what-is-quant-trading.md) often emphasises shorter-horizon execution and alpha research

---

## What Is Quant Investing?

Quant investing is simply the short name for quantitative investing: systematic, model-driven portfolio decisions. If you search “what is quant investing,” the answer is the same — data in, rules out, emotion removed from individual buy/sell calls.

- **Retail form:** factor/smart-beta ETFs and systematic robo allocations
- **Institutional form:** multi-factor equity, CTA/trend, market-neutral, and alternative-data strategies
- **Shared DNA:** backtests, risk models, and disciplined rebalancing

---

## Does Quantitative Investing Work?

Quantitative investing works when the edge survives costs, capacity, and regime change — historically demonstrated by firms like Renaissance, D.E. Shaw, and AQR, but not guaranteed for every published backtest. Crowding and model decay are real; process quality matters more than buzzwords.

- **Evidence for:** decades of live systematic AUM and academic factor premia
- **Evidence of failure:** overfit strategies, ignored costs, single-factor blow-ups
- **Practical test:** out-of-sample / live track record after fees, not a pretty in-sample Sharpe

---

## Quantitative Investment Strategies

Quantitative investment strategies are the playbooks systematic managers run — factor tilts, statistical arbitrage, trend-following/CTAs, volatility strategies, and multi-strategy portfolios. Most “quant funds” blend several of these with a risk overlay.

| Strategy family | Typical holding period | Edge source |
|----|----|----|
| Factor / smart beta | Weeks–years | Documented premia (value, momentum, quality…) |
| Stat arb / market neutral | Days–weeks | Relative mispricings |
| Trend / CTA | Days–months | Persistence in futures/FX |
| Volatility | Days–months | Variance risk premium, skew |

Deeper strategy detail: [quant trading strategies guide](quant-trading-strategies-guide.md) and [factor investing](factor-investing-explained.md).

---

## Quantitative Investing vs Traditional Investing

The simplest way to understand quant investing is to contrast it with traditional, discretionary approaches. The differences run through every stage of the investment process - from idea generation to execution to risk management.

| Dimension | Quantitative Investing | Traditional Investing |
|----|----|----|
| Decision-making | Systematic, model-driven | Discretionary, judgment-based |
| Emotional bias | Largely eliminated by design | Always present |
| Portfolio breadth | Hundreds to thousands of positions | Typically 20 - 50 positions |
| Data usage | Structured and alternative data at scale | Financial statements, management meetings, industry research |
| Rebalancing | Rules-based, regular | Ad hoc, based on conviction changes |
| Transparency | High - rules are documented | Lower - depends on manager's process |
| Scalability | High - models apply across securities | Limited - analyst time is the bottleneck |
| Typical fees | Lower (0.15 - 0.75%) | Higher (1 - 2% + performance fee) |
| Key risk | Model failure, crowding | Manager underperformance, style drift |
| Holding period | Days to months (varies by strategy) | Months to years |

A traditional fund manager might visit a company, speak with management, analyse the competitive position, form a view on the stock's value, and decide to buy based on conviction. A quantitative investor would never visit the company. Instead, they would feed data about the company - earnings, price history, analyst estimates, sector dynamics, and potentially alternative data - into a model that scores every stock in the universe on the same criteria and constructs a portfolio from the highest-scoring names.

Neither approach is inherently superior. Traditional managers have produced exceptional long-term track records (Warren Buffett being the obvious example), and quant strategies have experienced spectacular failures (Long-Term Capital Management in 1998, the quant quake of August 2007). The question isn't which is "better" but which suits a given investor's beliefs, temperament, and objectives.

That said, the trend is clearly toward quantitative approaches. The share of assets managed systematically has grown every year for the past two decades, and the tools available to quant investors - computing power, data, and open-source software - continue to improve. Even traditionally discretionary firms increasingly use quantitative tools for risk management, idea screening, and portfolio construction.

---

## Main Quantitative Investment Strategies (Detail)

The table above is the map; each family below is how those strategies actually run.

Quantitative investing isn't a single strategy - it's a family of approaches united by their reliance on data and models. The main strategies differ in what they try to exploit, how frequently they trade, and how much risk they take.

### Factor Investing

Factor investing targets specific, measurable stock characteristics - value, momentum, quality, low volatility, size - that academic research has shown to predict higher returns or lower risk over time. A factor strategy systematically tilts the portfolio toward stocks that score well on these characteristics.

This is the most accessible form of quant investing. Retail investors can access factor strategies through smart beta ETFs, and institutional investors run multi-factor models across global equity markets. The intellectual foundations are strong: decades of academic research, led by Fama, French, and others, have documented factor premiums across countries, time periods, and asset classes.

The [factor investing explained](factor-investing-explained.md) guide covers the main factor premiums, the academic evidence, and how to build a factor portfolio in detail.

### Statistical Arbitrage

Statistical arbitrage - stat arb - exploits temporary mispricings between related securities. The models identify when securities have drifted from their expected statistical relationships and bet on those relationships reverting to normal. A typical stat arb portfolio holds hundreds of long and short positions simultaneously, with near-zero net market exposure.

Stat arb was pioneered at Morgan Stanley in the 1980s and remains a core strategy at firms like D.E. Shaw, Two Sigma, and Renaissance Technologies. The strategy requires significant technology infrastructure, fast execution, and sophisticated risk management. It's most commonly practised by institutional investors and hedge funds rather than retail investors.

### Risk Parity

Risk parity allocates capital based on risk contribution rather than dollar amount. The idea, popularised by Ray Dalio's Bridgewater Associates, is that traditional portfolios (say, 60% equities and 40% bonds) are dominated by equity risk because equities are far more volatile than bonds. A risk parity portfolio equalises the risk contribution of each asset class, which typically means allocating more to bonds and less to equities, then using modest leverage to bring the overall expected return up to the desired level.

Risk parity has delivered strong risk-adjusted returns historically, particularly during periods of market stress when bonds rally as equities fall. Critics argue that the approach is vulnerable to simultaneous sell-offs in bonds and equities - as happened during parts of 2022 - and that the leverage required amplifies losses when correlations spike.

### Trend Following

Trend following - also called managed futures or CTA (commodity trading adviser) strategies - identifies and follows price trends across asset classes. When prices are rising, the model goes long. When prices are falling, it goes short. The strategy applies across equities, bonds, commodities, and currencies.

Trend following has one of the longest track records in systematic investing. Firms like Man AHL and Winton Group have run trend-following programmes for decades. The strategy tends to perform well during sustained market moves - both up and down - and poorly during choppy, range-bound markets. Its most valuable property is crisis alpha: trend-following strategies historically generate positive returns during major equity bear markets because they go short as prices decline.

### Machine Learning-Based Strategies

The newest frontier in quant investing uses machine learning - neural networks, gradient boosting, natural language processing, and reinforcement learning - to find patterns in data that traditional statistical methods miss. These models can process unstructured data (news articles, earnings call transcripts, satellite images) alongside structured data (prices, fundamentals) to generate alpha signals.

ML-based strategies are primarily the domain of well-resourced hedge funds. The challenge isn't building the models - it's avoiding overfitting (finding patterns in historical data that don't persist), managing the enormous data requirements, and maintaining the models as market conditions change. In 2026, ML is increasingly used to enhance traditional quant strategies rather than replace them entirely. A factor investing model might use ML to determine optimal factor weights, for example, or a stat arb system might use NLP to incorporate news sentiment into its signals.

---

## The Quant Investment Process

Every quantitative investment strategy follows a structured process. The specifics vary by strategy type and firm, but the core pipeline has five stages.

### Data Collection and Cleaning

Everything starts with data. A quant investment process ingests market data (prices, volumes, order book information), fundamental data (earnings, balance sheets, analyst estimates), macroeconomic data (interest rates, inflation, employment), and increasingly, alternative data (satellite imagery, web traffic, credit card transactions, patent filings).

The data must be clean, consistent, and free from look-ahead bias. This is harder than it sounds. Accounting standards differ across countries, companies restate financials, data vendors have errors, and survivorship bias can distort any dataset. Building and maintaining a reliable data infrastructure is one of the largest costs - and competitive advantages - for quantitative firms.

### Alpha Research

Alpha research is the process of discovering signals - patterns in data that predict future returns. A researcher might hypothesise that stocks with recent earnings upgrades outperform stocks with downgrades. They would formalise this as a quantitative signal, backtest it on historical data, and assess whether the results are statistically significant and economically meaningful after accounting for transaction costs.

The alpha research process is structured to guard against overfitting. Techniques include out-of-sample testing (testing on data not used to develop the model), cross-validation, and adjusting for multiple comparisons (if you test a thousand hypotheses, some will look statistically significant by chance alone). Most candidate signals fail these tests. The ones that survive become inputs to the portfolio model.

### Portfolio Construction

Raw alpha signals are noisy. Portfolio construction is where individual signals are combined into an actual portfolio of positions. This typically involves an optimisation that maximises expected return while controlling for risk, transaction costs, and various constraints (position limits, sector limits, turnover limits).

For a market-neutral strategy, the optimisation ensures the portfolio has no net exposure to the overall market. For a long-only strategy, the optimisation determines how much to overweight or underweight each stock relative to the benchmark. The output is a set of target portfolio weights that are passed to the execution system.

### Execution

Execution translates target portfolio weights into actual trades. The goal is to reach the target portfolio while minimising market impact and transaction costs. Execution algorithms break large orders into smaller slices, spread them across time, and route them to different trading venues to minimise the price movement caused by the fund's own trading.

Execution quality is critical. A strategy that generates 5 basis points of alpha per trade but incurs 6 basis points of market impact is a net loser. Sophisticated quant firms invest heavily in execution algorithms and transaction cost models, and many measure execution performance as carefully as they measure alpha generation.

### Risk Management

Risk management operates continuously alongside the other stages. It monitors the portfolio's exposure to market risk, sector risk, factor risk, and liquidity risk. It ensures that the portfolio stays within pre-defined limits and that losses don't exceed acceptable thresholds.

In practice, risk management at a quant fund involves real-time monitoring systems, automated alerts when exposures breach limits, and pre-trade risk checks that block trades violating constraints. Stress testing simulates the portfolio's behaviour under historical crisis scenarios and hypothetical shocks. The risk function has veto power - it can force position reductions even if the alpha model wants to hold.

---

## Top Quantitative Investment Firms

A handful of firms define the quant investing industry. Their track records, approaches, and scale illustrate what systematic investing looks like at the highest level.

### Renaissance Technologies

Founded by mathematician Jim Simons in 1982, Renaissance is widely considered the most successful quantitative firm in history. The Medallion Fund, available only to employees and insiders, has generated annualised returns above 60% before fees since 1988 - a record unmatched in the industry. Renaissance hires mathematicians, physicists, and computer scientists rather than traditional finance professionals, and its approach draws on signal processing, pattern recognition, and statistics. The firm manages roughly \$130 billion across all its funds.

### Two Sigma

Founded in 2001 by David Siegel and John Overdeck, [Two Sigma](two-sigma-guide.md) manages approximately \$60 billion using data science and technology-driven strategies. The firm invests heavily in machine learning, alternative data, and distributed computing infrastructure. Two Sigma's approach spans multiple time horizons and asset classes, with strategies ranging from short-term stat arb to longer-horizon factor investing. The firm is known for its engineering culture and its substantial investment in research infrastructure.

### AQR Capital Management

Co-founded by Clifford Asness in 1998, AQR manages around \$100 billion across hedge fund and long-only strategies. AQR's investment approach is grounded in academic factor research - Asness was a PhD student of Eugene Fama - and the firm runs multi-factor strategies across equities, bonds, currencies, and commodities. AQR is distinctive for its transparency: the firm's research team publishes extensively, contributing to both academic literature and public debate about factor investing.

### Bridgewater Associates

Founded by Ray Dalio in 1975, Bridgewater is the world's largest hedge fund, managing approximately \$150 billion. While Bridgewater uses systematic models, its approach differs from pure quant firms. The firm's core strategies - Pure Alpha and All Weather - combine macroeconomic analysis with systematic portfolio construction. The All Weather fund, which implements risk parity principles, has become one of the most influential systematic investment strategies. Bridgewater's approach sits at the intersection of macro thinking and quantitative implementation.

### D.E. Shaw

Founded in 1988 by computer scientist David Shaw, D.E. Shaw manages approximately \$60 billion across quantitative and discretionary strategies. The firm was one of the first to apply computational methods to financial markets at scale, and its systematic strategies span stat arb, relative value, and macro. D.E. Shaw is known for its interdisciplinary approach, combining quantitative modelling with fundamental research.

### Man Group

Man Group, headquartered in London, is the world's largest publicly traded hedge fund firm, managing over \$170 billion. Its quantitative arm, Man AHL, has run systematic strategies since the 1980s, with particular expertise in trend following and multi-strategy quantitative programmes. Man Numeric, another division, runs quantitative equity strategies. Man Group's scale, longevity, and public listing make it one of the most visible quantitative investment firms globally.

---

## The Technology Behind Quant Investing

Technology is the infrastructure that makes quantitative investing possible. The gap between what a well-resourced quant firm can do and what an individual researcher can do has narrowed in some areas (thanks to cloud computing and open-source tools) but remains vast in others (proprietary data, execution speed, and scale).

### Data Infrastructure

A quant firm's data infrastructure needs to handle three things: ingestion (getting data from multiple sources in real time and historically), storage (in formats that support both fast querying and large-scale backtesting), and quality control (detecting and correcting errors, handling missing data, and ensuring point-in-time accuracy so that backtests don't inadvertently use future information).

Time-series databases, columnar storage systems, and data lakes are standard. Firms processing alternative data - satellite imagery, web scraping, NLP on news feeds - need additional pipelines for unstructured data processing. Data quality is a permanent concern: even well-known data vendors have errors that can corrupt alpha signals.

### Backtesting

Backtesting simulates how a strategy would have performed on historical data. A good backtesting framework needs to be point-in-time accurate (only using data that was actually available at each historical date), account for transaction costs and market impact, handle corporate actions (splits, dividends, mergers) correctly, and avoid look-ahead bias.

Building a production-grade backtesting system is a substantial engineering project. Most quant firms build their own rather than using off-the-shelf tools, because the details matter enormously: a subtle bug in how dividends are handled or how prices are adjusted for splits can produce misleading results. Open-source frameworks like Backtrader and Zipline provide starting points, but institutional systems are far more complex.

### Execution Technology

Execution technology determines how efficiently a fund can translate model decisions into actual market positions. At the high-frequency end, this means co-located servers at exchange data centres, custom networking hardware, and execution latencies measured in microseconds. At the medium-frequency end (where most quant investing strategies operate), it means smart order routing, algorithmic execution, and real-time transaction cost analysis.

The execution layer also includes order management systems, position reconciliation, and connectivity to multiple exchanges and brokers. For a firm trading across dozens of markets globally, the operational complexity is significant.

---

## Performance Track Record

How have quantitative investment strategies actually performed? The evidence is mixed but generally positive, with important caveats about survivor bias and strategy-specific differences.

### Quant Hedge Funds vs Discretionary

Quantitative hedge funds have, in aggregate, delivered more consistent risk-adjusted returns than discretionary funds over the past two decades. Data from hedge fund databases shows that systematic funds tend to have higher Sharpe ratios, lower maximum drawdowns, and more predictable return profiles than their discretionary counterparts. The trade-off is that quant funds typically generate lower absolute returns during strong bull markets, when concentrated discretionary bets can outperform.

The [quant hedge fund guide](quant-hedge-fund-guide.md) covers performance comparisons in more detail.

| Metric | Quant Hedge Funds (avg.) | Discretionary Hedge Funds (avg.) |
|----|----|----|
| Annualised return | 8 - 12% | 7 - 15% |
| Sharpe ratio | 0.8 - 1.5 | 0.5 - 1.2 |
| Maximum drawdown | 10 - 20% | 15 - 40% |
| Correlation to S&P 500 | 0.2 - 0.5 | 0.4 - 0.7 |
| Return consistency | Higher | Lower |

### Factor Strategy Performance

Long-only factor strategies have, on average, added 1 - 3% annually over market-cap-weighted benchmarks, though with significant variation over time. Multi-factor approaches that combine value, momentum, quality, and low volatility have shown more consistent outperformance than any single factor. The period from 2018 to 2020 was particularly difficult for value-oriented quant strategies, but the broader multi-factor approach held up better.

### Trend Following

Managed futures and trend-following strategies have delivered positive returns over multi-decade periods, with their most valuable contributions coming during equity market drawdowns. During the 2008 financial crisis, trend-following indices gained roughly 15 - 20% while equities fell 40%+. During the 2022 drawdown, trend-following strategies again produced positive returns. This crisis alpha property makes trend following an attractive diversifier, even when absolute returns during benign markets are modest.

### Caveats

Performance data for quant strategies suffers from survivor bias (failed funds drop out of databases), backfill bias (funds only report to databases after achieving strong results), and self-selection (the most successful firms are the most visible). Real-world performance, after fees and accounting for these biases, is likely somewhat lower than what published indices suggest.

---

## Getting Started with Quant Investing

The path into quant investing depends on whether you're a retail investor looking for systematic exposure or a professional considering a career in the field.

### For Retail Investors

The simplest entry point is factor ETFs. Products from iShares, Vanguard, and Dimensional Fund Advisors offer systematic exposure to value, momentum, quality, and multi-factor strategies at fees of 0.15 - 0.50% annually. A straightforward approach is to combine a broad market index fund with one or two factor tilts - for example, supplementing a FTSE All-Share tracker with a global value ETF and a momentum ETF.

Robo-advisors represent another form of quant investing for retail investors. Platforms like Nutmeg, Wealthify, and Vanguard's own advisory service use systematic models to construct and rebalance diversified portfolios based on your risk tolerance and time horizon. The underlying investment process is quantitative - it's just wrapped in a user-friendly interface.

For more hands-on investors, building a simple systematic strategy using Python and publicly available data is an excellent learning exercise. Start with a single factor (value or momentum), backtest it on historical data, and paper-trade the results before committing real capital.

### For Professionals

Careers in quantitative investing span several roles. Quantitative researchers develop alpha signals and portfolio models. Quantitative developers build the infrastructure - data pipelines, backtesting frameworks, execution systems. Portfolio managers oversee the overall strategy and risk. Data scientists work with alternative data and machine learning models.

The educational background varies: mathematics, physics, computer science, statistics, and financial engineering are all common. Most quant firms require at minimum a master's degree, and PhDs are common at research-focused firms like Renaissance Technologies, Two Sigma, and D.E. Shaw.

The [quantitative trading strategies guide](quant-trading-strategies-guide.md) provides more detail on how different strategy types work in practice, which is useful context for anyone considering a career in the field.

---

## Risks and Challenges

Quantitative investing has clear advantages - discipline, scalability, and systematic risk management - but it faces real risks that investors and practitioners need to understand.

### Model Risk

Every quantitative strategy depends on models, and models are simplifications of reality. If the model is wrong - because the assumptions don't hold, the data is flawed, or the relationships change - the strategy will lose money. Model risk is particularly dangerous because it can produce losses precisely when the model appears to be working well. A model that has performed strongly for years may fail suddenly when market conditions shift outside the range of its historical training data.

### Factor Crowding

As quantitative investing has grown, more capital chases the same signals. When many funds hold similar positions, several problems emerge: expected returns decline (because the trades are already priced in), drawdowns deepen (because forced selling by one fund triggers losses at others), and correlation between supposedly independent strategies increases. The August 2007 quant quake, when many market-neutral quant funds suffered severe losses simultaneously, is the most dramatic example of crowding risk.

### Regime Changes

Statistical relationships estimated from historical data don't always persist. A factor that worked reliably for 30 years can stop working if the economic environment changes fundamentally. Interest rate regimes, regulatory changes, shifts in market microstructure, and structural changes in industries can all invalidate models. The value factor's prolonged underperformance from 2017 to 2020, driven partly by near-zero interest rates and the dominance of technology growth stocks, illustrates how regime shifts can challenge even well-established strategies.

### Data Mining Bias

With enough data and enough testing, you can find patterns that appear statistically significant but are actually random noise. The academic "factor zoo" - with over 400 published factors - illustrates the problem. Many of these factors don't survive out-of-sample testing or real-world implementation. Quant investors must be disciplined about testing methodology, multiple comparison adjustments, and the economic logic behind any signal. A pattern without a plausible explanation for why it should exist is likely to be spurious.

### Execution and Capacity Constraints

Strategies that look profitable in backtests may not be profitable in practice. Market impact - the price movement caused by the fund's own trading - can erode returns, particularly for larger funds or strategies trading in less liquid securities. Every strategy has a capacity limit beyond which additional capital reduces returns. This constraint is especially binding for stat arb and short-term strategies, where the mispricings being exploited are small and fleeting.

---

## Frequently Asked Questions

### What is the difference between quantitative investing and quant trading?

Quantitative investing is the broader term covering any systematic, model-driven approach to managing investment portfolios. It includes long-term strategies like [factor investing](factor-investing-explained.md), risk parity, and systematic macro, as well as shorter-term approaches. Quant trading typically refers to the execution side - using algorithms and models to buy and sell securities, often at higher frequency. In practice, the terms overlap considerably. A quant hedge fund is doing both quant investing (making systematic portfolio decisions) and quant trading (executing those decisions algorithmically). The [what is quant trading](what-is-quant-trading.md) guide covers the trading-specific aspects in more detail.

### How much money do you need to start quantitative investing?

For retail investors, you can access quantitative investment strategies with as little as a few hundred pounds through factor ETFs or robo-advisors. A multi-factor ETF portfolio can be built for under £1,000. If you want to run your own systematic strategy, you'll need a brokerage account with enough capital to build a diversified portfolio - typically £10,000 to £50,000 for a simple factor strategy. Institutional quant funds operate at a completely different scale: a quant hedge fund typically launches with at least £50 million, and the largest firms manage hundreds of billions.

### Is quantitative investing better than index investing?

It depends on your definition of "better." Broad market index funds offer extremely low fees, simplicity, and guaranteed market returns. Quantitative factor strategies aim to outperform the market over time by tilting toward characteristics associated with higher returns, but they charge higher fees and will underperform the index during some periods - potentially for years. The academic evidence suggests that multi-factor strategies have added value over very long horizons, but the outperformance isn't guaranteed and comes with tracking error that many investors find uncomfortable. For most retail investors, a core holding in index funds supplemented with modest factor tilts is a reasonable compromise.

### What qualifications do you need for a career in quantitative investing?

Most quant investment firms require at minimum a strong quantitative degree - mathematics, statistics, physics, computer science, or financial engineering - at master's level or above. PhDs are common, particularly at research-focused firms. Programming skills are essential: Python is the standard for research, while C++ or Java are used for production systems. Beyond formal qualifications, firms look for problem-solving ability, statistical reasoning, and the capacity to think independently about markets. Some firms run structured graduate programmes, while others hire experienced professionals from academia, technology, or other quantitative fields.

### Can quantitative investing strategies be used for crypto or alternative assets?

Yes, and increasingly so. The same principles - systematic data analysis, model-driven decisions, and disciplined execution - apply to any liquid market. Several quant firms now run crypto-specific strategies, including trend following, stat arb, and market making on digital asset exchanges. The crypto market's higher volatility, fragmented liquidity, and relative inefficiency compared to traditional equity markets create opportunities for systematic strategies. However, the data history is shorter, the infrastructure is less mature, and regulatory uncertainty adds risk. Alternative assets like real estate, private credit, and commodities are also increasingly managed with quantitative approaches, though liquidity constraints limit how systematic these strategies can be.

### What are the biggest risks of quantitative investing for retail investors?

The primary risk for retail investors in quant strategies is behavioural: abandoning the strategy after a period of underperformance. Factor strategies can trail the market for several years, and most retail investors lack the conviction or patience to stay the course. Beyond that, retail investors face the risk of choosing poorly constructed products (high fees, concentrated factor bets, or excessive turnover), misunderstanding what they own (buying a "value" ETF without knowing how value is defined), and treating backtested returns as guaranteed future performance. The best defence is understanding the strategy's logic, expecting periods of underperformance, and keeping factor allocations at a size where the tracking error is tolerable.
