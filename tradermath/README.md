# Quant firm interview prep (Python)

Python prep for **trading-technology and quant-developer** interviews: order books, ticker plants, gateways, real-time risk, and senior/lead system design.

> **Not sure this folder is for you?** Start at [`../quant-prep/README.md`](../quant-prep/README.md). It picks one plan for your role and time budget.

## Who should use what

| Your target role | How to use this folder |
|---|---|
| Trading-technology / quant developer | Main path: work through [`chapters/`](chapters/README.md) in the recommended order. |
| Data-platform / ETL | Appendix only: Chapters 3 and 4, selected sections of 10, the order book as a live-coding warm-up, and timed practice. See [the data-platform plan](chapters/README.md#which-order-to-study-in). |

New to the domain? Read **Part 0** of [`guides/course-overview.md`](guides/course-overview.md) first. It covers what the firms do and the market vocabulary.

## Layout

```
tradermath/
├── chapters/     # Main course (01–10): README, reference code & tests per chapter
├── practice/     # 34 free coding problems, solutions & tests
├── guides/       # Domain primer, course outline & cheatsheets
└── data/         # Public problem catalogue snapshot
```

## Chapters

[`chapters/`](chapters/README.md) is the course. Each chapter folder holds its explanation (`README.md`), tested reference code, and tests.

- **01–07** follow the seven sections of the public *Programming for Quantitative Developers* outline.
- **08–10** are extra chapters for senior/lead engineers:
  - 08: real-time trading system design
  - 09: production engineering and leadership
  - 10: quant platform design (reactive DAG, bitemporal LLD, RFC critique)

## Supplements

| File | Use it for |
|---|---|
| [`guides/course-overview.md`](guides/course-overview.md) | A one-file summary of all 33 lessons, plus a glossary, a 4-week plan, and further reading. Use it for revision the week before an interview. |
| [`practice/`](practice/README.md) ([`tradermath_free.py`](practice/tradermath_free.py)) | The 34 free practice problems with tested solutions. For daily timed practice, use the Order Books, Data Structures, Parsing, and Intervals sections. |
| [`guides/sync-primitives.md`](guides/sync-primitives.md) | Synchronization-primitives cheatsheet (referenced from Chapters 3 and 6). |
| [`guides/max-subarray-variants.md`](guides/max-subarray-variants.md) | Max-subarray cheatsheet (referenced from `practice/`). Every snippet is checked against brute force by [`test_max_subarray_variants.py`](guides/test_max_subarray_variants.py). |
| [`guides/tradermath-course.md`](guides/tradermath-course.md) | Public course outline and access notes. |

## Running the tests

From `tradermath/`:

```bash
uv sync                                    # installs dev group (pytest, sortedcontainers)
uv run pytest -v                           # everything: chapters, practice, guides
uv run pytest chapters/07-order-books -v   # a single chapter
```

From the repository root, `make test-prep` runs these together with the other prep suites.
