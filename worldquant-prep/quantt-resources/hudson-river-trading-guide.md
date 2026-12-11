# Hudson River Trading Careers & Interview Guide 2026

> Source: [https://www.quantt.co.uk/resources/hudson-river-trading-guide](https://www.quantt.co.uk/resources/hudson-river-trading-guide) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_HRT careers 2026 - what Hudson River Trading does, roles, interview themes and publicly discussed compensation. Pair with the HRT interview guide._

## What Is Hudson River Trading?

Hudson River Trading (HRT) is one of the world's largest quantitative trading firms and market makers, founded in 2002 and headquartered in New York City. The firm is known for its extreme commitment to technology - building custom hardware, designing proprietary FPGA systems, and running some of the lowest-latency trading infrastructure in the industry.

HRT was established by veterans of the quantitative trading industry who saw an opportunity to build a firm where technology and research were treated as equal partners. Unlike many competitors that outsource parts of their tech stack, HRT designs and builds nearly everything in-house - from network switches to trading algorithms. The firm now employs over 600 people across offices in New York, London, Singapore, Austin, Chicago, and Boulder, Colorado.

In 2026, HRT remains one of the most active participants on major exchanges worldwide. They trade across equities, options, futures, fixed income, and cryptocurrency markets. If you're exploring the wider [prop trading industry](prop-trading-firms-guide.md), HRT consistently ranks among the top firms by volume, influence, and compensation.

---

## What Does Hudson River Trading Do?

HRT is primarily a market maker and quantitative trading firm. They provide liquidity to financial markets by continuously quoting bid and ask prices across thousands of instruments, profiting from the spread while managing inventory risk through sophisticated statistical models.

### Market Making

Market making is HRT's core activity. The firm quotes prices on equities, ETFs, options, and futures across exchanges in the US, Europe, and Asia-Pacific. Their systems process millions of market data messages per second and adjust quotes in microseconds. This isn't manual trading - it's fully automated, driven by quantitative models that account for factors like order flow, volatility, correlation, and inventory position.

HRT's market-making operation spans multiple asset classes. They're one of the designated market makers (DMMs) on the New York Stock Exchange and are active on virtually every major electronic exchange globally. Their share of US equity volume alone makes them one of the most significant liquidity providers in the world.

### Statistical Arbitrage and Alpha Generation

Beyond pure market making, HRT runs statistical arbitrage strategies that identify and exploit pricing inefficiencies across correlated instruments. These might involve pairs trading, cross-asset relative value, or more complex multi-factor models. The research teams constantly develop new signals and strategies, testing them against historical data before deploying them in live markets.

### Cryptocurrency and Digital Assets

HRT expanded into cryptocurrency trading through its subsidiary, HRT Crypto (previously known as Hudson River Trading Crypto). The team trades across major centralised and decentralised exchanges, applying the same quantitative rigour and low-latency approach that defines HRT's traditional markets business. This division has grown substantially since its launch.

---

## HRT's Technology and Infrastructure

HRT's technology is what sets it apart from most competitors. The firm treats technology not as a support function but as its primary competitive advantage. If you're interested in [how hardware acceleration is used in quantitative finance](hardware-acceleration-for-quant.md), HRT is one of the firms pushing the boundaries hardest.

### Custom Hardware and FPGAs

HRT is one of the few trading firms that designs and manufactures custom hardware. Their FPGA (Field-Programmable Gate Array) systems sit at the heart of their trading infrastructure. FPGAs allow the firm to execute trading logic directly in hardware, bypassing the latency that comes with software running on general-purpose CPUs. This approach shaves microseconds - sometimes nanoseconds - off execution times, which matters enormously in high-frequency market making.

The firm's hardware engineering team works on everything from custom network interface cards to bespoke circuit board designs. This level of investment in physical infrastructure is rare even among top-tier quantitative firms. Jane Street and Two Sigma, for example, are primarily software-driven operations. HRT's willingness to go deep into hardware gives them a distinct edge in latency-sensitive strategies.

### Software Stack

On the software side, HRT's core systems are built primarily in [C++](cpp-in-quantitative-finance.md), which remains the industry standard for low-latency trading applications. The firm also uses Python extensively for research, data analysis, and strategy prototyping. Some teams have adopted [Rust](rust-for-low-latency-trading.md) for new performance-critical components where memory safety is a priority.

Their internal tools and infrastructure are sophisticated. HRT maintains its own build systems, testing frameworks, deployment pipelines, and monitoring dashboards. Engineers work with petabytes of market data stored in custom-built data systems optimised for both historical research and real-time processing.

### Co-location and Network Infrastructure

Like all serious market makers, HRT co-locates servers directly in exchange data centres to minimise the physical distance - and therefore the latency - between their systems and the exchange's matching engine. They maintain co-location presence at major exchanges including NYSE, NASDAQ, CME, CBOE, and multiple European and Asian venues.

But HRT goes further than simply renting rack space. They optimise at the network level, designing custom networking solutions and working on microwave and laser communication links between data centres. The goal is always the same: reduce the time between observing a market event and acting on it.

---

## Careers at Hudson River Trading

HRT hires across four main tracks: algorithm developer, quantitative researcher, quantitative trader, and core engineer. Each role contributes differently to the firm's trading operation, and the interview process varies significantly between them. For broader context on quant career paths, our [quant trader career guide](quant-trader-career-guide.md) covers the full range of options.

### Algorithm Developer

Algorithm developers at HRT sit at the intersection of software engineering and quantitative research. They design, build, and optimise the trading systems that execute HRT's strategies. This means writing ultra-low-latency C++ code, working closely with researchers to implement new models, and continuously improving the firm's execution quality.

Strong candidates typically have a degree in computer science, maths, or physics, plus demonstrable skill in C++ and systems programming. Experience with networking, concurrency, and performance optimisation is highly valued. Many algorithm developers come from competitive programming backgrounds.

### Quantitative Researcher

Quant researchers at HRT develop the mathematical models and trading strategies that drive the firm's PnL. This involves analysing large datasets, identifying statistical patterns, building predictive models, and rigorously testing hypotheses before deployment. Researchers use Python and R for analysis, with C++ for anything that needs to run in production.

The research team is relatively flat, giving junior researchers meaningful responsibility early. HRT tends to hire researchers with PhDs in maths, statistics, physics, or computer science, though exceptional candidates with master's degrees or strong research experience are also considered.

### Quantitative Trader

Quant traders at HRT combine market intuition with quantitative analysis. They monitor live strategies, adjust parameters based on changing market conditions, investigate unexpected behaviour, and work with researchers to improve models. The role requires both technical ability and the judgement to make real-time decisions when markets move unexpectedly.

Traders tend to have strong maths backgrounds and quick mental arithmetic skills. Many come from maths or physics programmes at top universities. Unlike some firms where traders are pure execution, HRT traders are actively involved in strategy development.

### Core Engineer

Core engineers build and maintain the foundational infrastructure that everything else runs on. This includes internal tools, data pipelines, storage systems, networking, monitoring, and deployment. It's a traditional software engineering role, but the performance requirements and scale of data involved are unusually demanding.

HRT also hires for specialised roles in hardware engineering, FPGA development, network engineering, and site reliability. These positions require deep domain expertise and are particularly unique to firms that build their own hardware.

### Internships

HRT runs competitive internship programmes for students in their penultimate or final year. Internships typically last 10 to 12 weeks over the summer and are available across all four tracks. Interns work on real projects alongside full-time teams, and a strong internship performance is the most reliable path to a full-time offer. Applications for the 2026 summer cycle typically open in August or September of the preceding year.

---

## Hudson River Trading Salary and Compensation

HRT's compensation is among the highest in the quantitative trading industry. Like most prop firms, the structure combines a base salary with a performance bonus, and the bonus component can be substantial - often exceeding the base for mid-career and senior professionals.

The following table shows estimated total compensation ranges for 2026 across HRT's main offices in New York and London. These figures are based on industry reports, Glassdoor data, and compensation surveys. Actual numbers vary based on individual performance, team profitability, and market conditions.

| Role | Level | NYC Total Comp (USD) | London Total Comp (GBP) |
|----|----|----|----|
| Algorithm Developer | Junior (0-2 yrs) | \$200,000 - \$350,000 | £150,000 - £280,000 |
| Algorithm Developer | Mid (3-5 yrs) | \$350,000 - \$600,000 | £280,000 - £500,000 |
| Algorithm Developer | Senior (6+ yrs) | \$600,000 - \$1,200,000+ | £500,000 - £950,000+ |
| Quant Researcher | Junior (0-2 yrs) | \$250,000 - \$400,000 | £180,000 - £320,000 |
| Quant Researcher | Mid (3-5 yrs) | \$400,000 - \$700,000 | £320,000 - £550,000 |
| Quant Researcher | Senior (6+ yrs) | \$700,000 - \$1,500,000+ | £550,000 - £1,100,000+ |
| Quant Trader | Junior (0-2 yrs) | \$250,000 - \$450,000 | £180,000 - £350,000 |
| Quant Trader | Mid (3-5 yrs) | \$450,000 - \$800,000 | £350,000 - £600,000 |
| Quant Trader | Senior (6+ yrs) | \$800,000 - \$2,000,000+ | £600,000 - £1,400,000+ |
| Core Engineer | Junior (0-2 yrs) | \$180,000 - \$300,000 | £130,000 - £240,000 |
| Core Engineer | Mid (3-5 yrs) | \$300,000 - \$500,000 | £240,000 - £400,000 |
| Core Engineer | Senior (6+ yrs) | \$500,000 - \$900,000+ | £400,000 - £700,000+ |
| Summer Intern | 10-12 weeks | \$15,000 - \$20,000/month | £10,000 - £15,000/month |

A few important notes on HRT compensation:

- **Bonus weighting is high.** At senior levels, bonuses can represent 60-80% of total comp. This means the range is wide because it depends heavily on firm and individual performance.
- **London vs New York.** London salaries are generally 15-25% lower in nominal terms, which partly reflects the lower tax burden and different cost-of-living profile. HRT's London office has grown and offers a genuine alternative to the New York headquarters.
- **Benefits.** HRT offers comprehensive benefits including health insurance, retirement contributions (401(k) in the US, pension in the UK), relocation assistance, free meals, and various wellbeing perks. The firm also covers exam fees for professional qualifications.

---

## The HRT Interview Process

HRT's interview process is rigorous and multi-staged, typically lasting four to eight weeks from initial application to final offer. The specifics depend on the role, but the overall structure follows a consistent pattern.

### Stage 1: Application and Screening

Submit your application through HRT's careers page. The firm recruits heavily from top universities - MIT, Stanford, Cambridge, Oxford, Imperial, ETH Zurich, Caltech, and similar programmes feature prominently. However, HRT also considers applications from non-traditional backgrounds if the technical skills are strong. A compelling GitHub profile, competitive programming achievements (Codeforces, TopCoder, ICPC), or published research can all strengthen an application.

### Stage 2: Online Assessment

Most candidates receive a timed online assessment as the first active step. For algorithm developer and engineering roles, this typically involves two to three algorithmic coding problems to be solved in 60 to 90 minutes, similar in format to LeetCode hard problems but often with a systems or performance twist.

For quant researcher and trader roles, the assessment leans towards probability, statistics, and mental arithmetic. Expect questions on conditional probability, expected value calculations, and rapid estimation. Speed matters - the tests are designed so that most candidates won't finish comfortably.

### Stage 3: Phone or Video Interviews (1-2 Rounds)

Successful candidates move to one or two technical interviews lasting 45 to 60 minutes each. Algorithm developers face live coding sessions focused on C++ and systems-level thinking. Researchers discuss probability, statistics, and modelling approaches. Traders face probability brainteasers, mental maths, and questions about market microstructure.

These rounds are evaluative but also conversational. HRT interviewers want to understand how you think, not just whether you can reach the right answer. Explaining your reasoning clearly is as important as getting the solution.

### Stage 4: On-site or Virtual Final Round

The final round consists of four to six interviews over the course of a day. Each session lasts 45 to 60 minutes and covers a different area. For algorithm developers, expect a mix of C++ coding, system design, and a discussion of past projects. Researchers face deeper statistical and modelling questions, often involving whiteboard derivations. Traders play mock trading games and face rapid-fire estimation questions.

The on-site is held at HRT's New York headquarters on Hudson Street (yes, they're named after the river, and their office overlooks it) or at the London office. Virtual final rounds are also available and have become standard since 2020.

