PROBLEM = {
    "id": "p08-threads-slower",
    "learner_need": "Pick the right kind of parallelism for CPU-heavy Python, instead of adding threads that make it slower.",
    "starting_intuition": "Eight threads on an eight-core machine should make a CPU-heavy loop about eight times faster.",
    "prerequisite": "You can run a function in a ThreadPoolExecutor and read a CPU usage graph.",
    "hidden_concepts": ["one thread runs Python at a time", "waiting work versus computing work", "processes and native code"],
    "expert_terms": ["GIL", "global interpreter lock"],
    "artifact": "A benchmark that runs a pure-Python pricing loop sequentially, with threads, with processes, and vectorized, with an explanation of each result.",
    "extends_from": "p07-memory-keeps-growing",
    "changed_assumption": "Memory is stable now; the job is CPU-bound, and someone tried to speed it up by adding threads.",
    "modules": ["12-python-concurrency"],
    "lede": "A pricing job runs in 8 seconds on one thread and 9 seconds on eight. Find out why, and which change gets it under one second.",
    "learner_need_prose": (
        "You will be asked to make Python computations faster on machines with many cores, in research tools and nightly jobs. Threads are the first tool most "
        "engineers reach for, and for pure-Python number crunching they give no speedup and often a slowdown. Knowing why, and what works instead, saves a day "
        "of confused benchmarking and shows interviewers you understand the runtime."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that eight threads on eight cores split the work eight ways, so a job that takes 8 seconds on one thread should take about "
        "1 second, the way it would in Java or C++."
    ),
    "prerequisite_prose": (
        "All you need is to submit tasks to <code>concurrent.futures.ThreadPoolExecutor</code> and to read a CPU graph that shows how many cores are busy."
    ),
    "scenario": """
A research tool prices 4,000 options by simulating 2,000 price paths each in plain Python loops. On one thread it takes 8 seconds. A teammate splits the
options into eight chunks and runs them on a <code>ThreadPoolExecutor(max_workers=8)</code> on an eight-core laptop:

<pre><code>with ThreadPoolExecutor(max_workers=8) as pool:
    results = list(pool.map(price_chunk, chunks))</code></pre>

It now takes 9 seconds. The CPU graph shows one core busy at about 100% and the other seven nearly idle.
""",
    "prediction": {
        "prompt": "Before reading on, explain in a sentence or two why eight threads did not spread the work across eight cores. Then predict what would happen if the work were downloading 4,000 files instead.",
        "feedback": """
In the standard Python interpreter, only one thread can run Python code at a time. The eight threads take turns on one lock, so the work stays on about one
core, and switching between threads adds a little overhead, which is why it got slower.

Downloading files is different: a thread waiting on the network gives up the lock, so other threads run meanwhile, and eight threads would cut the time a lot.
If your answer said "only one thread runs Python at a time, but waiting threads let others go", you have the main idea.
""",
    },
    "worked_title": "Try the three alternatives and time them",
    "worked": """
First confirm the work is pure Python computing, not waiting: the CPU graph shows one core at 100% for all 8 seconds, so the job is CPU-bound.

Processes: <code>ProcessPoolExecutor(max_workers=8)</code> runs eight separate Python interpreters, each with its own lock, so eight cores work at once.
The computing part drops from 8 seconds to about 8 / 8 = 1 second, plus about 0.3 seconds to start the processes and send each chunk's inputs and results
between them. Total: about 1.3 seconds.

Vectorizing: rewrite the path simulation with NumPy, so one call generates and processes all 2,000 paths for an option as arrays. The loops now run inside
compiled code, and the whole job takes about 0.4 seconds on a single thread. Running that version on two or four processes brings it to about 0.15 seconds.
Of the three changes, only threads gave nothing, because they were the only one that left the Python loop running on one lock.
""",
    "expert_name": """
The lock is called the GIL, the global interpreter lock. In the default CPython build, a thread must hold it to execute Python bytecode, so threads run Python
code one at a time. A thread releases the GIL while it waits on I/O, while it sleeps, and inside many C extensions, including most NumPy operations, hashing,
and compression. That is why threads speed up downloads and some NumPy work, and do nothing for loops written in Python.

The GIL does not make your code thread-safe: <code>counter += 1</code> can still lose updates between threads. And Python 3.13 and later offer an optional
free-threaded build without the GIL, where threads can run Python in parallel; it is still uncommon in production, and your locks matter more there.
""",
    "teach_back": (
        "On normal Python, one lock lets only one thread run Python code at a time. So eight threads doing pure-Python math take turns on one core, and the "
        "switching makes them slightly slower than one thread, 9 seconds instead of 8. Threads do help when they mostly wait, for example on downloads. For "
        "Python math you use processes, which each have their own interpreter and lock, about 1.3 seconds here, or you move the loops into NumPy, about 0.4 "
        "seconds on one thread. This changes on the newer free-threaded Python builds, where threads can run Python code in parallel."
    ),
    "diagram": {
        "alt": "A table comparing the pricing job's time on one thread, eight threads, eight processes, and NumPy vectorized code.",
        "figcaption": "Threads leave the Python loop on one lock, so they do not help. Processes spread it over eight cores. NumPy moves the loop into compiled code.",
        "spec": {
            "archetype": "matrix",
            "title": "Four ways to run the 4,000-option job",
            "rows": ["1 thread", "8 threads", "8 processes", "NumPy, 1 thread"],
            "cols": ["Seconds", "Cores busy"],
            "cells": [["8.0", "1"], ["9.0", "about 1"], ["1.3", "8"], ["0.4", "1"]],
            "rowTitle": "How the job runs",
            "colTitle": "Eight-core laptop, default CPython",
            "caption": "Only the thread version leaves pure-Python work stuck on one lock.",
        },
    },
    "example": (
        "Suppose a nightly job downloads 3,000 vendor files, each taking about half a second of network wait, and then parses each one with a pure-Python CSV "
        "loop that takes 0.1 seconds. Twenty threads cut the downloads from 25 minutes to about 75 seconds, because waiting threads release the lock. The parsing "
        "still takes 3,000 × 0.1 = 300 seconds on one core, so a process pool for the parse step is what brings the job down further."
    ),
    "metaphor": (
        "The interpreter lock works like a single microphone at a panel discussion. Eight panellists can sit on stage, and those waiting for an email reply can "
        "read their phones at the same time, but only the one holding the microphone can speak. Running eight processes is like booking eight rooms, each with "
        "its own microphone."
    ),
    "test": (
        "Change one condition: each option's pricing calls <code>numpy</code> on arrays of 2,000 paths, which releases the lock during the array work. Predict whether "
        "eight threads now speed it up, and what limits the gain."
    ),
    "campus": (
        "A researcher asks why their feature computation does not get faster on the new 64-core research servers. You look at the code: a thread pool of 64 workers "
        "running pure-Python loops over rows. The CPU graph shows one core busy. You show them a process pool version that uses 32 cores and a vectorized version that "
        "needs no pool at all, and the vectorized one wins."
    ),
    "boundary": (
        "Processes have costs threads do not: start-up time, separate memory, and copying inputs and results between processes. For many small tasks, or tasks with "
        "huge inputs, that overhead can swallow the gain, so measure before switching."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. The CPU graph showing one busy core settled the question in seconds: the work was CPU-bound Python on one lock, so "
         "more threads could not help."),
    ],
    "trap": """
The tempting next step is to raise the thread count, to 16 or 64, on the theory that the machine has spare cores. More threads compete for the same lock and add
more switching, so the job stays at one core and gets slightly slower again. Read the CPU graph before choosing: one busy core during pure-Python work means
processes or native code, while many idle cores during network waits means threads or asyncio.
""",
    "discrimination": {
        "prompt": "Which of these jobs will speed up with a thread pool on standard Python: downloading 1,000 web pages, a pure-Python loop computing 10 million sums, compressing 500 large files with zlib, parsing JSON strings in a Python loop?",
        "feedback": """
Downloading pages speeds up, because threads release the lock while waiting on the network. Compressing with zlib usually speeds up too, because zlib releases
the lock while it compresses large buffers. The pure-Python sums and the Python JSON parsing loop do not, because they run Python bytecode and need the lock the
whole time. The question to ask is whether the work waits or runs in native code, versus running Python.
""",
    },
    "transfer": {
        "prompt": "A Node.js service, which runs JavaScript on one thread, computes a heavy report and freezes all other requests for 5 seconds. Which ideas from this problem apply, and what is the fix?",
        "feedback": """
Node, like Python with the lock, runs your code on one thread, so CPU-heavy work blocks everything else. The fix mirrors Python's: move the computation to a
worker thread or a separate process, the way a ProcessPoolExecutor does, or make the computation cheaper. Waiting work, such as database calls, already overlaps
well in Node.
""",
    },
    "practice": {
        "worked": """
A job hashes 200 files of 50 MB each with <code>hashlib.sha256</code>, taking 20 seconds on one thread. hashlib releases the lock while hashing large buffers,
so 8 threads on 8 cores run the hashing in parallel and take about 20 / 8 = 2.5 seconds, plus a little time to read the files. This is a case where threads
work for CPU-heavy work, because the heavy part is native code.
""",
        "faded": {
            "prompt": "A pure-Python job takes 16 seconds. A process pool of 8 workers on 8 cores is expected to take 16 / 8 = 2 seconds of computing. Sending each worker its inputs and getting results back takes 0.1 seconds per task, and there are 40 tasks. Finish the estimate.",
            "solution": "Overhead is 40 × 0.1 = 4 seconds of transfer in total, spread over 8 workers, about 0.5 seconds each, plus start-up of about 0.2 seconds. Total about 2 + 0.5 + 0.2 = 2.7 seconds. Fewer, bigger tasks would cut the transfer overhead.",
        },
        "independent": {
            "prompt": "Write the code change that turns the scenario's thread pool into a process pool, and name one thing that must be true of price_chunk and its inputs for it to work.",
            "model": "Replace ThreadPoolExecutor with ProcessPoolExecutor, and run it under <code>if __name__ == '__main__':</code>. price_chunk must be defined at module level so worker processes can import it, and its inputs and outputs must be picklable, because they are copied between processes. A good answer names both the import rule and pickling.",
        },
        "transfer": {
            "prompt": "A web scraper fetches 10,000 pages and extracts prices with a pure-Python regex loop. Design a concurrency setup for it, and say which part uses which tool.",
            "model": "Fetch pages with asyncio or a thread pool of 20 to 50 workers, because fetching is waiting. Send the downloaded pages to a process pool for the regex extraction, because that part is Python CPU work. Bound the queue between the two stages so fetching does not run far ahead of parsing.",
        },
    },
    "quizzes": [
        {
            "q": "Why did eight threads make the pure-Python pricing job no faster?",
            "options": [
                "Only one thread can run Python bytecode at a time, so the threads take turns on one core.",
                "The laptop's operating system limits each Python process to running one thread at a time.",
                "The ThreadPoolExecutor ran the chunks one after another, since map does not run in parallel.",
            ],
            "correct": 0,
            "explain": "The interpreter lock serializes Python bytecode, so the threads cannot compute in parallel. The operating system schedules many threads per process, and pool.map does submit all chunks at once; they just cannot run Python at the same time.",
        },
        {
            "q": "Which job gets a large speedup from a thread pool on standard Python?",
            "options": [
                "Downloading 1,000 files, since waiting threads release the lock for others.",
                "Summing 10 million numbers in a Python loop, since the threads split the list.",
                "Parsing JSON in a Python loop, since each thread parses a separate string.",
            ],
            "correct": 0,
            "explain": "Network waits release the lock, so downloads overlap. Python loops, whether summing or parsing, hold the lock while they run, so splitting them across threads does not run them in parallel.",
        },
        {
            "q": "Why does a ProcessPoolExecutor speed up the job when threads did not?",
            "options": [
                "Each process has its own interpreter and lock, so eight processes compute on eight cores.",
                "Processes skip the lock by running Python bytecode as machine code instead of interpreting it.",
                "Processes share one interpreter more efficiently, so the lock is passed between them faster.",
            ],
            "correct": 0,
            "explain": "Separate processes mean separate locks, so they run Python in parallel. They still interpret bytecode the same way, and they do not share an interpreter at all.",
        },
        {
            "q": "What is the main cost of using processes instead of threads?",
            "options": [
                "Inputs and results are copied between processes, and each one takes time to start.",
                "Processes cannot use more than one core each, which limits their total speedup.",
                "Processes cannot return values, so results must be written to files and read back.",
            ],
            "correct": 0,
            "explain": "Processes pay for pickling data across and for start-up, which matters for many small tasks. Each process uses a core, which is the point, and executors return results through futures.",
        },
        {
            "q": "Does the interpreter lock make <code>counter += 1</code> safe across threads?",
            "options": [
                "No, because the read, add, and write are separate steps and a switch can fall between them.",
                "Yes, because only one thread runs Python at a time, so updates can never interleave.",
                "Yes, because integers are immutable, so two threads cannot change the same counter.",
            ],
            "correct": 0,
            "explain": "The lock makes each bytecode atomic, but += takes several bytecodes, so updates can be lost. Immutability of ints means += rebinds the name to a new int; two threads rebinding the same global still race.",
        },
    ],
    "build": {
        "goal": "A benchmark that runs a pure-Python pricing loop four ways and explains each result.",
        "steps": [
            "Write price_option(seed) that simulates 2,000 random price paths of 50 steps in plain Python and returns the average payoff.",
            "Time 400 options sequentially, with a ThreadPoolExecutor of 8, and with a ProcessPoolExecutor of 8.",
            "Write a NumPy version that simulates all paths for one option as arrays, and time it sequentially.",
            "Check that all four versions give the same prices within a small tolerance, and write one sentence per result explaining it.",
        ],
        "check": "threads give no real speedup, processes give several times, NumPy beats both on one core, and all four agree on the prices.",
        "stretch": "make a version where each option first sleeps 50 ms to simulate fetching data, and show that threads now help.",
        "mine": (
            "Find one place in your own work where code uses threads. Write whether its work waits or computes, whether threads help there, and what you would use if "
            "it is CPU-bound Python."
        ),
        "rubric": [
            ("All versions agree", "Prices match across the four versions within tolerance."),
            ("Timings are explained", "Each result has a sentence naming the lock, cores, or native code."),
            ("Overhead is measured", "The process version's start-up and transfer cost is noted."),
            ("Your thread review is concrete", "It says whether the work waits or computes."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a benchmark that reports thread and process times with no explanation, which shows a difference without showing why.",
        "repair": "if threads appear to speed things up, check whether your loop calls something that releases the lock, such as sleep, I/O, or NumPy.",
    },
}

PROBLEM["deeper"] = [
    ("Why the threaded loop got slower", r"""
If only one thread can run Python at a time, you might expect four threads to take as long as one. They often take longer. A thread
running Python code is asked to release the GIL every few milliseconds, five by default, which <code>sys.getswitchinterval()</code>
reports. Each handover wakes another thread through the operating system, and on a multi-core machine the waiting threads keep trying
to grab the lock, which costs time on every core. The threads also run on different cores in turn, so each one finds its data missing
from that core's cache.

Raising the interval with <code>sys.setswitchinterval(0.05)</code> cuts the handovers and can claw back some of the loss, at the cost of
slower responses for any thread waiting on I/O. It makes the time-sharing cheaper and adds no parallelism.
"""),
    ("Ways to make the loop use more cores", r"""
Measure each option against the single-threaded baseline. A process pool runs the loop in separate interpreters, so four processes can
give close to four times on four cores, minus the cost of starting them and moving data in and out. Vectorizing with NumPy often beats
both, because one C loop over an array can be a hundred times faster than the Python loop, on one core.

Compiled code can release the GIL while it runs. Numba with <code>@njit(nogil=True)</code>, or Cython with a <code>nogil</code> block,
turns the loop into machine code that does not touch Python objects, and then threads do run in parallel. The free-threaded CPython
build does the same for ordinary Python code, though library support and single-thread speed still need checking for your workload.

Pick by data size and effort: vectorize first when the logic allows it, then processes, then compiled code for the parts that remain.
"""),
]

PROBLEM["interview"] = [
    ("When do threads speed up CPU-heavy Python code?", r"""
When the heavy work runs in C code that releases the GIL, such as most large NumPy operations, compression, hashing of big buffers, and
some image or parsing libraries. Then each thread spends most of its time outside the lock. They also help on the free-threaded build.
For loops written in Python on the default build, they do not.
"""),
    ("Four threads made a pure-Python loop 30% slower. Explain why.", r"""
They take turns holding the GIL, so there is no parallel work, and each switch costs lock contention, operating-system wakeups, and cold
CPU caches on the new core. With the default 5 ms switch interval and several threads all wanting the lock, that overhead adds up. The
total work stays the same and the overhead is added on top.
"""),
    ("You switch to a process pool and see no speedup. What do you check?", r"""
How much data each task sends and returns, since pickling large arguments can cost more than the work. Whether tasks are too small, so
overhead per task dominates, which <code>chunksize</code> fixes. Whether the pool size matches the cores available to the container.
And whether the work is limited by memory bandwidth or disk, which more processes do not fix.
"""),
]

PROBLEM["interview"].append(("Would free-threaded Python have fixed this lesson's slowdown?", r"""
Probably for the pure-Python loop, since the free-threaded build lets threads run bytecode on several cores at once. But single-threaded
code runs somewhat slower in that build, any shared object the threads update becomes a point of contention, and every C extension in
use must support free threading. So measure on that build before switching. On the default build, the dependable fixes are still processes
for Python CPU work or moving the loop into native code such as NumPy.
"""))

PROBLEM["recall"] = [
    'Why did eight threads make a pure-Python pricing job slightly slower instead of faster?',
    'Which kinds of work do threads speed up on the standard CPython build, and which need processes?',
    'What does a process pool cost that a thread pool does not, and how do you keep that cost small?',
]
