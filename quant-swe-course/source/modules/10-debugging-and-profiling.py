MODULE = {
    "id": "10-debugging-and-profiling",
    "lede": "Find why a program is slow, wrong, or growing in memory by collecting evidence first, then changing one thing at a time.",
    "diagram": {
        "alt": "A bar for a 40-minute job split into reading CSV 31 minutes, computing 4 minutes, and writing 5 minutes.",
        "figcaption": "A profile turns a guess into a share of time. Here the math is 10% of the job, so even a perfect rewrite of it saves at most 4 minutes of 40.",
        "spec": {
            "archetype": "stack",
            "title": "Where a 40-minute nightly job spends its time",
            "segments": [
                {"label": "Read CSV 31 min", "frac": 0.775},
                {"label": "Compute 4", "frac": 0.10},
                {"label": "Write 5", "frac": 0.125},
            ],
            "totalLabel": "Total 40 minutes, from cProfile on one night's input",
            "caption": "Switching the input to Parquet attacks 31 minutes; rewriting the math attacks 4.",
        },
    },
    "example": (
        "Suppose a nightly feature job that used to take 15 minutes now takes 40, and a teammate wants to rewrite the math in Numba. You run it under "
        "<code>cProfile</code> on last night's input before anyone writes code. The profile shows 31 of the 40 minutes inside the CSV reader, because "
        "the vendor's file grew threefold last month. A rewrite of the math would have saved at most 4 minutes."
    ),
    "metaphor": (
        "Debugging without evidence is like a mechanic replacing parts until the noise stops. A good mechanic first listens, reads the engine "
        "computer, and narrows the fault to one system before touching a spanner. Each test drive checks one change, so when the noise stops, the "
        "mechanic knows which part caused it."
    ),
    "test": (
        "Change one condition: the vendor file goes back to its old size, but the job still takes 40 minutes. Predict which share in the profile you "
        "would expect to shrink, and what you would look at next if it did not."
    ),
    "grid": [
        ("Why do most performance fixes miss the slow part?",
         ["People optimize the part they suspect instead of the part that is slow.",
          "Without numbers, nobody can tell if a change helped."]),
        ("Reproduce, measure, form one hypothesis, change one thing, measure again.",
         ["A reproducible case turns a vague report into a test.",
          "One change per run tells you which change mattered."]),
        ("A reproducer, a profiler, a memory tracer, logs, and version control history.",
         ["<code>cProfile</code> and <code>py-spy</code> show where time goes.",
          "<code>git bisect</code> finds the commit that introduced a change."]),
        ("Total speedup is 1 / ((1 - p) + p / s) for share p sped up s times.",
         ["Speeding the 10% compute stage 10 times gives 1 / (0.9 + 0.01) = 1.10.",
          "So measure p before you spend a week shrinking it."]),
        ("A 40-minute job with 31 minutes in reading CSV.",
         ["Parquet reading ten times faster saves about 28 minutes.",
          "A ten times faster compute stage saves 3.6 minutes."]),
        ("Profilers miss time they cannot see and change what they measure.",
         ["Sampling can miss short calls and time spent in native code.",
          "Tracing profilers slow the program and can shift the hot spot."]),
    ],
    "teach_back": (
        "When something is slow or broken, I first make it happen on demand with a fixed input. Then I measure: a profiler for time, a memory "
        "tracer for growth, logs for what happened in what order. The measurement usually points at one stage, and I change only that stage and "
        "measure again. A 40-minute job with 31 minutes in reading CSV gets fixed by changing the input format, not by rewriting the math, which "
        "was only 4 minutes. For a bug that appeared recently, git bisect finds the guilty commit in about ten steps out of a thousand. The method "
        "struggles when the problem only shows up under real load, because then you have to measure in production."
    ),
    "core": [
        ("Reproduce before you fix", """
Start by making the problem happen on demand. Copy last night's input, pin the library versions, and write a script or test that shows the failure
in under a minute. A report like "the job is slow sometimes" becomes "the job takes 40 minutes on the 2024-11-04 input and 15 on the 2024-10-04
input". Now every idea can be checked against that pair.

Then write down your hypotheses before you test them, such as "the input grew", "a new library version is slower", "the disk is full". Pick the
cheapest one to check first. For a bug that appeared after some change, <code>git bisect</code> marks commits as good or bad and halves the range
each step, so 1,000 commits need about log2(1,000) ≈ 10 tests.
"""),
        ("Profiling time", """
<code>cProfile</code> records every function call and reports cumulative time per function. Run it with
<code>python -m cProfile -o out.prof job.py</code> and read it sorted by cumulative time; the top few lines usually show which stage dominates.
It adds overhead to every call, so for a running service use a sampling profiler such as <code>py-spy</code>, which reads stacks from outside the
process a hundred times a second and barely slows it.

Once you know the share, Amdahl's law gives the best possible gain. Speeding up a part that takes share p of the time by a factor s gives a total
speedup of 1 / ((1 - p) + p / s). For the job above, a perfect tenfold speedup of the 10% compute stage gives 1 / (0.9 + 0.01) = 1.10, a 10% gain.
A tenfold faster read of the 77.5% CSV stage gives 1 / (0.225 + 0.0775) = 3.3 times.
"""),
        ("Profiling memory", """
When a process grows until the operating system kills it, measure allocations before you guess. <code>tracemalloc</code> takes snapshots of
Python allocations, and comparing two snapshots taken a few minutes apart lists the source lines whose memory grew the most. A cache keyed by
something unique, such as a timestamp, is the classic finding: it never hits, and it never shrinks.

Keep two caveats in mind. <code>tracemalloc</code> sees only memory Python allocates itself, so NumPy or Arrow buffers need a tool such as
<code>memray</code>. And the process size the operating system reports, called RSS, can stay high after objects are freed, because the
allocator keeps freed memory for reuse. So a flat line in <code>tracemalloc</code> next to a rising RSS points at native memory or fragmentation,
not at a Python leak.
"""),
    ],
    "small_case": """
A job takes 40 minutes: read CSV 31, compute 4, write 5. Two proposals compete for a week of work.

Proposal A rewrites the compute stage in Numba and makes it 10 times faster. New time: 31 + 4 / 10 + 5 = 36.4 minutes, a saving of 3.6.

Proposal B switches the input to Parquet and makes reading 10 times faster. New time: 31 / 10 + 4 + 5 = 12.1 minutes, a saving of 27.9.

Check B with the formula: p = 31 / 40 = 0.775 and s = 10, so the speedup is 1 / (0.225 + 0.0775) = 1 / 0.3025 = 3.31, and 40 / 3.31 = 12.1 minutes.
After B, compute is 4 of 12.1 minutes, about a third, so A becomes worth discussing only once B ships.
""",
    "campus": (
        "A pricing service's memory climbs by about 1 GB an hour until Kubernetes kills it with exit code 137, roughly every six hours. You take two "
        "<code>tracemalloc</code> snapshots ten minutes apart in a staging copy fed with recorded traffic and compare them. The top line is a "
        "<code>functools.lru_cache</code> without a size limit on a function whose arguments include the request timestamp, so every call adds a new entry."
    ),
    "boundary": (
        "Profiling a staging copy finds problems that depend on the code and the data. It misses problems that depend on real traffic, contention with "
        "other services, or the production network, which is why sampling profilers that run safely in production exist."
    ),
    "trap": """
The tempting move is to optimize the code you understand best or suspect most. It is tempting because the suspicion often feels like knowledge:
the math looks heavy, so the math must be slow.

The small case shows what that costs. Proposal A takes a week and saves 3.6 minutes. Proposal B takes about a day and saves 27.9. Without a profile,
the team would have picked A, because it was the work they had already imagined.

The repair is a rule: no performance change without a profile of the current version on a realistic input, and no change merged without a second
profile showing the gain. Write both numbers in the pull request.
""",
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. One <code>cProfile</code> run on last night's input turned the Numba proposal into the Parquet change, "
         "and Amdahl's law put a ceiling on every option before anyone wrote code."),
    ],
    "recall": [
        "Why reproduce a problem on a fixed input before changing any code?",
        "How many <code>git bisect</code> steps does a range of 1,000 commits need, and why?",
        "Why can a process's RSS stay high after Python has freed its objects?",
    ],
    "show": (
        "Pick a script of yours that takes more than a minute. Profile it, write the share of time in each of its top three functions, predict the gain "
        "from speeding up the biggest one with Amdahl's law, make the change, and compare the prediction with the measured result."
    ),
    "practice": {
        "worked": """
A test started failing sometime in the last 512 commits. <code>git bisect start</code>, mark the current commit bad and the 512-commits-ago commit
good. Git checks out the middle commit; you run the test and mark it good or bad. Each answer halves the range: 512, 256, 128, 64, 32, 16, 8, 4, 2, 1.
After 9 tests you have the first bad commit. <code>git bisect run pytest tests/test_x.py</code> automates the whole search.
""",
        "faded": {
            "prompt": """
A service spends 60% of each request waiting on a database and 40% in Python. Someone proposes making the Python part 4 times faster. Compute the
total speedup, then say what you would profile next.
""",
            "solution": """
Speedup = 1 / (0.6 + 0.4 / 4) = 1 / (0.6 + 0.1) = 1 / 0.7 = 1.43. The database wait is now 0.6 / 0.7 = 86% of the request, so the next profile
should look at the queries: their plans, their count per request, and whether any can be batched.
""",
        },
        "independent": {
            "prompt": """
A worker's memory grows steadily. <code>tracemalloc</code> shows Python allocations flat at 300 MB, while RSS climbs from 1 GB to 6 GB over a day. List two
likely causes and the tool you would use for each.
""",
            "model": """
Flat Python allocations with rising RSS point outside Python: native buffers from NumPy, Arrow, or a C library that is leaking, which
<code>memray</code> with native tracking can show, or allocator fragmentation, where freed memory cannot be returned to the operating system, which shows
as high RSS with little live data. A good answer separates Python allocations from process memory and names a tool for the native side.
""",
        },
        "transfer": {
            "prompt": """
A web page that shows a trader's positions loads in 9 seconds. Describe how you would find the slow part without guessing, across the browser,
the network, and the server.
""",
            "model": """
Use the browser's network panel to split the 9 seconds into waiting for the server, downloading, and rendering. If the server dominates, add timing
logs or tracing for each stage of the request and profile the slowest stage. If rendering dominates, profile the page's JavaScript. The setting
changed from a batch job to a web page; the method of splitting time into shares and attacking the largest did not.
""",
        },
    },
    "labs": ["amdahl"],
    "quizzes": [
        {
            "q": "A job spends 10% of its time computing. A rewrite makes that part 10 times faster. What is the best total speedup?",
            "options": [
                "About 1.10 times, since 1 / (0.9 + 0.01) is about 1.10.",
                "About 10 times, since the rewrite is 10 times faster.",
                "About 1.90 times, since 0.9 plus ten times 0.1 is 1.9.",
            ],
            "correct": 0,
            "explain": "Amdahl's law leaves the other 90% untouched, so the total can improve by at most about 10%. The rewrite's own speedup applies only to its share. The third option adds instead of dividing.",
        },
        {
            "q": "Why use <code>py-spy</code> instead of <code>cProfile</code> on a live production service?",
            "options": [
                "It samples stacks from outside the process, so it barely slows the service it watches.",
                "It records every function call exactly, so it gives more accurate totals than cProfile.",
                "It runs only in tests, so it can never affect the behaviour of production traffic.",
            ],
            "correct": 0,
            "explain": "A sampling profiler reads stacks periodically and adds little overhead, which makes it safe on live traffic. cProfile is the one that records every call, and that overhead can change the program's behaviour. py-spy is used precisely on running processes.",
        },
        {
            "q": "A test started failing within the last 1,000 commits. Roughly how many builds does <code>git bisect</code> need to find the cause?",
            "options": [
                "About 10, since each test halves the range of commits that remain.",
                "About 500, since on average the bad commit is halfway through the range.",
                "About 1,000, since every commit must be built and tested once to be sure.",
            ],
            "correct": 0,
            "explain": "Bisect is binary search over history, so it needs about log2(1,000), or 10, steps. Testing commits one by one from the start takes about 500 on average. Bisect needs only that the failure appears at one commit and stays.",
        },
        {
            "q": "<code>tracemalloc</code> shows Python memory flat at 300 MB, while the process's RSS keeps rising. What does that suggest?",
            "options": [
                "Memory is growing outside Python's own allocations, such as native buffers or fragmentation.",
                "The Python objects are leaking, but tracemalloc hides them because they are too small to show.",
                "The garbage collector is disabled, so Python objects pile up without tracemalloc counting them.",
            ],
            "correct": 0,
            "explain": "tracemalloc counts every Python allocation, so a flat line means Python objects are not the growth. Native libraries and allocator behaviour sit outside its view. A disabled cycle collector would still show up as growing Python allocations.",
        },
        {
            "q": "A cache keyed by request timestamp makes memory grow without limit. Why does it never help either?",
            "options": [
                "Every request has a new timestamp, so no key repeats and the cache never gets a hit.",
                "Timestamps cannot be hashed, so every lookup scans the cache from start to finish.",
                "The cache evicts the newest entries first, so each key is removed before it is reused.",
            ],
            "correct": 0,
            "explain": "A cache only helps when keys repeat, and a timestamp is close to unique per request, so each call adds an entry and none are reused. Floats and datetimes hash fine. An unbounded cache evicts nothing at all, which is why it grows.",
        },
    ],
    "build": {
        "goal": "A profiling report for a slow script: the profile, an Amdahl prediction, one change, and a second profile proving the gain.",
        "steps": [
            "Write a script that reads a 2 million row CSV, computes a rolling mean per group, and writes the result, then time it end to end.",
            "Run it under <code>cProfile</code>, sort by cumulative time, and write the share of time in reading, computing, and writing.",
            "Use Amdahl's law to predict the gain from a tenfold speedup of each stage, and pick the stage with the biggest predicted gain.",
            "Make that one change, profile again, and compare the measured total with your prediction.",
        ],
        "check": "your report shows both profiles, the predicted and measured times, and an explanation of any gap larger than 20%.",
        "stretch": "add a deliberate memory leak, a dict that keeps every row, and find it with two tracemalloc snapshots.",
        "mine": (
            "Profile one real job or test suite from your own work. Write a half-page report in the same shape: shares, the Amdahl ceiling for the top "
            "stage, and what you would change first."
        ),
        "rubric": [
            ("Evidence comes first", "A profile of the original version appears before any change."),
            ("The prediction is explicit", "Amdahl's law gives a predicted total before the change."),
            ("One change at a time", "The second profile differs from the first by a single change."),
            ("Gaps are explained", "A difference between prediction and result has a stated reason."),
        ],
        "threshold": "all four rows pass, and the measured gain is within 20% of the prediction or explained.",
        "weak": "a report that says \"I rewrote it in NumPy and it feels faster\", with no profile and no numbers.",
        "repair": "if your prediction is far off, check that the stage shares in the first profile add up to the total, and rerun with the same input file.",
    },
    "glossary": [
        ("Profiler", "A tool that measures where a program spends its time or memory."),
        ("Sampling profiler", "A profiler that records the call stack many times a second instead of tracing every call."),
        ("Amdahl's law", "The rule that speeding up part of a job is limited by the share of time that part takes."),
        ("git bisect", "A git command that binary-searches commit history for the change that introduced a bug."),
        ("tracemalloc", "Python's built-in tool for tracing memory allocations by source line."),
        ("RSS", "Resident set size: the memory the operating system counts as in use by a process."),
    ],
}
