# What Does a Quant Do? A Day in the Life Explained 2026

> Source: [https://www.quantt.co.uk/resources/what-does-a-quant-do](https://www.quantt.co.uk/resources/what-does-a-quant-do) · Published 2026-04-09 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_A clear look at what quants actually do day-to-day - the different types of quant roles, typical daily routines, the tools they use._

## What Does a Quant Do?

A quant uses mathematics, statistics, and programming to price risk, build trading strategies, or engineer the systems that run them. Day-to-day work depends on the role: researchers test signals, traders run live strategies, developers ship infrastructure, and risk quants measure exposures — all under the same "quant" label.

- **Shared foundation:** strong maths, at least one programming language (usually Python), and market literacy
- **Shared output:** models or systems that directly affect capital, risk limits, or execution
- **Biggest variable:** firm type (bank vs hedge fund vs prop) and whether you own P&L

If you need the definition first, see [what is a quant](what-is-a-quant.md). For the entry path, see [how to become a quant](how-to-become-a-quant.md).

A quant researcher at a hedge fund might spend an entire week investigating whether satellite data predicting crop yields can improve a commodity trading strategy. A quant developer at an investment bank might spend that same week optimising a pricing engine to shave milliseconds off calculation times. A risk quant at the same bank might be building a model to estimate losses during extreme market events. They all get called "quants," but their daily lives look nothing alike.

---

## Day in the Life of a Quant

A day in the life of a quant typically runs from early market prep through research or trading, then end-of-day review — often roughly 7:30am to 6pm at prop firms, with more flexible research hours at systematic hedge funds. Most of the day is spent in code, notebooks, or risk dashboards rather than in meetings.

- **Researcher day:** data cleaning, hypothesis tests, backtests, write-ups; most ideas fail out of sample
- **Trader day:** pre-market risk setup, live monitoring, execution quality checks, strategy tweaks around events
- **Developer day:** production bugs, pricing/risk features, code review, deployment — closer to high-stakes software engineering

The three timelines below show realistic London-based days for each of those roles.

---

## Do Quants Work Long Hours?

Quants usually work long-but-bounded hours, not investment-banking marathon hours. Prop firms are often ~7:30am–6pm tied to markets; systematic hedge funds commonly ~8am–7pm with crunch stretches; bank quant desks are often closer to 9am–6pm.

- **Weekend work:** less common than banking or consulting, though many quants study or research voluntarily
- **Stress source:** more often model performance and production incidents than endless meeting load
- **Role difference:** traders with live P&L feel the day most intensely; developers and validation roles are usually more predictable

Culture still varies by firm — pod shops and event-driven desks can be materially more intense than steady systematic research teams.

---

## Types of Quant Roles

The word "quant" covers a range of roles with quite different responsibilities. Here are the five main types you'll encounter.

### Quant Researcher

Quant researchers develop the mathematical models and trading signals that drive systematic strategies. They spend most of their time analysing data, testing hypotheses, running backtests, and writing research papers or internal memos that explain their findings. At a systematic hedge fund like Two Sigma or Man AHL, a researcher might work for months on a single alpha signal before it goes into production - or gets discarded because it doesn't hold up.

The work is closer to academic research than to anything you'd associate with "finance." You're reading papers, running experiments, questioning your assumptions, and accepting that most ideas don't work. The ones that do can be worth tens of millions to the firm.

### Quant Trader

Quant traders sit between research and execution. They run strategies in live markets, manage real-time risk, and take responsibility for profit and loss. At a prop firm like Jane Street or Optiver, quant traders often develop their own strategies as well as running them - they're both the researcher and the person watching the screens when things go sideways.

The key difference from a quant researcher is accountability. If the model loses money today, the trader feels it immediately. This makes the role more intense and more reactive. For a full breakdown, our [quant trader career guide](quant-trader-career-guide.md) covers the role in detail.

### Quant Developer

Quant developers build the software that makes everything else possible: data pipelines, backtesting frameworks, execution systems, risk engines, and internal tools. The role is primarily software engineering with domain knowledge in finance. A quant developer at a bank might spend a week rewriting a pricing library in C++ to meet new performance requirements; at a hedge fund, they might be building the infrastructure that allows researchers to test strategies across decades of tick data.

If you're stronger in programming than maths but still want to work in quantitative finance, this is likely your path. Our [quant developer career guide](quant-developer-career-guide.md) covers skills, salary, and how to get hired.

### Risk Quant

Risk quants build models that measure and manage financial risk. They calculate metrics like Value at Risk (VaR), Expected Shortfall, and stress test results. At a bank, this work feeds directly into regulatory capital requirements - the models determine how much money the firm must hold in reserve. At a hedge fund, risk quants help portfolio managers understand their exposures and set appropriate limits.

The work is methodical and detail-oriented. Risk quant models get scrutinised by regulators, auditors, and internal validation teams, so accuracy and documentation matter more here than in a research role where speed of iteration is prized.

### Model Validation Quant

Model validation quants (sometimes called model risk quants) are the internal auditors of the quant world. They independently review models built by other teams - pricing models, risk models, trading strategies - to check for errors, unreasonable assumptions, and implementation bugs. It's less glamorous than building strategies, but it's critically important. A broken pricing model can cost a firm hundreds of millions.

The role requires breadth rather than depth. You need to understand derivatives pricing, risk modelling, statistical techniques, and numerical methods well enough to spot problems in other people's work.

---

## A Day in the Life: Quant Researcher at a Hedge Fund

Here's a realistic day for a mid-level quant researcher at a systematic hedge fund in London.

**7:00** - Arrive at the office. You're an early starter because you like having quiet time before the morning meeting. Open your laptop, check overnight results. One of your signals flagged unusual behaviour in Asian equity futures - worth investigating later.

**7:30** - Skim through overnight emails and Slack messages. A colleague in the New York office has left comments on your latest research notebook. They've spotted a potential survivorship bias issue in your dataset. Good catch.

**8:00** - Morning meeting with the research team. The PM (portfolio manager) runs through yesterday's P&L and highlights which signals contributed positively and which detracted. Your cross-sectional momentum signal had a rough day - down 4 basis points. Not alarming, but you make a mental note to check if it's noise or something more systematic.

**8:30** - Back at your desk. You're three weeks into a new project: investigating whether order-flow imbalance data from European exchanges predicts short-term equity returns. You open your Jupyter notebook from yesterday and start cleaning a new batch of data that arrived overnight. The data vendor changed their column format without warning - this costs you 45 minutes to fix.

**10:00** - Data is clean. You run a simple univariate regression to check whether the raw signal has any predictive power. The t-statistic is 2.8 on the in-sample period - promising, but you've been burned by this before. You set up an out-of-sample test across three separate time windows.

**11:00** - While the backtest runs, you read a recent working paper on limit order book dynamics that a teammate recommended. It suggests an alternative way to construct the signal that might reduce noise. You sketch out the maths on paper to check whether it's worth implementing.

**12:00** - Lunch in the office kitchen with other researchers. The conversation bounces between a new machine learning paper on arXiv, weekend plans, and whether the firm should invest in a new alternative dataset that costs £500,000 a year. Nobody reaches a conclusion on the dataset.

**13:00** - Backtest results are in. The signal loses most of its power out of sample. Disappointing but typical - this is the normal outcome. You dig into why. It turns out the signal works well in large-cap, liquid names but fails completely in mid-caps, probably because the data quality is worse for smaller stocks. You decide to test a version restricted to the top 200 names by market cap.

**14:30** - Code review session. A junior researcher has submitted a pull request for a new feature in the team's backtesting library. You review their code, suggest some performance improvements (they're creating unnecessary copies of large DataFrames), and approve it with minor changes.

