# Quant firm interview prep (Python)

## Main path (Single source of truth)

**[chapters/](chapters/README.md)** is the course: one chapter per section of the *Programming for Quantitative Developers* outline (1–7), plus **three added chapters for senior/lead software engineers** (8: real-time trading system design, 9: production engineering and leadership, 10: quant platform design, reactive DAG / bitemporal LLD, and RFC critique). Each chapter has explanations, tested reference code (`ch03_structures.py`..`ch10_lead_swe.py`, `orderbook.py`), exercises and a mock interview.

Before you start, if the domain is new: **Part 0 of [course-overview.md](course-overview.md)** (what the firms do, market vocabulary).

## Active supplements

| File | Use it for |
|---|---|
| [course-overview.md](course-overview.md) | One-file summary of all 33 lessons, glossary, 4-week plan and further reading. Good for revision the week before. |
| [tradermath-coding-problems.md](tradermath-coding-problems.md) + [tradermath_free.py](tradermath_free.py) | The 34 free practice problems and tested solutions. Use the Order Books, Data Structures, Parsing, and Intervals sections for daily timed practice. |
| [sync-primitives.md](sync-primitives.md), [max-subarray-variants.md](max-subarray-variants.md) | Cheatsheets referenced from Chapters 3, 5 and 6. |
| [tradermath-course.md](tradermath-course.md) | Public course outline and access notes. |

## Earlier-pass / quant-research files (skip on the Senior/Lead SWE track)

These earlier-pass files overlap with `chapters/` or cover quant-research ML/statistics outside non-quant SWE loops. Kept for reference and test coverage, not needed for your main study path:

- `tradermath-reconstructed.md`, `learning_examples.py`, `printer.py` — earlier-pass contracts superseded by `chapters/01`–`07` and `ch03..ch06` / `orderbook.py`.
- `tradermath-additions.md`, `quant_examples.py`, `systems_examples.py` — extra projects (skip the ML/quant-stats ones: ridge path, tree splits, boosted stumps, cointegration, DSR, barrier Monte Carlo; only the OS/bus simulations in `systems_examples.py` are SWE-relevant).

For senior/lead loops, also use the sibling folder [`../worldquant-prep/`](../worldquant-prep/README.md): leadership stories (week 6), code-review drills, data-platform and distributed-compute design (weeks 3–4). Chapters 8–10 link to the relevant parts.

Run tests:

```bash
uv run pytest -v                                 # pytest
uv run python -m unittest discover -s tests -v   # unittest
```
