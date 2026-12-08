# Quant firm interview prep (Python)

> **Preparing for a data-platform / ETL role (for example WorldQuant's Senior SWE in Hanoi/HCMC)?** This folder is an **appendix**. Your main plan is [`../worldquant-prep/senior-plan.md`](../worldquant-prep/senior-plan.md). From here, take only the chapters listed under "Data-platform" in [chapters/README.md](chapters/README.md#which-order-to-study-in): 3, 4, selected sections of 10, the order book as a live-coding warm-up, and timed practice problems.
>
> This folder's main path targets **trading-technology** and quant-developer loops: order books, ticker plants, gateways, and real-time risk.

## Directory layout

```
tradermath/
├── chapters/     # Main course (01–10): each chapter has its own README, reference code & tests
├── practice/     # 34 free coding problems, solutions & tests
├── guides/       # Domain primer, course outline & cheatsheets
└── data/         # Public problem catalogue snapshot
```

## Main path for trading-technology roles

**[chapters/](chapters/README.md)** is the course: one folder per section of the *Programming for Quantitative Developers* outline (01–07), plus **three added chapters for senior/lead software engineers** (08: real-time trading system design, 09: production engineering and leadership, 10: quant platform design, reactive DAG / bitemporal LLD, and RFC critique). Each chapter folder keeps its explanation (`README.md`), tested reference code, and tests together.

Before you start, if the domain is new: **Part 0 of [guides/course-overview.md](guides/course-overview.md)** (what the firms do, market vocabulary).

## Active supplements

| File | Use it for |
|---|---|
| [guides/course-overview.md](guides/course-overview.md) | One-file summary of all 33 lessons, glossary, 4-week plan and further reading. Good for revision the week before. |
| [practice/README.md](practice/README.md) + [practice/tradermath_free.py](practice/tradermath_free.py) | The 34 free practice problems and tested solutions. Use the Order Books, Data Structures, Parsing, and Intervals sections for daily timed practice. |
| [guides/sync-primitives.md](guides/sync-primitives.md), [guides/max-subarray-variants.md](guides/max-subarray-variants.md) | Cheatsheets referenced from Chapters 3, 5 and 6. Every max-subarray snippet is run against brute force by [`guides/test_max_subarray_variants.py`](guides/test_max_subarray_variants.py). |
| [guides/tradermath-course.md](guides/tradermath-course.md) | Public course outline and access notes. |

## Related

The sibling folder [`../worldquant-prep/`](../worldquant-prep/README.md) is the main guide for data-platform roles: point-in-time ingestion, SQL, storage, API and data-modeling drills, the incident drill, and leadership stories. Chapters 8–10 link to the relevant parts.

Run tests (from `tradermath/`):

```bash
uv sync                                          # includes the dev group (pytest, sortedcontainers)
uv run pytest -v                                 # all tests across chapters & practice
uv run pytest chapters/07-order-books -v         # one chapter
```