**15:30** - Back to your project. The large-cap-only version of the signal shows more robust results. You run additional checks: turnover, correlation with existing signals in the portfolio, sensitivity to transaction cost assumptions. It passes the first two but is more sensitive to transaction costs than you'd like.

**16:30** - Write up your progress in the team's research log. You document what you've tried, what worked, what didn't, and your plan for tomorrow (experiment with a decay function to reduce turnover). Clear documentation matters - six months from now, someone will need to understand your reasoning.

**17:30** - Quick chat with the PM about your preliminary findings. They're cautiously interested but want to see the turnover problem solved before committing any capital to it.

**18:00** - Head home. On the train, you think about whether a different normalisation method might reduce the signal's turnover without killing its predictive power.

---

## A Day in the Life: Quant Trader at a Prop Firm

Here's what a typical day looks like for a quant trader at a proprietary trading firm in London, running systematic strategies across European and US equities.

**6:45** - Check your phone before getting out of bed. Overnight P&L looks fine - your Asian momentum strategy made a small gain. No alerts from the monitoring system, which means no positions breached risk limits.

**7:15** - Arrive at the office. Pull up dashboards showing current positions, margin usage, and today's economic calendar. ECB rate decision at 13:15 - that'll need attention.

**7:30** - Morning briefing with the trading desk. The head of desk runs through key events, unusual market moves, and any system issues from overnight. One of the execution algorithms had a connectivity blip with Euronext at 2am - the dev team is investigating.

