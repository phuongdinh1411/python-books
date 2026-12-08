# Quant firm interview prep (Python)

## Main path

**[chapters/](chapters/README.md)** is the course: one chapter per section of the *Programming for Quantitative Developers* outline (1–7), plus two added chapters for senior/lead engineers (8: system design for trading infrastructure, 9: production engineering and leadership). Each chapter has explanations, tested reference code, exercises and a mock interview. The chapter README gives a **study order for senior/lead software engineers** and one for quant developers.

Before you start, if the domain is new: **Part 0 of [course-overview.md](course-overview.md)** (what the firms do, market vocabulary).

## Supplements (optional; they overlap with the chapters)

| File | Use it for |
|---|---|
| [course-overview.md](course-overview.md) | A one-file summary of all 33 lessons, a glossary, a 4-week plan and further reading. Good for revision the week before. |
| [tradermath-coding-problems.md](tradermath-coding-problems.md) + [tradermath_free.py](tradermath_free.py) | The 34 free practice problems and tested solutions. Use them for daily timed practice. |
| [tradermath-reconstructed.md](tradermath-reconstructed.md) | Per-lesson exercise contracts (an earlier, denser version of the chapters). |
| [tradermath-additions.md](tradermath-additions.md) | Extra projects. |
| [tradermath-course.md](tradermath-course.md) | The public course outline and access notes. |
| [sync-primitives.md](sync-primitives.md), [max-subarray-variants.md](max-subarray-variants.md) | Cheatsheets referenced from Chapters 3, 5 and 6. |

For senior/lead loops, also use the sibling folder [`../worldquant-prep/`](../worldquant-prep/README.md): leadership stories (week 6), code-review drills, data-platform and distributed-compute design (weeks 3–4). Chapters 8–9 link to the relevant parts.

Run tests: `uv run python -m unittest discover -s tests -v`
