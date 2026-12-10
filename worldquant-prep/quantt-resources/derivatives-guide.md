# Derivatives: Types, Uses & How They Work in Finance 2026

> Source: [https://www.quantt.co.uk/resources/derivatives-guide](https://www.quantt.co.uk/resources/derivatives-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A comprehensive guide to financial derivatives - the main types (futures, options, swaps, forwards), how they're used for hedging and speculation, pricing basics, and the derivatives market._

## What Are Derivatives?

Derivatives are financial contracts whose value is derived from the price of an underlying asset, index, or rate. They don't represent ownership of the asset itself. Instead, they represent an agreement between two parties to exchange cash flows or assets at a future date, based on what happens to the underlying.

The underlying can be almost anything with a measurable price: individual stocks, stock indices, government bonds, interest rates, currencies, commodities like oil and wheat, or even non-financial quantities like temperature or carbon emissions. What makes a derivative a derivative is that its value depends on - is derived from - something else.

In 2026, the global derivatives market represents over \$600 trillion in notional value outstanding. That figure sounds staggering, but it's a measure of the face value of contracts, not the actual money at risk. The gross market value - the cost of replacing all contracts at current prices - is closer to \$20 trillion. Still enormous, but not the economy-ending number the headline figure suggests.

There are four main types of financial derivatives: futures, options, swaps, and forwards. Each works differently, but they all serve the same basic purposes - transferring risk, expressing a view on price movements, and allowing participants to gain exposure to assets they might not want to (or can't) hold directly.

---

## The Four Main Types of Derivatives

Derivatives fall into four broad categories. Every complex structured product, no matter how exotic, is ultimately built from combinations of these four building blocks.

| Type | Traded Where | Standardised? | Key Feature |
|----|----|----|----|
| Futures | Exchange (CME, ICE, Eurex) | Yes | Obligation to buy/sell at a set price on a set date |
| Options | Exchange and OTC | Mostly yes (exchange); customisable (OTC) | Right, not obligation, to buy/sell |
| Swaps | OTC (increasingly cleared) | No - customised | Exchange of cash flow streams |
| Forwards | OTC | No - customised | Like futures, but private and bespoke |

**Futures** are standardised contracts traded on exchanges. Both parties are obligated to transact at the agreed price when the contract expires. A wheat farmer selling December wheat futures locks in a price today, regardless of where wheat trades in December.

**Options** give the buyer the right, but not the obligation, to buy or sell at a specified price before or on a given date. The buyer pays a premium for this right. If the market moves against them, they simply let the option expire. Options are asymmetric - the most you can lose is the premium you paid, but your upside can be substantial.

**Swaps** are private agreements to exchange cash flows over time. The most common type is the interest rate swap, where one party pays a fixed rate and receives a floating rate (or vice versa). Swaps don't trade on exchanges - they're negotiated between counterparties, though most are now centrally cleared through organisations like LCH or CME.

**Forwards** are the simplest derivative. Two parties agree to trade an asset at a specified price on a future date. Unlike futures, forwards are private contracts - not standardised, not exchange-traded, and not marked to market daily. This makes them flexible but introduces counterparty risk.

For a more introductory treatment of these concepts, see our [introduction to derivatives](introduction-to-derivatives.md).

---

## Futures Contracts in Detail

Futures contracts are the most widely traded derivatives in the world. In 2026, exchanges like the CME Group, ICE, and Eurex process billions of contracts per year across equity indices, interest rates, commodities, and currencies.

A futures contract commits both the buyer and seller to transact a specific quantity of an asset at a pre-agreed price on a specific date. The buyer (long position) profits if the price rises; the seller (short position) profits if it falls.

**The margin system** is what makes futures work. You don't pay the full contract value up front. Instead, you post initial margin - a fraction of the contract's notional value, typically 5-15%. Each day, your position is marked to market: if the price moved in your favour, the profit is added to your margin account; if it moved against you, the loss is deducted. If your account falls below the maintenance margin, you receive a margin call and must top it up.

This daily settlement eliminates the counterparty risk that plagues forward contracts. Because gains and losses are settled every day, neither party ever builds up a large unrealised obligation to the other.

**Settlement** happens in one of two ways. Physical delivery means the underlying asset actually changes hands - the seller delivers barrels of oil or bushels of wheat to the buyer. Cash settlement means the parties simply exchange the cash difference between the futures price and the spot price at expiry. Most financial futures (equity indices, interest rates) are cash-settled. Most commodity futures are also cash-settled in practice, because traders close their positions before the delivery date.

**Example.** Suppose you buy one FTSE 100 futures contract at 8,200 with a multiplier of 10 per point. The notional value is 82,000. Initial margin might be 8,000. If the FTSE rises to 8,300 by settlement, your profit is (8,300 - 8,200) x 10 = 1,000. That's a 12.5% return on your 8,000 margin, from a 1.2% move in the index. This is the power - and the danger - of leverage in derivatives trading.

---

## Options Contracts in Detail

Options are the second most traded type of derivative and arguably the most versatile. They give the holder the right, but not the obligation, to buy or sell an underlying asset at a specified price (the strike price) on or before a specified date.

**Call options** give the holder the right to buy. You'd buy a call if you think the underlying will rise. **Put options** give the holder the right to sell. You'd buy a put if you think the underlying will fall, or if you want to protect an existing position against a decline.

The option buyer pays a premium to the seller (writer) in exchange for this right. The premium is the maximum the buyer can lose. The seller, in contrast, receives the premium but takes on potentially unlimited risk (for a naked call) or substantial risk (for a naked put).

**European vs American options.** European options can only be exercised at expiry. American options can be exercised at any time up to and including expiry. Most listed equity options are American-style; most index options are European-style. The naming has nothing to do with geography.

**Payoff profiles** illustrate the asymmetry. A long call's payoff at expiry is max(S - K, 0) minus the premium. Below the strike, you lose the premium. Above the strike, you gain pound for pound with the underlying. A long put's payoff is max(K - S, 0) minus the premium.

| Position   | Max Loss         | Max Gain         | Breakeven        |
|------------|------------------|------------------|------------------|
| Long call  | Premium paid     | Unlimited        | Strike + premium |
| Long put   | Premium paid     | Strike - premium | Strike - premium |
| Short call | Unlimited        | Premium received | Strike + premium |
| Short put  | Strike - premium | Premium received | Strike - premium |

Options pricing is a rich field in its own right. The key inputs are the underlying price, strike price, time to expiry, volatility, and the risk-free rate. For the mathematical details, see our guides on [option pricing models](option-pricing-models-explained.md) and the [Black-Scholes formula](black-scholes-formula-explained.md).

---

## Swaps

Swaps are the largest segment of the derivatives market by notional value. According to the Bank for International Settlements (BIS), interest rate swaps alone account for roughly \$400 trillion in notional outstanding as of 2026.

A swap is an agreement between two parties to exchange cash flows over a period of time. Unlike futures and options, swaps don't involve the exchange of an asset - they involve the exchange of payment streams calculated according to different formulas.

### Interest Rate Swaps

The plain vanilla interest rate swap is the most common derivative contract in existence. One party pays a fixed interest rate on a notional principal amount; the other pays a floating rate (typically linked to SONIA in the UK or SOFR in the US) on the same notional. Only the net difference is exchanged - the notional principal never changes hands.

**Example.** A company has borrowed 50 million at a floating rate of SONIA + 1.5%. They're worried rates will rise. They enter a swap where they pay a fixed rate of 4% and receive SONIA. Their net borrowing cost is now 4% + 1.5% = 5.5%, regardless of where SONIA goes. They've swapped floating-rate exposure for fixed-rate certainty.

### Currency Swaps

Currency swaps involve exchanging principal and interest payments in one currency for principal and interest payments in another. A UK company with dollar revenue and sterling costs might use a currency swap to lock in an exchange rate over several years, removing FX risk from their business.

### Credit Default Swaps (CDS)

A credit default swap is essentially insurance against a borrower defaulting. The buyer pays a periodic premium (the "spread") to the seller. If the reference entity defaults, the seller compensates the buyer for the loss. CDS became notorious during the 2008 financial crisis - more on that below.

### Total Return Swaps

In a total return swap, one party receives the total economic return of a reference asset (price appreciation plus any income) and pays a financing rate in return. Hedge funds use total return swaps to gain synthetic exposure to assets without owning them directly, which can be more capital-efficient and avoids the need to show up on shareholder registers.

---

## Forward Contracts

Forward contracts are the oldest and simplest form of derivative. Two parties agree today on the price at which they'll trade an asset at a specified future date. No money changes hands until the settlement date, and the contract is private - negotiated directly between buyer and seller.

Forwards predate modern financial markets by centuries. Merchants in ancient Mesopotamia used forward agreements to lock in prices for grain deliveries. The basic structure hasn't changed: you agree a price now, you settle later.

The key difference from futures is the absence of standardisation and exchange infrastructure. Forwards are over-the-counter (OTC) contracts. This gives them flexibility - you can customise the quantity, delivery date, and settlement terms to match your exact needs. But it also introduces counterparty risk: if the other party can't or won't honour the contract, you're left with a loss and no exchange guarantee to fall back on.

**FX forwards** are the most heavily traded forward contracts. A UK importer buying goods priced in dollars might enter a three-month GBP/USD forward to lock in today's exchange rate for a payment due in three months. Without the forward, a move in the exchange rate could wipe out their profit margin.

---

## How Derivatives Are Used

Derivatives serve four primary functions in financial markets: hedging, speculation, arbitrage, and income generation. The same contract can serve different purposes depending on who's trading it and why.

### Hedging

Hedging is the original purpose of derivatives and still the most important. A hedger uses derivatives to reduce or eliminate an existing risk. The wheat farmer selling futures, the airline buying jet fuel forwards, the bank swapping floating-rate exposure for fixed - all are hedging.

Hedging doesn't make risk disappear. It transfers it to someone willing to bear it, usually in exchange for compensation. The farmer gives up the chance of windfall profits in exchange for price certainty. The speculator on the other side of the trade accepts the risk in hope of a gain.

### Speculation

Speculators use derivatives to bet on price movements. Derivatives are attractive for speculation because of leverage - you can control a large notional position with a small amount of capital. A speculator buying FTSE 100 futures doesn't need 82,000 to take a position; they need perhaps 8,000 in margin.

Options add another dimension. You can speculate not just on direction (up or down) but on volatility, the passage of time, and the shape of the probability distribution. This makes options the instrument of choice for traders with nuanced views about how prices will behave.

### Arbitrage

Arbitrageurs exploit pricing inconsistencies between related instruments. If a futures contract is trading at a price that doesn't match the theoretical fair value implied by the spot price and interest rates, an arbitrageur can lock in a risk-free profit by simultaneously buying the cheap instrument and selling the expensive one. This activity keeps derivative prices in line with their underlyings.

### Income Generation

Selling options generates premium income. Covered call writing - selling calls against stock you own - is the most common example. You collect the premium and give up some upside if the stock rallies past the strike. This strategy is widely used by pension funds and income-oriented investors.

---

## The Derivatives Market: OTC vs Exchange-Traded

The derivatives market is split into two segments: exchange-traded derivatives and over-the-counter (OTC) derivatives. The OTC market is far larger.

**Exchange-traded derivatives** are standardised contracts that trade on regulated exchanges. Futures and listed options fall into this category. The exchange acts as the central counterparty (CCP) - it guarantees every trade, so you don't need to worry about whether the person on the other side will honour their obligation. Prices are transparent, margin requirements are enforced, and the contracts are fungible (one contract is identical to another with the same terms).

Major derivatives exchanges in 2026 include the CME Group (Chicago), ICE (Intercontinental Exchange), Eurex (Frankfurt), and the London Metal Exchange (LME). The CME alone processes over 20 million contracts per day on a busy day.

**OTC derivatives** are privately negotiated between two parties, typically large banks, hedge funds, corporates, or institutional investors. Swaps and forwards are overwhelmingly OTC. These contracts can be customised to meet the exact needs of the parties involved, which is their main advantage. The disadvantage is counterparty risk - if one party defaults, the other bears the loss.

Since the 2008 financial crisis, regulators have pushed hard to move OTC derivatives onto central clearing platforms. In 2026, most standardised interest rate swaps and credit default swaps are centrally cleared, meaning a CCP sits between the two parties and guarantees performance. But many bespoke or exotic OTC derivatives are still bilaterally settled.

| Feature           | Exchange-Traded         | OTC                             |
|-------------------|-------------------------|---------------------------------|
| Standardisation   | High                    | Low - customised                |
| Counterparty risk | Eliminated by CCP       | Present (unless cleared)        |
| Transparency      | Full price transparency | Limited                         |
| Liquidity         | Generally high          | Varies widely                   |
| Regulation        | Heavy                   | Increasing since 2008           |
| Examples          | Futures, listed options | Swaps, forwards, exotic options |

---

## Derivatives Pricing Basics

Derivatives pricing rests on one principle: no-arbitrage. If a derivative's price deviates from its theoretical fair value, someone can construct a combination of trades that produces a risk-free profit. In liquid markets, these opportunities are competed away almost instantly, which pins derivative prices to their theoretical values.

**Risk-neutral pricing** is the mathematical framework that implements this idea. The fair price of a derivative equals the expected value of its discounted future payoff, calculated under a special probability measure called the risk-neutral measure. Under this measure, all assets earn the risk-free rate on average. You don't need to forecast whether a stock will go up or down to price an option on it - you only need to know its volatility.

For European options, the [Black-Scholes formula](black-scholes-formula-explained.md) gives a closed-form solution. For more complex derivatives - American options, exotics, interest rate products - numerical methods like binomial trees, Monte Carlo simulation, and finite difference methods are used.

The [Greeks](greeks-and-volatility-in-options.md) measure how a derivative's price changes in response to small changes in its inputs: delta for the underlying price, gamma for the rate of change of delta, theta for time decay, vega for volatility, and rho for interest rates. Understanding the Greeks is essential for anyone trading or risk-managing a derivatives book.

For a detailed treatment of pricing methods with Python implementations, see our [derivatives pricing guide](derivatives-pricing-guide.md).

---

## Risks of Derivatives

Derivatives are powerful tools, but they carry real risks. Several of these risks are amplified by the leverage that derivatives inherently provide.

**Leverage risk.** A small move in the underlying can produce a large move in the derivative's value relative to the capital invested. This works both ways. The same leverage that turns a 1% market move into a 10% return on margin can turn it into a 10% loss just as quickly. Leverage is probably the single biggest source of blowups in derivatives trading.

**Counterparty risk.** In OTC derivatives, you're exposed to the risk that the other party can't meet their obligations. Central clearing has reduced this risk significantly for standardised products, but it hasn't eliminated it for bespoke contracts.

**Complexity risk.** Some derivatives are genuinely difficult to value and risk-manage. Exotic structures with path-dependent payoffs, multiple underlyings, or embedded early-exercise features can behave in ways that aren't intuitive. Models can be wrong. Assumptions can break down. The 2008 crisis showed what happens when market participants trade instruments they don't fully understand.

**Liquidity risk.** Not all derivatives trade in deep, liquid markets. OTC products in particular can be difficult to exit if market conditions deteriorate. During a crisis, liquidity can evaporate precisely when you need it most.

**Basis risk.** A hedge is only as good as the correlation between the hedging instrument and the exposure being hedged. If you're hedging jet fuel costs with crude oil futures, a divergence between the two prices (basis risk) means your hedge won't be perfect.

**Model risk.** Every derivative price comes from a model, and every model involves assumptions. If the model is wrong - volatility isn't constant, returns aren't normally distributed, correlations shift in a crisis - the prices and risk measures it produces will be wrong too.

---

## Derivatives and the 2008 Financial Crisis

The 2008 financial crisis is the most important cautionary tale in derivatives history. While derivatives didn't cause the crisis on their own - the root causes were loose lending standards, housing speculation, and regulatory failures - they amplified it dramatically.

**Collateralised debt obligations (CDOs)** were at the centre. Banks pooled thousands of mortgage loans into securities, sliced them into tranches with different risk profiles, and sold them to investors. The senior tranches were rated AAA by credit rating agencies, on the assumption that enough diversification made them virtually risk-free. That assumption was wrong. When house prices fell across the entire US market simultaneously, the diversification benefit collapsed, and the "safe" tranches suffered massive losses.

**Credit default swaps (CDS)** on mortgage-backed securities amplified the damage. Firms like AIG sold enormous volumes of CDS protection on CDOs, collecting premiums while betting that widespread mortgage defaults wouldn't happen. When they did, AIG owed tens of billions in payouts and had to be bailed out by the US government to prevent a chain reaction of defaults across the financial system.

The key lessons were about concentration, interconnection, and transparency. The OTC CDS market was bilateral and opaque - no one knew the full picture of who owed what to whom. When confidence evaporated, the inability to assess counterparty exposures caused the entire interbank lending market to freeze.

Post-crisis reforms - the Dodd-Frank Act in the US, EMIR in Europe - mandated central clearing for standardised OTC derivatives, trade reporting to repositories, and higher capital requirements for uncleared positions. In 2026, these reforms have made the derivatives market considerably more transparent and resilient, though regulators continue to monitor for new concentrations of risk.

---

## Who Trades Derivatives?

The derivatives market has a wide range of participants, each with different motivations.

**Investment banks** are the backbone of the OTC derivatives market. They act as dealers - making markets in swaps, options, and structured products, warehousing risk, and earning the bid-ask spread. The largest dealers (Goldman Sachs, JPMorgan, Barclays, Deutsche Bank) dominate the market.

**Hedge funds** use derivatives extensively for speculation, hedging, and portfolio construction. Macro funds trade interest rate and currency derivatives to express views on monetary policy. Volatility funds trade options and variance swaps. Relative value funds use derivatives to construct market-neutral positions.

**Corporates** are natural hedgers. Airlines hedge fuel costs. Food companies hedge commodity prices. Multinationals hedge currency exposure. Any company with exposure to a volatile input or output price is a potential derivatives user.

**Pension funds and asset managers** use derivatives for portfolio management. Interest rate swaps allow pension funds to match the duration of their liabilities. Equity index futures provide quick, cheap market exposure. Options strategies generate income or provide downside protection.

**Retail traders** have growing access to derivatives through online brokers. Listed options and futures on major indices, commodities, and currencies are available to individual investors in 2026, though the complexity and leverage involved make these instruments unsuitable for many. Spread betting and contracts for difference (CFDs), popular in the UK, are also derivative products.

**Central banks and governments** use derivatives markets for monetary policy implementation and reserve management. Sovereign wealth funds and central banks trade FX forwards and interest rate swaps as part of their portfolio operations.

---

## Careers in Derivatives

The derivatives industry employs a wide range of professionals, from quantitative researchers developing pricing models to traders managing risk in real time.

**Derivatives traders** manage books of derivatives positions, making markets and expressing views. On the sell side (banks), traders provide pricing and liquidity to clients. On the buy side (hedge funds), traders use derivatives to implement investment strategies. Compensation in derivatives trading is among the highest in finance, particularly at top-tier investment banks and quantitative hedge funds.

**Quantitative analysts (quants)** build and validate the models used to price and risk-manage derivatives. This role requires strong mathematical skills - typically a PhD or master's in mathematics, physics, or financial engineering. Quants work closely with traders to ensure models accurately reflect market behaviour. See our guide on [what a quant does](what-does-a-quant-do.md) for more detail.

**Structurers** design bespoke derivative products for institutional clients. A pension fund might need a specific risk profile that can't be achieved with standard products - a structurer combines vanilla derivatives into a custom solution. This role requires both technical knowledge and client-facing skills.

**Risk managers** monitor and control the risk of derivatives portfolios. They ensure that trading desks stay within their limits, stress-test positions against adverse scenarios, and report risk exposures to senior management and regulators.

**Quantitative developers** build the technology infrastructure that supports derivatives trading - pricing engines, risk systems, real-time market data feeds, and execution platforms. Strong programming skills in Python, C++, or Java are essential.

| Role | Typical Background | UK Salary Range (2026) |
|----|----|----|
| Junior derivatives trader | Maths/physics degree, graduate programme | 50,000 - 80,000 + bonus |
| Quantitative analyst | PhD maths/physics/CS | 70,000 - 130,000 + bonus |
| Structurer | Engineering/maths degree, MBA | 80,000 - 150,000 + bonus |
| Risk manager | Quantitative degree, CFA/FRM | 60,000 - 120,000 + bonus |
| Quant developer | CS/maths degree | 70,000 - 140,000 + bonus |

---

## Regulation of Derivatives in 2026

Derivatives regulation has tightened considerably since the 2008 crisis. The goal has been to increase transparency, reduce systemic risk, and ensure that the failure of a single large participant doesn't cascade through the financial system.

In the UK, derivatives markets are regulated by the Financial Conduct Authority (FCA) and the Prudential Regulation Authority (PRA). The UK's post-Brexit regulatory framework - UK EMIR - requires central clearing of standardised OTC derivatives, reporting of all derivative transactions to trade repositories, and risk mitigation techniques for uncleared derivatives.

**Central clearing** is the most significant structural change. When a derivative is centrally cleared, a CCP (such as LCH or ICE Clear Europe) steps in between the two original parties, becoming the buyer to every seller and the seller to every buyer. This eliminates bilateral counterparty risk but concentrates risk at the CCP itself, which must be extremely well capitalised and risk-managed.

**Margin requirements** for uncleared derivatives have been phased in globally since 2016. Firms must post initial margin (upfront collateral) and variation margin (daily mark-to-market payments) for their uncleared OTC positions, reducing the build-up of uncollateralised exposures.

**Trade reporting** means every derivative transaction must be reported to a registered trade repository, giving regulators a comprehensive view of market activity and exposures. This addresses the transparency gap that contributed to the 2008 crisis.

---

## Frequently Asked Questions

### What are derivatives in simple terms?

Derivatives are financial contracts whose value comes from the price of something else - called the underlying. The underlying could be a stock, a bond, a commodity, an interest rate, or a currency. The contract itself specifies what happens (payment, delivery, exercise rights) depending on how the underlying's price changes. The four main types are futures, options, swaps, and forwards. They're used by businesses to manage risk, by investors to speculate on price movements, and by financial institutions to manage their balance sheets.

### What is the difference between futures and forwards?

Futures and forwards both commit two parties to trade an asset at a set price in the future, but they differ in important ways. Futures are standardised, exchange-traded, and settled daily through a margin system - the exchange guarantees performance, eliminating counterparty risk. Forwards are private OTC contracts between two parties, fully customisable but carrying counterparty risk since there's no exchange standing behind the trade. Futures are more liquid; forwards are more flexible.

### How big is the derivatives market?

The global derivatives market has a notional value outstanding of roughly \$600 trillion according to the Bank for International Settlements. This notional figure represents the face value of all contracts and overstates the actual economic exposure. The gross market value - what it would cost to replace all contracts at current prices - is closer to \$20 trillion. Interest rate derivatives make up the largest segment by far, followed by foreign exchange derivatives and credit derivatives.

### Are derivatives risky?

Derivatives themselves are neither safe nor dangerous - it depends entirely on how they're used. A farmer selling wheat futures to lock in a price is reducing risk. A speculator buying out-of-the-money call options with money they can't afford to lose is taking on substantial risk. The main risks are leverage (small price moves can cause large gains or losses relative to capital), counterparty risk (particularly for OTC products), complexity (some structures are genuinely difficult to understand and value), and liquidity risk (some markets can dry up in a crisis). Used carefully, derivatives are essential risk management tools. Used recklessly, they can cause enormous losses.

### What qualifications do you need to trade derivatives?

There's no single required qualification, but the field is highly quantitative. Most derivatives traders at investment banks and hedge funds have degrees in mathematics, physics, engineering, computer science, or economics from top universities. Many have postgraduate degrees. Professional qualifications like the CFA, FRM, or CQF are common. Programming skills in Python and often C++ are increasingly expected. Beyond formal qualifications, derivatives trading demands strong analytical thinking, an intuitive feel for risk, and the ability to make decisions under pressure.

### How do derivatives differ from stocks and bonds?

Stocks represent ownership in a company. Bonds represent a loan to a company or government. Both are primary securities - they have intrinsic value based on the issuer's cash flows and assets. Derivatives are secondary instruments - their value is derived from the price of an underlying asset, which could be a stock, a bond, or something else entirely. You can hold a stock indefinitely; most derivatives have an expiry date. Derivatives also allow leverage - you can control a large position with relatively little capital - and they can be used to profit from falling prices as easily as rising ones.
