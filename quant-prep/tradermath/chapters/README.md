# Course chapters

Original study material. Chapters 1–7 follow the 7 sections of the public course outline for *Programming for Quantitative Developers*. They're written from the public lesson titles and general industry knowledge; none of the paid course's text is used. Chapters 8–10 aren't in the course and cover senior/lead software engineer loops.

| # | Chapter | Lessons | Code | Tests |
|---|---|---|---|---|
| 1 | [How firms test developers](01-how-firms-test/README.md) | 1–5 | — | — |
| 2 | [Code that gets read](02-code-that-gets-read/README.md) | 6–7 | inline | — |
| 3 | [Data structures you implement yourself](03-data-structures/README.md) | 8–11 | [`ch03_structures.py`](03-data-structures/ch03_structures.py) | [`test_ch03.py`](03-data-structures/test_ch03.py) |
| 4 | [Parsing and data hygiene](04-parsing-and-data-hygiene/README.md) | 12–14 | [`ch04_feeds.py`](04-parsing-and-data-hygiene/ch04_feeds.py) | [`test_ch04.py`](04-parsing-and-data-hygiene/test_ch04.py) |
| 5 | [Algorithms under a complexity bound](05-algorithms/README.md) | 15–20 | [`ch05_algorithms.py`](05-algorithms/ch05_algorithms.py) | [`test_ch05.py`](05-algorithms/test_ch05.py) |
| 6 | [Quant Python that survives review](06-quant-python/README.md) | 21–29 | [`ch06_quant.py`](06-quant-python/ch06_quant.py) | [`test_ch06.py`](06-quant-python/test_ch06.py) |
| 7 | [Order books and matching](07-order-books/README.md) | 30–33 | [`orderbook.py`](07-order-books/orderbook.py) | [`test_orderbook.py`](07-order-books/test_orderbook.py) |
| 8 | [System design for trading infrastructure](08-system-design/README.md) | *added* | [`ch08_systems.py`](08-system-design/ch08_systems.py) | [`test_ch08.py`](08-system-design/test_ch08.py) |
| 9 | [Production engineering and leadership](09-production-and-leadership/README.md) | *added* | uses [`ch08_systems.reconcile`](08-system-design/ch08_systems.py) | — |
| 10 | [Lead & senior SWE: quant platform, LLD & leadership](10-lead-swe-quant-platform/README.md) | *added* | [`ch10_lead_swe.py`](10-lead-swe-quant-platform/ch10_lead_swe.py) | [`test_ch10.py`](10-lead-swe-quant-platform/test_ch10.py) |

From Chapter 3 on, each chapter has explanations, reference code, tests against brute-force models, exercises, and a mock interview.

## How to study a chapter

Read the chapter and try the exercises *before* opening the reference module. Then run the tests and do the mock interview under a timer.

```bash
uv run pytest -v                                     # everything (from tradermath/)
uv run pytest chapters/10-lead-swe-quant-platform -v # one chapter
```
