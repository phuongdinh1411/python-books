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

MODULE["deeper"] = [
    ("Reading a cProfile report", r"""
A profile has one row per function, and four columns carry most of the meaning. <code>ncalls</code> is how many times it ran.
<code>tottime</code> is time spent inside the function itself, not counting the functions it called. <code>cumtime</code> includes
everything it called. <code>percall</code> divides one of those by the call count.

```python
import pstats
stats = pstats.Stats("out.prof")
stats.sort_stats("cumulative").print_stats(12)   # where the time goes, top down
stats.sort_stats("tottime").print_stats(12)      # which function does the work
```

Read the cumulative view first to find the stage, then the self-time view to find the line of work. A function with a huge
<code>ncalls</code> and a tiny <code>percall</code>, such as a property called 40 million times, is a sign the cost comes from the loop
around it. The fix is usually to move the loop into NumPy or to hoist the call out of the loop.

cProfile adds a fixed cost to every Python call, so code with many tiny calls looks slower under the profiler than it is. Confirm a
finding with a plain timer around the stage before and after your change.
"""),
    ("When the process hangs", r"""
A job that stops making progress without crashing is often stuck on a lock, a network read with no timeout, or a child process that
never exits. You need the stack of every thread, right now, without restarting it.

<code>py-spy dump --pid 4242</code> prints the current Python stack of each thread in a running process, from outside, with no code
change. If you see one thread in <code>acquire</code> and another thread waiting on a queue that the first thread fills, you have
found a deadlock. For processes you start yourself, enable <code>faulthandler</code>, which can dump all stacks after a timeout:

```python
import faulthandler, sys
faulthandler.dump_traceback_later(timeout=600, repeat=True, file=sys.stderr)
```

If the job is stuck in the operating system rather than in Python, look one layer down. <code>strace -p 4242</code> on Linux shows the
system calls the process is making. A stream of <code>poll</code> calls that all time out points at a peer that stopped sending, and
a single <code>read</code> that never returns points at a socket with no timeout. Add timeouts to every network call so a hang becomes
an error with a stack trace.
"""),
    ("Using a debugger well", r"""
<code>breakpoint()</code> stops the program and opens <code>pdb</code> at that line. A few commands cover most sessions: <code>p
expr</code> prints a value, <code>n</code> runs the next line, <code>s</code> steps into a call, <code>c</code> continues, <code>w</code>
shows the stack, and <code>u</code> and <code>d</code> move up and down it.

The most useful mode is post-mortem. <code>python -m pdb -c continue job.py</code> runs the script and, when it crashes, drops you into
the frame that raised, with every local variable intact. In a test run, <code>pytest --pdb</code> does the same on the first failure.
You see the bad row and the state around it instead of guessing from the traceback.

For a bug that appears on the 40,000th row, add a condition instead of stepping 40,000 times:
<code>if fill.exec_id == "E-88123": breakpoint()</code>. Set <code>PYTHONBREAKPOINT=0</code> in production environments so a
forgotten <code>breakpoint()</code> does nothing instead of freezing a service.
"""),
    ("Finding a memory leak with snapshots", r"""
Take a snapshot, run the suspect work a few times, take another, and compare by source line:

```python
import tracemalloc
tracemalloc.start(25)              # keep 25 frames of traceback per allocation
before = tracemalloc.take_snapshot()
for _ in range(10):
    handle_batch()
after = tracemalloc.take_snapshot()
for stat in after.compare_to(before, "lineno")[:5]:
    print(stat)
```

Each line reports a file and line number, the size growth, and the count growth. Growth that scales with the number of batches is a
leak. Growth that appears once and then stops is a cache warming up. To see who holds the leaked objects, switch the key to
<code>"traceback"</code> and print <code>stat.traceback.format()</code> for the top entry.

Common findings are a module-level dict or list that only grows, an <code>lru_cache</code> with no <code>maxsize</code> on a function
called with unique arguments, a list of callbacks that registers on every request, and exceptions stored with their tracebacks, which
keep every frame and its locals alive.
"""),
    ("Automating git bisect", r"""
Bisecting by hand means building and checking each commit yourself. <code>git bisect run</code> does it with a script whose exit code
says good or bad: 0 means good, 125 means "cannot test this commit, skip it", and any other code from 1 to 127 means bad.

```bash
git bisect start HEAD v1.4.0        # bad commit first, then a known good one
git bisect run python check_pnl.py  # exits 1 if ACME's P&L on the fixed input is wrong
git bisect reset
```

The check script must be fast and must fail only on the bug you are chasing. Use a fixed input file and compare one number, for
example the total P&L on 2024-06-03. If some old commits do not build, have the script exit 125 for them so bisect steps around them.
Over 1,000 commits the run takes about 10 checks, so a 30-second check finds the culprit in five minutes.
"""),
    ("Timing that you can trust", r"""
Use <code>time.perf_counter()</code> for elapsed time, never <code>time.time()</code>, because the wall clock can jump when the system
adjusts it. Run the code a few times before you measure, so caches, imports, and lazy initialization are out of the way. Repeat the
measurement and look at the spread of the runs.

Machines add noise. A laptop slows its CPU when hot or on battery. A shared CI runner has neighbors. A cloud VM can be paused for
another tenant's work. So compare two versions on the same machine, in alternating runs, and report the median and a high percentile.
If two versions differ by 3% and the runs vary by 10%, you have not shown a difference.

For a change that is supposed to make a job faster, write down the expected gain from Amdahl's law before you run it. If the measured
gain is far from the prediction, your model of where the time goes is wrong, and that is worth knowing before the next change.
"""),
]

