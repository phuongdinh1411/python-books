# Quant firm interview prep (Python)

## Directory layout

```
tradermath/
├── chapters/     # Main course (01–10): each chapter has its own README, reference code & tests
├── practice/     # 34 free coding problems, solutions & tests
├── guides/       # Domain primer, course outline & cheatsheets
├── archive/      # Earlier-pass & quant-research files (skip on Lead/Senior SWE track)
└── data/         # Public problem catalogue snapshot
```

## Main path (Single source of truth)

**[chapters/](chapters/README.md)** is the course: one folder per section of the *Programming for Quantitative Developers* outline (01–07), plus **three added chapters for senior/lead software engineers** (08: real-time trading system design, 09: production engineering and leadership, 10: quant platform design, reactive DAG / bitemporal LLD, and RFC critique). Each chapter folder keeps its explanation (`README.md`), tested reference code, and tests together.

Before you start, if the domain is new: **Part 0 of [guides/course-overview.md](guides/course-overview.md)** (what the firms do, market vocabulary).

## Active supplements

| File | Use it for |
|---|---|
| [guides/course-overview.md](guides/course-overview.md) | One-file summary of all 33 lessons, glossary, 4-week plan and further reading. Good for revision the week before. |
| [practice/README.md](practice/README.md) + [practice/tradermath_free.py](practice/tradermath_free.py) | The 34 free practice problems and tested solutions. Use the Order Books, Data Structures, Parsing, and Intervals sections for daily timed practice. |
| [guides/sync-primitives.md](guides/sync-primitives.md), [guides/max-subarray-variants.md](guides/max-subarray-variants.md) | Cheatsheets referenced from Chapters 3, 5 and 6. |
| [guides/tradermath-course.md](guides/tradermath-course.md) | Public course outline and access notes. |

## Earlier-pass / quant-research files (`archive/` — skip on the Senior/Lead SWE track)

These earlier-pass files overlap with `chapters/` or cover quant-research ML/statistics outside non-quant SWE loops. Kept for reference and test coverage, not needed for your main study path:

- `archive/tradermath-reconstructed.md`, `archive/learning_examples.py`, `archive/printer.py` — earlier-pass contracts superseded by `chapters/01`–`07`.
- `archive/tradermath-additions.md`, `archive/quant_examples.py`, `archive/systems_examples.py` — extra projects (skip the ML/quant-stats ones: ridge path, tree splits, boosted stumps, cointegration, DSR, barrier Monte Carlo; only the OS/bus simulations in `archive/systems_examples.py` are SWE-relevant).

For senior/lead loops, also use the sibling folder [`../worldquant-prep/`](../worldquant-prep/README.md): leadership stories (week 6), code-review drills, data-platform and distributed-compute design (weeks 3–4). Chapters 8–10 link to the relevant parts.

Run tests (from `tradermath/`):

```bash
uv run pytest -v                                 # all tests across chapters, practice & archive
uv run pytest chapters/07-order-books -v         # one chapter
```