### Offers and Timelines

HRT typically extends offers within one to two weeks of the final round. They're known for moving quickly once a decision is made. Offers are competitive and usually come with an exploding deadline of two to four weeks.

---

## How to Prepare for an HRT Interview

Preparation for an HRT interview depends on the role, but the underlying theme is the same: technical depth, speed, and clear communication. Here's what to focus on for each track. For a comprehensive list of practice questions, see our [quant interview questions guide](quant-interview-questions.md).

### For Algorithm Developers and Engineers

**C++ proficiency is essential.** HRT's core systems run on C++, and interviewers expect you to write clean, efficient code without hand-holding. Focus on:

- Modern C++ features (C++17/20): move semantics, smart pointers, templates, constexpr
- Data structures and algorithms at LeetCode medium-to-hard level
- Systems programming: memory management, concurrency, cache-aware coding
- Networking fundamentals: TCP/UDP, socket programming, serialisation

**Recommended resources:**

- *Effective Modern C++* by Scott Meyers
- *Competitive Programming 4* by Steven Halim
- LeetCode (focus on medium and hard problems in C++)
- Codeforces and TopCoder for timed competitive programming practice

### For Quantitative Researchers

**Probability and statistics are the foundation.** You need to be comfortable deriving results from first principles, not just applying formulas. Focus on:

