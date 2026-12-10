# Trillium Trading Interview: Trader and Internship Process

> Source: [https://www.quantt.co.uk/resources/trillium-trading-interview](https://www.quantt.co.uk/resources/trillium-trading-interview) · Published 2026-10-05 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A current Trillium Trading interview guide using the firm's published trader, internship and technology processes, with role-specific preparation advice._

## First, identify the Trillium role

Trillium is not presenting itself as a generic “quant firm”. Its [current company description](https://www.trlm.com/about-us/) is more particular: an independent proprietary trading business founded in 2003, built around traders, in-house technology and risk management. Current job copy names US equities, US options, Canadian equities and OTC equities.

The official [contact page](https://www.trlm.com/contact/) lists a New York headquarters and trading floors in Chicago and Miami. AUM is not a useful descriptor here because Trillium trades firm capital rather than managing a public fund whose assets are marketed to outside investors.

There are three recruitment routes worth separating:

- full-time equity trader;
- trader internship; and
- technology and operations.

Trillium publishes a process for each. That makes old “superday” anecdotes less useful than the firm's own pages.

## Full-time trader process

The [trader careers page](https://www.trlm.com/careers-trader/) sets out six steps:

1.  application through the careers portal;
2.  candidate assessment tests;
3.  a 30-minute screen with the senior recruiting lead;
4.  an in-person visit to a trading floor, with a remote option;
5.  a 20-minute virtual final interview with the Managing Director of Trading; and
6.  an offer by email if selected.

Trader roles usually open in late summer. The page gives cohort-specific application dates, so check the live page or create a candidate profile rather than relying on last year's calendar.

Trillium does not publish the subjects, duration or pass mark for its assessment tests. Mental arithmetic, probability and market games appear in candidate reports, but they should be treated as reports, not guaranteed rounds. Prepare them because they are relevant to trading judgement, not because an unaffiliated guide says a particular puzzle is “real”.

## Decide whether trader training fits you

The full-time route is for candidates who want to develop as discretionary equity traders inside a proprietary firm. That differs from applying for a pure quantitative research seat, a software role or a market-making desk whose central task is continuously quoting two-sided markets. Trillium's own trader material emphasises market analysis, its proprietary platform, risk management and progressively greater responsibility.

Evidence of fit should therefore combine interest with decisions. Following markets is useful, but “I read financial news” says little. Prepare an example where you formed a view from incomplete evidence, sized the consequence, updated when facts changed and reviewed the outcome without hindsight. The example can come from trading, sport, research or another competitive setting, provided you can distinguish process quality from luck.

Also test the fit in the other direction. Ask how trainees receive feedback, how performance is evaluated while they are learning and how different products or trading styles are introduced. The firm's public pages describe substantial training but do not disclose a universal syllabus. A candidate should be comfortable being coached, making repeated decisions and owning errors. Someone more motivated by long research cycles, software construction or externally managed portfolios may have a stronger match elsewhere, including Trillium's technology route.

## Internship process

The [trader internship page](https://www.trlm.com/careers-internship/) uses the same broad sequence: application, assessments, a 30-minute recruiting interview, a trading-floor interview and a 20-minute virtual final. Intern roles usually open in March, pause around mid-June and reopen in late July.

The published eligibility and work are more informative than rumoured acceptance rates. Trillium targets rising college seniors who can show curiosity, competitiveness and achievement. Interns analyse market data and microstructure, work on team projects, learn the proprietary platform and receive mentorship. The firm says approximately half of its full-time traders began as interns; it does not publish cohort sizes or a programme “pass rate”.

## Technology and operations process

For technology and operations, Trillium publishes a shorter [role-specific route](https://www.trlm.com/careers-tech-operations/): application, screen interview, technical interview, in-person meeting with the team and hiring manager, then offer. There is no official support for prescribing Python, C++ or a standard algorithm set across every opening.

Read the vacancy for the actual system. Trillium says its tools are built, tested and optimised in-house with direct trader collaboration. A strong engineer should be ready to discuss user feedback, data correctness and operational resilience as well as code complexity.

## What to prepare for a trader interview

### Know the tape, not merely the vocabulary

Follow a handful of liquid equities closely enough to explain a move without hindsight theatre. Separate a market-wide move from company news, distinguish price from liquidity and say what evidence would change your view. Trillium's public materials emphasise US and Canadian equities and options; there is no reason to rehearse a rates-volatility monologue unless the role asks for it.

### Make risk decisions explicit

For any trading example, state entry logic, size, liquidity, time horizon, invalidation and exit. “I would cut the loss” is incomplete unless you can say what observation tells you the original trade is no longer attractive. The firm says risk limits grow as a trader advances, but it publishes no starting-capital band or timetable for receiving a solo book.

### Keep arithmetic serviceable

You may need percentages, expected values and position P&L quickly. Practise until calculation no longer consumes the attention needed for the trading decision. The [mental maths question bank](quant-mental-math-questions.md) is useful for this, but speed targets copied from options-market-making firms are not Trillium policy.

### Understand equity microstructure

Be able to reason about spread, depth, queue priority, adverse selection, opening and closing auctions, halts and the difference between displayed and executable liquidity. Our [market microstructure guide](market-microstructure-guide.md) supplies the foundations.

### Distinguish a trade from a story

For a market view, build the chain from observation to action. A fact such as stronger guidance is not automatically bullish at the current price. Ask what expectations were embedded, who may need to trade, where liquidity sits and over what horizon the information should matter. Then define a price or event that would weaken the thesis.

During discussion, separate what you know from what you infer. If an interviewer adds a large seller, a volatility halt or a sector reversal, restate the new information before changing the trade. This makes reasoning auditable. It is better to choose no trade because payoff and information are unclear than to force a directional opinion for every scenario.

### Review decisions without rewriting them

Keep a small preparation journal for several sessions. Before or during the market, record a hypothesis, expected catalyst, entry condition, risk and invalidation. Afterwards, compare the realised path with the one you anticipated. Attribute the result to information, execution, sizing and chance. This produces concrete evidence that you can learn from repeated decisions, which is closer to Trillium's published work than a memorised answer about being passionate about markets.

For internship candidates without trading experience, the same method can be applied to a paper portfolio. Label it honestly. Do not imply live performance or hide that fills are simulated. The value lies in the chronology of the decision and the quality of the review, not in manufacturing a profitable track record.

## Original exercises for Trillium candidates

These prompts are written for practice. They are **not authenticated Trillium questions**.

### An earnings gap

A liquid stock opens 8% higher after earnings, trades down for twenty minutes and then stabilises on heavy volume. What would you inspect before taking a position?

Build an evidence tree: guidance and estimates, overnight and opening-auction volume, sector moves, spread and depth, block prints, news chronology and nearby technical levels. Give conditions for long, short and no trade. “It will fill the gap” is not a thesis.

### Thin displayed liquidity

You want to buy 20,000 shares, but the best offer shows only 700. How do you decide whether the market can absorb the order?

Discuss recent prints, replenishment, hidden liquidity, participation rate, urgency, volatility and information leakage. Quote size is evidence, not total available liquidity. Explain how you would stage the order and what would cause you to stop.

### A losing position

Your position is down, but the market has not reached your original invalidation level. Do you hold it?

Recalculate with current information. Has the expected payoff changed? Is liquidity deteriorating? Has the position become too large relative to realised volatility or correlated exposure? A pre-trade stop is a control, not an excuse to ignore new evidence.

### A trader-facing feature

A trader asks an engineer for a hotkey that cancels and replaces every working order in a symbol. What should happen before it ships?

Clarify exchange and risk constraints, define atomicity, handle partial fills and stale acknowledgements, add limits and audit logs, test failure paths and design a safe rollout. The point is collaboration under real trading consequences.

## Training claims: what the firm actually says

Trillium promises extensive education, an assigned trainer, collaboration with experienced traders and progressively larger positions and risk limits. It also says traders never put up their own money. Those are useful, attributable facts.

It does not publish a week-by-week classroom syllabus, a starting allocation, a fourth-month launch date or a survival rate. Plan around the published process, not around numbers the employer has never committed to.

For a wider view of the career, see the [proprietary trading firms guide](prop-trading-firms-guide.md) and [quant trader career guide](quant-trader-career-guide.md).

## Frequently Asked Questions

### What is the official Trillium trader interview process?

Trillium lists an application, assessment tests, a 30-minute recruiting screen, a trading-floor interview, a 20-minute virtual final interview and then an offer decision. The detailed content of the assessments is not published.

### Where can a Trillium trader work?

Trillium's current trading floors are in New York, Chicago and Miami. The same offices are offered on current equity-trader applications, subject to the vacancy.

### Does Trillium require a finance degree?

Its internship page welcomes rising seniors with an interest in trading regardless of major. Candidates still need to show curiosity, competitiveness and achievement, and each full-time vacancy may set its own requirements.

### Is Trillium's process the same for developers?

No. Technology and operations candidates follow a screen, technical interview and in-person team meeting. Technical content should be taken from the live job description rather than inferred from the trader assessments.
