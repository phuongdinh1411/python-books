# Squarepoint Capital: Careers, Salary & Interview Guide 2026

> Source: [https://www.quantt.co.uk/resources/squarepoint-capital-guide](https://www.quantt.co.uk/resources/squarepoint-capital-guide) · Published 2026-08-15 · Finance
>
> Copied from Quantt for personal study. Content is unverified and may be outdated; company and interview claims are the source's, not facts about WorldQuant.

_What Squarepoint Capital does, why it is a developer-heavy quant fund, the interview process, and London salary estimates by role._

## From a Barclays Desk to a Global Quant Fund

In 2014, four quants - Olivier Durantel, Antoine Fillet, Maxime Fortin and Gregoire Schneider - led the spin-out of Barclays' internal systematic trading business, widely reported as the nEDGE and QPS group, into an independent firm called Squarepoint Capital. The move was part of the post-crisis wave that pushed proprietary trading out of banks, and it produced one of the quieter success stories in systematic investing: a fund that has grown to a reported \$75 billion+ in gross exposure with offices in London, New York, Paris, Singapore and several other cities, while remaining almost unknown outside the industry.

Squarepoint runs systematic strategies across equities, futures, credit and other liquid markets, spanning horizons from intraday to weeks. What makes it distinctive as an employer is the balance of its workforce: this is famously a developer-heavy shop. Engineers are not a support function; a large share of the firm builds and operates the research platform, execution systems and data infrastructure that the strategies run on, and the firm recruits accordingly.

This guide covers what Squarepoint does, the quant researcher and quant developer tracks, the interview process, London-centric pay estimates, and how the firm compares with the other big European systematic shops. There is also a [Squarepoint firm page](https://www.quantt.co.uk/quant-firms/squarepoint-capital) on Quantt.

---

## Squarepoint at a Glance

- **Founded:** 2014, spun out of Barclays
- **Founders:** Olivier Durantel, Antoine Fillet, Maxime Fortin, Gregoire Schneider
- **Headquarters:** Registered in multiple jurisdictions; London and New York are the main hubs
- **Offices:** London, New York, Paris, Singapore, plus other locations including Geneva, Montreal, Hong Kong and Bangalore have been reported
- **Scale:** Reported \$75 billion+ gross exposure; headcount widely reported above 1,000
- **What it runs:** Systematic strategies across equities, futures, credit and other liquid markets
- **Roles it hires:** Quantitative Researcher, Quantitative Developer, Software Engineer, Data Engineer, Infrastructure
- **Application route:** the firm's careers page or via the [Squarepoint firm page](https://www.quantt.co.uk/quant-firms/squarepoint-capital)

---

## The Roles: Researcher and Developer

### Quantitative Researcher

Researchers at Squarepoint design and improve signals and strategies, working in small pods with meaningful ownership of a strategy area. The day-to-day is statistical: hypothesis generation, data work, backtesting, and the long grind of separating signal from noise in financial data. Python is the working language for most research, and strong candidates are expected to write production-quality code, not notebooks that someone else industrialises. Our [quant researcher salary guide](quant-researcher-salary-guide.md) covers how this role is paid across the industry.

### Quantitative Developer

This is where Squarepoint's reputation is strongest. Quant developers build the platform: data pipelines, backtesting engines, execution systems, risk tooling and the research environment itself. The stack centres on Python and C++, with the usual low-latency emphasis where execution is involved. Because the firm's edge depends on platform quality, developers are treated as first-class citizens to a degree that is not universal in hedge funds. If you are weighing this track, our [quant developer career guide](quant-developer-career-guide.md) sets out how it differs from research.

A practical note for applicants: Squarepoint hires more developers than researchers in most cycles, and the developer bar, while high, is reachable for strong software engineers without a finance background. It is one of the better entry points into systematic finance for engineers.

---

## The Interview Process

Candidate reports describe a process of three to five rounds over four to eight weeks, varying by role and office.

### Stage 1: CV Screen and Online Assessment

Developers typically face an algorithmic coding assessment (HackerRank-style, one to three problems). Researchers face a mix of coding and probability or statistics questions. PhD applicants for research roles sometimes skip straight to technical calls.

### Stage 2: Technical Phone Screens

One or two calls of 45 to 60 minutes. Developers: live coding, data structures, complexity analysis, and language depth in Python or C++ depending on the team. Researchers: probability, statistics and applied questions such as regression diagnostics, time-series pitfalls and how you would test a candidate signal. The style is practical rather than puzzle-heavy; expect fewer brainteasers than at a prop shop and more questions about how you would actually build or test something.

### Stage 3: Onsite or Virtual Final Round

Three to five sessions. For researchers this usually includes a research discussion: a deep walk-through of your own past work (thesis, papers, projects), with interviewers probing assumptions, data hygiene and what you would do differently. For developers there is typically a system design session alongside further coding. Both tracks get a hiring-manager conversation about the team and fit.

### Stage 4: Offer

Decisions typically arrive within one to two weeks. Because hiring is pod-driven, timelines can vary a lot depending on which team is hiring.

---

## Real Question Types

**Question 1: Rolling correlation trap.** A junior researcher shows you that a signal's 60-day rolling correlation with returns has been rising for a year and proposes scaling it up. What do you check first?

*Approach:* Rolling correlation on overlapping windows is heavily autocorrelated, so a rising path can be noise. Check the effective sample size, look at the signal's turnover and capacity, test for regime dependence, and re-run out-of-sample with realistic costs. The interviewer wants evidence you distrust in-sample stories by default.

**Question 2: Coin identification.** You have 1,000 coins; one is double-headed, the rest fair. You pick a coin at random, flip it ten times and see ten heads. What is the probability you hold the double-headed coin?

*Approach:* Bayes. P = (1/1000) / (1/1000 + 999/1000 × (1/2)^10) = 1024 / (1024 + 999) ≈ 0.506. About even odds, which surprises people and is exactly why it gets asked. More of this style in our [probability interview questions](quant-probability-interview-questions.md).

**Question 3: Data pipeline design.** Design a system that ingests end-of-day prices from three vendors, reconciles disagreements and serves a clean series to researchers.

*Approach:* Talk through vendor precedence rules, outlier detection versus genuine corporate actions, point-in-time storage so backtests see what was known at the time, and how you version corrections. Point-in-time correctness is the detail that separates candidates who have done this from candidates who have read about it.

**Question 4: Python depth.** What does Python's GIL actually prevent, and how do you get real parallelism in a numerical workload?

*Approach:* The GIL serialises bytecode execution within a process, so threads help with IO-bound but not CPU-bound work. For numerical workloads: multiprocessing, native extensions that release the GIL (NumPy does), or moving hot loops to C++ or vectorised code. Our [Python quant interview questions](python-quant-interview-questions.md) cover this ground in detail.

---

## Salary Estimates (London-Centric)

Squarepoint does not publish pay. The estimates below are assembled from levels.fyi entries, recruiter-shared bands and candidate reports, and should be read with the usual error bars.

| Role | Level | Base (London) | Total comp (est.) |
|----|----|----|----|
| Quantitative Researcher | Graduate / junior | £90,000 - £120,000 | £130,000 - £200,000 |
| Quantitative Researcher | Experienced (3-7 yrs) | £120,000 - £160,000 | £250,000 - £600,000+ |
| Quantitative Developer | Graduate / junior | £70,000 - £100,000 | £100,000 - £160,000 |
| Quantitative Developer | Experienced (3-7 yrs) | £110,000 - £150,000 | £180,000 - £350,000 |
| Software / Data Engineer | Mid | £90,000 - £130,000 | £130,000 - £250,000 |

Bonuses are discretionary and tied to firm and pod performance, so senior researcher compensation in strong years can go well beyond these bands. New York packages run meaningfully higher in nominal terms, consistent with the wider market. For the cross-firm picture, see our [hedge fund salary UK guide](hedge-fund-salary-uk-guide.md).

---

## Culture

Squarepoint is consistently described as low-ego and engineering-led. There is no star-PM culture of the Millennium type; strategies are owned by pods, infrastructure is shared, and internal mobility between teams is described as real. The firm is also quiet to the point of austerity in its public presence, which suits people who want interesting work without a brand-name glow, and frustrates people who want one.

Hours are described as reasonable by hedge fund standards, closer to a serious technology company than to a bank. As always, this varies by pod, and candidates should ask direct questions about the specific team during the process.

---

## Squarepoint Versus QRT, G-Research and Man AHL

These four come up together in almost every London systematic-fund conversation, and they differ more than their websites suggest.

**Qube Research & Technologies (QRT)** is the closest comparison: another bank spin-out (Credit Suisse, 2018), London-based, systematic, multi-asset. QRT has posted strong recent performance and reportedly pays aggressively for senior researchers.

**G-Research** is a research firm rather than a fund manager in its public positioning, ML-heavy, and famous for high UK pay along with strict confidentiality. Its interviews are more puzzle-and-maths flavoured than Squarepoint's.

**Man AHL** is the most institutional of the four: part of a listed asset manager, longer horizons on average, more public research output, and a somewhat lower but more transparent pay structure.

Squarepoint's distinctive position is the developer emphasis. Engineers who want to be close to the money without becoming researchers arguably get the best version of that deal here. For the wider landscape, our [quant hedge fund guide](quant-hedge-fund-guide.md) maps the whole space.

---

## Caveats

Squarepoint discloses very little, and this guide leans on regulatory filings, press reporting and candidate accounts. Gross exposure figures are point-in-time and move with markets and leverage; headcount and office lists drift; and the pay bands above are estimates, not employer data. Interview loops are pod-specific, so two candidates in the same month can have quite different experiences. Where a detail matters to a decision, check it against the firm directly.

---

## Compensation & recruiting notes

Pay ranges in this guide are **illustrative estimates** from publicly discussed bands and anecdotal reports - not official figures from the employer. Packages vary widely by role, office, performance and year. Hiring processes change; **nothing here guarantees** an interview, assessment format or offer.

---

## Frequently Asked Questions

### What is Squarepoint Capital?

Squarepoint is a systematic investment manager formed in 2014 when the internal quant trading business of Barclays was spun out under founders Olivier Durantel, Antoine Fillet, Maxime Fortin and Gregoire Schneider. It runs quantitative strategies across liquid markets from offices including London, New York, Paris and Singapore.

### Is Squarepoint a hedge fund or a technology firm?

Legally an investment manager, culturally close to a technology firm. A large share of its staff are developers and engineers building the research and trading platform, which is why it is often described as a developer-heavy quant shop.

### How much does Squarepoint pay in London?

Estimates from public and anecdotal sources put graduate quant researchers at roughly £130,000 to £200,000 total in year 1 and graduate quant developers at roughly £100,000 to £160,000, with discretionary bonuses driving wide variance above that. These are estimates, not employer figures.

### How hard is the Squarepoint interview?

Rigorous but practical. Expect a coding assessment, technical screens on coding and statistics, and a final round with a research discussion or system design. There are fewer brainteasers than at prop trading firms and more emphasis on how you actually build and test things.

### Does Squarepoint hire graduates without finance experience?

Yes, particularly on the developer track. Strong software engineering fundamentals matter more than market knowledge for platform roles, and the firm has hired plenty of engineers straight from technology backgrounds.

### How does Squarepoint compare with Qube (QRT)?

Both are London-centred systematic funds spun out of banks, and they compete for the same talent. QRT is newer (2018), has grown its assets quickly and reportedly pays aggressively at the senior end; Squarepoint is larger by headcount and more developer-weighted. Candidates regularly interview at both.
