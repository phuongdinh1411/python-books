# Quant Software Engineer course

A self-study course on the software fundamentals a quant firm relies on and interviews for, from exact numbers and data structures to concurrency, databases, distributed systems, matching engines, and system design. It targets senior and lead software engineering interviews at research-driven firms such as WorldQuant, and the first months of that job. Finance appears only where a topic needs it.

The course has two ways in:

- **Problems** (20, in three tracks): each lesson starts from something that goes wrong or puzzles people on the job, such as a report showing 0.30000000000000004, threads that make a loop slower, or a retry that doubles rows. You make a first guess, work the numbers, and meet the expert term once you need it.
- **Concept modules** (27, in three tracks): programming foundations (a short domain tour, numbers, data structures, algorithms, Python internals, vectorized code, testing, code review, debugging), systems fundamentals (operating systems, concurrency, networking, databases, storage, time and correctness, reliable pipelines, messaging, distributed systems), and advanced systems and the senior role (order books, matching engines, replay, low latency, low-level design, research compute, system design, leadership).

Every lesson ends its reasoning section with three or four interview questions and strong answers to compare against, and the concept modules go past the interview headline into how the parts work inside, with runnable code. A playbook of ten thinking patterns and seven pick-the-move drills sits alongside both, with five interactive labs and a glossary of 165 terms.

## Status

All 47 lessons are written. `npm run check:strict` fails if any lesson in `source/course.py` has no content file.

## Run it locally

The guide is static HTML, CSS, and JavaScript. Serve the `guide/` folder with any static server:

```bash
cd guide
python3 -m http.server 8765 --bind 127.0.0.1
# open http://127.0.0.1:8765/
```

Progress is saved in your browser's local storage.

## Edit and rebuild

Lesson content lives in Python files under `source/`, one file per module or problem. `build.py` turns them into `guide/content/*.html`, the JavaScript data files, the SVG diagrams, `PROBLEM_LADDER.md`, and `THINKING_PATTERNS.md`.

```bash
python3 build.py          # regenerate everything from source/
cd guide && npm test      # static quality gates, then browser smoke tests
```

## Layout

```text
quant-swe-course/
  PROFILE.md               course settings the checks read
  README.md                this file
  learning_guide.md        how to study the course, week by week
  COURSE_REVIEW.md         subject-expert and learning-expert review
  DESIGN_SYSTEM.md         tokens, components, accessibility rules
  UI_UX_REVIEW.md          product-design review of the guide
  PROBLEM_LADDER.md        generated: every problem's fields
  THINKING_PATTERNS.md     generated: the ten patterns and the drills
  build.py                 builds the guide from source/
  source/                  course map, modules, problems, patterns, labs
  guide/                   the static course app and its tests
```