**7:45** - Pre-market preparation. You adjust position sizing for today's ECB event. Your risk management framework automatically reduces gross exposure ahead of major announcements, but you want to be more conservative than usual because the market is pricing a close decision. You manually reduce your maximum position sizes by 20% for the two hours around the announcement.

**8:00** - European markets open. Your strategies start trading. You watch the execution quality metrics: fill rates, slippage relative to arrival price, queue priority on limit orders. Everything looks normal. One of your mean-reversion strategies immediately puts on a large position in a German industrial stock that gapped down overnight on an analyst downgrade. You check the analyst note - it looks like a routine target price cut, not a genuine deterioration. You let the strategy run.

**9:30** - The opening rush settles. You switch to working on a new execution algorithm. You've noticed that your existing algo underperforms during the first 15 minutes after market open because it doesn't account for the wider spreads and faster price moves during that period. You're coding a time-of-day adjustment factor and testing it against historical order data.

**11:00** - One of your strategies is showing higher-than-expected correlation with another team's strategy. You pull up the factor exposure report and identify the overlap - both strategies are currently long the same basket of European utilities. You reduce your exposure to avoid concentration risk across the desk.

**12:00** - Quick lunch at your desk. You scan the FT and Bloomberg for anything that might affect afternoon trading. There's nothing surprising.

**12:45** - Pre-ECB preparation. Final risk checks. Your systems are configured to widen spread requirements and reduce order sizes during the announcement window. You set up a monitoring screen specifically for your EUR-denominated positions.

**13:15** - ECB announces a 25bp rate cut, in line with consensus. Markets react calmly. Your rates-sensitive positions move as expected. No intervention needed.

**14:00** - US pre-market starts getting active. You have some cross-listed strategies that trade the same names in London and New York. Monitor the transition as liquidity shifts from European to US venues.

**15:00** - Research time. You've been collecting data on a potential new strategy - using options-implied skew as a predictor of equity returns. You run some preliminary analysis and the results are interesting enough to warrant a proper backtest. You sketch out the research plan and add it to your project board.

**16:30** - European close. Run end-of-day reconciliation. All positions match. Today's P&L: up £47,000 across all strategies. Not spectacular, but solid.

**17:00** - Post-market review with the desk. Discuss execution quality, notable trades, and any issues. The connectivity blip from last night has been traced to a firmware update on a network switch - the dev team is putting in safeguards.

**17:30** - Update your strategy performance tracker and review weekly metrics. One of your older strategies has been slowly decaying over the past quarter - it's still profitable, but the [Sharpe ratio](sharpe-ratio-explained.md) has dropped from 2.1 to 1.4. You add it to your list for investigation.

**18:00** - Head home.

---

## A Day in the Life: Quant Developer at a Bank

Here's a realistic day for a quant developer working in an investment bank's derivatives technology team in London.

