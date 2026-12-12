MODULE = {
    "id": "11-operating-systems",
    "lede": "Explain what the operating system does for your program, from processes and memory to file descriptors and signals, and read the failures it reports.",
    "diagram": {
        "alt": "A state machine for a container's process: running, then SIGTERM to draining and a clean exit, or a 30-second timeout to SIGKILL and exit 137, or a memory limit to OOM kill.",
        "figcaption": "A process that handles SIGTERM drains and exits cleanly. One that ignores it, or that exceeds its memory limit, is killed with exit code 137 and runs no cleanup at all.",
        "spec": {
            "archetype": "branching",
            "title": "How a container's process ends",
            "states": [
                {"id": "run", "label": "Running", "col": 0},
                {"id": "drain", "label": "Draining", "col": 1, "row": 0},
                {"id": "oom", "label": "OOM kill, 137", "col": 1, "row": 1, "terminal": True},
                {"id": "clean", "label": "Exit 0", "col": 2, "row": 0, "terminal": True},
                {"id": "kill", "label": "SIGKILL, 137", "col": 2, "row": 1, "terminal": True},
            ],
            "transitions": [
                {"from": "run", "to": "drain", "label": "SIGTERM"},
                {"from": "run", "to": "oom", "label": "over limit"},
                {"from": "drain", "to": "clean", "label": "done"},
                {"from": "drain", "to": "kill", "label": "30 s grace"},
            ],
            "caption": "Exit code 137 is 128 + 9: the process received signal 9, SIGKILL.",
        },
    },
    "example": (
        "Suppose a market data recorder runs in a container. During a deploy, the platform sends it SIGTERM and waits 30 seconds. The recorder "
        "never installed a handler, and its write buffer holds the last 20 seconds of ticks. After 30 seconds the platform sends SIGKILL, the "
        "process dies at once, and those 20 seconds of data are gone, with exit code 137 the only trace."
    ),
    "metaphor": (
        "The operating system is like a hotel's front desk. It hands each guest a room (memory), a set of keys (file descriptors), and a phone line "
        "(signals). A guest who keeps taking keys without returning them runs out, a guest who ignores the checkout call gets their bags carried "
        "out by security, and nobody can walk into another guest's room without the desk's say-so."
    ),
    "test": (
        "Change one condition: the recorder installs a SIGTERM handler that flushes its buffer and exits, and the flush takes 45 seconds. Predict "
        "what happens with a 30-second grace period, and which two settings you could change."
    ),
    "grid": [
        ("Why does a healthy process die with exit code 137 and no error message?",
         ["The kernel or the platform killed it from outside.",
          "A killed process runs no cleanup and writes no last log line."]),
        ("The OS gives each process memory, file handles, CPU time, and signals.",
         ["Processes are isolated from each other's memory.",
          "Threads inside one process share its memory and handles."]),
        ("Processes, threads, virtual memory, page faults, file descriptors, and signals.",
         ["A file descriptor is the small integer that names an open file or socket.",
          "A signal is a short message from the kernel or another process."]),
        ("A process killed by signal n exits with code 128 + n.",
         ["SIGKILL is 9, so its exit code is 128 + 9 = 137.",
          "SIGTERM is 15 and can be caught to shut down cleanly."]),
        ("A service leaks one socket per request at 20 requests a second.",
         ["With a limit of 1,024 descriptors, it fails after about 51 seconds.",
          "The error is \"Too many open files\", far from the leak."]),
        ("The model gets fuzzy inside containers and virtual machines.",
         ["A container's memory limit can be far below the host's RAM.",
          "Libraries that read host memory size choose the wrong defaults."]),
    ],
    "teach_back": (
        "Every program runs as a process, which gets its own memory, its own table of open files and sockets, and a share of CPU. Threads inside "
        "one process share all of that. The kernel can interrupt a process with a signal: SIGTERM asks it to stop and can be handled, while SIGKILL "
        "stops it at once with no cleanup. So exit code 137, which is 128 plus signal 9, means something killed the process from outside, often the "
        "memory limit. Open files are numbered from a fixed budget, typically 1,024, and a leak of one socket per request uses it up in under a "
        "minute at 20 requests a second. Containers complicate this, because their limits are smaller than the machine they run on."
    ),
    "core": [
        ("Processes, threads, and context switches", """
A process has its own virtual address space, its own file descriptor table, and its own user and permissions. Threads inside a process share the
address space and the descriptors, and each thread has its own stack and registers. So threads talk by reading shared memory, which is fast and needs
locks, while processes talk through pipes, sockets, or shared memory segments, which is slower and safer.

The kernel runs many threads on few cores by switching between them. A context switch saves one thread's registers and loads another's, which costs
a few microseconds directly and more afterwards, because the new thread finds the CPU caches full of someone else's data. A server with 2,000 busy
threads on 8 cores spends a real share of its CPU switching, which is one reason async code and thread pools exist.
"""),
        ("Virtual memory and the out-of-memory killer", """
Each process sees its own address space, and the hardware translates those virtual addresses to physical memory in pages, usually 4 KB. Touching a
page that is not mapped yet causes a page fault; a minor fault maps a page already in memory, and a major fault reads from disk, which is thousands
of times slower. That is why memory from <code>malloc</code> or <code>mmap</code> looks free until you write to it.

Linux lets programs ask for more memory than exists, and only fails when the pages are used. Under pressure it reclaims cache, and if that is not
enough, the out-of-memory killer picks a process and sends SIGKILL. In a container, exceeding the memory limit set for that container triggers it even
when the host has free memory. The process exits with 137, runs no <code>finally</code> blocks, and loses anything not yet written to disk.
"""),
        ("File descriptors and signals", """
Every open file, socket, and pipe is a file descriptor, a small integer in the process's table. The limit is often 1,024 by default, shown by
<code>ulimit -n</code>. A program that opens a socket per request and forgets to close it fails with "Too many open files" once the table fills,
often in code far from the leak. The fix is a <code>with</code> block or a connection pool, not a higher limit, which only delays the failure.

Signals are how the outside world talks to a process. SIGTERM, number 15, asks it to stop; your code can catch it, stop taking new work, finish or
save what it has, and exit. SIGKILL, number 9, cannot be caught. Container platforms send SIGTERM, wait a grace period, 30 seconds by default in
Kubernetes, then send SIGKILL. So shutdown code must finish inside that window, and anything important must already be on disk.
"""),
    ],
    "small_case": """
A pricing service opens an HTTP connection per request to a reference-data server and never closes it. It handles 20 requests a second, and its
descriptor limit is 1,024. A few descriptors are already used for stdin, stdout, stderr, and log files, say 10.

Time to failure = (1,024 - 10) / 20 = 1,014 / 20 ≈ 51 seconds. After that, every new connection fails with <code>OSError: [Errno 24] Too many open files</code>.
Raising the limit to 65,536 moves the failure to about (65,536 - 10) / 20 ≈ 3,276 seconds, about 55 minutes, which hides the bug until the first busy hour.

Closing each connection in a <code>with</code> block keeps the count flat at about 11. Reusing connections through a pool of 20 keeps it at about 30,
and also saves the cost of a new connection per request.
""",
    "campus": (
        "Your market data recorder restarts every few hours with exit code 137 and nothing in its logs. You check the container's events and see "
        "\"OOMKilled\". The recorder's memory limit is 4 GB on a 256 GB host, and its writer thread buffers ticks in an unbounded list when the disk is "
        "slow. Capping the buffer and blocking the reader when it is full keeps the process inside its limit."
    ),
    "boundary": (
        "These rules describe Linux, where nearly all trading and research servers run. macOS and Windows have different signal sets, limits, and memory "
        "behaviour, so a laptop test of shutdown or memory limits can pass while the server version fails."
    ),
    "trap": """
The tempting reaction to "Too many open files" or an OOM kill is to raise the limit. It is tempting because it makes the error go away at once and
looks like a configuration problem.

The small case shows what it buys. Raising the descriptor limit from 1,024 to 65,536 turns a failure after 51 seconds into a failure after 55
minutes. The leak is the same size; it has more room to grow before anyone sees it, usually during the busiest part of the day.

The repair is to treat a hit limit as evidence of growth. Count descriptors with <code>ls /proc/&lt;pid&gt;/fd | wc -l</code> or memory with the
container's metrics over time. A flat line means the limit is too low; a rising line means a leak, and you fix the code that leaks.
""",
    "moves": [
        ("bound-every-queue",
         "Bound every queue and buffer, including the ones the operating system gives you. A recorder that buffers ticks in an unbounded list, or a service "
         "that holds a socket per request, is a queue without a limit. Give the buffer a size, block or drop at the limit, and watch the count."),
    ],
    "recall": [
        "What does exit code 137 tell you, and how is it computed?",
        "What is the difference between SIGTERM and SIGKILL for a process with unsaved data?",
        "Why does raising the file descriptor limit not fix a descriptor leak?",
    ],
    "show": (
        "Write a Python service loop that handles SIGTERM: it stops accepting new work, finishes the item in progress, flushes a buffer to disk, and exits "
        "0. Test it by sending SIGTERM with <code>kill</code> and checking the file. Then send SIGKILL and show what is lost."
    ),
    "practice": {
        "worked": """
A batch job forks 16 worker processes, each reading a 2 GB lookup table loaded in the parent. Linux uses copy-on-write, so the children share the
parent's pages until someone writes. But in CPython, reading an object updates its reference count, which writes to its memory page. So each child
gradually copies the pages it touches, and memory climbs from 2 GB toward 16 × 2 = 32 GB. Storing the table in a NumPy array or shared memory avoids
per-object reference counts and keeps the pages shared.
""",
        "faded": {
            "prompt": """
A service runs 400 threads on a 4-core machine, and each thread sleeps on network I/O most of the time. Response times are fine at low load and jump
at high load. Two causes are context switching and memory: each thread reserves its own stack. Estimate the stack memory if each thread reserves 8 MB,
and suggest a change.
""",
            "solution": """
400 × 8 MB = 3,200 MB of virtual address space for stacks. Most of it is never touched, so real memory use is smaller, but at high load hundreds of
runnable threads compete for 4 cores and switch constantly. An asyncio event loop or a pool of about 16 to 32 threads with a queue handles the same
I/O with far fewer switches.
""",
        },
        "independent": {
            "prompt": """
A container is limited to 2 GB of memory, and a library sizes its cache to 25% of the machine's RAM. The host has 128 GB. What happens, and how do you
fix it?
""",
            "model": """
The library reads the host's 128 GB and sets a 32 GB cache, so the process grows past its 2 GB limit and is OOM killed with 137. Configure the cache size
explicitly, or use a library version that reads the container's cgroup limit instead of the host's RAM. A good answer names the gap between host and
container memory.
""",
        },
        "transfer": {
            "prompt": """
A phone app is killed by the mobile OS when it uses too much memory in the background. Which ideas from this module carry over, and what is different?
""",
            "model": """
The same ideas hold: an outside authority enforces a memory budget, kills the process without running cleanup, and the app must save state before that
happens. The difference is that mobile systems send a lifecycle callback, such as entering the background, instead of SIGTERM, and their budgets change
with what else the phone is doing.
""",
        },
    },
    "quizzes": [
        {
            "q": "A process exits with code 137 and leaves no error in its logs. What most likely happened?",
            "options": [
                "It received SIGKILL, often from the OOM killer, and ran no cleanup code.",
                "It raised an uncaught Python exception whose traceback went to a null device.",
                "It returned 137 from main, the conventional code for an unhandled network error.",
            ],
            "correct": 0,
            "explain": "Codes above 128 mean death by signal, and 137 - 128 = 9 is SIGKILL, which cannot be caught, so nothing gets logged. An uncaught Python exception exits with code 1 and prints a traceback to stderr. There is no convention that 137 means a network error.",
        },
        {
            "q": "Kubernetes sends SIGTERM and waits 30 seconds. Your shutdown flush takes 45. What happens?",
            "options": [
                "The process is killed with SIGKILL after 30 seconds, so the last 15 seconds of flushing are lost.",
                "The platform waits until the flush finishes, because SIGTERM handlers extend the grace period.",
                "The process ignores the deadline, because a running handler blocks any further signals.",
            ],
            "correct": 0,
            "explain": "After the grace period the platform sends SIGKILL, which cannot be blocked or handled. A handler does not extend the period. Either raise terminationGracePeriodSeconds or make the flush incremental so little is left to write at shutdown.",
        },
        {
            "q": "A service fails with \"Too many open files\" after about a minute under load. What is the right first step?",
            "options": [
                "Count its open descriptors over time to see whether they grow, which points at a leak.",
                "Raise the limit to 65,536 descriptors, since modern servers can easily handle that many.",
                "Restart the service every 30 seconds, since that resets the descriptor table each time.",
            ],
            "correct": 0,
            "explain": "A steady climb in open descriptors shows a leak, and the fix is to close or pool connections. Raising the limit only delays the same failure. Frequent restarts drop in-flight work and hide the bug.",
        },
        {
            "q": "Sixteen forked workers share a 2 GB table loaded by the parent, yet total memory grows toward 32 GB. Why?",
            "options": [
                "Reading Python objects updates reference counts, which writes pages and forces copies.",
                "Forked children always copy the parent's memory at once, so sharing never happens.",
                "Each child loads the table again from disk, because fork does not copy open files.",
            ],
            "correct": 0,
            "explain": "Fork shares pages copy-on-write, but CPython writes to an object's header whenever its reference count changes, so touched pages get copied. Fork does not copy everything up front, and children inherit open files rather than reloading them.",
        },
        {
            "q": "Why do context switches cost more than the few microseconds the kernel spends on them?",
            "options": [
                "The new thread finds the CPU caches full of other data and runs slowly until they refill.",
                "Each switch writes the old thread's memory to disk, so the next thread waits for the write.",
                "Each switch restarts the program from its first line, so all the earlier work is repeated.",
            ],
            "correct": 0,
            "explain": "The indirect cost is cache and TLB misses after the switch. Memory goes to disk only under swapping, which is a separate problem, and a switch resumes a thread exactly where it stopped.",
        },
    ],
    "build": {
        "goal": "A small Python worker that shuts down cleanly on SIGTERM, plus a script that shows what SIGKILL loses.",
        "steps": [
            "Write a worker that appends a line to an in-memory buffer every 100 ms and flushes the buffer to a file every 5 seconds.",
            "Install a SIGTERM handler with the <code>signal</code> module that stops the loop, flushes the buffer, and exits 0.",
            "Write a test script that starts the worker, waits 3 seconds, sends SIGTERM, and checks that every line reached the file.",
            "Repeat with SIGKILL and print how many lines were lost and the exit code the parent sees.",
        ],
        "check": "the SIGTERM run loses no lines and exits 0, and the SIGKILL run loses the lines since the last flush and reports -9 from Popen or 137 from a shell.",
        "stretch": "add a descriptor leak, one open file per loop, and print the count from <code>/proc/self/fd</code> or <code>os.listdir</code> each second until it fails.",
        "mine": (
            "Pick one service you run or depend on. Write down its memory limit, its descriptor limit, its shutdown grace period, and whether it handles "
            "SIGTERM. For any you cannot find, write how you would find it."
        ),
        "rubric": [
            ("Clean shutdown is proven", "The SIGTERM test checks the file and finds every line."),
            ("SIGKILL loss is measured", "The second test prints the number of lost lines."),
            ("Exit codes are explained", "Your notes explain -9 from Popen and 137 from a shell."),
            ("Your service note is concrete", "It lists the four limits or how to find each."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a handler that calls sys.exit without flushing, so the SIGTERM test still loses data.",
        "repair": "if lines go missing on SIGTERM, print a log line at the start and end of the handler and check that the flush runs before exit.",
    },
    "glossary": [
        ("Process", "A running program with its own memory, open files, and permissions."),
        ("Thread", "A path of execution inside a process that shares the process's memory with other threads."),
        ("Virtual memory", "Each process's private view of memory, which the hardware maps to physical memory in pages."),
        ("File descriptor", "The small integer a process uses to refer to an open file, socket, or pipe."),
        ("Signal", "A short message to a process from the kernel or another process, such as SIGTERM or SIGKILL."),
        ("OOM killer", "The Linux mechanism that kills a process when memory runs out or a container exceeds its limit."),
    ],
}
