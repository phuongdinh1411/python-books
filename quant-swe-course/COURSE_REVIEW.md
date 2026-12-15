# Course review

Two lenses, applied to every lesson as it was written. This file records the findings and the changes they caused.

## Scope change after stage 1

Stage 1 delivered a course map weighted towards quant research (alpha signals, backtests, a security master). The learner asked for a course focused on the software fundamentals a quant firm relies on. The map was rebuilt around programming foundations, systems fundamentals, and advanced systems. Finance stays only where a topic needs it: a domain tour, P&L, the order book, and point-in-time data. The two finance modules already written were kept and placed in Track 1 (P&L) and Track 3 (the order book), which takes the course to 27 modules. The playbook's research-statistics pattern, "Compare within one day, then average", was replaced with a systems pattern, "Bound every queue and buffer", and every pattern was remapped to the new modules.

## Depth pass

The first release kept each module's core ideas to three short sections, about 400 words, which covered the interview headline and little of what sits behind it. A second pass added 4 to 7 deeper subsections to every module's core ideas, 2 or 3 to every problem's name section, and 3 or 4 interview questions with strong answers to every lesson, 168 in all. Lesson prose grew from about 106,000 to about 154,000 words, and the lessons now carry 114 code samples.

The new material follows the same rules as the old: every number has its inputs, and code samples were run before shipping where the runtime allowed (CPython 3.15, pandas 3.1). Examples include the matching engine core in module 21, the log record reader in module 22, the log-bucket histogram in module 23, consistent hashing in module 19 (27% of keys moved going from 3 to 4 nodes, against 75% for modulo hashing), and the expression evaluator in module 24. Samples that need services or packages not installed here (Kafka, Redis, PostgreSQL, pyarrow, DuckDB, Hypothesis) were written against their documented APIs and were not executed, so check them first if one fails. The static check now fails a module with fewer than 7 core subsections, a problem with fewer than 2 deeper subsections, or any lesson with fewer than 3 interview questions or an answer under 30 words.

The build also had a bug: a code block with a blank line inside it was split into paragraphs, which mangled the snippets in module 06 and problem p03. `paras()` in `build.py` now pulls `<pre>` blocks and fenced code out before splitting, and escapes fenced code itself.

## Subject Matter Expert review

Reviewer stance: a senior engineer who has worked on a quant research platform and on trading technology.

**Coverage.** The 27 modules cover what senior and lead loops probe: data structures, algorithms, and Python internals for coding rounds; operating systems, concurrency, networking, databases, storage, pipelines, messaging, and distributed systems for depth and design rounds; matching, replay, and low latency for trading-systems rounds; and low-level design, system design, and leadership for senior rounds. The 20 problems exercise the same topics through concrete failures.

**Facts checked by running code or recomputing:**
- Every arithmetic example was recomputed. Examples include the Sharpe ratio (0.08 × 15.87 = 1.27), the P&L cash-flow check ($747), Amdahl's law (1 / (0.9 + 0.01) = 1.10), Little's law (4.2 × 120 ≈ 500 cores), bandwidth-delay (64 KB over 70 ms ≈ 7.5 Mbit/s), Parquet bytes read (75 MB versus 629 GB), quorum sizes, and latency percentiles.
- The Python claims were run on Python 3.13 before shipping.
- **Corrections made:**
  - `sum([0.1] * 10)` returns exactly 1.0 since Python 3.12, which uses compensated summation, so module 03 now shows a `+=` loop and explains the change.
  - `0.35 + 0.20 - 0.55` is exactly 0.0, so problem p01's practice uses `0.30 + 0.35 - 0.65`, which leaves about -1.1e-16, and notes that some triples cancel by luck.
  - Module 16 originally said a fixed five-hour London offset "reads New York prices late". The leak in fact comes from a fixed four-hour New York offset applied in winter, which stamps prices an hour early. The paragraph and its scene were rewritten.
  - The buggy two-pointer count in p05 crashes when k = 0, so the lesson's random generator uses k from 1 to 4.
  - The buggy rolling maximum in module 08 was run and does return [3, 1] on [3, 3, 1] with k = 2.
- WorldQuant appears only through its public BRAIN syntax (`rank`, `ts_delta`, delay, universe, neutralization). Nothing claims knowledge of internal systems, and every scale figure is stated as an assumption.

**Depth limits, by request.** Low latency and matching engines are covered at interview depth: cache lines, allocation, kernel bypass, percentiles, and coordinated omission, without C++ tuning. Derivatives pricing and portfolio optimization are out of scope.

## Learning Expert review

Reviewer stance: an instructional designer checking whether a solo adult learner can reach mastery without a teacher.

- **Retrieval and feedback.** Every lesson has 5 to 6 quiz questions whose explanations name why the tempting wrong answer fails, and three recall prompts. The static check rejects stems that test study skills instead of the subject.
- **No answer-format cues.** The build shuffles options with a fixed seed, and the check fails a lesson where the correct option is the longest in more than half its questions. About a dozen lessons were rewritten to pass it.
- **Scaffolded practice.** Every lesson runs solved, half-solved with a hidden solution, independent with a model answer, then a far-transfer case with a new surface, such as a hospital scheduler for the matching engine or a print server for the deque.
- **Problem-first order.** In every problem lesson, the expert terms first appear in "The name for it", after the learner has worked the case. The check scans the earlier sections for each term and fails if one appears. Several first drafts used the term too early and were reworded.
- **Mastery decisions.** Every build section has a rubric, a pass mark, a weak-attempt example, and a repair step that points back into the lesson.
- **Reading level and voice.** Every lesson stays at Flesch-Kincaid grade 11 or below, with at least ten second-person references and five causal connectives. A humanizer pass removed staged openers, tacked-on closers, binary contrasts, and stock words ("quietly", "valuable", "the real question"). The check bans dashes and filler phrases.
- **Open item.** The weekly plan assumes about twelve weeks because the learner set no time budget. The guide says to keep the order and change the dates.