**8:00** - Arrive at the office. Open your terminal and check the build pipeline. Last night's deployment went smoothly - the new Monte Carlo engine passed all regression tests and is live in production.

**8:30** - Stand-up meeting with the quant dev team. Three items on today's agenda: a performance issue with the exotic options pricer reported by the trading desk, a new feature request from the risk team for additional Greeks output, and a code review for a colleague's interest rate model refactor.

**9:00** - Start investigating the performance issue. The desk reported that pricing a basket of autocallable notes is taking 12 seconds instead of the usual 3. You profile the code and find that a recent change to the correlation matrix handling is creating unnecessary memory allocations. It's a straightforward fix - swap out a naive matrix copy for an in-place operation - but you need to verify it doesn't change any pricing results.

**10:30** - Fix implemented and tested. You run the full regression test suite (about 4,000 test cases across different product types). While it runs, you pick up the code review. Your colleague has refactored the yield curve construction to use a new interpolation method. The maths looks sound, but you flag some edge cases around negative rates that need additional unit tests.

**11:30** - Regression tests pass. You submit your fix for review and deploy it to the UAT (user acceptance testing) environment for the desk to verify.

**12:00** - Lunch with colleagues from the strats (quantitative strategies) team. They're working on a new volatility surface model and want your input on the numerical implementation. The current prototype in Python takes 20 minutes to calibrate - they need it in under 5 seconds for production use. You discuss potential approaches: GPU acceleration, algorithmic improvements to the optimiser, or rewriting the hot path in C++.

**13:00** - Start on the risk team's feature request. They need additional sensitivity outputs (vega bucketing by maturity) from the exotic options pricer. You review the current architecture to work out where to add the calculation with minimal disruption. The existing code is well-structured, so it's mostly a matter of extending the output interface and adding the aggregation logic.

**15:00** - Meeting with a front-office quant who's developing a new pricing model for variance swaps. They walk you through the mathematics and you discuss how to implement it within the existing framework. You identify a potential issue: their model requires a specific type of numerical integration that the current library doesn't support efficiently. You propose an approach using Gauss-Laguerre quadrature and agree to prototype it.

**16:00** - Back to coding. You've got the vega bucketing feature half-done. You write unit tests as you go - each bucket should sum to the total vega, which gives you a built-in sanity check.

**17:00** - Wrap up for the day. Push your work-in-progress branch, update the JIRA tickets, and write a brief note in the team's channel about the performance fix you deployed. The desk confirms the autocallable pricing is back to normal speed.

**17:30** - Head home. Reasonable hours today - bank quant dev is generally more predictable than the trading side.

---

## What Tools Do Quants Use?

The specific tools vary by role and firm, but most quants work with some combination of the following.

**Python** is the universal language of quantitative finance. Researchers use it for data analysis, signal research, and backtesting. Libraries like NumPy, pandas, scikit-learn, statsmodels, and PyTorch are standard. Nearly every quant role requires strong Python skills.

**C++** is used for performance-critical systems: pricing engines, execution algorithms, real-time risk systems, and anything that needs to run fast. Quant developers at banks and low-latency trading firms write a lot of C++. Some firms are adopting Rust for new systems.

**Bloomberg Terminal** is the primary source of real-time market data, news, and analytics at most financial institutions. Quants use it for data retrieval (via the API as much as the interface), monitoring positions, and checking market information.

**Jupyter notebooks** are where much of the exploratory research happens. They allow quants to mix code, visualisations, and written analysis in a single document - ideal for the iterative nature of research work.

**Git** is standard for version control. All production code and most research code is tracked in Git repositories. Code review through pull requests is common practice at serious firms.

**SQL and databases** are essential. Quants constantly query large datasets - historical price data, trade records, risk metrics. Knowledge of SQL and experience with time-series databases (kdb+/q is particularly prevalent in finance) is expected.

**Internal tools** are a big part of the stack at any established firm. Backtesting frameworks, risk dashboards, execution management systems, and data platforms are typically built in-house and represent years of accumulated development effort.