- Probability theory: Bayes' theorem, conditional expectation, Markov chains
- Statistics: hypothesis testing, regression, maximum likelihood estimation
- Stochastic processes: Brownian motion, Ito's lemma, martingales
- Machine learning: regularisation, cross-validation, feature engineering
- Python for data analysis: pandas, NumPy, scikit-learn

**Recommended resources:**

- *Heard on the Street* by Timothy Crack
- *Fifty Challenging Problems in Probability* by Frederick Mosteller
- *An Introduction to Statistical Learning* by James, Witten, Hastie, and Tibshirani
- *Stochastic Calculus for Finance* by Steven Shreve

### For Quantitative Traders

**Mental arithmetic and probabilistic thinking are critical.** Trader interviews test your speed, intuition, and ability to update beliefs in real time. Focus on:

- Mental maths: practice rapid multiplication, division, and percentage calculations
- Expected value and risk: be able to evaluate bets and gambles instantly
- Market microstructure: understand bid-ask spreads, order books, and market-making basics
- Trading games: practise making markets and managing inventory under uncertainty

**Recommended resources:**

- *Heard on the Street* by Timothy Crack
- *Trading and Exchanges* by Larry Harris
- Mental maths drills (Zetamac, Arithmetic Game)
- Mock trading game practice with friends or online simulators

