MODULE = {
    "id": "12-python-concurrency",
    "lede": "Choose threads, processes, or asyncio from what your program waits on, and put a limit on every queue so a fast producer cannot sink a slow consumer.",
    "diagram": {
        "alt": "A table matching kinds of work to Python tools: many network waits to asyncio, blocking libraries to a thread pool, CPU-heavy Python to processes, NumPy kernels to threads.",
        "figcaption": "Pick the tool from what the work spends its time on. Waiting on the network, running Python bytecode, and running native code each want a different primitive.",
        "spec": {
            "archetype": "matrix",
            "title": "Match the concurrency tool to the work",
            "rows": ["1,000 HTTP calls", "Blocking SDK", "Pure-Python math", "NumPy kernels"],
            "cols": ["Best first tool", "Watch out for"],
            "cells": [["asyncio", "blocking calls"], ["thread pool", "pool size"], ["processes", "pickling cost"], ["threads", "BLAS threads"]],
            "rowTitle": "What the work waits on",
            "colTitle": "Default CPython build, with the GIL",
            "caption": "Threads help when work waits or runs in native code that releases the GIL.",
        },
    },
    "example": (
        "Suppose a job fetches end-of-day files from 100 vendor URLs, each taking about 200 ms, and then computes a pure-Python checksum over each "
        "file for 40 ms. Run one at a time, it takes 100 × 240 ms = 24 seconds. Twenty concurrent downloads cut the waiting part to about one "
        "second, but threads cannot cut the 4 seconds of Python checksums, because only one thread runs Python bytecode at a time."
    ),
    "metaphor": (
        "The GIL works like a single microphone in a meeting room. Many people can sit in the room, wait for replies by email, and read printed "
        "notes at the same time, but only the person holding the microphone can speak. Adding chairs helps when people mostly wait; it does nothing "
        "for a meeting where everyone needs to talk. For that you book more rooms, which are processes."
    ),
    "test": (
        "Change one condition: the checksum is rewritten to call <code>hashlib.sha256</code>, which runs in C and releases the GIL on large inputs. "
        "Predict whether four threads now speed up the checksum stage, and by roughly how much."
    ),
    "grid": [
        ("Why did adding threads make my CPU-bound loop no faster?",
         ["Only one thread runs Python bytecode at a time on default CPython.",
          "Threads still help when they spend their time waiting."]),
        ("Match the tool to whether work waits, runs Python, or runs native code.",
         ["asyncio and threads overlap waiting; processes split Python CPU work.",
          "Native code that releases the GIL lets threads run in parallel."]),
        ("The GIL, threads, processes, the event loop, queues, and semaphores.",
         ["A semaphore limits how many operations run at once.",
          "A bounded queue limits how much work can wait."]),
        ("Concurrent time is about total work divided by usable workers, plus waiting.",
         ["100 waits of 200 ms, 20 at a time, take about one second.",
          "Python CPU work divides only across processes, not threads."]),
        ("Four threads run a 4-second pure-Python loop.",
         ["The loop still takes about 4 seconds, often a little more.",
          "Four processes take about 1 second plus start-up and pickling."]),
        ("These rules change on free-threaded Python and in native code.",
         ["Python 3.13 and later offer optional builds without the GIL.",
          "Libraries with their own thread pools can oversubscribe the CPU."]),
    ],
    "teach_back": (
        "On the normal CPython build, one lock lets only one thread run Python code at a time. So threads speed up work that waits, like network "
        "calls, and work in C libraries that release the lock, but not pure-Python number crunching. For many waits, asyncio does the same job with "
        "less overhead; for Python CPU work, you need processes. A job with 100 downloads of 200 ms each drops from 20 seconds to about one with 20 at "
        "a time, while its pure-Python checksums do not speed up at all with threads. Every concurrent design also needs limits: how many calls at once, "
        "and how much work may wait. This picture changes on the free-threaded Python builds, where threads can run Python code in parallel."
    ),
    "core": [
        ("The GIL: what it stops and what it does not", """
The global interpreter lock in the default CPython build lets only one thread execute Python bytecode at a time. A thread releases it while it waits
on I/O, during <code>time.sleep</code>, and inside many C extensions such as NumPy operations, compression, and hashing of large buffers. So threads
give real parallelism for waiting and for native work, and none for loops written in Python.

The GIL does not make your code thread-safe. <code>counter += 1</code> is a read, an add, and a write, and another thread can run between them,
so updates get lost. Check-then-act code, such as <code>if key not in cache: cache[key] = load(key)</code>, races too. Protect shared state with a
<code>threading.Lock</code>, or give one thread ownership of it and send it messages through a <code>queue.Queue</code>.
"""),
        ("asyncio: one thread, many waits", """
An asyncio program runs one event loop on one thread. A coroutine runs until it reaches an <code>await</code> on something not ready, such as a
network read, and the loop switches to another coroutine. So thousands of connections can be open at once, each costing a small object instead of an
OS thread.

The price is that nothing may block. One call to a synchronous HTTP library or <code>time.sleep(2)</code> inside a coroutine freezes every other task
for that time. Wrap unavoidable blocking calls with <code>await asyncio.to_thread(fn)</code>. Group related tasks in <code>asyncio.TaskGroup</code>,
which cancels the others when one fails; <code>asyncio.gather</code> with default arguments raises the first error but leaves the other tasks
running, holding connections nobody is watching.
"""),
        ("Bound the waiting work as well as the workers", """
A semaphore of 20 limits how many downloads run at once. It does not limit how many tasks you created, how many results you are holding, or how
many items sit in a queue. A producer that reads a feed at 50,000 messages a second into an unbounded <code>asyncio.Queue</code>, with a consumer
that writes 30,000 a second to a database, grows the queue by 20,000 messages every second until the process runs out of memory.

Give every queue a <code>maxsize</code>. When it is full, <code>await queue.put()</code> waits, which slows the producer to the consumer's pace; this
is called backpressure. If the producer cannot slow down, as with a feed you do not control, decide explicitly what to drop and count what you dropped.
"""),
    ],
    "small_case": """
Estimate the job from the example: 100 files, each a 200 ms download and a 40 ms pure-Python checksum, on a 4-core machine.

Sequential: 100 × (200 + 40) ms = 24 seconds.

Threads with 20 workers: downloads overlap, about 100 / 20 × 200 ms = 1 second of waiting. The checksums still run one at a time under the GIL:
100 × 40 ms = 4 seconds. Total about 5 seconds, so threads gave about 24 / 5 = 4.8 times, all of it from the waiting.

Threads for downloads plus a pool of 4 processes for checksums: about 1 second of waiting and 4 / 4 = 1 second of checksums, plus some time to send
each file to a process. Total about 2 seconds or a little more. The extra gain came from the processes, and only for the CPU part.
""",
    "campus": (
        "A teammate's async service that streams quotes to dashboards freezes for about two seconds every few minutes. You run it with asyncio's debug "
        "mode, which logs slow callbacks, and it points at a coroutine that calls a vendor's synchronous SDK to refresh reference data. Moving that call "
        "into <code>asyncio.to_thread</code> ends the freezes, because the event loop keeps serving other tasks while the SDK waits."
    ),
    "boundary": (
        "These rules describe the default CPython build. On free-threaded builds, available from Python 3.13, threads can run Python bytecode in "
        "parallel, but extension support varies and your own locks matter even more."
    ),
    "trap": """
The tempting belief is that more threads means more speed. It is tempting because it is true for downloads, which is often the first concurrency
code people write.

The small case shows where it stops. Twenty threads brought the downloads from 20 seconds to 1, and then the 4 seconds of Python checksums stayed
at 4 seconds no matter how many threads you add. With very many threads it gets slightly worse, because they compete for the GIL and the CPU switches
between them.

The repair is to measure the split first: how much time is waiting and how much is Python CPU. Use threads or asyncio for the first, processes or
native code for the second, and check the gain with a timer after each change.
""",
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. Timing the download and checksum stages separately showed that 4 of the 5 remaining seconds were Python CPU "
         "work, which told you to add processes there instead of more threads."),
        ("bound-every-queue",
         "Bound every queue and buffer. The feed-to-database example grows by 20,000 messages a second with an unbounded queue; a <code>maxsize</code> turns "
         "that growth into backpressure, so the reader slows to the writer's pace instead of crashing."),
    ],
    "recall": [
        "When do threads speed up Python code on the default build, and when do they not?",
        "Why does one blocking call inside a coroutine freeze an asyncio program?",
        "What does a semaphore limit, and what does it leave unlimited?",
    ],
    "show": (
        "Write a script that downloads 50 pages and computes a pure-Python hash of each. Time it sequentially, with a thread pool, and with threads plus a "
        "process pool. Write the three times and explain each gain using the GIL."
    ),
    "practice": {
        "worked": """
<code>asyncio.gather(*[fetch(u) for u in urls])</code> over 5,000 URLs starts 5,000 requests at once. The vendor rate-limits you and your machine runs out
of sockets. Add <code>sem = asyncio.Semaphore(50)</code> and wrap each fetch in <code>async with sem:</code>, so at most 50 run at once. Now 5,000 requests
of 200 ms take about 5,000 / 50 × 0.2 = 20 seconds, and the vendor sees a steady rate.
""",
        "faded": {
            "prompt": """
Two threads each run <code>for _ in range(1_000_000): counter += 1</code> on a shared global. The expected total is 2,000,000. Explain why the result can be
lower, then write the fix.
""",
            "solution": """
<code>counter += 1</code> reads the value, adds one, and writes it back, and a thread switch between the read and the write loses the other thread's update.
The GIL protects each bytecode, not the three together. Fix: wrap the update in <code>with lock:</code> using a shared <code>threading.Lock()</code>, or let each
thread count locally and add the two totals at the end.
""",
        },
        "independent": {
            "prompt": """
A service reads orders from a socket at up to 10,000 a second in bursts and writes them to a database that sustains 6,000 a second. Design the queue between
them: its size, what happens when it is full, and what you monitor.
""",
            "model": """
A bounded queue sized for the longest expected burst, for example 4,000 a second of excess for 10 seconds is 40,000 items. When full, the reader stops reading
the socket, which pushes back through TCP to the sender. Monitor queue depth and time spent full. A good answer sizes the queue from numbers and states the
behaviour at the limit.
""",
        },
        "transfer": {
            "prompt": """
A Node.js web server is single-threaded like asyncio. A route calls a function that parses a 200 MB JSON file synchronously. What happens to other requests,
and what fixes it?
""",
            "model": """
Every other request waits until the parse finishes, because the one thread is busy, the same as a blocking call in asyncio. Move the parse to a worker
thread or a separate process, or stream-parse the file in chunks so the event loop gets control back between chunks.
""",
        },
    },
    "quizzes": [
        {
            "q": "A pure-Python loop takes 4 seconds. You split it across 4 threads on a 4-core machine. About how long does it take?",
            "options": [
                "About 4 seconds, since only one thread runs Python bytecode at a time under the GIL.",
                "About 1 second, since the work divides evenly across the four threads and four cores.",
                "About 16 seconds, since each thread repeats the whole loop on its own copy of the data.",
            ],
            "correct": 0,
            "explain": "The GIL serializes bytecode, so the threads take turns and total time stays near 4 seconds, often a little more. Four processes would get close to 1 second. Threads share data rather than copying it, so the work is not repeated.",
        },
        {
            "q": "An asyncio service freezes for two seconds every few minutes. What is the most likely cause?",
            "options": [
                "A coroutine makes a blocking call, which stops the event loop from running other tasks.",
                "The event loop runs out of tasks, so it sleeps for two seconds before checking again.",
                "Python's garbage collector stops asyncio every few minutes to free unused coroutines.",
            ],
            "correct": 0,
            "explain": "The loop is single-threaded, so a synchronous call freezes everything until it returns; asyncio's debug mode reports such slow callbacks. An idle loop wakes as soon as anything is ready, and garbage collection pauses are usually milliseconds, not seconds.",
        },
        {
            "q": "Why prefer <code>asyncio.TaskGroup</code> over a plain <code>asyncio.gather</code> for related fetches?",
            "options": [
                "TaskGroup cancels the other tasks when one fails, so none keep running unwatched.",
                "TaskGroup runs tasks in parallel threads, so it is faster than gather for I/O.",
                "TaskGroup retries failed tasks automatically, so transient errors never reach you.",
            ],
            "correct": 0,
            "explain": "With default arguments, gather raises the first exception and leaves the rest running. TaskGroup waits for and cancels siblings and reports all errors. Both run tasks on the same event loop thread, and neither retries anything.",
        },
        {
            "q": "A producer adds 50,000 messages a second and the consumer handles 30,000. You have a semaphore of 20 on the consumer. What happens?",
            "options": [
                "The queue grows by about 20,000 messages a second, because the semaphore does not cap waiting work.",
                "The producer slows to 30,000 a second, because the semaphore makes it wait for the consumer to catch up.",
                "Nothing goes wrong, because 20 concurrent consumers are always enough for 50,000 messages a second.",
            ],
            "correct": 0,
            "explain": "A semaphore limits concurrent operations, not the backlog in front of them. Only a bounded queue that makes put wait slows the producer. Whether 20 consumers suffice depends on how long each message takes, and here the measured rate is 30,000.",
        },
        {
            "q": "Why do two threads doing <code>counter += 1</code> a million times each often end below 2,000,000?",
            "options": [
                "The read, add, and write are separate steps, and a switch between them loses an update.",
                "Integers are immutable, so each thread works on its own copy and only one copy survives.",
                "The GIL drops every update made while the other thread holds it, by design of the lock.",
            ],
            "correct": 0,
            "explain": "The GIL makes each bytecode atomic, but += takes several bytecodes, so updates interleave and some are overwritten. Both threads rebind the same global name, not private copies, and the GIL does not discard work.",
        },
    ],
    "build": {
        "goal": "A small async pipeline with a bounded queue, a concurrency limit, and clean shutdown, plus timings that show where each speedup came from.",
        "steps": [
            "Write a producer coroutine that yields 10,000 fake messages as fast as it can into <code>asyncio.Queue(maxsize=1_000)</code>.",
            "Write 8 consumer coroutines that each sleep 5 ms per message to simulate a database write, inside a TaskGroup.",
            "Record the queue size every 100 ms and assert it never exceeds 1,000.",
            "Shut down cleanly: after the producer finishes, put one stop marker per consumer and assert every message was processed once.",
        ],
        "check": "the queue never exceeds 1,000, all 10,000 messages are processed exactly once, and the run takes about 10,000 × 5 ms / 8 ≈ 6.3 seconds.",
        "stretch": "add a CPU-bound step per message and move it to a ProcessPoolExecutor with run_in_executor, then compare total times.",
        "mine": (
            "Find one place in your own code that runs work concurrently. Write down what it waits on, which tool it uses, every queue or pool and whether "
            "it has a limit, and what happens when the limit is hit."
        ),
        "rubric": [
            ("Queues are bounded", "The queue has a maxsize and the size log proves it holds."),
            ("Work is done exactly once", "A count or set shows 10,000 unique messages processed."),
            ("Shutdown is clean", "Every consumer exits after its stop marker with no task left running."),
            ("Timing matches the estimate", "Measured time is within 20% of the 6.3-second estimate."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a pipeline with an unbounded queue that finishes on 10,000 messages and would run out of memory on 10 million.",
        "repair": "if the queue grows past its limit, check that the producer uses await queue.put rather than put_nowait in a try block that drops the error.",
    },
    "glossary": [
        ("GIL", "The global interpreter lock in default CPython, which lets one thread run Python bytecode at a time."),
        ("Event loop", "The scheduler at the heart of asyncio that runs coroutines and switches between them at each await."),
        ("Coroutine", "A function defined with async def, which can pause at await and resume later."),
        ("Semaphore", "A counter that limits how many tasks may run a section of code at the same time."),
        ("Backpressure", "Slowing a producer down when its consumer falls behind, usually through a bounded queue."),
        ("Race condition", "A bug where the result depends on the timing of threads or tasks that share state."),
    ],
}