**MATLAB and R** still appear in some firms, particularly older banks and academic-leaning hedge funds, though Python has largely replaced them for new work.

---

## What Skills Do Quants Need?

### Mathematics and Statistics

This is the core. The specific depth depends on the role - a risk quant pricing exotic derivatives needs stochastic calculus and PDE theory, while a quant researcher building equity signals needs strong applied statistics and machine learning knowledge. But every quant needs comfort with probability theory, linear algebra, and statistical inference at a level beyond what most undergraduate courses cover.

### Programming

You'll spend more time writing code than doing maths on paper. Python is the baseline for all roles. C++ is required for quant developers and essential at latency-sensitive firms. SQL is expected everywhere. Beyond specific languages, you need to write clean, testable, well-documented code. The days of quants getting away with messy scripts are mostly over - firms expect professional software engineering practices.

### Domain Knowledge

Understanding how financial markets work - order types, market microstructure, how different asset classes behave, the basics of derivatives pricing, and how institutional trading operates. You don't need to know everything on day one, but you need to learn fast. Our [quantitative analyst career guide](quantitative-analyst-career-guide.md) covers the knowledge base expected at different levels.

### Communication

Often overlooked, but genuinely important. You need to explain complex models to portfolio managers who control capital allocation. You need to write clear documentation that others can follow months later. You need to present research findings to a room that includes both PhDs in mathematics and people who think in terms of profit, not proofs. Quants who can communicate well advance faster than equally talented peers who can't.

---

## What's the Work Culture Like?

Work culture in quant finance varies more by firm type than by role. Here's an honest assessment.

### Hedge Funds

The intensity is high. At top systematic funds, you're surrounded by exceptionally smart people, and the expectations match. Research-heavy funds tend to offer more flexibility - you might set your own hours as long as you produce results. But the implicit expectation is that you're thinking about your work a lot, including outside of office hours. Performance reviews are often tied to the profitability of your signals, which creates real pressure.

Hours vary. At a firm like AQR or Man AHL, 8am to 6:30pm is a typical day, with occasional late nights during crunch periods. At more intense outfits, particularly pod-based multi-strategy funds like Millennium or Citadel, the hours and pressure can be significantly higher - especially if your strategy is underperforming.

### Prop Trading Firms

Prop firms tend to have strong team cultures and a more transparent, meritocratic feel. Your P&L is visible, your contribution is measurable, and compensation follows accordingly. The atmosphere is often competitive but collegial - people share ideas because the firm's success depends on collective performance.

Hours are generally tied to market hours. If you trade European markets, you're in the office by 7:30 and leave around 6pm. US hours push the end of the day later. There's typically less expectation of weekend work than at hedge funds, though many people choose to study or work on personal projects outside of hours.

### Banks

Bank quant culture is more structured and corporate. Hours are typically more predictable (9am to 6pm with occasional late nights for project deadlines), the hierarchy is more defined, and the work is steadier. You're less likely to have the extreme highs and lows of running a live trading strategy.

The trade-off is lower compensation and potentially less intellectual excitement. Bank quant work can be more incremental - maintaining and extending existing models rather than building new strategies from scratch. That said, some of the most technically challenging quant work in finance happens in bank structuring and exotic derivatives desks.

---

## The Best and Worst Parts of Being a Quant

### The Best Parts

**Intellectually stimulating work.** If you're the kind of person who enjoys hard problems, working as a quant is difficult to beat. You're using advanced mathematics and computer science to solve real problems with measurable outcomes. The feedback loop is tight - you build a model, test it, and see whether it makes money.

**Excellent compensation.** Even at the junior level, quant salaries are well above typical graduate roles. At senior levels, the numbers become very large. A successful quant researcher or trader at a top fund can earn seven figures.

**Working with smart people.** Quant teams tend to attract genuinely brilliant people from top universities. The quality of your colleagues is one of the most commonly cited positives by people in the industry.

**Continuous learning.** Markets change, techniques evolve, and new data sources emerge. The field rewards intellectual curiosity and punishes complacency. If you enjoy learning, you'll have no shortage of material.

