# Course chapters

Original study material. Chapters 1–7 follow the 7 sections of the public course outline for *Programming for Quantitative Developers*. They're written from the public lesson titles and general industry knowledge, not the paid course's text. **Chapters 8–10 aren't in the course.** They were added for senior/lead software engineer loops. New to the domain? Read Part 0 of [`../guides/course-overview.md`](../guides/course-overview.md) first.

| # | Chapter | Lessons | Code | Tests |
|---|---|---|---|---|
| 1 | [How firms actually test developers](01-how-firms-test/README.md) | 1–5 | — | — |
| 2 | [Code that gets read](02-code-that-gets-read/README.md) | 6–7 | inline | — |
| 3 | [Data structures you implement, not import](03-data-structures/README.md) | 8–11 | [`ch03_structures.py`](03-data-structures/ch03_structures.py) | [`test_ch03.py`](03-data-structures/test_ch03.py) |
| 4 | [Parsing and data hygiene](04-parsing-and-data-hygiene/README.md) | 12–14 | [`ch04_feeds.py`](04-parsing-and-data-hygiene/ch04_feeds.py) | [`test_ch04.py`](04-parsing-and-data-hygiene/test_ch04.py) |
| 5 | [Algorithms under a complexity bound](05-algorithms/README.md) | 15–20 | [`ch05_algorithms.py`](05-algorithms/ch05_algorithms.py) | [`test_ch05.py`](05-algorithms/test_ch05.py) |
| 6 | [Quant Python that survives review](06-quant-python/README.md) | 21–29 | [`ch06_quant.py`](06-quant-python/ch06_quant.py) | [`test_ch06.py`](06-quant-python/test_ch06.py) |
| 7 | [Order books and matching](07-order-books/README.md) | 30–33 | [`orderbook.py`](07-order-books/orderbook.py) | [`test_orderbook.py`](07-order-books/test_orderbook.py) |
| 8 | [System design for trading infrastructure](08-system-design/README.md) | *added* | [`ch08_systems.py`](08-system-design/ch08_systems.py) | [`test_ch08.py`](08-system-design/test_ch08.py) |
| 9 | [Production engineering and leadership](09-production-and-leadership/README.md) | *added* | uses [`ch08_systems.reconcile`](08-system-design/ch08_systems.py) | — |
| 10 | [Lead & senior SWE: quant platform, LLD & leadership](10-lead-swe-quant-platform/README.md) | *added* | [`ch10_lead_swe.py`](10-lead-swe-quant-platform/ch10_lead_swe.py) | [`test_ch10.py`](10-lead-swe-quant-platform/test_ch10.py) |

Each chapter from 3 on has: explanations → reference code → tests against brute force/models → exercises → a mock interview.

## Which order to study in

**Data-platform / ETL senior SWE (for example WorldQuant, Hanoi/HCMC): use [`../../worldquant-prep/senior-plan.md`](../../worldquant-prep/senior-plan.md) as the main plan.** Treat this folder as an appendix and take only:

| Chapter | Take | Why |
|---|---|---|
| 3 Data structures | full | Coding-round fluency (heaps, LRU, intervals) |
| 4 Parsing and data hygiene | full | Messy vendor input is the job |
| 10 Lead/senior SWE | §2 security master, §4 storage/outbox, §5A shadow-diff migration, §6 RFC critique | Bitemporal reference data and migration are data-platform design topics |
| 7 Order books | build once as a live-coding warm-up | A reported live-coding prompt; not a design topic for this role |
| 5 Algorithms, `practice/` | timed problems | Extra reps beside the first-round core 75 |
| 1, 2, 6, 8, 9 | skip unless the recruiter says the team is trading-facing | Trading-infrastructure scope |

**Senior/lead software engineer for a trading-technology team:** the system design, platform LLD, production and behavioral rounds usually decide the level, so they come early.

| Order | Chapter | Depth |
|---|---|---|
| 1 | 7 Order books | full: it's the domain's signature problem and the base for Chapter 8 |
| 2 | 3 Data structures | full |
| 3 | 4 Parsing and data hygiene | full |
| 4 | 8 System design (real-time trading infra) | full, plus all three mock interviews |
| 5 | 10 Lead/senior SWE (Risk/PnL, Security Master, Reactive DAG, RFC critique) | full — highest ROI for Python/platform lead SWE loops |
| 6 | 9 Production and leadership | full; build the story bank early, it takes the longest |
| 7 | 2 Code that gets read | full (short) |
| 8 | 5 Algorithms | patterns + mock interview; keep doing 1 timed problem a day throughout |
| 9 | 6 Quant Python | §2, §3, §5–9 full; §1 skim; §4 skim-only |
| 10 | 1 How firms test | §3–5 full; §1–2 skim |

**Quant developer / new grad (the course's own audience):** chapters 1 → 7 in order, then 8.

**How to study a chapter:** read it → try the exercises *before* opening the reference module → run the tests → do the mock interview under a timer.

```bash
uv run pytest -v                                     # everything (from tradermath/)
uv run pytest chapters/10-lead-swe-quant-platform -v # one chapter
```
