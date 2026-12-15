# PROFILE: Quant Software Engineer

Resolved intake settings for this course. The static check reads the YAML block below, so the course size, mode, and options live here and nowhere else.

## Intake (resolved)

| Setting | Value | Notes |
|---|---|---|
| Subject and scope | Software fundamentals for engineers at a quant firm, beginner to advanced | A short domain tour, then numbers, data structures, algorithms, Python internals, testing, debugging, operating systems, concurrency, networks, databases, storage, data correctness, pipelines, messaging, distributed systems, matching engines, replay, low latency, design, leadership, API design, observability, large-scale batch processing, caching and service boundaries, and shipping software. Finance appears only where a topic needs it. |
| Audience | The learner: a senior software engineer at an IT company | Strong general engineering; new to trading and quant research. Prior knowledge is not re-taught. |
| Goal | Pass the senior/lead software engineer loop at WorldQuant, aimed at the [Senior Software Engineer posting](https://job-boards.greenhouse.io/worldquant/jobs/4672066006) in Hanoi and Ho Chi Minh City | That posting is a data platform role: ETL systems, APIs, databases, observability, CI/CD, and AI coding agents. The loop is assumed to include coding, Python depth, system design for a data platform, and leadership and incident rounds. Confirm the real rounds with the recruiter. `JOB_MATCH.md` maps the posting to lessons. |
| Size | 32 modules in 4 tracks (10, 9, 8, 5) plus 23 problems (7, 7, 6, 3) | Refocused on software fundamentals after stage 1, which took the count to 27. Track 4 (data platform engineering) and problems 21 to 23 were added after a review against the posting, which found no lessons on API design, observability, CI/CD, caching, or Spark-scale processing. |
| Depth and tone | Rigorous, plain-spoken, practitioner | Low latency and matching engines are covered at interview depth, not production depth. |
| Course mode | `hybrid` | Problem ladder plus concept modules. The home page offers both. |
| Thinking patterns | Enabled, 10 patterns, 7 drills, own page | |
| Resource library | Off | |
| Tutor loop | Off | |
| Image provider | `svg` | Deterministic engine in `guide/tools/diagrams.mjs`. No image generator in this runtime. |
| Publish target | New folder `quant-swe-course/` inside the `python-books` repository | No separate GitHub repo. |
| Writing voice | Course-creator voice rules plus the humanizer skill | No em dashes, no staged contrasts, no filler. |
| Source material | `quant-prep/` in this repository, used as reference only | All prose is written fresh; lessons do not link to `quant-prep/`. |

## Anchor profile

| Field | Value |
|---|---|
| Anchor domain | Work on a quant firm's research platform or trading-technology team: tickets, fill reports, vendor files, simulations, design reviews, and incidents. Not campus life. |
| Anchor label | `Where this shows up` (the machine hook stays `data-campus` and `data-boundary`) |
| Metaphor domain | Everyday systems a working adult knows: newspapers, markets, restaurants, logistics, banking, traffic. |
| Tiny case | Three or four stocks, two or three days, or one small order book, with numbers you can check by hand in a minute. |
| Formal card heading | `Write the Rule Down` (the rule may be a formula, an invariant, or a condition such as `available_at <= decision_time`) |
| Verification mode | `runnable` by default (Python asserts). Modules 26 and 27 use `estimate` and `rubric` and say so in their build sections. |
| Lab interactions | `numeric` |
| Diagram archetypes | pipeline, matrix, topology, sequence, branching, curve, stack, barsToValue, scorecard |
| Canonical tokens | none |

## Machine-readable settings

```yaml
course_mode: hybrid
module_count: 32
track_split: [10, 9, 8, 5]
anchor_label: "Where this shows up"
anchor_domain: "quant firm engineering work"
formal_card_heading: "Write the Rule Down"
verification_mode: runnable
lab_interactions: [numeric]
canonical_tokens: []
image_provider: svg
problem_first:
  enabled: true
  problem_count: 23
  problem_track_split: [7, 7, 6, 3]
  diagnostic:
    real_goal: "Pass the WorldQuant Senior Software Engineer (data platform) loop in Vietnam and be effective in the first months of the job."
    current_level: working
    known_terms: [big O, hash table, transaction, queue, cache, Docker, REST]
    math_comfort: algebra
    domain_contexts: [research platform engineering, trading technology, data engineering, interviews]
    preferred_problem_domains: [fill reports, backtests, vendor data, APIs, batch jobs, latency, incidents, design rounds]
    time_budget: "Not fixed. The learner asked for the best content and will fit it into their schedule."
    depth: practitioner
    safety_boundaries: [education only, no market manipulation, no trading advice]
thinking_patterns:
  enabled: true
  pattern_count: 10
  drill_count: 7
  display: page
resource_library:
  enabled: false
tutor_loop:
  enabled: false
learner_design:
  mission: "Pass the senior/lead SWE loop at WorldQuant."
  starting_point: "Senior software engineer at an IT company; strong engineering, new to quant finance."
  time: "Flexible; quality over a fixed pace."
  anchors: "Quant firm engineering work; out of scope: deep C++ optimization, derivatives pricing, trading advice."
```
