# Quant Interview Prep — Start Here

[Core guide](core/guide.md) · [Senior plan](core/senior-plan.md) · [Short paths](core/minimal-path.md) · [Trading-tech chapters](../tradermath/chapters/README.md) · [Overlays](overlays/README.md)

Preparation material for software-engineering loops at quant firms: senior/lead Python and data-platform roles first, trading-technology and quant-developer roles second. It is written to be shared: the [core](core/guide.md) is company-neutral, and anything specific to one employer lives in an [overlay](overlays/README.md).

This page does one job: it sends you to **one** plan. Every other schedule in the repository is reference material for that plan, not a second thing to follow.

## 1. Name the role

Read the job description, ask the [recruiter questions](core/interview-practice.md#recruiter-questions), then pick the row whose signals match best.

| Role | Signals in the job description |
|---|---|
| **A. Data platform / ETL** | Pipelines, Spark, Kafka, Airflow, Parquet/Iceberg, data quality, "platform for researchers" |
| **B. Backend / product** | APIs, services, FastAPI/Django, web front ends, internal tools |
| **C. Infrastructure** | Distributed compute, Kubernetes, scheduling, HPC |
| **D. Trading technology / quant developer** | Low latency, market data, order books, gateways, risk, C++ |
| **E. Quant researcher or trader** | Probability, statistics, brainteasers, modelling: **not covered here** (see [section 5](#5-known-gaps)) |

If the description says "lead", "manage", "mentor" or "hire", add the leadership extras in [section 3](#3-add-these-whatever-the-plan).

## 2. Pick one plan

Find the cell for your role and the time you have before the first round.

| Time available | A. Data platform | B. Backend | C. Infrastructure | D. Trading tech |
|---|---|---|---|---|
| **Under 3 weeks** | [Two-week crunch](core/minimal-path.md#2-two-week-crunch-40-hours) | Two-week crunch | Two-week crunch | Two-week crunch, with the [order book](../tradermath/chapters/07-order-books/README.md) on day 7 |
| **3–4 weeks** | [Four-week plan](core/minimal-path.md#3-four-week-plan-about-70-hours) | Four-week plan, raising the [backend column](core/minimal-path.md#1-role-triage) | Four-week plan, raising the infrastructure column | [Trading-tech track](#trading-tech-track), first four chapters |
| **5+ weeks, 10–12 h/week** (working engineer) | **[Senior plan](core/senior-plan.md)** | Four-week plan, stretched | Four-week plan, stretched | [Trading-tech track](#trading-tech-track) |
| **6 weeks, 20 h/week, strong foundations** | [Six-week platform sprint](core/guide.md#what-to-study-six-week-platform-sprint) | [Eight-week route](../README.md#eight-week-route) weeks 1–3, 6–8 | Six-week sprint, Weeks 2 and 4 in depth | [Trading-tech track](#trading-tech-track) plus the AlgoMonster modules |
| **8 weeks, 20 h/week, foundations need work** | [Eight-week foundation route](../README.md#eight-week-route) | Eight-week route | Eight-week route | Eight-week route weeks 1–3, then the trading-tech track |

"Stretched" means the same order with more re-solves and one extra mock a week, not extra topics. Write your choice on the first line of your [progress tracker](core/interview-practice.md#progress-tracker).

### Trading-tech track

For role D. The study order is in [tradermath/chapters](../tradermath/chapters/README.md#which-order-to-study-in) ("Senior/lead software engineer for a trading-technology team"): order books → data structures → parsing → trading-system design → quant platform → production and leadership. Keep one timed problem a day from the [first-round track](core/first-round-coding.md) throughout. With 20 hours a week, add the [AlgoMonster modules](algomonster-quant-course/README.md#how-to-study-it) for hot-path, concurrency, OS and networking vocabulary.

## 3. Add these, whatever the plan

- **Timed coding every week** from the [first-round track](core/first-round-coding.md). It is the round that ends most loops.
- **10–15 minutes a day** of [rapid-fire fundamentals](core/rapid-fire-fundamentals.md).
- **One [mistake/evidence log](core/interview-practice.md#mistake-and-evidence-log).** Re-solve what you missed three days later.
- **The [debugging labs](core/debugging-labs/README.md):** four broken programs, about 2.5 hours in total. Worth doing for every role.
- **Leadership roles:** [Week 6](core/week-06-leadership.md) Stories 6 and 7, and [behavioural starter](core/behavioral-starter.md) Section 4.
- **A target company:** create or read its [overlay](overlays/README.md) (job-description map, reported formats, "why this company").
- **The night before:** the [night-before sheet](core/minimal-path.md#5-the-night-before-sheet), then stop.

## 4. Refreshing before another interview

For someone who has done a full plan once and has a week:

| Day | Work |
|---|---|
| 1 | [Rapid-fire fundamentals](core/rapid-fire-fundamentals.md), all sections, answers hidden; note every miss |
| 2 | Re-solve the last ten entries in your mistake log; two unseen mediums in 45 minutes |
| 3 | Build the [order book](../tradermath/chapters/07-order-books/README.md) from a blank file in 45 minutes; check it with `test_orderbook.py` |
| 4 | One [general design prompt](core/general-system-design.md#4-worked-prompts) and one data-platform prompt, 45 minutes each, aloud |
| 5 | Two [debugging labs](core/debugging-labs/README.md) from a clean checkout; one [code-review drill](core/code-review-drills.md) |
| 6 | Five stories at 2 minutes each; the 90-second pitch; the overlay's "why this company" |
| 7 | [Course overview](../tradermath/guides/course-overview.md) glossary for trading roles, the night-before sheet, rest |

## 5. Known gaps

Be honest about these with yourself and with anyone you hand this to:

- **Quant research and trading interviews** (probability puzzles, statistics, market-making games, mental maths) are out of scope. The rapid-fire deck has six probability questions only, and the [Quantt index](core/quantt-index.md) links to third-party articles that have not been checked.
- **C++.** The [AlgoMonster course](algomonster-quant-course/README.md) teaches C++ hot-path concepts through Python models. That prepares you to *explain* vtables, memory orders and allocators; it does not prepare you to write C++ in a low-latency loop. Budget a separate C++ track if the role needs it.
- **Python versions.** Version-specific claims are written against Python 3.12–3.14 and pandas 3.1/NumPy 2.5 (see the [version matrix](core/guide.md#environment-and-version-matrix)). Check the current "What's New" before quoting a version-specific feature.

## 6. Layout and tests

```
quant-prep/
├── README.md                 this page: role → time → one plan
├── core/                     company-neutral curriculum: guide, plans, weekly chapters, drills, labs
├── overlays/<company>/       job-description map, reported formats, "why this company", provenance
└── algomonster-quant-course/ trading-tech appendix: C++ systems concepts as tested Python models
../tradermath/                trading-tech chapters 1–10, 34 practice problems (own uv project)
```

Run every check from the repository root:

```bash
make test-prep
```

It runs the documentation harness, the debugging-lab harness, the AlgoMonster tests and the tradermath tests, and fails if a count quoted in a README drifts from the files or if a company name leaks from an overlay into `core/`.
