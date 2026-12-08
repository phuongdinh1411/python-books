# Course chapters

Original study material. Chapters 1–7 follow the 7 sections of the public course outline for *Programming for Quantitative Developers*. They're written from the public lesson titles and general industry knowledge, not the paid course's text. **Chapters 8–10 aren't in the course.** They were added for senior/lead software engineer loops. New to the domain? Read Part 0 of [`../course-overview.md`](../course-overview.md) first.

| # | Chapter | Lessons | Code | Tests |
|---|---|---|---|---|
| 1 | [How firms actually test developers](01-how-firms-test.md) | 1–5 | — | — |
| 2 | [Code that gets read](02-code-that-gets-read.md) | 6–7 | inline | — |
| 3 | [Data structures you implement, not import](03-data-structures.md) | 8–11 | [`ch03_structures.py`](../ch03_structures.py) | `tests/test_ch03.py` |
| 4 | [Parsing and data hygiene](04-parsing-and-data-hygiene.md) | 12–14 | [`ch04_feeds.py`](../ch04_feeds.py) | `tests/test_ch04.py` |
| 5 | [Algorithms under a complexity bound](05-algorithms.md) | 15–20 | [`ch05_algorithms.py`](../ch05_algorithms.py) | `tests/test_ch05.py` |
| 6 | [Quant Python that survives review](06-quant-python.md) | 21–29 | [`ch06_quant.py`](../ch06_quant.py) | `tests/test_ch06.py` |
| 7 | [Order books and matching](07-order-books.md) | 30–33 | [`orderbook.py`](../orderbook.py) | `tests/test_orderbook.py` |
| 8 | [System design for trading infrastructure](08-system-design.md) | *added* | [`ch08_systems.py`](../ch08_systems.py) | `tests/test_ch08.py` |
| 9 | [Production engineering and leadership](09-production-and-leadership.md) | *added* | uses `ch08_systems.reconcile` | — |
| 10 | [Lead & senior SWE: quant platform, LLD & leadership](10-lead-swe-quant-platform.md) | *added* | [`ch10_lead_swe.py`](../ch10_lead_swe.py) | `tests/test_ch10.py` |

Each chapter from 3 on has: explanations → reference code → tests against brute force/models → exercises → a mock interview.

## Which order to study in

**Senior/lead software engineer (not quant):** the system design, platform LLD, production and behavioral rounds usually decide the level, so they come early.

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
uv run pytest -v                                 # everything (pytest)
uv run pytest tests/test_ch10.py -v              # one chapter
uv run python -m unittest discover -s tests -v   # stdlib runner
```