### The Worst Parts

**High pressure.** When your models are losing money, it weighs on you. Drawdown periods are stressful, even when you intellectually understand that they're normal and expected. The pressure is amplified at firms where compensation is tightly linked to performance.

**Most ideas fail.** The research process involves a lot of dead ends. You might spend weeks on a promising hypothesis only to see it fall apart during out-of-sample testing. This is normal, but it can be demoralising, especially early in your career.

**Sedentary and screen-heavy.** You'll spend most of your day sitting at a desk, staring at code and data. The work is mentally exhausting but physically inactive. Many quants report that maintaining physical health takes deliberate effort.

**Competitive hiring and career risk.** Getting into the field is extremely competitive. Staying in it requires continuous performance. Quants whose strategies stop working face real career risk, particularly at performance-oriented hedge funds.

**Difficulty explaining your job.** A minor annoyance, but real. Most people outside finance have no idea what you do. "I build mathematical models that trade financial markets" usually generates polite confusion.

---

## Frequently Asked Questions

### What does a quant do on a daily basis?

It depends entirely on the type of quant. A quant researcher spends most of their day writing Python code, analysing data, and testing hypotheses - the work resembles data science more than traditional finance. A quant trader monitors live strategies, manages risk, and splits time between research and real-time decision-making. A quant developer writes and maintains the software systems that support trading and risk management. Across all roles, expect to spend 60-80% of your day in front of a code editor or notebook.

### Is being a quant stressful?

It can be, but the nature of the stress differs by role. Quant traders with P&L responsibility feel the pressure most directly - your models make or lose real money every day. Quant researchers face a different kind of stress: the frustration of ideas that don't work and the pressure to produce profitable signals. Quant developers generally experience the least trading-related stress, though they face the usual pressures of software engineering deadlines. The overall consensus from people in the industry: intellectually demanding and sometimes high-pressure, but less emotionally volatile than discretionary trading.

### Do quants work long hours?

Typical hours vary by firm type. At prop trading firms, expect roughly 7:30am to 6pm on most days - tied to market hours. At systematic hedge funds, 8am to 7pm is common, with occasional longer stretches during research deadlines or market events. At banks, hours tend to be the most predictable - usually 9am to 6pm. Weekend work is less common than in investment banking or management consulting, though many quants voluntarily study or work on personal research outside of office hours.

### What qualifications do you need to be a quant?

A strong quantitative degree is the foundation - most quants hold degrees in mathematics, statistics, physics, computer science, or engineering. For research roles at top hedge funds, a master's or PhD is the norm. For quant developer roles and trading positions at prop firms, a strong bachelor's degree from a well-regarded university can be sufficient. What matters most is demonstrated ability in mathematics and programming, not the specific title on your certificate. Our [guide to becoming a quant](how-to-become-a-quant.md) lays out the detailed requirements by role type.

### What is the quant job description at a bank vs a hedge fund?

At a bank, quants typically focus on derivatives pricing, risk modelling, and regulatory capital calculations. The work is more methodical and model-maintenance-oriented. You're building pricing models for structured products, calculating Greeks, running stress tests, and ensuring models comply with regulatory requirements. At a hedge fund, quants focus on generating trading signals and building strategies that produce returns. The work is more research-driven and creative. You have more freedom to pursue your own ideas, but you're also judged more directly on whether those ideas make money. The cultural differences are significant too - banks are more hierarchical and process-driven, while hedge funds tend to be flatter and more results-focused.

### Can you become a quant without a PhD?

Yes - and many do. Prop trading firms like Jane Street, Optiver, and IMC regularly hire strong graduates with bachelor's or master's degrees. Quant developer roles rarely require a PhD. Even at research-focused hedge funds, a master's in a quantitative field combined with strong programming skills and evidence of independent research ability can be enough. A PhD helps at firms that value deep expertise in specific areas (machine learning, stochastic processes, econometrics), but it's not a universal requirement. What you can demonstrably do matters more than your credentials.