### General Tips

- **Think out loud.** HRT interviewers value clear reasoning over silent correctness. Walk through your approach, state your assumptions, and flag when you're unsure.
- **Don't bluff.** If you don't know something, say so. Interviewers can tell when you're guessing, and honesty is respected more than overconfidence.
- **Ask good questions.** At the end of each interview, ask specific questions about the team's work. Generic questions about "culture" won't leave an impression - questions about a team's current research problems or technical challenges will.

If you're exploring a career in quantitative finance more broadly, our guide on [how to become a quant](how-to-become-a-quant.md) covers the full range of educational and career pathways.

---

## Hudson River Trading vs Other Prop Trading Firms

HRT competes for talent against a small group of elite quantitative firms. Here's how they compare across the dimensions that matter most to candidates in 2026.

|  | Hudson River Trading | Citadel Securities | Jane Street | Jump Trading | Two Sigma |
|----|----|----|----|----|----|
| **Founded** | 2002 | 2002 | 2000 | 1999 | 2001 |
| **Headquarters** | New York | New York | New York | Chicago | New York |
| **Approx. Employees** | 600+ | 4,000+ | 2,500+ | 700+ | 2,200+ |
| **Primary Focus** | Market making, stat arb | Market making | Market making, prop trading | Market making, HFT | Systematic trading |
| **Key Asset Classes** | Equities, options, futures, crypto | Equities, options, fixed income | ETFs, bonds, options, equities | Futures, options, crypto | Equities, futures, macro |
| **Tech Approach** | Custom hardware + software | Primarily software | Primarily software (OCaml) | Custom hardware + software | Software + ML/AI |
| **Primary Languages** | C++, Python, Rust | C++, Python, Java | OCaml, Python | C++, VHDL, Python | Python, C++, Java |
| **FPGA/Hardware** | Yes - extensive | Limited | No | Yes - extensive | No |
| **London Office** | Yes | Yes | Yes | Yes (Bristol) | Yes |
| **Interview Difficulty** | 5/5 | 5/5 | 5/5 | 4/5 | 5/5 |
| **Culture** | Engineering-driven, flat | Competitive, fast-paced | Collaborative, intellectual | Engineering-driven, secretive | Tech company feel |
| **Junior Total Comp (NYC)** | \$200K - \$450K | \$200K - \$400K | \$250K - \$450K | \$200K - \$400K | \$180K - \$350K |

