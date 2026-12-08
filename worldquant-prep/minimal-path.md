# Short Paths — Role Triage, a 40-Hour Crunch, and a Four-Week Plan

[Guide index](README.md) · [First-round coding](first-round-coding.md) · [General system design](general-system-design.md) · [Behavioural starter](behavioral-starter.md) · [Practice log](interview-practice.md#progress-tracker)

The six- and eight-week routes assume 20 hours a week and contain far more material than anyone finishes. Use this page when the interview is close, when you can spare only a few hours a week, or when the role turns out to be a general senior/lead software-engineering position rather than a data-platform one. It reorders existing material; it adds no new curriculum. With five weeks or more and 10–12 hours a week for the data-platform role, use the [senior plan](senior-plan.md) instead.

## In 60 seconds

- **Triage first:** read the job description and ask the recruiter before choosing what to study. Platform internals are wasted hours for a backend or web role, and vice versa.
- **The first round decides everything:** in every path, timed coding gets the largest share until you can pass two mediums in 45 minutes.
- **Two weeks, 40 hours:** coding (16 h), fundamentals and Python (6 h), system design (8 h), behavioural (6 h), mocks (4 h).
- **Four weeks, about 70 hours:** the same mix with more design depth, the domain chapters most relevant to the role, and three full mocks.
- **Cut aggressively:** labs, lakehouse internals, distributed-catalog details, and quant statistics are the first things to drop for a general SWE role.

**Priority:** Must — Sections 1, 2 or 3, 5 · Should — 4

> **Say this to yourself:** "Coding volume, crisp fundamentals, one practised design framework, and five real stories. Everything else is depth for follow-up questions."

## 1. Role triage

Confirm these with the job description and the [recruiter questions](interview-practice.md#recruiter-questions), then pick the column that matches.

| Signal in the job description | Likely focus | Raise priority | Lower priority |
|---|---|---|---|
| APIs, services, web, React/Django/FastAPI, "platform for researchers" (for example BRAIN) | Backend / product engineering | [General system design](general-system-design.md), [backend chapter](backend-data-foundations.md), [low-level design](low-level-design-drills.md), networking fundamentals | Weeks 1 and 4 internals, quant statistics |
| Data pipelines, Spark, Kafka, Airflow, Parquet, data quality | Data platform | [Senior plan](senior-plan.md), Weeks 1 and 3, [SQL drills](sql-drills.md), [senior loop drills](senior-loop-drills.md) 1 and 3, [platform breadth](platform-breadth.md) | Front-end and web topics, trading-infrastructure chapters |
| Distributed compute, Kubernetes, scheduling, HPC | Infrastructure | Week 4, [general prompt B](general-system-design.md#b-distributed-job-scheduler), OS fundamentals | pandas drills, quant statistics |
| Low latency, C++, market data, trading systems | Trading technology | [General prompt A](general-system-design.md#a-real-time-market-data-distribution), the [order book](week-05-coding.md#9-limit-order-book-price-time-priority), OS and networking fundamentals; **check whether C++ is required**, which this guide does not cover | Lakehouse internals |
| "Lead", "manage", "mentor", "hire" | Leadership scope | [Week 6](week-06-leadership.md) Stories 6 and 7, [behavioural starter](behavioral-starter.md) Section 4 | — |

If the job description mentions a language other than Python, settle that with the recruiter before anything else.

## 2. Two-week crunch (40 hours)

About 20 hours a week. Each day has one coding block; the other blocks rotate.

| Days | Coding (16 h total) | Other work |
|---|---|---|
| 1–2 | Rows 1, 2, 3 of the [core 75](first-round-coding.md#4-the-core-75-and-the-stretch-set): hashing, two pointers, sliding window | [Rapid-fire](rapid-fire-fundamentals.md) Sections 1–2; write the 90-second [pitch](behavioral-starter.md#1-tell-me-about-yourself-90-seconds) |
| 3–4 | Rows 4, 5, 9: stacks, binary search, heaps | Rapid-fire Section 3; [design framework and numbers](general-system-design.md#1-the-45-minute-framework) |
| 5–6 | Rows 7, 11, 12: trees, graphs, topological sort | Rapid-fire Sections 4–5; [design prompt B](general-system-design.md#b-distributed-job-scheduler) on paper, 45 minutes |
| 7 | [Order book](week-05-coding.md#9-limit-order-book-price-time-priority) from a blank editor, then [LRU with TTL](week-05-coding.md#7-lru-with-per-entry-ttl) | Two Week 6 stories: the wrong call (Story 6) and an incident (Story 2) |
| 8–9 | Rows 10, 16, 17: intervals, DP | Rapid-fire Section 6; [design prompt A or C](general-system-design.md#4-worked-prompts) |
| 10 | [Code-review drills](code-review-drills.md) 1 and 2 | Three more stories, including the people story (Story 7); [lead prompts](behavioral-starter.md#4-senior-and-lead-prompts-with-answer-skeletons); for a data-platform role, [incident drill](senior-loop-drills.md#3-incident-root-cause-from-evidence) |
| 11 | Re-solve every logged failure | [Low-level design drill 2](low-level-design-drills.md#2-job-scheduler-with-priorities-and-retry-policies) in 40 minutes |
| 12 | Mock: two unseen mediums in 45 minutes | Mock: 45-minute system design with a friend, recorded |
| 13 | Rows 6, 13 if time remains; otherwise more re-solves | Mock: behavioural, pitch plus four prompts; "why WorldQuant" |
| 14 | Light review only | The [night-before sheet](#5-the-night-before-sheet); rest |

Take the first two or three problems of each row; leave hards for later unless the recruiter confirms a hard online test.

## 3. Four-week plan (about 70 hours)

About 17–18 hours a week.

| Week | Coding (7 h/week) | Fundamentals and domain | Design | Behavioural and mocks |
|---|---|---|---|---|
| 1 | Rows 1–5 | Rapid-fire 1–3; [Python craft](python-craft-drills.md) 1–3 | Framework, numbers, building blocks | Pitch; Stories 1 and 6 |
| 2 | Rows 6, 7, 9, 11, 12; order book | Rapid-fire 4–5; [backend chapter](backend-data-foundations.md) Sections 2–4 | Prompts A and B | Stories 2 and 7; lead prompts |
| 3 | Rows 10, 13, 16, 17; one hard | Rapid-fire 6; [SQL drills](sql-drills.md) 1, 2, 3, 6, 7; the role's domain chapter from Section 1 | Prompt C plus one [data-platform prompt](interview-practice.md#system-design-practice); [low-level design](low-level-design-drills.md) 1–2 | Two architecture sheets (Week 6 Section 2) |
| 4 | Rows 18–20; re-solves; one assessment simulation | Code-review drills 1–4; rapid-fire misses | Prompts D and E, or a second data-platform prompt | Three full mocks: coding, design, behavioural; fix the gaps they reveal |

## 4. What to cut first

In this order, for a general senior/lead SWE role:

1. All large labs (the 10 GB/2 GiB lab, Iceberg layout benchmark, crash-injection labs): know their design, do not build them.
2. [Week 1](week-01-storage-lakehouse.md) Iceberg/Delta internals beyond the "In 60 seconds" summary.
3. [Week 4](week-04-distributed-global.md) multi-region catalog and spot-capacity material.
4. [Quant-research coding](quant-research-coding.md) and coding exercises 6, 8, 11, and 12 (portfolio, IC, EWMA, rolling correlation). Keep the vocabulary in the [backend chapter's finance section](backend-data-foundations.md#7-role-dependent-ai-tooling-and-finance-awareness).
5. Stretch-column hards, unless the online test is confirmed to use them.
6. pandas/NumPy drills other than 1, 4, and 8.

Keep, whatever the role: coding reps and re-solves, the order book, rapid-fire fundamentals, one practised system-design framework, idempotency and crash-window reasoning ([Week 3](week-03-ingestion-correctness.md#idempotency-and-the-crash-windows)), and five real stories.

## 5. The night-before sheet

Read this, then stop studying.

- **Coding:** restate the problem, confirm input size and edge cases, say the invariant before typing, test empty/duplicate/extreme cases, state complexity. Brute force first if stuck at two-thirds of the time.
- **Python traps:** mutable defaults, late-binding closures, `is` vs `==`, `heapq` is a min-heap (negate, add a counter for ties), recursion limit 1,000, `"".join` not `+=`.
- **Design:** requirements → numbers → API/data → high level → deep dive → failures → trade-offs. Partition for scale, replicate for availability, idempotent effects for at-least-once delivery, fence the old leader.
- **Numbers:** 10⁵ seconds a day; memory 100 ns; datacenter round trip 0.5 ms; cross-continent round trip ~100 ms; 1 Gbit/s ≈ 125 MB/s; concurrency = throughput × latency.
- **Behavioural:** 90-second pitch; "I" vs "we"; a result or lesson at the end of every story; one wrong call you own; one people story.
- **Questions to ask:** pick three from [Week 6 Section 13](week-06-leadership.md#13-questions-to-ask-engineering-leads).
- **Logistics:** platform and editor tested, language confirmed, water, quiet room, a blank file and a timer ready.
