# Belvedere Trading Interview: Process

> Source: [https://www.quantt.co.uk/resources/belvedere-trading-interview](https://www.quantt.co.uk/resources/belvedere-trading-interview) · Published 2026-05-02 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_The full Belvedere Trading interview guide - online assessments, the trader test, real probability and options questions._

## What to Expect from a Belvedere Trading Interview

Belvedere Trading is one of the largest options market-making firms in Chicago, sitting alongside DRW, Wolverine and Group One in the Chicago Loop's prop trading scene. They are smaller and more selective than SIG or Optiver - the entire firm is around 250 people - and the interview reflects that. You will face fewer rounds, but each one is more directly with senior traders.

This guide covers Belvedere's full process for trader and software developer roles, the question types that come up most often, and a four-week preparation plan you can run alongside the [Quantt coding tests](https://www.quantt.co.uk/app/coding-tests).

---

## Belvedere Trading at a Glance

- **Founded:** 2002
- **Headquarters:** Chicago, Illinois
- **Size:** ~250 employees
- **What they trade:** Equity index options (S&P, Russell, Nasdaq), VIX derivatives, ETF options
- **Roles they hire:** Junior Trader, Quantitative Trader, Software Engineer, Risk Analyst
- **Application route:** [careers page](https://www.belvederetrading.com/careers/) or via the [Belvedere Trading firm page](https://www.quantt.co.uk/quant-firms/belvedere-trading) on Quantt

For broader context on Chicago's options market makers, see our [prop trading firms guide](prop-trading-firms-guide.md).

---

## The Interview Process

### Stage 1: Online Assessment

A 60-minute timed test with 30 to 40 questions on mental maths, basic probability and pattern recognition. Belvedere's OA is shorter than SIG's but the bar is similar - speed matters as much as accuracy. Pass rates are around 25 to 30%.

### Stage 2: First-Round Interview

A 45-minute virtual interview, usually with one trader and one HR business partner. Trader candidates get a mix of brain teasers and a short market-intuition discussion. Developer candidates get live coding in Python or C++.

### Stage 3: Super Day in Chicago

Belvedere flies promising candidates to Chicago for an in-person Super Day. Four to five back-to-back interviews, one or two trading exercises, and lunch with the team. Decisions usually arrive within a week.

---

## How Interviews Differ by Role

### Junior Trader

The most-hired track. Heavy on probability, mental maths and decision-making under uncertainty. Expect rapid-fire arithmetic questions throughout the day - candidates who can do two-digit multiplication in under three seconds have a real advantage.

Typical split: 35% probability, 30% mental maths, 25% market intuition, 10% behavioural.

### Quantitative Trader

More statistical than the junior trader role. Questions on volatility surfaces, the Greeks, and time-series analysis. Expect to discuss specific options strategies (verticals, calendars, condors) and how they behave in different vol regimes.

### Software Engineer

A standard FAANG-style technical interview with a trading-systems flavour. C++ is heavily favoured - expect questions on memory layout, lock-free data structures, and low-latency message passing. Python is acceptable for some teams.

---

## Real Question Types

### Probability and Mental Maths

**Question 1: Coin sequence** You flip a fair coin until you get HTH. What is the expected number of flips?

*Approach:* Set up states based on what you have just flipped. Solve a small system of equations. Answer is 10.

**Question 2: Mental arithmetic** What is 7 \* 8 \* 9 / 6?

*Approach:* Reorder. (8/6) is awkward, but 9/6 = 1.5, so 7 \* 8 \* 1.5 = 56 \* 1.5 = 84.

### Market and Options

**Question 3: Vega intuition** You are long an at-the-money call. Implied vol drops by one point. What happens to your P&L, and roughly by how much for a one-year option on a \$100 stock?

*Approach:* Vega for an ATM one-year option is roughly S \* sqrt(T) / (some constant near 25), giving vega around \$0.40 per vol point per share. So a one-point drop costs you roughly \$0.40 per share.

**Question 4: Spreads** Why might a market maker quote a wider bid-ask spread on out-of-the-money calls than at-the-money calls of the same expiry?

*Approach:* Lower liquidity, harder to hedge (lower delta means smaller position needed but also less informative), higher gamma risk relative to vega, and adverse selection - OTM call buyers often have specific information about a tail event.

### Coding (Developer Roles)

**Question 5: Sliding window maximum** Given a stream of prices and a window size N, return the rolling maximum. Aim for O(n) total work.

``` python
from collections import deque

def rolling_max(prices: list[float], n: int) -> list[float]:
    window: deque[int] = deque()
    out = []
    for i, p in enumerate(prices):
        while window and prices[window[-1]] <= p:
            window.pop()
        window.append(i)
        if window[0] <= i - n:
            window.popleft()
        if i >= n - 1:
            out.append(prices[window[0]])
    return out
```

A monotonic deque is the right shape. Each element is added and removed at most once.

---

## How to Prepare - A Four-Week Plan

**Week 1: Mental maths.** Daily 30-minute drills on Zetamac, target 40+ correct in two minutes by end of week.

**Week 2: Probability and brain teasers.** Work through chapters 1 to 6 of *A Practical Guide to Quantitative Finance Interviews* (Xinfeng Zhou) and *Heard on the Street*.

**Week 3: Options theory.** Read the first half of *Options, Futures and Other Derivatives* (Hull). Understand the Greeks intuitively, not just formally - see our [Greeks and volatility in options](greeks-and-volatility-in-options.md) guide.

**Week 4: Mock interviews.** Three 45-minute sessions per week with a study partner, alternating between probability, mental maths, and market intuition.

---

## What Belvedere Looks For Beyond Technical Skill

Belvedere has a notably tight culture. The firm rarely hires laterally and traders often spend their entire careers there. Interviewers screen heavily for two things beyond technical ability: composure under repeated pushback (they will challenge correct answers to test how you respond), and genuine interest in markets versus interest in just being paid well.

For broader context on the skills that translate across the quant industry, see our [quantitative analyst career guide](quantitative-analyst-career-guide.md).

---

## Compensation & recruiting notes

Pay ranges in this guide are **illustrative estimates** from publicly discussed bands and anecdotal reports - not official figures from the employer. Packages vary widely by desk, office, performance, and year. Hiring processes change; **nothing here guarantees** an interview, assessment format, or offer.

---

## Frequently Asked Questions

### How hard is it to get a Belvedere Trading interview?

Selective. Belvedere hires roughly 20 to 30 graduate traders each year, primarily from Chicago-area universities (Northwestern, University of Chicago, UIUC) and a small number of east-coast targets. Strong OA performance is the route in for non-target candidates.

### Does Belvedere hire from non-target universities?

Yes, but the bar is high. The OA is often described as a leveller - candidates who score in the top 10% frequently progress to interviews regardless of school, but thresholds change and nothing is guaranteed. Demonstrable signals like ICPC results, a competitive trading record, or significant open-source contributions all help.

### What programming languages should I know for a Belvedere interview?

For trader roles, no programming is required for the interview itself, though basic Python comfort helps once you join. For software engineer roles, C++ is heavily favoured. Some teams use Python or Rust.

### How does Belvedere's compensation compare to other prop firms?

Belvedere sits in the upper-middle tier of Chicago prop firms. Graduate traders typically receive \$150,000 to \$200,000 in their first year (base plus signing bonus plus first-year guarantee), with senior traders earning into the seven-figure range based on P&L. See our [quantitative analyst salary guide](quantitative-analyst-salary-guide.md) for cross-firm comparison.

### How is Belvedere different from DRW or Group One?

DRW is broader (fixed income, energy, crypto, equities) and significantly larger. Group One is more focused on equity options and slightly more institutional in feel. Belvedere is the most options-pure of the three and has a culture closer to a partnership than a corporation.

### Can I reapply if rejected?

Yes, after 12 months. Candidates who reapply with a clear demonstration of improvement (a higher-scoring re-take of a similar OA, a relevant project, or a different angle on their experience) often do well on the second attempt.