### Key Differentiators

**HRT vs Citadel Securities:** Both are massive market makers, but HRT is significantly smaller in headcount and more focused on technology as a differentiator. Citadel Securities has broader asset class coverage and a larger research organisation. HRT's culture tends to be flatter and more engineering-centric, while Citadel Securities operates with a more structured hierarchy.

**HRT vs Jane Street:** Jane Street and HRT are both top-tier but philosophically different. Jane Street is famous for its collaborative culture, emphasis on functional programming (OCaml), and strong training programme. HRT is more hardware-oriented and places greater emphasis on raw systems performance. Jane Street tends to pay slightly more at junior levels, while the gap narrows at senior levels.

**HRT vs Jump Trading:** These two firms are the most similar in the group. Both invest heavily in custom hardware and FPGA technology. Both are relatively small and secretive. Jump is headquartered in Chicago rather than New York and has a strong presence in cryptocurrency through Jump Crypto (now Jump Digital). The interview processes are comparable in difficulty.

**HRT vs Two Sigma:** Two Sigma is primarily a systematic investment manager rather than a market maker. They manage external capital and focus on longer-horizon strategies, machine learning, and big data. HRT's work is faster-paced and more execution-focused. Two Sigma feels more like a technology company, while HRT feels more like a trading firm that happens to be exceptionally good at technology.

---

## Frequently Asked Questions

### Is Hudson River Trading a good place to work?

HRT consistently receives positive reviews from employees, particularly around compensation, technical challenge, and work-life balance relative to other top trading firms. The firm's flat structure means junior employees get meaningful responsibility early. Glassdoor ratings in 2026 remain strong, and employee retention is high compared to industry averages. The main criticism is that the firm's small size means fewer opportunities for lateral movement compared to a larger organisation like Citadel Securities.

### What GPA or degree do I need to get hired at HRT?

HRT doesn't publish a minimum GPA requirement, but the practical threshold is high. Most successful candidates have a GPA of 3.7/4.0 or equivalent (first-class honours in the UK system) from a top university. Degrees in computer science, mathematics, physics, statistics, and electrical engineering are the most common backgrounds. However, HRT is more willing than some competitors to consider candidates with non-traditional backgrounds if they demonstrate exceptional technical ability through competitive programming, open-source contributions, or research publications.

### How selective is Hudson River Trading?

Extremely selective. HRT's acceptance rate is estimated at below 1% for most roles, comparable to firms like Jane Street and Citadel Securities. The firm receives thousands of applications for each hiring cycle and the bar is consistently high across all stages. The online assessment alone filters out roughly 70-80% of applicants. That said, the firm is actively growing and hiring more than in previous years, particularly in London and for its crypto trading division.

### Does HRT sponsor work visas?

Yes. HRT sponsors H-1B visas for its US offices and Skilled Worker visas for its London office. The firm has extensive experience with immigration processes and provides legal support throughout. Many employees, particularly in research and engineering roles, are international hires. If you're an international student at a UK or US university, HRT's internship programmes are a common entry point.

### What programming languages should I learn for HRT?

C++ is the most important language for algorithm developer and engineering roles at HRT. Their core trading systems are built in C++, and interviewers expect strong proficiency. Python is essential for research roles and useful across all tracks. Beyond those two, familiarity with low-level concepts - memory management, hardware interfaces, networking - matters more than knowing additional languages. Some teams are experimenting with Rust for new systems, so experience with it is a bonus but not a requirement.

### How does HRT's London office compare to New York?

HRT's London office has expanded significantly and offers the same types of roles available in New York: algorithm developers, quant researchers, quant traders, and engineers. The London team trades European markets and collaborates closely with New York. Compensation in London is generally 15-25% lower in nominal terms than New York, but when adjusted for the lower tax burden, the gap narrows. London also offers proximity to other major European trading venues and a strong talent pool from UK universities like Cambridge, Oxford, Imperial, and UCL.
