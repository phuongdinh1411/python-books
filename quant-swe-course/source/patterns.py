"""Thinking-pattern playbook: the reasoning moves quant engineers reuse.

Source of truth for guide/content/patterns.html and the pattern checks in guide/tools/check-data.mjs.
Every module listed under a pattern must tag that pattern with data-move.
"""

PATTERNS = [
    {
        "id": "ask-what-was-knowable",
        "name": "Ask what was knowable at decision time",
        "formal_term": "point-in-time correctness",
        "cue": "a backtest, report, or feature joins data that arrived at different times, or a result looks better than anyone could have achieved live.",
        "steps": [
            "Write down the exact decision time for one row, including the time zone.",
            "For every input to that row, find the time it became available to the system, not the time it describes.",
            "Drop or replace any input whose availability time falls after the decision time.",
            "Rerun the result and compare it with the leaky version; a large gap means the leak was doing the work.",
        ],
        "expert_trace": (
            "A researcher showed me a signal with a 3.1 Sharpe ratio built from quarterly earnings. I first thought about "
            "<em>Decide what makes a record unique</em>, because duplicate rows can inflate results, but the row counts matched the vendor's. "
            "So I asked what was knowable instead. The earnings rows were stamped with the quarter-end date, March 31, while the companies "
            "published them around May 5. Re-keying each row to its publication time dropped the Sharpe ratio to 0.4."
        ),
        "misleads_when": "you are building a report about the past for accounting, where the latest corrected value is the one you want.",
        "contrast_with": "decide-what-is-unique",
        "how_to_tell_apart": "If the question is when a fact could be seen, ask what was knowable. If the question is whether two rows are the same fact, decide what is unique.",
        "modules": ["01-quant-firm-pipeline", "16-time-and-correctness"],
        "problems": ["p12-backtest-too-good"],
    },
    {
        "id": "decide-what-is-unique",
        "name": "Decide what makes a record unique",
        "formal_term": "entity identity and natural versus surrogate keys",
        "cue": "data can arrive twice, change name, or be corrected, and you must count or join it exactly once.",
        "steps": [
            "Name the real-world thing a row describes: a fill, an instrument, a revision of a fact.",
            "List the fields that identify that thing and only that thing, such as venue plus execution id.",
            "Check whether any of those fields can change or be reused over time, such as a ticker.",
            "Enforce the chosen key in the database with a unique constraint, so a retry cannot create a second copy.",
        ],
        "expert_trace": (
            "Positions were double after a nightly retry. I thought about <em>Walk every crash window</em> first, since a crash caused the retry, "
            "but the crash itself was harmless; the damage came from the insert. The fills table used an auto-increment id as its only key, "
            "so the same fill from the vendor got two ids. Making (venue, exec_id) unique turned the retry into a no-op."
        ),
        "misleads_when": "two rows share the same key on purpose, for example two genuine trades with the same timestamp, price, and size.",
        "contrast_with": "ask-what-was-knowable",
        "how_to_tell_apart": "Uniqueness decides whether rows are the same fact. Time decides which version of a fact a reader may see.",
        "modules": ["02-returns-pnl-positions", "14-databases", "16-time-and-correctness", "17-reliable-pipelines", "28-api-design"],
        "problems": ["p10-double-counted-rows"],
    },
    {
        "id": "write-the-slow-version",
        "name": "Write the slow version first and compare",
        "formal_term": "differential testing against a test oracle",
        "cue": "you have written, or are about to write, a clever or fast version of something that a short brute-force loop could also compute.",
        "steps": [
            "Write the most obvious implementation you can, even if it is quadratic.",
            "Generate many small random inputs, including duplicates, ties, empty lists, and negative numbers.",
            "Run both versions on every input and stop at the first disagreement.",
            "Shrink the failing input by hand until the bug is visible, then add it as a fixed test.",
        ],
        "expert_trace": (
            "My sliding-window maximum passed the three examples in the prompt. I considered <em>Name the invariant before the code</em>, "
            "but I had already stated it and the code looked right to me. So I wrote a five-line version that calls max on every slice and "
            "compared the two on 2,000 random lists. It failed on [3, 3, 1] with k = 2 because I evicted by value instead of by index."
        ),
        "misleads_when": "the slow version shares the fast version's misunderstanding of the spec, so both agree and both are wrong.",
        "contrast_with": "name-the-invariant",
        "how_to_tell_apart": "An invariant tells you what must stay true while the code runs. A slow version tells you what the final answer must be.",
        "modules": ["03-numbers-you-can-trust", "05-algorithms-under-time", "07-vectorized-research-code", "08-testing-money-code", "21-matching-engine", "32-shipping-software"],
        "problems": ["p01-float-position-report", "p04-first-day-return", "p05-fast-version-same-answer"],
    },
    {
        "id": "name-the-invariant",
        "name": "Name the invariant before the code",
        "formal_term": "invariant reasoning",
        "cue": "a data structure keeps several pieces of state that must agree, such as a dict of orders and a queue per price level.",
        "steps": [
            "Write one sentence that must be true after every operation, for example: every live order sits in exactly one price level.",
            "List each operation, such as add, cancel, fill, and expire.",
            "For each operation, check that it keeps the sentence true on every path, including errors.",
            "Turn the sentence into a check function and call it after every step in your tests.",
        ],
        "expert_trace": (
            "Cancels were leaving empty price levels in our book. I could have reached for <em>Write the slow version first and compare</em>, "
            "but an oracle would only tell me the depth was wrong, not where. So I wrote the invariant: no price level is ever empty. "
            "Checking it after each operation pointed straight at cancel, which removed the order but never the level."
        ),
        "misleads_when": "the invariant you wrote is weaker than the spec, so the code keeps it while still returning wrong answers.",
        "contrast_with": "write-the-slow-version",
        "how_to_tell_apart": "Reach for the invariant when state is spread across structures. Reach for the slow version when you need to know the right output.",
        "modules": ["04-python-cost-model", "05-algorithms-under-time", "09-clean-code-and-review", "20-orders-and-the-book", "21-matching-engine", "28-api-design"],
        "problems": ["p15-better-fill-price", "p21-rename-broke-jobs"],
    },
    {
        "id": "walk-the-crash-windows",
        "name": "Walk every crash window",
        "formal_term": "failure-mode analysis",
        "cue": "a job writes to more than one place, or acknowledges input, and a process can die between two of those steps.",
        "steps": [
            "List every durable step in order: read, write output, commit offset, publish, notify.",
            "Between each pair, imagine the process dying, then restarting and running from the top.",
            "For each gap, write what the world looks like: lost data, duplicate data, or a half-published result.",
            "Pick a fix for each bad gap: reorder the steps, make a write idempotent, or put two writes in one transaction.",
        ],
        "expert_trace": (
            "Our consumer read fills from Kafka, updated Postgres, then committed the offset. I first asked <em>Make time and randomness inputs</em>, "
            "because the bug looked random, but the order of steps was the issue. Dying after the Postgres commit and before the offset commit "
            "replays the batch, so every fill in it lands twice. A unique key on the fill id made that gap safe."
        ),
        "misleads_when": "the steps are not durable at all, for example an in-memory cache that a restart wipes clean anyway.",
        "contrast_with": "make-it-deterministic",
        "how_to_tell_apart": "Crash windows ask what happens between steps when a process dies. Determinism asks whether the same inputs always give the same outputs.",
        "modules": ["17-reliable-pipelines", "18-messaging-and-streams", "19-distributed-systems", "22-sequenced-log-replay", "25-research-compute", "27-leading-as-senior", "31-caching-and-services"],
        "problems": ["p10-double-counted-rows", "p14-replicas-disagree", "p16-backup-takeover", "p20-stale-prices-shipped"],
    },
    {
        "id": "make-it-deterministic",
        "name": "Make time and randomness inputs",
        "formal_term": "deterministic replay",
        "cue": "code reads the wall clock, a random generator, or thread timing, and you need to test it, replay it, or run a backup copy.",
        "steps": [
            "Find every place the code reads the clock, draws a random number, or depends on thread order.",
            "Pass the clock and the random generator in as arguments instead of reading them inside.",
            "Record those inputs with the events, so a replay feeds the same values.",
            "Run the same input twice and assert the outputs match bit for bit.",
        ],
        "expert_trace": (
            "A backup matching engine disagreed with the primary after a failover. I considered <em>Walk every crash window</em>, but both copies had "
            "processed the same 4.2 million events with no crash in between. The difference was order expiry: each engine called time.time() "
            "itself. Stamping the time into each event at the sequencer made the two engines agree."
        ),
        "misleads_when": "the system's job is to react to the real clock, such as a heartbeat timeout, where faking time hides real delays.",
        "contrast_with": "walk-the-crash-windows",
        "how_to_tell_apart": "Determinism fixes differences between two runs that saw the same events. Crash windows fix damage from a run that stopped partway.",
        "modules": ["08-testing-money-code", "19-distributed-systems", "22-sequenced-log-replay", "24-low-level-design", "32-shipping-software"],
        "problems": ["p16-backup-takeover"],
    },
    {
        "id": "put-numbers-on-it",
        "name": "Put numbers on load before drawing boxes",
        "formal_term": "back-of-the-envelope estimation",
        "cue": "a design question names users, data, or jobs but you do not yet know if one machine, one database, or one link can carry it.",
        "steps": [
            "Write the peak rate, not the average: messages per second, jobs per hour, bytes per day.",
            "Multiply by size to get bandwidth and by retention to get storage.",
            "Compare each number against one known capacity, such as about 125 MB/s for a 1 Gbit/s link.",
            "Let the first number that does not fit decide where the design needs sharding, caching, or batching.",
        ],
        "expert_trace": (
            "Asked to design simulation for 2,000 researchers, I was tempted by <em>Measure where the time goes first</em>, but there was nothing to "
            "measure yet. So I estimated: 2,000 researchers times 50 simulations a day is 100,000 runs. If each run reads 20 GB, that is 2 PB "
            "a day, or about 23 GB/s. That number alone told me caching shared inputs mattered more than the scheduler."
        ),
        "misleads_when": "the load is driven by a rare burst, such as the market open, that an average-based estimate smooths away.",
        "contrast_with": "measure-before-tuning",
        "how_to_tell_apart": "Estimate when the system does not exist yet. Measure when it exists and is slow.",
        "modules": ["13-networking", "15-columnar-storage", "25-research-compute", "26-system-design-round", "30-batch-at-scale", "31-caching-and-services"],
        "problems": ["p11-one-day-query-slow", "p19-simulation-platform", "p23-one-task-runs-for-an-hour"],
    },
    {
        "id": "measure-before-tuning",
        "name": "Measure where the time goes first",
        "formal_term": "profiling and Amdahl's law",
        "cue": "existing code is too slow or uses too much memory, and you are tempted to rewrite the part you suspect.",
        "steps": [
            "Time the whole job end to end on a realistic input.",
            "Profile it and find the share of time each stage takes.",
            "Compute the best possible gain from speeding up only the biggest stage.",
            "Change that one stage, measure again, and stop when the gain no longer pays for the complexity.",
        ],
        "expert_trace": (
            "A nightly feature job took 40 minutes and a teammate wanted to rewrite the math in Numba. I thought about <em>Put numbers on load "
            "before drawing boxes</em>, but the job already existed, so measuring beat estimating. The profile showed 31 minutes in reading CSV "
            "and only 4 in the math. Switching the input to Parquet saved more than a perfect Numba rewrite could have."
        ),
        "misleads_when": "the profiler's sampling hides time spent in native code or waiting on I/O, so the biggest stage looks small.",
        "contrast_with": "put-numbers-on-it",
        "how_to_tell_apart": "Measuring needs running code and a real input. Estimating works on a whiteboard before any code exists.",
        "modules": ["04-python-cost-model", "06-python-internals", "10-debugging-and-profiling", "12-python-concurrency", "14-databases", "15-columnar-storage", "23-low-latency-basics", "29-observability", "30-batch-at-scale"],
        "problems": ["p02-list-front-slow", "p06-find-the-slow-step", "p07-memory-keeps-growing", "p08-threads-slower", "p09-query-slower-monthly", "p22-which-call-is-slow"],
    },
    {
        "id": "judge-latency-by-tail",
        "name": "Judge latency by its tail",
        "formal_term": "percentile latency analysis",
        "cue": "a latency, delay, or loss number is reported as an average, and the people affected complain about the worst moments.",
        "steps": [
            "Collect every sample, or a histogram of them, instead of a running mean.",
            "Report p50, p99, and p99.9 side by side.",
            "Find when the slow samples happen: market open, garbage collection, a full queue.",
            "Fix the cause of the slow samples and judge success by the high percentile, not the average.",
        ],
        "expert_trace": (
            "Our gateway's mean latency was 18 microseconds and traders still saw lag. I nearly used <em>Bound every queue and buffer</em>, "
            "because a full queue can cause lag, but the queues never came close to their limits. So I looked at the tail instead. One request in 200 "
            "took 4 milliseconds during garbage collection. The mean hid it; p99.5 showed it at once."
        ),
        "misleads_when": "you have too few samples for the percentile you quote, such as a p99.9 computed from 300 requests.",
        "contrast_with": "bound-every-queue",
        "how_to_tell_apart": "Read the tail when the work gets done but some of it is slow. Bound the queues when work piles up faster than it is done.",
        "modules": ["13-networking", "23-low-latency-basics", "26-system-design-round", "29-observability"],
        "problems": ["p17-average-fine-users-angry"],
    },
    {
        "id": "bound-every-queue",
        "name": "Bound every queue and buffer",
        "formal_term": "backpressure and admission control",
        "cue": "one part of a system can produce work faster than the next part can consume it, such as a feed handler writing to a slow consumer.",
        "steps": [
            "List every place work waits: queues, buffers, task lists, connection pools, retry lists.",
            "Give each one a maximum size in items and, where items vary, in bytes.",
            "Decide what happens at the limit: block the producer, drop the oldest, drop the newest, or reject.",
            "Measure queue depth over time and alert when it stays near the limit.",
        ],
        "expert_trace": (
            "A market data recorder ran out of memory every Monday at the open. I first reached for <em>Judge latency by its tail</em>, since the "
            "slow writes looked like a tail problem, but the writes were not the cause of the crash. The in-memory queue between the feed handler and "
            "the disk writer had no limit, and it grew to 30 GB during the first minute of heavy trading. Capping it at 200,000 messages and blocking "
            "the reader thread kept memory flat, and the recorder now falls behind for a few seconds instead of dying."
        ),
        "misleads_when": "the producer cannot slow down, such as a UDP feed from an exchange, so a bound can only choose which data to lose.",
        "contrast_with": "judge-latency-by-tail",
        "how_to_tell_apart": "A bound decides what happens when work piles up. Reading the tail measures how long the work that does get done takes.",
        "modules": ["11-operating-systems", "12-python-concurrency", "18-messaging-and-streams", "24-low-level-design"],
        "problems": ["p13-missing-messages", "p18-shared-rate-limiter"],
    },
]

