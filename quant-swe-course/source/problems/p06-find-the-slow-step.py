PROBLEM = {
    "id": "p06-find-the-slow-step",
    "learner_need": "Find which part of a slow job to fix before spending a week on the wrong part.",
    "starting_intuition": "The heavy math is the slow part, so rewriting it in a faster library will speed up the job.",
    "prerequisite": "You can time a block of Python code and work out what share of a total a part takes.",
    "hidden_concepts": ["timing each stage", "share of total time", "ceiling on the total gain"],
    "expert_terms": ["profiler", "Amdahl's law"],
    "artifact": "A timing report for a slow job: stage shares, a predicted gain for each fix, and the measured result of the chosen fix.",
    "extends_from": "p05-fast-version-same-answer",
    "changed_assumption": "The code now gives the right answer; the question is where its time goes and which change shortens it most.",
    "modules": ["10-debugging-and-profiling"],
    "lede": "A nightly risk report takes 90 minutes, and the team wants to rewrite its math. Measure first, and find the change that saves an hour instead of eight minutes.",
    "learner_need_prose": (
        "You will be asked to make slow jobs fast: nightly reports, research pipelines, test suites. Engineers usually guess the slow part from what looks "
        "complicated, and a week of careful optimization then saves a few minutes. Measuring where the time goes takes an hour and usually points at something "
        "nobody suspected, such as waiting on a network call thousands of times."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that the pricing math is the slow part, because it is the most complex code in the job, and that rewriting it with NumPy or "
        "running it on eight processes will cut the 90 minutes a lot."
    ),
    "prerequisite_prose": (
        "All you need is to wrap a block of code with <code>time.perf_counter()</code> calls and to compute what share of 90 minutes a stage takes."
    ),
    "scenario": """
A nightly risk report loads 3,000 positions, fetches each position's latest market data from an internal service, computes risk numbers, and writes a report.
It now takes 90 minutes and must finish before traders arrive. The proposal on the table is a week of work to rewrite the risk math in NumPy, which a quick
test showed is about 10 times faster than the current Python loops.

The job looks like this in outline:

<pre><code>positions = load_positions()                 # from the database
for p in positions:
    p.data = fetch_market_data(p.symbol)     # one HTTP call per position
risk = compute_risk(positions)               # the pricing math
write_report(risk)</code></pre>
""",
    "prediction": {
        "prompt": "Before reading on, say how you would decide whether the NumPy rewrite is worth a week, and predict which line you think takes most of the 90 minutes.",
        "feedback": """
Time each stage on a real night's input before choosing. If the math takes most of the 90 minutes, the rewrite helps; if it takes a small share, a perfect
rewrite still saves little, because the other stages keep their time.

Many people guess the math. The loop of 3,000 separate HTTP calls is a strong suspect too: if each call waits about 1.4 seconds for the service, that alone
is 3,000 × 1.4 = 4,200 seconds, 70 minutes. If your answer was "measure each stage first", you have the main idea.
""",
    },
    "worked_title": "Time each stage and compare the options",
    "worked": """
Wrap each stage with <code>time.perf_counter()</code> and run one night's input. The result: load 3 minutes, fetch 72 minutes, compute 9 minutes, write 6
minutes, 90 in total. The fetch stage is 72 / 90 = 80% of the job and the math is 9 / 90 = 10%.

Option A, the NumPy rewrite, makes compute 10 times faster: 3 + 72 + 0.9 + 6 = 81.9 minutes, a saving of 8.1 minutes for a week of work.

Option B asks the market data service for all 3,000 symbols in one batched request, which a test shows takes about 40 seconds. Then the job is
3 + 0.7 + 9 + 6 = 18.7 minutes, a saving of about 71 minutes, and the change is a day's work. After B, the math is 9 of 18.7 minutes, about half the job,
so option A becomes worth discussing next, and not before.
""",
    "expert_name": """
A tool that measures where a program spends its time is a profiler. Python's <code>cProfile</code> records every function call and reports total time per
function, so here it would show <code>fetch_market_data</code> with 3,000 calls and about 72 minutes of cumulative time at the top of the list. For a running
service, a sampling profiler such as <code>py-spy</code> reads the call stack from outside many times a second, which barely slows the program.

The rule that a speedup of one part is limited by that part's share of the total is called Amdahl's law. If a part takes share p of the time and you make it s
times faster, the whole job speeds up by 1 / ((1 - p) + p / s). For the math, p = 0.1 and s = 10 give 1 / (0.9 + 0.01) = 1.10, a 10% gain. For the fetch,
p = 0.8 and s = 100 give 1 / (0.2 + 0.008) = 4.8 times.
""",
    "teach_back": (
        "Before making a slow job faster, I time each stage on real input. In this report, fetching market data one position at a time took 72 of the 90 "
        "minutes, while the math everyone wanted to rewrite took 9. Speeding up a part can only save the time that part takes, so a perfect math rewrite saves "
        "at most 9 minutes, while batching the fetch saves about 71. I pick the change with the biggest predicted saving, make only that one, and measure again. "
        "The approach can mislead when the slow stage only shows up under production load, such as a database that is fast at night and slow at the open."
    ),
    "diagram": {
        "alt": "A bar for the 90-minute report: load 3 minutes, fetch 72 minutes, compute 9 minutes, write 6 minutes.",
        "figcaption": "Fetching market data one call at a time is 80% of the job. The math the team wanted to rewrite is 10%.",
        "spec": {
            "archetype": "stack",
            "title": "Where the 90-minute risk report spends its time",
            "segments": [
                {"label": "Load 3", "frac": 0.033},
                {"label": "Fetch 72 min", "frac": 0.8},
                {"label": "Math 9", "frac": 0.1},
                {"label": "Write 6", "frac": 0.067},
            ],
            "totalLabel": "3,000 HTTP calls of about 1.4 s each dominate the job",
            "caption": "A batched fetch saves about 71 minutes; a perfect math rewrite saves at most 9.",
        },
    },
    "example": (
        "Suppose the test suite for a research library takes 25 minutes and the team plans to buy faster CI machines. A profile of one run shows 19 of the 25 "
        "minutes spent creating and dropping a database for every test. Sharing one database per test module and rolling back each test's transaction cuts the "
        "suite to 7 minutes on the same machines, a saving no hardware upgrade would have matched."
    ),
    "metaphor": (
        "Optimizing without measuring is like trying to shorten a road trip by driving faster on the motorway when most of the time is spent queuing at one "
        "toll booth. Timing each part of the trip shows the toll booth, and a pass that skips the queue saves more than any speed you could legally drive."
    ),
    "test": (
        "Change one condition: the market data service is replaced by a local file that loads in 2 seconds. Predict the new stage shares, and which option, the "
        "NumPy rewrite or batching, is now worth doing."
    ),
    "campus": (
        "A portfolio manager asks why the morning risk report was late three times this month. You run the job with stage timers on a copy of last night's data "
        "and send the shares to the team: 80% in one-at-a-time market data calls. The team drops the NumPy rewrite from the sprint, batches the calls in a day, "
        "and the report now finishes in under 20 minutes."
    ),
    "boundary": (
        "Timing a copy of last night's run finds problems that depend on code and data. It can miss problems that depend on load, such as the market data "
        "service being slow only when every team's jobs start at 05:00, which needs measurements from the real run."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. Four timers around four stages turned a week-long rewrite into a one-day change that saves eight times as much."),
    ],
    "trap": """
The tempting move is to parallelize the whole job, for example by splitting positions across eight processes. It does help the fetch stage, but it does so by
hammering the market data service with eight times the requests, it adds process start-up and coordination code, and it leaves 3,000 separate requests where
one batched request would do. Measure first, then remove the waste in the slowest stage before adding parallelism around it.
""",
    "discrimination": {
        "prompt": "A job takes 60 minutes: 30 in reading files, 20 in computing, 10 in writing. Option X makes computing 10 times faster. Option Y makes reading 2 times faster. Which saves more, and by how much?",
        "feedback": """
X: 30 + 2 + 10 = 42 minutes, a saving of 18. Y: 15 + 20 + 10 = 45 minutes, a saving of 15. So X saves more here, even though Y attacks the biggest stage,
because a 10 times speedup on a third of the job beats a 2 times speedup on half of it. The share and the speedup both matter, which is why you compute both
before choosing.
""",
    },
    "transfer": {
        "prompt": "A web page takes 6 seconds to load and the front-end team wants to shrink its JavaScript bundle. Describe how you would decide whether that is the right change.",
        "feedback": """
Split the 6 seconds with the browser's network and performance panels: server response time, download time per file, and script execution and rendering.
If the server takes 4.5 seconds to respond, shrinking the bundle can save at most part of the remaining 1.5. The same rule holds: measure each stage's share,
then fix the biggest one you can change.
""",
    },
    "practice": {
        "worked": """
A backtest takes 40 minutes: 28 loading prices, 8 simulating, 4 writing results. Loading from Parquet instead of CSV makes loading 7 times faster:
28 / 7 + 8 + 4 = 16 minutes. Making simulation 4 times faster instead: 28 + 2 + 4 = 34 minutes. The loading change saves 24 minutes against 6.
""",
        "faded": {
            "prompt": "A job's stages are 10, 50, and 40 minutes. Someone makes the 50-minute stage infinitely fast. Compute the new total and the speedup with Amdahl's formula. The share p is 50 / 100 = 0.5.",
            "solution": "With s infinite, the speedup is 1 / (1 - p) = 1 / 0.5 = 2, so the job takes 100 / 2 = 50 minutes: the 10 and 40 minute stages are left. Even a perfect fix of half the job only halves it.",
        },
        "independent": {
            "prompt": "Write the five lines you would add to the scenario's job to measure its stages, and say what you would do if the four stages did not add up to the 90 minutes you measured end to end.",
            "model": "Record <code>t0 = time.perf_counter()</code> before each stage and print the difference after it, with the stage name. If the stages add up to much less than 90 minutes, time is going somewhere not covered, such as module imports, a slow connection setup before load_positions, or garbage collection, so add a timer around the whole script and narrow it down.",
        },
        "transfer": {
            "prompt": "A colleague says their Spark job is slow and asks whether to add more machines. What would you ask them to measure first?",
            "model": "Ask for the job's stage breakdown from the Spark UI: which stage takes the most time, whether one task in it runs far longer than the others, which points at skew, and how much time goes to shuffles between stages. More machines help only if the slow stage is spread evenly across tasks; a skewed stage stays slow however many machines you add.",
        },
    },
    "labs": ["amdahl"],
    "quizzes": [
        {
            "q": "The math is 10% of a 90-minute job. A perfect rewrite makes it take no time at all. How long does the job take then?",
            "options": [
                "81 minutes, since the other 90% of the time stays as it was.",
                "9 minutes, since the rewrite removes the job's heavy work.",
                "45 minutes, since a perfect rewrite halves any job's total.",
            ],
            "correct": 0,
            "explain": "Removing 10% of 90 minutes saves 9 minutes and leaves 81. The heavy-looking code is only a small share here, and no rule says a perfect rewrite halves a job.",
        },
        {
            "q": "Why does the batched fetch save so much more than the NumPy rewrite?",
            "options": [
                "The fetch stage is 80% of the job, so cutting it removes most of the time.",
                "Network code always runs faster than numeric code once it is rewritten.",
                "The batched request runs on more machines, so it gets parallel speedup.",
            ],
            "correct": 0,
            "explain": "Savings are bounded by a stage's share of the total, and the fetch is 72 of 90 minutes. Network code is not faster in general, and one batched request runs on the same machines; it removes 2,999 round trips.",
        },
        {
            "q": "Your stage timers add up to 60 minutes, but the job takes 90 end to end. What should you conclude?",
            "options": [
                "About 30 minutes are spent outside the timed stages, so add timers to find where.",
                "The timers are inaccurate, so switch to a profiler and ignore the stage numbers.",
                "The job ran on a slow night, so rerun it until the two totals happen to agree.",
            ],
            "correct": 0,
            "explain": "Missing time is evidence of work you have not measured, such as imports, connection setup, or a step between stages. perf_counter is accurate at this scale, and rerunning until numbers agree hides the gap instead of explaining it.",
        },
        {
            "q": "Why is splitting the job across eight processes a weaker first move than batching the fetch?",
            "options": [
                "It keeps 3,000 separate requests and multiplies the load on the data service.",
                "It cannot work, because Python processes are not allowed to make HTTP calls.",
                "It makes the math slower, because processes share one interpreter lock in Python.",
            ],
            "correct": 0,
            "explain": "Parallel processes overlap the waiting but keep the waste of one request per position and push eight times the traffic at the service. Processes can make HTTP calls, and each process has its own interpreter, so they do not share a lock.",
        },
        {
            "q": "After the batched fetch, the job takes 18.7 minutes with 9 in the math. Is the NumPy rewrite worth considering now?",
            "options": [
                "Yes, since the math is now about half the job, so a 10 times speedup saves about 8 minutes of 18.7.",
                "No, since the math still takes the same 9 minutes, so its share of the job is the same as before.",
                "No, since a job already sped up once cannot get any further benefit from another rewrite.",
            ],
            "correct": 0,
            "explain": "The math's share grew from 10% to about 48% once the fetch shrank, so the same 8.1-minute saving is now a large part of the job. Shares change after each fix, which is why you measure again.",
        },
    ],
    "build": {
        "goal": "A timing report for a slow job: stage shares, a predicted gain for each fix, and the measured result of the chosen one.",
        "steps": [
            "Write a toy job with four stages, one of which makes 300 calls to a function that sleeps 0.05 seconds to stand in for a network call.",
            "Time each stage and the whole job, and print each stage's share of the total.",
            "Use Amdahl's formula to predict the total after two candidate fixes, such as batching the calls into one, and speeding up the math 10 times.",
            "Make the fix with the bigger predicted saving, time the job again, and compare the measured total with the prediction.",
        ],
        "check": "the stage times add up to within 5% of the total, and the measured result is within 20% of the prediction or the gap is explained.",
        "stretch": "run the job under cProfile, sort by cumulative time, and check that the top function matches the stage your timers found.",
        "mine": (
            "Time the stages of one real slow job, test suite, or report from your own work. Write a half-page note with the shares, the Amdahl ceiling for the "
            "biggest stage, and the change you would make first."
        ),
        "rubric": [
            ("Stages cover the job", "The timed stages add up to the measured total within 5%."),
            ("Predictions come first", "Each option has a predicted total before any change is made."),
            ("One change at a time", "The second timing differs from the first by a single change."),
            ("Your note uses real numbers", "It gives the shares and the ceiling for your own job."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a note that says the job \"feels faster\" after a rewrite, with no timings before or after.",
        "repair": "if your prediction is far off, check that the stage you sped up was timed on the same input both times and that no other stage changed.",
    },
}
