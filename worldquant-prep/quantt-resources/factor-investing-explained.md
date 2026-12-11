# Factor Investing: What It Is & How It Works in 2026

> Source: [https://www.quantt.co.uk/resources/factor-investing-explained](https://www.quantt.co.uk/resources/factor-investing-explained) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A practical guide to factor investing - what factors are, why they generate returns, the main factor premiums._

## What Is Factor Investing?

Factor investing is a systematic approach that tilts portfolios toward measurable stock characteristics — value, momentum, size, quality, low volatility, profitability — that research links to higher long-run returns or better risk-adjusted performance. Instead of picking names one by one, you own a diversified basket that shares the target trait.

- **Core idea:** characteristics (factors) explain return differences better than stock-picking stories alone
- **Classic foundation:** Fama–French size and value premiums beyond the [CAPM](portfolio-theory-and-capm.md)
- **Who uses it:** smart-beta ETF investors through to multi-factor [quant hedge funds](quantitative-investing-guide.md)

You do not need to predict which single stock wins. You need exposure to the characteristic that has historically been compensated.

---

## Does Factor Investing Work?

Factor investing works on average over long horizons, but individual factors go through multi-year drawdowns and premiums can compress when crowded. The evidence is strongest for value, momentum, size, quality/profitability, and low volatility across markets — not for every published “factor zoo” paper.

- **What “works” means:** positive long-run premium after costs, with painful interim underperformance
- **What fails:** expecting every factor to outperform every year, or ignoring implementation costs and capacity
- **2026 practical take:** multi-factor diversification beats single-factor faith

Value’s 2017–2020 drawdown is the textbook reminder: academically supported ≠ always comfortable.

---

## Factor Investing vs Traditional Active Management

Factor investing differs from traditional active management because decisions are rules-based tilts to characteristics, not discretionary stock picks from management meetings. Traditional active is concentrated conviction; factor investing is systematic exposure at scale.

- **Factor:** score the universe, build a diversified tilt, rebalance on a schedule
- **Traditional active:** analyst research, fewer holdings, judgment-driven timing
- **Overlap:** many “active” funds secretly load on known factors — factor analysis reveals that

Smart beta sits in between: index-like products that deliberately target one or more factors. See [smart beta section](#smart-beta-etfs-and-factor-products) below.

---

## What Is the Carhart Four-Factor Model?

The Carhart four-factor model extends Fama–French with a momentum factor (WML / UMD): market, size (SMB), value (HML), and momentum. It is widely used to explain mutual-fund and equity-strategy returns beyond the three-factor model.

- **Market:** excess market return
- **SMB / HML:** size and value (Fama–French)
- **Momentum:** winners minus losers over ~12 months (skipping the most recent month)

For the original three-factor setup, see [Fama–French explained](fama-french-model-explained.md).

---

## The Main Factor Premiums

Factor premiums are the excess returns historically earned by stocks that score well on a given characteristic. Six factors have the strongest academic support and the most widespread adoption: value, momentum, size, quality, low volatility, and profitability. Each has its own logic, its own evidence base, and its own periods of underperformance.

### Value

The value factor captures the tendency for cheap stocks to outperform expensive ones over time. "Cheap" and "expensive" are measured using fundamental ratios - book-to-market, earnings-to-price, or cash flow-to-price being the most common.

Fama and French documented the value premium in their 1992 and 1993 papers. Stocks in the highest book-to-market quintile earned meaningfully higher average returns than those in the lowest quintile, and this held after controlling for market risk and company size. The effect has been observed in US equities, international developed markets, and emerging markets.

Why might value work? There are two broad explanations. The risk-based view says that cheap stocks are cheap for a reason - they tend to be distressed companies or firms facing uncertain futures. Investors demand higher returns for bearing that risk, and the value premium is compensation. The behavioural view says that investors systematically overreact to bad news, pushing prices below fair value for struggling companies, and underreact to mean reversion in fundamentals.

The value factor had a well-documented difficult stretch from roughly 2017 to 2020, during which growth stocks dramatically outperformed. This led some commentators to declare value investing dead. Since 2021, value has staged a meaningful recovery, particularly in energy, financials, and industrial sectors. In 2026, the debate over whether value's long drawdown was a structural shift or a temporary regime continues - but the factor remains a cornerstone of most multi-factor models.

Historical annual premium: approximately 3-5% in the US, with similar magnitudes internationally, though with significant variation across decades.

### Momentum

The momentum factor captures the tendency for stocks that have performed well recently to continue performing well in the near term, and for recent losers to keep losing. The standard implementation looks at returns over the past 12 months, excluding the most recent month (to avoid short-term reversal effects), and goes long winners and short losers.

Narasimhan Jegadeesh and Sheridan Titman published the foundational momentum paper in 1993. Mark Carhart added momentum as a fourth factor to the Fama-French model in 1997, creating what's known as the Carhart four-factor model. Momentum has been documented in virtually every equity market, as well as in bonds, commodities, and currencies.

The intuition for momentum is primarily behavioural. Investors underreact to new information - earnings surprises, management changes, sector trends - and prices adjust gradually rather than instantaneously. Herding behaviour and confirmation bias may also contribute: as a stock rises, more investors take notice, creating additional buying pressure.

The catch is that momentum crashes can be severe. When market regimes reverse sharply - as they did in the 2009 recovery - momentum portfolios can experience brutal drawdowns because they're short the stocks that rebound hardest and long the stocks that led the previous trend. Managing momentum crash risk is a significant focus for [quantitative trading practitioners](quant-trading-strategies-guide.md).

Historical annual premium: approximately 6-8% gross, though transaction costs and capacity constraints reduce the net figure substantially.

### Size

The size factor captures the tendency for smaller companies to earn higher average returns than larger ones. It's measured simply: market capitalisation. You go long small-cap stocks and short (or underweight) large-cap stocks.

Rolf Banz first documented the size effect in 1981, and it was incorporated into the Fama-French three-factor model in 1993 as the SMB (Small Minus Big) factor. The logic is that smaller companies are riskier - they have less diversified revenue streams, thinner trading volume, weaker balance sheets, and less analyst coverage. Investors should therefore demand a premium for holding them.

The size premium has been more contested than value or momentum. In the US, much of the historical small-cap premium is concentrated in micro-cap stocks that are difficult to trade at scale. After adjusting for liquidity and transaction costs, the standalone size premium is modest. However, size interacts powerfully with other factors. Small value stocks, for example, have historically earned substantially higher returns than large value stocks. Many practitioners treat size as a conditioning variable rather than a standalone factor.

Historical annual premium: approximately 2-3% in the US (unadjusted), materially less after accounting for liquidity constraints.

### Quality

The quality factor captures the outperformance of companies with strong fundamentals - high profitability, stable earnings, low financial risk, and conservative accounting practices. Quality is typically measured using metrics like return on equity, earnings stability, debt-to-equity ratio, and accruals.

Robert Novy-Marx published influential research in 2013 showing that gross profitability (revenue minus cost of goods sold, scaled by assets) was a strong predictor of future returns. Fama and French incorporated a profitability factor (RMW - Robust Minus Weak) into their five-factor model in 2015. Clifford Asness and colleagues at AQR Capital Management have written extensively about quality, proposing a composite "quality minus junk" factor.

The quality premium is intuitive in one sense - better companies earn higher returns - but puzzling in another. Why would the market underprice quality? One explanation is that investors are drawn to lottery-like stocks with volatile earnings and turnaround stories, neglecting boring but consistently profitable businesses. Another is that quality acts as a hedge during downturns, and the premium compensates for the opportunity cost of missing speculative rallies.

Quality has been one of the more consistent factors in recent years, performing relatively well during the 2020 market stress and the rate-tightening cycle that followed.

Historical annual premium: approximately 3-5%, with notably lower drawdowns than value or momentum.

### Low Volatility

The low volatility factor captures the empirical finding that low-risk stocks earn risk-adjusted returns equal to or higher than high-risk stocks - contradicting the basic intuition that higher risk should mean higher reward. Stocks with lower historical volatility or lower beta tend to deliver better Sharpe ratios than their high-volatility counterparts.

This anomaly has been documented since at least the 1970s, with Robert Haugen and James Heins among the early researchers. Baker, Bradley, and Wurgler published a highly cited 2011 paper arguing that the low-volatility anomaly persists because of institutional constraints: many fund managers are benchmarked against indices and are career-penalised for underperformance, making them reluctant to hold boring low-beta stocks even if they offer better risk-adjusted returns. Instead, managers chase high-beta stocks to try to beat the benchmark, pushing those stocks' prices up and their future returns down.

Low-volatility strategies tend to have a defensive character. They outperform in bear markets and underperform in strong bull markets. They also carry significant sector concentration risk - low-vol portfolios often overweight utilities, consumer staples, and healthcare.

Historical risk-adjusted premium: the absolute return premium is modest (1-2%), but the Sharpe ratio improvement is meaningful.

### Profitability

The profitability factor overlaps with quality but deserves separate mention because of its central role in the Fama-French five-factor model. Fama and French define it as operating profitability: revenue minus cost of goods sold, minus selling, general, and administrative expenses, minus interest expense, all divided by book equity.

Stocks with high operating profitability earn higher subsequent returns than those with low profitability, even after controlling for value, size, and market exposure. The five-factor model (market, size, value, profitability, and investment) has become the standard academic benchmark for evaluating whether a strategy generates genuine alpha or is simply capturing known factor exposures.

Historical annual premium: approximately 3-4%.

---

## The Academic Foundation

Factor investing grew directly out of academic research in financial economics. Understanding the progression from the CAPM through multi-factor models explains why factors are taken seriously - and why the debate over their interpretation continues.

The story begins with the [Capital Asset Pricing Model](portfolio-theory-and-capm.md), developed independently by William Sharpe, John Lintner, and Jan Mossin in the 1960s. The CAPM says that the only risk that matters for expected returns is market risk, measured by beta. A stock's expected return should be a linear function of its beta relative to the market portfolio.

The CAPM is elegant, but it doesn't fit the data. By the 1980s, researchers had documented multiple anomalies - patterns of return that beta alone couldn't explain.

### The Fama-French Three-Factor Model (1993)

Eugene Fama and Kenneth French proposed that two additional factors - SMB (Small Minus Big, capturing the size premium) and HML (High Minus Low book-to-market, capturing the value premium) - were needed alongside the market factor to explain the cross-section of stock returns. Their three-factor model dramatically improved the ability to explain why different portfolios earn different average returns.

The model doesn't tell you *why* value and size premiums exist. Fama argued they represent compensation for risk. French and Fama's data showed that HML and SMB were correlated with macroeconomic conditions in ways consistent with a risk interpretation, but the debate was - and remains - unresolved.

### The Carhart Four-Factor Model (1997)

Mark Carhart added the momentum factor (UMD - Up Minus Down, or WML - Winners Minus Losers) to the Fama-French three-factor model. This was motivated by Jegadeesh and Titman's findings on price momentum. The four-factor model became the standard for evaluating mutual fund performance: if a fund's returns could be explained by its loadings on market, size, value, and momentum, it wasn't generating alpha.

### The Fama-French Five-Factor Model (2015)

Fama and French extended their own model by adding two more factors: RMW (Robust Minus Weak operating profitability) and CMA (Conservative Minus Aggressive investment). Firms with high profitability and conservative investment patterns earned higher returns than their counterparts, even after controlling for the original three factors.

One notable finding: in the five-factor model, the value factor (HML) became largely redundant - its explanatory power was absorbed by the profitability and investment factors. This sparked debate about whether value is a standalone phenomenon or a proxy for other characteristics.

| Model | Year | Factors | Key Contribution |
|----|----|----|----|
| CAPM | 1964 | Market | Single-factor benchmark |
| Fama-French 3 | 1993 | Market, Size, Value | Explained size and value anomalies |
| Carhart 4 | 1997 | Market, Size, Value, Momentum | Added price momentum |
| Fama-French 5 | 2015 | Market, Size, Value, Profitability, Investment | Incorporated fundamental quality |

In 2026, these models serve as the standard toolkit for academic research and practical performance attribution. Every factor-based strategy is ultimately evaluated against them.

---

## How to Build a Factor Portfolio

Building a factor portfolio involves scoring stocks on the target characteristic, ranking them, constructing a portfolio from the top-ranked names, and rebalancing periodically. The process is systematic and rules-based - which is precisely what makes it amenable to [quantitative and algorithmic approaches](algorithmic-trading-beginners-guide.md).

### Step 1: Define and Calculate Factor Scores

For each stock in your universe, calculate a score for the factor you're targeting. For value, this might be the book-to-market ratio or the earnings yield. For momentum, it's typically the trailing 12-month return excluding the most recent month. For quality, you might combine return on equity, earnings variability, and debt-to-equity into a composite score.

Getting clean, consistent data across a broad universe is harder than it sounds. Accounting standards differ across countries, reporting dates vary, and survivorship bias can distort backtests. Firms like MSCI, S&P, and FTSE Russell publish standardised factor scores through their index methodologies, which many investors use as starting points.

### Step 2: Rank and Select

Sort all stocks by their factor score. The simplest approach is to take the top quintile (20%) or decile (10%) and equal-weight them. More sophisticated approaches use continuous factor scores to determine portfolio weights, with higher-scoring stocks receiving larger allocations.

### Step 3: Long-Short vs Long-Only

Academic factor portfolios are typically long-short: you buy the top-scoring stocks and short the bottom-scoring ones. This isolates the factor premium and removes market exposure. In practice, most institutional and retail factor products are long-only - they tilt toward high-scoring stocks within a fully invested equity portfolio. Long-only portfolios capture a portion of the factor premium but also carry full market risk.

The choice matters. A long-short value portfolio captures both the outperformance of cheap stocks and the underperformance of expensive ones. A long-only value tilt only captures the first half. Research by Asness and others at AQR has shown that a meaningful fraction of many factor premiums comes from the short side.

### Step 4: Combine Multiple Factors

Most practitioners don't rely on a single factor. They combine several - typically value, momentum, quality, and low volatility - into a multi-factor portfolio. There are two main approaches:

**Mixed allocation.** Build separate single-factor portfolios and blend them (e.g., 25% value, 25% momentum, 25% quality, 25% low vol). This is simple and transparent but can lead to unintended conflicts - a stock that's attractive on value might be a momentum loser.

**Integrated scoring.** Calculate a composite factor score for each stock that combines all factors, then build one portfolio from the top-ranked names. This avoids the conflict problem because every stock in the portfolio scores well on multiple dimensions simultaneously. Most sophisticated quant firms use this approach.

### Step 5: Rebalance

Factor portfolios require periodic rebalancing - typically monthly or quarterly - to maintain factor exposure as scores change. More frequent rebalancing captures factor signals more quickly but increases transaction costs. Finding the right frequency involves a trade-off between signal decay and trading costs, which is where [statistical analysis](statistics-for-quantitative-trading.md) becomes essential.

---

## Factor Investing vs Traditional Investing

How does factor investing compare to conventional approaches? The table below summarises the key differences between passive market-cap indexing, factor investing, and traditional active management.

| Dimension | Market-Cap Indexing | Factor Investing | Traditional Active Management |
|----|----|----|----|
| Selection basis | Market capitalisation | Systematic factor scores | Manager judgment and research |
| Rules-based? | Yes | Yes | No |
| Typical fee (annual) | 0.03-0.10% | 0.15-0.50% | 0.60-1.50%+ |
| Expected alpha source | None (captures market return) | Factor premiums | Manager skill |
| Transparency | Very high | High | Low to moderate |
| Capacity | Very high | Moderate to high | Varies widely |
| Key risk | Full market drawdown | Factor drawdowns, tracking error | Manager underperformance |
| Turnover | Very low | Low to moderate | Moderate to high |
| Tax efficiency | High | Moderate | Low to moderate |

Factor investing occupies a middle ground. It's more systematic and cheaper than traditional active management, but it makes an active bet - it tilts away from the market-cap benchmark and accepts tracking error in exchange for the expectation of higher risk-adjusted returns over time.

The critical distinction from passive indexing is that factor investing takes a view. A market-cap index weights by size, which means you own more of whatever has already gone up in price. A value factor strategy explicitly underweights expensive stocks and overweights cheap ones. That's an active decision, even though it's implemented through rules rather than human judgment.

Compared to traditional active management, factor investing offers lower fees, greater transparency, and more consistent exposure. Active managers may drift in and out of factor exposures depending on their current views. A factor fund maintains its target exposure systematically.

---

## Smart Beta ETFs and Factor Products

Smart beta is the industry's marketing term for factor investing packaged into index funds and ETFs. These products track rules-based indices that weight stocks by factor scores rather than market capitalisation, giving investors systematic access to factor premiums at relatively low cost.

The smart beta market has grown substantially. In 2026, global assets in factor-based ETFs exceed \$2 trillion, and the product range covers single-factor, multi-factor, and sector-specific strategies across developed and emerging markets.

### Major Providers

**MSCI** publishes some of the most widely used factor indices. The MSCI World Value Weighted Index, MSCI World Minimum Volatility Index, and MSCI World Quality Index serve as benchmarks for hundreds of billions in assets. MSCI's factor index methodology is transparent and well-documented, making these indices a reference point for academic research and institutional mandates alike.

**Dimensional Fund Advisors** was founded in 1981 by David Booth and Rex Sinquefield, with Eugene Fama and Kenneth French serving as academic advisors. Dimensional's approach tilts portfolios toward small-cap and value stocks using a systematic process. They don't track a published index - instead, they use flexible trading rules to reduce transaction costs while maintaining factor exposure. Dimensional manages over \$700 billion and is arguably the purest expression of academic factor investing in practice.

**AQR Capital Management**, co-founded by Clifford Asness (a former PhD student of Fama), offers both hedge fund and long-only factor products. AQR's style premia strategies combine value, momentum, carry, and defensive factors across equities, bonds, currencies, and commodities. Their research team has published extensively on factor investing, making them both a practitioner and an intellectual contributor to the field.

**Vanguard** offers several factor ETFs, including the Vanguard U.S. Value Factor ETF (VFVA) and the Vanguard U.S. Momentum Factor ETF (VFMO). These are aimed at cost-conscious investors who want factor exposure at fees close to passive levels.

**iShares (BlackRock)** operates the iShares Edge range of factor ETFs. Products like the iShares MSCI USA Value Factor ETF (VLUE), iShares MSCI USA Momentum Factor ETF (MTUM), and iShares MSCI USA Quality Factor ETF (QUAL) are among the most liquid factor ETFs globally.

### Choosing a Factor ETF

When selecting a factor product, pay attention to:

- **Factor definition.** Not all "value" ETFs use the same metrics. Some use book-to-market, others use earnings yield, and others use composite scores. The specific definition meaningfully affects which stocks end up in the portfolio.
- **Concentration.** Some factor ETFs hold 100-200 stocks with aggressive factor tilts. Others hold 500+ stocks with mild tilts. Concentrated portfolios capture more of the factor premium but carry higher tracking error.
- **Rebalancing frequency and turnover.** More frequent rebalancing maintains tighter factor exposure but generates higher trading costs and tax events.
- **Fees.** Factor ETFs range from about 0.10% to 0.50% annually. For a long-term factor tilt, lower fees compound significantly.

---

## The Risks of Factor Investing

Factor investing isn't risk-free. Factors can underperform for years, and there are structural risks that investors need to understand before committing capital.

### Extended Drawdown Periods

Every major factor has experienced multi-year drawdowns. Value's underperformance from 2017 to 2020 is a recent example - a period where growth stocks, particularly in technology, dramatically outperformed cheap stocks. Momentum suffered a sharp drawdown in 2009 when the market reversed violently. Low volatility underperformed during the 2020-2021 rally as speculative stocks surged.

These drawdowns are not anomalies. They're a necessary feature of factor premiums. If a factor never underperformed, everyone would own it, and the premium would disappear. Sticking with a factor strategy through painful periods requires conviction in the long-term evidence and a tolerance for tracking error.

### Factor Crowding

As factor investing has grown in popularity, there's a legitimate concern about crowding. When too much capital chases the same factor signals, several things can happen: entry prices for factor stocks get pushed up (reducing future premiums), exit prices during drawdowns get pushed down (amplifying losses), and correlation among factor portfolios increases (reducing diversification benefits).

Research from AQR and others suggests that while factor strategies have attracted significant assets, the premiums haven't been fully arbitraged away - yet. But monitoring valuation spreads and factor crowding metrics has become an important part of managing factor portfolios.

### Regime Dependence

Factors don't perform equally in all market environments. Value tends to do well during economic recoveries and periods of rising interest rates. Momentum thrives in trending markets and suffers in sharp reversals. Quality and low volatility outperform during recessions and market stress. Understanding these regime dependencies is crucial for setting expectations and designing multi-factor portfolios that are less sensitive to any single environment.

### Transaction Costs and Implementation Drag

Academic factor returns are calculated before transaction costs, using hypothetical portfolios that may include illiquid stocks. Real-world implementation involves bid-ask spreads, market impact, commissions, and taxes - all of which reduce net returns. High-turnover factors like momentum are particularly affected. A momentum strategy that earns 8% gross but turns over 200% of its portfolio annually might net considerably less after costs. This is where [risk management](risk-management-in-quantitative-finance.md) and efficient execution become critical.

### Data Mining and the Factor Zoo

The academic literature has identified hundreds of factors - some researchers have catalogued over 400. Most of these don't survive rigorous out-of-sample testing, adjustment for multiple comparisons, or implementation in live portfolios. The term "factor zoo" describes this proliferation. A healthy scepticism toward novel factors is warranted. The factors with the strongest evidence are those documented across multiple countries, multiple time periods, and multiple asset classes by independent research teams.

---

## Factor Investing in Practice: What Quant Firms Do

The academic factor models provide the foundation, but real-world quantitative firms go well beyond textbook implementations. Understanding how professional allocators build and manage factor strategies illustrates both the power and the complexity of the approach.

### AQR Capital Management

AQR, founded in 1998, runs factor-based strategies across equities, fixed income, currencies, and commodities. Their flagship approach - style premia - combines value, momentum, carry, and defensive factors in a global, multi-asset framework. AQR's research team publishes prolifically, and their public factor data library has become a standard resource for academics and practitioners.

A distinguishing feature of AQR's approach is their insistence on diversification across factors, geographies, and asset classes. They argue that combining many uncorrelated factor bets reduces the probability of long drawdowns relative to any single factor in isolation.

### Dimensional Fund Advisors

Dimensional takes a different tack. Rather than running hedge fund strategies with shorting and high leverage, they manage long-only equity and fixed income portfolios that systematically tilt toward small-cap, value, and profitability factors. Their trading approach is distinctive: instead of mechanically rebalancing on a fixed date (which concentrates trades and increases market impact), they use flexible trading ranges and patient execution to reduce costs.

Dimensional's long-term track record provides evidence that factor premiums can be captured in a real, investable, cost-efficient way. Their close relationship with Fama and French gives them an unusual intellectual credibility in the asset management industry.

### Two Sigma and Renaissance Technologies

At the other end of the spectrum, highly quantitative firms like Two Sigma and Renaissance Technologies use factors as one input among many in complex statistical models. Their approaches typically involve hundreds or thousands of signals - some of which map to traditional factors, others which capture more transient patterns in data. These firms operate at high frequency relative to traditional factor investors, and their edge lies partly in data processing, execution technology, and the combination of many weak signals into a strong aggregate prediction.

For firms like these, factor investing isn't a separate strategy - it's woven into a broader quantitative framework that includes [algorithmic execution](algorithmic-trading-beginners-guide.md), alternative data, machine learning, and sophisticated risk management.

### Implementation Differences

| Aspect | Long-Only Factor Fund (e.g., Dimensional) | Multi-Factor Hedge Fund (e.g., AQR) | High-Frequency Quant (e.g., Two Sigma) |
|----|----|----|----|
| Holding period | Months to years | Weeks to months | Days to weeks |
| Shorting | No | Yes | Yes |
| Leverage | None or minimal | Moderate (2-4x) | Can be high |
| Number of factors | 3-5 | 5-10+ | Hundreds to thousands |
| Data sources | Fundamental, price | Fundamental, price, macro | All of the above plus alternative data |
| Fees | 0.20-0.40% | 1-2% management + performance fee | Not available to outside investors |
| Minimum investment | Low (via ETF or mutual fund) | Typically \$5M+ | Not applicable |

---

## Frequently Asked Questions

### Is factor investing the same as smart beta?

Smart beta is essentially the commercial label that the asset management industry uses for factor investing strategies packaged as index funds and ETFs. The underlying concept is identical: tilting a portfolio toward stocks that score well on specific characteristics like value, momentum, or quality. "Factor investing" is the broader term used in academic research and by institutional investors, while "smart beta" is more common in the retail ETF space. When you buy a smart beta ETF from iShares or Vanguard, you're implementing a factor investing strategy - just through a convenient, low-cost wrapper.

### How long do you need to hold a factor strategy before expecting results?

Factor premiums are long-run phenomena. Any individual factor can underperform for three to five years or more - value's difficult stretch from 2017 to 2020 is a clear example. Most academic research and practitioner guidance suggests a minimum investment horizon of at least five to ten years for a single-factor strategy. Multi-factor portfolios, which combine several factors with low correlation to each other, tend to have shorter drawdown periods and can show their edge over three to five years. The key is that factor premiums are averages over very long periods, and short-term results can diverge substantially from long-term expectations.

### Can individual investors use factor investing, or is it only for institutions?

Individual investors have excellent access to factor investing in 2026. The proliferation of smart beta ETFs from providers like iShares, Vanguard, Dimensional, and Invesco means you can build a multi-factor portfolio with annual fees under 0.30%. You don't need a quantitative background to get started - simply choosing a diversified multi-factor ETF or combining a value ETF with a momentum ETF gives you meaningful factor exposure. That said, understanding what you own and why is important. Factor strategies will underperform the market-cap benchmark at times, and investors who don't understand this are likely to sell at exactly the wrong moment.

### Which factor has the strongest historical evidence?

Momentum has the highest raw historical return premium among the major factors, with gross annual returns typically estimated at 6-8% for a long-short portfolio. However, momentum also has the highest turnover and the most severe crash risk, so net-of-cost returns are lower. Value has the longest research history and the broadest international evidence, documented in virtually every equity market with data going back to the 1920s in the US. Quality and profitability have shorter track records but have shown impressive consistency. There's no single "best" factor - the strongest practical approach is to combine multiple factors, because their return patterns are largely uncorrelated with each other.

### Do factor premiums still exist in 2026, or have they been arbitraged away?

This is the central question in factor investing. The evidence as of 2026 suggests that the major factor premiums persist, though they may be somewhat smaller than their historical averages. Value spreads - the valuation gap between cheap and expensive stocks - remain wide in many markets, suggesting the value premium hasn't been fully competed away. Momentum continues to generate returns in global equities. Quality and low volatility have performed well in recent years. The factors most at risk of being diminished are those that are easiest to implement and have attracted the most capital. Complex, high-turnover factors like short-term momentum in micro-cap stocks are harder to crowd because of capacity constraints, while simple value in large caps is more vulnerable. Diversifying across factors, geographies, and time horizons remains the best defence against premium erosion.

### How does factor investing relate to quantitative trading?

Factor investing is one of the foundational building blocks of quantitative trading. Many quant strategies - from systematic long-short equity funds to multi-asset macro models - start with factor signals as core inputs. The difference is that a pure factor investor might hold a static multi-factor portfolio and rebalance quarterly, while a quantitative trader might combine factor signals with timing models, alternative data, machine learning, and [sophisticated statistical techniques](statistics-for-quantitative-trading.md) to make more dynamic portfolio decisions. If you're interested in quantitative trading as a career, understanding factor investing is an essential starting point - it's the vocabulary and framework that the entire industry uses.