DRILLS = [
    {
        "track": "foundations",
        "problem": "Your pandas code computes a 20-day moving average per stock. It runs and the numbers look smooth, but you replaced a loop with a vectorized version an hour ago. What do you do first?",
        "candidates": ["write-the-slow-version", "measure-before-tuning", "judge-latency-by-tail"],
        "best": "write-the-slow-version",
        "tempting": "measure-before-tuning",
        "best_feedback": "Vectorizing changes how the answer is computed, so the first risk is a wrong answer. A plain loop over each stock's rows is easy to trust, and comparing it with the vectorized result on random data catches a missing groupby or an off-by-one window.",
        "tempting_feedback": "Profiling tells you which part is slow. Nobody said the code was slow, and a fast wrong answer is worse than a slow right one.",
    },
    {
        "track": "foundations",
        "problem": "A report of daily P&L per trader double-counts some days after the vendor resends a file. Which move do you reach for first?",
        "candidates": ["decide-what-is-unique", "ask-what-was-knowable", "make-it-deterministic"],
        "best": "decide-what-is-unique",
        "tempting": "ask-what-was-knowable",
        "best_feedback": "A resent file delivers the same fills a second time. Deciding that a fill is identified by venue and execution id, and enforcing that key, makes the second copy a no-op.",
        "tempting_feedback": "Availability time matters for backtests, but both copies of the file describe the same fills at the same times. The problem is counting, not timing.",
    },
    {
        "track": "toolkit",
        "problem": "A factor built from analyst estimates shows a 2.5 Sharpe ratio in backtest and loses money in its first month live. What do you check first?",
        "candidates": ["ask-what-was-knowable", "decide-what-is-unique", "write-the-slow-version"],
        "best": "ask-what-was-knowable",
        "tempting": "decide-what-is-unique",
        "best_feedback": "A big drop from backtest to live is the classic sign of lookahead. Estimates are often revised, and if the backtest used the final revised value, it saw information that did not exist on the trade date.",
        "tempting_feedback": "Duplicate rows can inflate a backtest, but they would inflate the live month too if the same data fed both. A gap that appears only when the strategy goes live points at what the backtest could see, not at how many rows it counted.",
    },
    {
        "track": "toolkit",
        "problem": "You are asked whether one Postgres instance can store five years of minute bars for 8,000 US stocks and serve research queries. Nothing is built yet.",
        "candidates": ["put-numbers-on-it", "measure-before-tuning", "decide-what-is-unique"],
        "best": "put-numbers-on-it",
        "tempting": "measure-before-tuning",
        "best_feedback": "With no system yet, an estimate decides the answer: 8,000 stocks times 390 minutes times 252 days times 5 years is about 3.9 billion rows. At around 50 bytes a row that is roughly 200 GB before indexes, which shapes the storage choice.",
        "tempting_feedback": "Measuring needs a running system and a real workload. Here you would first have to build the thing you are trying to decide about.",
    },
    {
        "track": "advanced",
        "problem": "After a failover, the backup order router reports different open orders from the primary, even though both read the same sequenced log. What do you look for?",
        "candidates": ["make-it-deterministic", "walk-the-crash-windows", "name-the-invariant"],
        "best": "make-it-deterministic",
        "tempting": "walk-the-crash-windows",
        "best_feedback": "Two copies fed the same log should reach the same state. If they differ, something outside the log leaked in: a clock read, a random number, or iteration over an unordered set.",
        "tempting_feedback": "Crash windows explain damage from a run that stopped between two writes. Here neither copy crashed while processing the log, so the gap between steps is not the cause.",
    },
    {
        "track": "advanced",
        "problem": "A risk check adds 3 microseconds on average, and the desk says it sometimes freezes for several milliseconds at the open. How do you start?",
        "candidates": ["judge-latency-by-tail", "measure-before-tuning", "put-numbers-on-it"],
        "best": "judge-latency-by-tail",
        "tempting": "measure-before-tuning",
        "best_feedback": "The complaint is about rare slow moments, which the 3 microsecond average hides. A latency histogram split by time of day shows how slow p99.9 is and when it happens, which points at the cause.",
        "tempting_feedback": "A profile shows where the time goes on average, so it can miss a stall that hits one request in a thousand. Find the slow samples first, then profile those moments.",
    },
    {
        "track": "toolkit",
        "problem": "A Kafka consumer that writes trades to Postgres is OOM-killed every morning a few minutes after the market opens, and runs fine the rest of the day. What do you reach for first?",
        "candidates": ["bound-every-queue", "measure-before-tuning", "walk-the-crash-windows"],
        "best": "bound-every-queue",
        "tempting": "measure-before-tuning",
        "best_feedback": "Memory that grows only during the busiest minutes means work piles up between reading and writing. Find the buffer between the consumer and the database writes, give it a limit, and let the consumer pause polling when it is full.",
        "tempting_feedback": "A profiler will show where time goes, but the process dies from memory, not slowness. Profiling the steady part of the day will look healthy and hide the queue that only grows at the open.",
    },
]
