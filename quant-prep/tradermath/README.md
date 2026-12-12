# Quant firm interview prep (Python)

Python prep for trading-technology and quant-developer interviews: order books, ticker plants, gateways, real-time risk, and senior/lead system design.

> If you're not sure this folder is for you, start at the [quant-prep guide](../core/guide.md), which sets out the plans by role and time budget.

## Who should use what

| Your target role | How to use this folder |
|---|---|
| Trading-technology / quant developer | Main path: work through [`chapters/`](chapters/README.md). |
| Data-platform / ETL | Appendix only: Chapters 3 and 4, selected sections of 10 (security master, storage/outbox, shadow-diff migration, RFC critique), the order book as a live-coding warm-up, and timed practice. |

## Layout

```
tradermath/
├── chapters/     # Main course (01–10): README, reference code & tests per chapter
└── practice/     # 34 free coding problems, solutions & tests
```

## Chapters

[`chapters/`](chapters/README.md) is the course. Each chapter folder holds its explanation (`README.md`), tested reference code, and tests.

- **01–07** follow the seven sections of the public *Programming for Quantitative Developers* outline.
- **08–10** are extra chapters for senior/lead engineers:
  - 08: real-time trading system design
  - 09: production engineering and leadership
  - 10: quant platform design (reactive DAG, bitemporal LLD, RFC critique)

## Practice

[`practice/`](practice/README.md) holds the 34 free practice problems, with tested solutions in [`tradermath_free.py`](practice/tradermath_free.py). For daily timed practice, use the Order Books, Data Structures, Parsing, and Intervals sections.

## Running the tests

From `tradermath/`:

```bash
uv sync                                    # installs dev group (pytest, sortedcontainers)
uv run pytest -v                           # everything: chapters and practice
uv run pytest chapters/07-order-books -v   # a single chapter
```

From the repository root, `make test-prep` runs these together with the other prep suites.
