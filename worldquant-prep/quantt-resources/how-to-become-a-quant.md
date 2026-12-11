# How to Become a Quant in 2026: 12-Month Roadmap

> Source: [https://www.quantt.co.uk/resources/how-to-become-a-quant](https://www.quantt.co.uk/resources/how-to-become-a-quant) · Published 2026-04-08 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A step-by-step quant roadmap for 2026: the maths, Python and interview prep to become a quant researcher, trader, developer or analyst, month by month._

## What Is a Quant?

A **quantitative analyst** (or "quant") is a professional who uses mathematical models, statistical analysis, and programming to solve problems in finance. Quants work at hedge funds, investment banks, prop trading firms, and asset managers.

The term "quant" has become an umbrella covering several distinct roles:

- **Quantitative Analyst** — builds pricing models, risk models, and valuation frameworks
- **Quant Developer** — writes the software that implements and runs quantitative models in production
- **Quant Trader** — designs and executes [algorithmic trading strategies](algorithmic-trading-basics.md)
- **Quant Researcher** — develops new trading signals, alpha factors, and statistical models

Each role has different requirements, compensation, and day-to-day work. But they all share a common foundation: strong mathematics, solid programming, and an understanding of financial markets.

**The short answer:** to become a quant, get a quantitative degree (maths, physics, computer science, engineering or statistics), learn probability, statistics and Python to interview standard, build two or three quant projects, then prepare specifically for quant interviews. With a STEM background that usually takes 6-12 months of focused work.

---

## The Quant Roadmap: 12 Months, Step by Step

This is the order we recommend for someone with a STEM degree starting from zero finance knowledge. Career changers without a quantitative degree should roughly double each phase.

| Months | Focus | What "done" looks like |
|----|----|----|
| 1-2 | Probability and statistics | Conditional probability, expected value, Bayes, common distributions and regression without notes |
| 3-4 | Python for quant work | NumPy, pandas and clean functions; you can load price data and compute returns, volatility and a backtest |
| 5-6 | Linear algebra, calculus and markets | Matrices, eigenvalues, optimisation, basic options and the Black-Scholes intuition |
| 7-8 | Projects | Two or three portfolio projects - a factor backtest, an options pricer, a market-data analysis |
| 9-10 | Interview preparation | Probability puzzles, brain teasers, mental maths and firm-specific online assessments |
| 11-12 | Applications and iteration | Tailored CV, applications in the July-October graduate cycle, mock interviews |

### Roadmap by Role

- **Quant researcher roadmap:** weight months 1-2 and 5-6 heavily; a Master's or PhD is common at top funds. See the [quant researcher salary guide](quant-researcher-salary-guide.md) for what the role pays.
- **Quant trader roadmap:** probability, mental maths and trading games matter most. Start the [quant probability interview questions](quant-probability-interview-questions.md) early and drill speed with the [mental maths trainer](https://www.quantt.co.uk/tools/mental-math-trainer).
- **Quant developer roadmap:** extend months 3-4 into C++ and data structures; interviews look closer to software engineering with a finance flavour. Our [how to become a quant developer](how-to-become-a-quant-developer.md) guide covers that route in full.

### Interview Preparation Resources

When you reach months 9-10, these are the resources that map most directly onto real interviews:

- [Quant probability interview questions](quant-probability-interview-questions.md) - worked solutions to the most common first-round problems
- [The Green Book study guide](green-book-quant-guide.md) - how to work through *A Practical Guide to Quantitative Finance Interviews*
- [Quant brain teasers](quant-brain-teasers.md) and [quant interview questions](quant-interview-questions.md) - the wider question bank
- [Quant resume guide](quant-resume-guide.md) - how to present projects and grades for quant screeners

---

## The Three Pillars of Quant Finance

Every quant role requires competence across three areas. The weighting differs by role, but you need all three.

### 1. Mathematics

This is the non-negotiable foundation. At minimum, you need solid grounding in:

- **[Probability and statistics](probability-for-quant-finance.md)** — distributions, hypothesis testing, Bayesian reasoning, stochastic processes
- **[Linear algebra](linear-algebra-for-quant-finance.md)** — matrix operations, eigenvalues, PCA, covariance matrices
- **[Calculus](calculus-for-quantitative-finance.md)** — multivariate calculus, differential equations, Taylor expansions
- **Stochastic calculus** — Brownian motion, [Itô's lemma](itos-lemma-explained.md), [martingales](brownian-motion-and-random-walks.md)
- **[Optimisation](optimisation-in-quantitative-finance.md)** — convex optimisation, gradient descent, Lagrange multipliers

For quant analyst and quant researcher roles, you will use these daily. For quant developer roles, you need enough mathematical fluency to understand the models you are implementing — even if you are not deriving them yourself.

### 2. Programming

Quant finance is a technology-driven field. The key languages are:

- **[Python](python-fundamentals-for-quant-finance.md)** — the lingua franca of quant finance. Used for research, data analysis, backtesting, and prototyping. You need to be proficient with [NumPy](numpy-for-quantitative-finance.md), [pandas](pandas-for-financial-data-analysis.md), and core data science libraries.
- **C++** — essential for quant developers working on [low-latency trading systems](rust-for-low-latency-trading.md) and pricing engines. Commands a significant salary premium.
- **[SQL](sql-for-financial-data.md)** — required everywhere for working with financial databases and time series data.

Beyond languages, you should understand [data structures and algorithms](design-patterns-for-financial-software.md), [version control](git-version-control-for-developers.md), and ideally some exposure to [cloud infrastructure](cloud-computing-for-finance.md) and [containerisation](docker-containers-for-finance.md).

### 3. Finance

You need to understand the markets you will be working in:

- [Financial markets structure](understanding-financial-markets.md) — how exchanges, order books, and market makers work
- [Derivatives](introduction-to-derivatives.md) — options, futures, swaps, and how they are priced
- [Portfolio theory](portfolio-theory-and-capm.md) — CAPM, Modern Portfolio Theory, factor models
- [Risk management](risk-management-in-quantitative-finance.md) — VaR, stress testing, Greeks
- [Fixed income](bonds-and-fixed-income-explained.md) — bond pricing, yield curves, duration

You do not need to be an expert in all of these from day one. But you need enough context to understand why the models matter and how they connect to real trading decisions.

---

## Qualifications: What Do You Actually Need?

### Do You Need a PhD?

**No — but it depends on the role.**

- **Quant Researcher** — a PhD is strongly preferred (often required) at top firms. The expectation is that you can conduct independent research and generate novel ideas.
- **Quantitative Analyst** — a Master's in a quantitative field is usually sufficient. A PhD helps but is not required.
- **Quant Developer** — a strong Bachelor's or Master's in Computer Science, Mathematics, or Engineering is enough. Programming skill matters more than academic credentials.
- **Quant Trader** — the most credential-agnostic role. Firms care about problem-solving ability, mental math speed, and commercial instinct. Some top firms hire from undergraduate programmes. See our [quant trader career guide](quant-trader-career-guide.md).

### Best Degree Subjects

In rough order of how directly applicable they are:

1.  **Mathematics / Statistics** — the most direct preparation
2.  **Physics** — strong mathematical training plus problem-solving culture (many successful quants come from physics)
3.  **Computer Science** — ideal for quant dev roles
4.  **Engineering** — good mathematical foundation, especially electrical and mechanical
5.  **Economics / Finance** — useful for market understanding, but you will likely need to supplement with mathematical and programming skills

### Master's Programmes Worth Considering

If you are targeting quant analyst or quant researcher roles, a specialist Master's can be valuable:

- **Mathematical Finance / Financial Engineering** — programmes at Imperial, Oxford, UCL, Edinburgh, LSE
- **Computational Finance** — Carnegie Mellon (MScCF), ETH Zurich
- **Statistics / Machine Learning** — increasingly relevant for systematic trading roles

The **CQF (Certificate in Quantitative Finance)** is a popular part-time alternative for people already working who want to transition into quant roles.

---

## How to Break In Without a Traditional Background

Many successful quants did not follow a traditional path. Here is what works:

### 1. Build Projects That Demonstrate Quantitative Skill

Firms want to see evidence that you can apply quantitative thinking to real problems. Strong project ideas include:

- Build and backtest a simple trading strategy with real market data
- Implement a pricing model (Black-Scholes, Monte Carlo simulation) from scratch
- Analyse a financial dataset and extract meaningful insights
- Contribute to an open-source [quantitative finance](quantitative-finance-guide.md) library

### 2. Learn the Core Skills Systematically

Avoid the trap of learning randomly from YouTube videos and scattered blog posts. Follow a structured path that builds mathematical, programming, and financial skills in the right order.

Quantt provides exactly this kind of structured learning path — [60+ interactive courses](https://www.quantt.co.uk/resources) covering technology, mathematics, and finance, with hands-on coding exercises throughout.

### 3. Prepare Intensively for Interviews

Quant interviews are unlike any other type of interview. You will face:

- **Probability brain teasers** — "You roll two dice. What is the expected value of the maximum?"
- **Mental math** — rapid arithmetic under time pressure
- **Coding challenges** — implement algorithms on the spot
- **Market questions** — "How would you hedge a portfolio of options?"
- **Behavioural questions** — "Tell me about a time you found an error in your own analysis"

Our [quant interview prep cheatsheet](https://www.quantt.co.uk/free/quant-interview-cheatsheet) covers the most common question types with worked solutions.

### 4. Network Strategically

Many quant roles are not advertised publicly. Build connections through:

- University careers events and quant finance societies
- LinkedIn (follow firms, engage with quant content)
- Quant meetups and conferences (QuantMinds, RiskMinds, London Quant Group)
- Competitive programming and maths competitions (signals problem-solving ability)

---

## Career Paths in Quant Finance

### The Quant Developer Path

**Year 0-2:** Join as a junior quant dev at a bank or tech-forward fund. Focus on learning the codebase, understanding the models, and writing reliable production code.

**Year 3-5:** Take ownership of major systems. Start making architectural decisions. Specialise in an area (low-latency, pricing engines, data pipelines, risk systems).

**Year 6-10:** Lead a team or become a principal engineer. At this point, your compensation at a top firm can exceed £300,000+.

### The Quant Trader Path

**Year 0-2:** Join a prop firm or systematic fund as a junior trader. Learn the firm's infrastructure, trading signals, and risk management framework. Start managing small books.

**Year 3-5:** Develop your own strategies. Grow your book size. Compensation becomes heavily PnL-linked.

**Year 6+:** Run a significant portfolio. At top firms, senior traders can earn seven figures.

### The Quant Analyst Path

**Year 0-2:** Join a bank's quant team (typically in derivatives pricing, risk, or XVA). Learn the existing model library and start contributing improvements.

**Year 3-5:** Own a model domain. Publish internal research. Start influencing trading desk decisions.

**Year 6+:** Become a VP or Director. Move into leadership, or transition to buy-side for higher compensation.

### The Quant Researcher Path

**Year 0-3:** Join a systematic hedge fund or prop firm. Work within an existing research framework. Generate and test signal ideas.

**Year 3-7:** Develop a track record of alpha-generating research. Your signals are now running real money.

**Year 7+:** Lead a research team or become a portfolio manager. This is where the enormous compensation packages live.

---

## Where to Start Right Now

If you are reading this and want to pursue a career in quant finance, here is a practical starting checklist:

1.  **Assess your current level** — take our free [Quant Readiness Quiz](https://www.quantt.co.uk/quant-readiness-quiz) to see where you stand across maths, programming, and finance
2.  **Fill your skill gaps** — start with the area where you are weakest. Most career changers need to strengthen their mathematics
3.  **Pick a target role** — decide whether you are aiming for quant dev, quant analyst, quant trader, or quant researcher. This shapes your preparation
4.  **Build a project portfolio** — two or three strong projects that demonstrate applied quantitative skill
5.  **Prepare for interviews** — work through [quant probability questions](quant-probability-interview-questions.md) and the [Green Book](green-book-quant-guide.md) before your first online assessment
6.  **Start applying** — do not wait until you feel "ready." Apply to firms, do practice interviews, and iterate
7.  **Understand compensation** — read our [UK salary guide](quant-finance-salary-guide-uk.md) or [US quant salary guide](us-quant-salary-guide.md) to set expectations and negotiate effectively

The quant finance industry values demonstrated skill over credentials. If you can solve hard problems with mathematics and code, there is a path in — regardless of your background.

---

## Frequently Asked Questions

### How long does it take to become a quant?

If you already have a strong mathematical and programming foundation (e.g. a STEM degree), you can be interview-ready within 6-12 months of focused preparation. Career changers from non-quantitative backgrounds should expect 12-24 months of intensive skill-building.

### Can I become a quant without a degree?

It is extremely rare but not impossible, particularly for quant developer roles. Most firms require at minimum a Bachelor's degree in a quantitative subject. In practice, the technical skill bar is high enough that self-taught candidates need to demonstrate exceptional ability through projects, open-source contributions, or competition results.

### What is the best programming language to learn for quant finance?

Start with [Python](python-fundamentals-for-quant-finance.md). It is the most widely used language in quant finance and will get you productive fastest. If you are targeting quant developer roles focused on low-latency systems, learn C++ as your second language.

### Is quant finance a good career in 2026?

Yes. Demand for quantitative talent continues to grow as more of the financial industry shifts toward systematic, data-driven approaches. Compensation remains among the highest in the UK job market, and the intellectual challenge attracts some of the strongest minds from mathematics, physics, and computer science.

### How competitive is getting into quant finance?

Very. Top firms like Citadel, Jane Street, and Two Sigma receive thousands of applications for a handful of roles. However, the candidate pool is also self-selecting — many applicants are poorly prepared. If you build genuine quantitative skill and prepare specifically for quant interviews, your odds are much better than the raw acceptance rates suggest.
