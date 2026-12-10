# Larry Hilibrand and LTCM's Convergence Trades

> Source: [https://www.quantt.co.uk/resources/larry-hilibrand-ltcm-story](https://www.quantt.co.uk/resources/larry-hilibrand-ltcm-story) · Published 2026-09-29 · Editorial
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A sourced profile of Larry Hilibrand, from Salomon's $23 million trader to LTCM principal, the 1998 recapitalisation and his later work at JWM._

## The \$23 Million Trader

In January 1991, Newsweek reported that Salomon Brothers had paid Lawrence Hilibrand \$23 million for the previous year. He was 31. The firm's bond-arbitrage group had reportedly produced about \$400 million and negotiated a 15% share of its trading profit.

The date is often retold as 1989, 1990 or "his 1990 bonus", depending on whether an account refers to the performance period, payment year or publication. The contemporary [Newsweek report](https://www.newsweek.com/gloomy-wall-streets-23-million-man-202612) is the cleanest formulation, so we do not pretend the ambiguity is settled.

Hilibrand's later place in finance history is clearer. The MIT-trained economist went from John Meriwether's Salomon arbitrage desk to Long-Term Capital Management, where a highly leveraged relative-value portfolio nearly failed in September 1998. This profile focuses on Hilibrand's documented role. Our [LTCM collapse guide](long-term-capital-management-collapse.md) covers the fund as a whole.

---

## Salomon's Relative-Value Machine

Hilibrand held a PhD from MIT and joined a Salomon group populated by economists and mathematically trained traders. A [Harvard Magazine review of Roger Lowenstein's account](https://www.harvardmagazine.com/2001/01/risk-without-reward-html) identifies Hilibrand alongside Eric Rosenfeld, William Krasker and Gregory Hawkins in Meriwether's team.

Their basic problem was not to predict whether all bonds would rise. It was to find two related securities whose prices had moved too far apart, buy the cheaper exposure and sell the dearer one. The familiar example is the liquidity premium between a newly issued US Treasury and a similar older issue. The spread can be small. Applied across many markets with borrowed money, small becomes material.

That description needs two qualifications. "Arbitrage" did not mean risk-free profit: funding costs could rise, a spread could widen and counterparties could demand more collateral. And it is not possible to attribute every Salomon strategy to Hilibrand personally from the public record. The desk traded government bonds, mortgages and related fixed-income instruments; private books did not come with public position logs.

Our [statistical arbitrage guide](statistical-arbitrage-guide.md) explains the wider mean-reversion idea. LTCM's version added far more balance sheet.

---

## From Salomon to LTCM

Meriwether left Salomon after the 1991 Treasury-auction scandal and later assembled LTCM. Hilibrand became one of its principals, alongside traders including Victor Haghani and academics including Robert Merton and Myron Scholes. Merton and Scholes received the 1997 economics prize for work on derivatives pricing; that award did not certify LTCM's portfolio or risk controls.

The fund pursued relative-value opportunities across government bonds, swaps, mortgages, equities and volatility. Some positions were hedged against broad market direction. They were still exposed to liquidity, financing, basis and crowding risk. A position can be neutral to a small parallel move in rates and remain acutely vulnerable to a market-wide demand for cash.

That is the key to the 1998 failure. Russia's 17 August debt moratorium and rouble devaluation intensified a flight to liquid assets. Spreads LTCM expected to converge widened instead. Losses reduced the fund's capital, counterparties became more cautious and the portfolio became harder to unwind without moving prices.

---

## 23 September 1998

The authoritative public chronology comes from the Federal Reserve Bank of New York. Its [1998 annual report](https://www.newyorkfed.org/medialibrary/media/aboutthefed/annual/annual98/report.pdf) says representatives from 17 firms met on 23 September. Fourteen banks and securities firms ultimately agreed to recapitalise LTCM. It was a private-sector transaction: no public money was spent or committed.

A later [New York Fed staff report](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr616.html) gives the numbers: the consortium invested \$3.625 billion for 90% of the fund. Calling that a "\$3.6 billion Fed bailout" gets both the amount and the source of capital wrong. The New York Fed facilitated meetings because it feared a chaotic close-out; creditors supplied the capital and took control.

Lowenstein's reporting, quoted by Harvard Magazine, says LTCM's principals saw their combined investment fall from \$1.8 billion to \$27 million. It describes Hilibrand as having been worth close to \$500 million and emerging \$24 million in debt. These are reported estimates, not audited personal accounts. They do not establish a precise six-week loss or prove that his was the largest individual loss.

---

## Correct Trade, Insolvent Trader

It is comforting to say that LTCM was right eventually and merely ran out of time. The record is less tidy. A New York Fed study says the consortium later made a small profit while winding down the portfolio. That does not prove that every original trade converged or that LTCM would have survived without intervention.

The failure combined several mechanisms:

- gross exposures were enormous relative to equity;
- superficially different trades shared a dependence on normal liquidity;
- losses and collateral demands arrived together;
- selling into a stressed market would have worsened prices.

Saying "correlations went to one" turns that into a slogan. They rose sharply across positions that had looked diversified, but no public risk file shows a literal correlation of one for every trade. The practical lesson is about common failure modes, not a magic coefficient. Our [value-at-risk explainer](value-at-risk-explained.md) shows why historical covariance can miss a funding shock.

---

## Why a Tiny Spread Needs a Large Balance Sheet

A stylised convergence trade shows the attraction and the danger. Suppose an older Treasury yields 5.10% and a similar new issue yields 5.00%. A trader buys the cheaper old bond and shorts the dearer new one, expecting the 10-basis-point gap to narrow.

On \$10 million of matched face value, a small convergence produces a small dollar return after financing. Multiply the position to \$1 billion and the expected dollars become interesting. The directional interest-rate exposure may still appear closely hedged because one bond offsets the other.

But the balance sheet is not hedged against everything. If a rush for liquidity makes investors prefer the newest issue, the spread might widen from 10 to 30 basis points. The old bond falls relative to the short. Mark-to-market losses arrive before any eventual convergence, while the short and financing counterparties may demand collateral.

The exact sensitivity depends on duration. Using the standard small-change approximation,

percentage price change ≈ -modified duration × yield change.

a relative 20-basis-point move with duration five implies roughly a 1% adverse relative price move. On \$1 billion, that is about \$10 million before convexity, financing and hedge imperfections. Ten similar trades are not independent if they all widen when dealers reduce balance-sheet capacity.

This example is illustrative, not a reconstruction of Hilibrand's book. It explains why "the spread eventually converged" is not a complete defence. Survival depends on the path, collateral terms and the amount of unencumbered cash. Expected value alone cannot pay a margin call.

LTCM's creditor problem amplified the same mechanism. Each counterparty could rationally seek more protection without seeing the full set of claims made by other counterparties. The fund could look hedged trade by trade while the system around it became procyclical: falling values caused collateral calls, which made sales more likely, which threatened lower values.

The New York Fed's concern was therefore not that one clever hedge fund deserved saving. It was that an abrupt close-out by many institutions could put the same positions into the market at once. The private consortium bought time for an orderly wind-down.

---

## JWM and the Quiet Years

Meriwether returned with JWM Partners in 1999. Contemporary reporting identifies Hilibrand among the LTCM veterans involved and says the new vehicle promised lower leverage. JWM later suffered heavy losses in the financial crisis and closed in 2009.

There is little reliable public evidence about Hilibrand's work after JWM. "Retired" and "still trading" would both go beyond the record. The accurate answer, as of 8 September 2026, is that he has maintained a low public profile.

That silence leaves the \$23 million headline doing too much work. Hilibrand's more instructive legacy is structural: a collection of individually plausible trades can become one liquidity trade when financed in the same way.

---

## Frequently Asked Questions

### How much did Larry Hilibrand earn at Salomon Brothers?

Newsweek reported in January 1991 that Salomon paid him \$23 million for the previous year. Other retrospective accounts attach the figure to 1989, so the reporting period should be stated rather than silently reconciled.

### Did Larry Hilibrand have a PhD?

Yes. Authoritative retrospective accounts identify him as an MIT PhD. Available primary and authoritative sources do not establish Franco Modigliani as his doctoral supervisor.

### What did Hilibrand do at LTCM?

He was a principal and a leading fixed-income relative-value trader. Precise position ownership is not public, which makes claims that a named trade was exclusively his unsafe.

### Was LTCM rescued by the Federal Reserve?

The New York Fed convened and facilitated discussions, but 14 private firms invested \$3.625 billion for 90% of LTCM. No public money was spent or committed.

### How much did Hilibrand lose?

Lowenstein reported that he had been worth close to \$500 million and was \$24 million in debt after the collapse. Those numbers are journalistic estimates rather than a published personal balance sheet.

### What should quants learn from LTCM?

Model different trades by their shared liquidity and funding dependencies, not only by recent return correlations. Diversification can disappear just when borrowed capital makes it most necessary.