MODULE["interview"] = [
    ("A nightly job that used to take 20 minutes now takes two hours. Walk me through what you do.", r"""
Confirm and scope it: when did it start, and did the input size, the code, the libraries, or the machine change on that date. Reproduce
it on a copy of the slow night's input and a fast night's input. Profile both and compare stage times to find which stage grew. If the
input grew, check whether the stage is quadratic. If the code changed, bisect between the fast and slow versions with a fixed input. Make
one change, measure again, and add a timing alert per stage so the next regression is caught the first night.
"""),
    ("What is the difference between tottime and cumtime in cProfile, and which do you read first?", r"""
<code>tottime</code> is time inside the function's own code. <code>cumtime</code> includes all the functions it calls. Read cumulative
first to find which top-level stage dominates, then self time to find the functions doing the work. Keep in mind that cProfile's per-call
overhead inflates code with many small calls, so confirm with a plain timer.
"""),
    ("A worker's memory grows by about 50 MB an hour and it gets killed overnight. How do you find the cause?", r"""
Check whether the growth is Python objects or native memory by comparing <code>tracemalloc</code>'s traced total with the process's
RSS. If the Python total grows, compare snapshots taken an hour apart by line and by traceback to find what holds the objects. Look for
unbounded caches, growing module-level containers, and callbacks registered per request. If only RSS grows, look at native libraries
with a tool like memray, and consider fragmentation. Ship a fix plus a memory metric with an alert, and as a stopgap restart workers
after a fixed number of tasks.
"""),
    ("A production service is hung. You can't restart it yet. What do you look at?", r"""
Dump every thread's stack without stopping it, with <code>py-spy dump</code>. Look for threads waiting on locks or blocked in network
reads. Check the process's system calls with <code>strace</code> and its open sockets with <code>lsof</code> or <code>ss</code> to see
which peer it is waiting on. Capture the evidence before restarting, then fix the cause, usually a missing timeout or a lock order
problem, and add the timeout everywhere that call pattern appears.
"""),
]

MODULE["deeper"].append(("When two runs disagree in the last digits", r"""
The same backtest gives a Sharpe of 1.2731 on your laptop and 1.2729 on the cluster. Nothing crashed, so most people shrug, but a
platform that cannot repeat its own numbers cannot tell a real change from noise. Floating-point addition is not associative, so
anything that changes the order of a sum changes the last digits:

```python
import random, math

random.seed(7)
xs = [random.uniform(-1e6, 1e6) for _ in range(100_000)]

def loop_sum(values):
    total = 0.0
    for v in values:
        total += v
    return total

print(loop_sum(xs) - loop_sum(sorted(xs)))    # about 6.5e-05, not zero
print(math.fsum(xs) - math.fsum(sorted(xs)))  # 0.0, exactly rounded
```

The usual sources of a changed order are a parallel reduction that splits work differently on more cores, a BLAS library that picks a
different kernel or thread count, a groupby whose output order changed between library versions, and iteration over a set of strings.
String hashes are randomized per process, so <code>for s in symbols_set</code> visits symbols in a different order on each run unless
<code>PYTHONHASHSEED</code> is fixed. Less often it is a float32 column somewhere, or a different library version with a new algorithm.

Treat it like any other bug. Save the intermediate outputs of each stage on both machines and find the first stage where they differ.
Then pin one thing at a time: sort before reducing, set <code>OMP_NUM_THREADS=1</code> and the BLAS thread count, fix the hash seed,
and pin library versions in a lock file. Decide which numbers must match exactly, such as positions, share counts, and fills in
integer ticks, and which may differ within a stated tolerance, such as a correlation to 1e-9. Write both rules into the regression tests.
"""))

MODULE["interview"].append(("The same backtest gives slightly different P&L on a laptop and on the cluster. How do you track it down?", r"""
First decide whether it matters: integer quantities and fills must match exactly, while float analytics may differ within a tolerance.
To find the cause, dump each stage's output on both machines and compare them to find the first stage that differs. Common causes are
summation order changed by parallelism or thread count, BLAS kernels, set iteration over strings with randomized hashes, and different
library versions. Fix the order where it matters, for example by sorting before a reduction or using math.fsum, pin thread counts and
versions, and add a test that compares against a stored result.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('04-python-cost-model',
     'Membership in a list scans every item; membership in a set is one hash lookup.',
     "A profile shows 80% of a job's time on one line, <code>if trade.id in seen_ids</code>, where <code>seen_ids</code> is a list that grows. What do you change, and what is the best speedup you can expect?",
     "The line is cheap per call but runs once per trade against a growing list, so total work is quadratic. Turn <code>seen_ids</code> into a set, and re-measure, because Amdahl's law says the gain is bounded by that 80%: at best the job runs five times faster. The profile, not a guess, picked the line, and the cost model from module 4 explained it."),
    ('08-testing-money-code',
     'Code is easier to test and repeat when time and randomness are passed in as inputs.',
     'Two runs of a backtest disagree in the last digits. How does injected time and randomness help you find the cause?',
     "If the clock and the random seed are inputs, you can run both versions with the same values, so any remaining difference must come from the order of operations, such as a parallel sum or a dict iteration order, or from the platform's maths library. Then bisect the pipeline: compare intermediate outputs stage by stage until the first one differs, and look there."),
]
