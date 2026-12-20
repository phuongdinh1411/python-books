# Quant Software Engineer course

A self-study course on the software fundamentals a quant firm relies on and interviews for, from exact numbers and data structures to concurrency, databases, distributed systems, matching engines, and system design. It targets senior and lead software engineering interviews at research-driven firms such as WorldQuant, in particular the [Senior Software Engineer posting](https://job-boards.greenhouse.io/worldquant/jobs/4672066006) for its data platform team in Vietnam, and the first months of that job. Finance appears only where a topic needs it.

The course has two ways in:

- **Problems** (23, in four tracks): each lesson starts from something that goes wrong or puzzles people on the job, such as a report showing 0.30000000000000004, threads that make a loop slower, a retry that doubles rows, or one Spark task that runs for an hour. You make a first guess, work the numbers, and meet the expert term once you need it.
- **Concept modules** (32, in four tracks): programming foundations (a short domain tour, numbers, data structures, algorithms, Python internals, vectorized code, testing, code review, debugging), systems fundamentals (operating systems, concurrency, networking, databases, storage, time and correctness, reliable pipelines, messaging, distributed systems), advanced systems and the senior role (order books, matching engines, replay, low latency, low-level design, research compute, system design, leadership), and data platform engineering (REST and gRPC APIs, observability and root-cause analysis, Spark-scale batch processing and data modelling, caching and service boundaries, CI/CD, containers, and AI coding agents).

Every lesson ends its reasoning section with four or five interview questions and strong answers to compare against, and the concept modules go past the interview headline into how the parts work inside, with runnable code. Every lesson asks you to explain it in your own words before it shows a model explanation, and lists recall prompts to answer from memory three days later. From module 2 on, each module also asks two questions that build on an earlier lesson. Each one names that lesson and states its main idea as a hint, so you work the answer out instead of having to remember it. A playbook of ten thinking patterns and seven pick-the-move drills sits alongside both, with five interactive labs and a glossary of 208 terms.

## Status

All 55 lessons are written. `npm run check:strict` fails if any lesson in `source/course.py` has no content file.

## Run it locally

The guide is static HTML, CSS, and JavaScript. Serve the `guide/` folder with any static server:

```bash
cd guide
python3 -m http.server 8765 --bind 127.0.0.1
# open http://127.0.0.1:8765/
```

Progress is saved in your browser's local storage.

## Edit and rebuild

Lesson content lives in Python files under `source/`, one file per module or problem. `build.py` turns them into `guide/content/*.html`, the JavaScript data files, the SVG diagrams, and `guide/tools/check-data.mjs` (the problem ladder and pattern playbook that the static checks read).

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
  build.py                 builds the guide from source/
  source/                  course map, modules, problems, patterns, labs
  guide/                   the static course app and its tests
```
