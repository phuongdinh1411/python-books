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
        ("epoll", "The Linux call that tells one thread which of many registered sockets are ready, used under asyncio."),
        ("Cgroup", "The Linux feature that caps the CPU, memory, and I/O a group of processes such as a container may use."),
        ("IOPS", "Input and output operations per second, the limit that small random reads hit before bandwidth."),
    ],
}

MODULE["deeper"] = [
    ("How processes start: fork, exec, and spawn", r"""
On Linux a new process starts with <code>fork</code>, which makes a copy of the parent, and usually <code>exec</code>, which replaces
that copy with a new program. The copy is cheap because of copy-on-write: parent and child share the same physical pages until one of
them writes to a page, and only then does the kernel copy that page. A research job that loads 20 GB of prices and then forks 16 workers
does not use 340 GB, as long as the workers only read.

Python's reference counts weaken that saving. Reading an object updates its reference count, which writes to the page that holds it,
so pages full of small Python objects get copied anyway. NumPy arrays hold their data in large buffers that are not touched by reference
counting, which is one more reason to keep big data in arrays.

Forking a process that has threads is risky. The child gets a copy of the memory, including any lock another thread was holding, but
only the thread that called <code>fork</code>. A lock held at that moment stays locked forever in the child. That is why
<code>multiprocessing</code> offers other start methods. <code>spawn</code> starts a fresh interpreter, which is slower but safe, and has
been the default on macOS since Python 3.8. <code>forkserver</code> forks from a clean helper process, and Python 3.14 made it the
default on Linux. Set it explicitly in code that must behave the same everywhere:

```python
import multiprocessing as mp
ctx = mp.get_context("spawn")
with ctx.Pool(processes=8) as pool:
    results = pool.map(score_alpha, alpha_ids)
```
"""),
    ("CPU limits inside containers", r"""
A container's CPU limit is enforced as a time quota. A limit of 2 CPUs means the container may use 200 ms of CPU time in every 100 ms
period, spread across any number of cores. A process with 8 busy threads on an 8-core host burns that 200 ms in about 25 ms of wall
time. Then the kernel stops every thread until the next period starts, 75 ms later. Average CPU use looks fine, and yet requests that
arrive in the stopped window wait up to 75 ms. That throttling shows up as tail latency that nobody can explain from CPU graphs.

The fix is to size thread and process pools to the limit, not to the host. <code>os.cpu_count()</code> reports the host's cores, and
<code>os.process_cpu_count()</code>, added in 3.13, reports the cores the process may be scheduled on. Neither one reads the container
quota, so pass the worker count in through configuration. The throttle counters live in the container's cgroup files, such as
<code>cpu.stat</code>, where <code>nr_throttled</code> and <code>throttled_usec</code> grow when this is happening.

A memory limit has no throttle. A container that goes over it is killed with SIGKILL, as in the out-of-memory section.
"""),
    ("The page cache, writes, and fsync", r"""
Linux keeps recently read file data in memory, in the page cache. The second read of a 2 GB file can be ten times faster than the
first, because it comes from RAM. So time a read benchmark both cold and warm, and say which one you report. The <code>free</code>
command lists this memory as buff/cache. It is reclaimed when programs need it, so a host with little "free" memory and a lot of cache
is healthy.

Writes are cached too. <code>write()</code> returns once the data is in the page cache, and the kernel writes it to disk later. If the
machine loses power before then, the data is gone even though your program saw success. <code>os.fsync(fd)</code> waits until the
device reports the data stored. Databases call it on every commit, which is why commit latency depends on the disk.

A safe way to replace a file, used by most loaders, writes a temporary file, fsyncs it, and renames it over the old name. The rename is
atomic, so a reader sees the old file or the new one and never a half-written mix:

```python
import os
def write_atomic(path: str, data: bytes) -> None:
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
```

For full safety after a crash, also fsync the directory that holds the file, so the rename itself is on disk.
"""),
    ("System calls and buffering", r"""
Each system call crosses from your program into the kernel and back. That costs from well under a microsecond to a few microseconds,
plus whatever work the call does. Code that makes one call per small item pays that cost millions of times. Writing a log line with an
unbuffered <code>os.write</code> per line, or reading a socket one byte at a time, can spend most of its time crossing into the kernel.

Python's file objects buffer for you. <code>open(path, "w")</code> collects writes in an 8 KB buffer and issues one
<code>write</code> call when it fills. That is also why output can appear late or be lost if a process is killed: the buffer had not
been flushed. Pass <code>flush=True</code> to <code>print</code>, or set <code>PYTHONUNBUFFERED=1</code>, for logs that must appear at
once, such as a container's stdout.

To see what a program asks the kernel for, run <code>strace -c python job.py</code> on Linux. It counts system calls by type. A job with
four million <code>read</code> calls on a 400 MB file is reading 100 bytes at a time, and a bigger buffer is the fix.
"""),
    ("Reading the failure the OS reports", r"""
A crash with no traceback still leaves evidence. A process killed by a signal exits with 128 plus the signal
number, so 137 is SIGKILL, often the out-of-memory killer, and 143 is SIGTERM. The kernel log, read with <code>dmesg</code> or
<code>journalctl -k</code>, names the process the OOM killer chose and how much memory it held.

Error numbers name the cause. <code>ENOSPC</code> means no space left, which can also mean the disk ran out of inodes while bytes are
still free, after a job created millions of tiny files; <code>df -i</code> shows it. <code>EMFILE</code> is the descriptor limit from
the section above. <code>ECONNREFUSED</code> means nothing listens on that port. <code>ETIMEDOUT</code> means no answer at all, which
often points at a firewall dropping packets.

A short list of tools covers first checks on a Linux box: <code>top</code> or <code>htop</code> for CPU and memory per process,
<code>vmstat 1</code> for swapping and run queue length, <code>iostat -x 1</code> for disk wait, <code>lsof -p PID</code> for open files
and sockets, and <code>/proc/PID/status</code> for a process's resident memory and thread count.
"""),
]

MODULE["interview"] = [
    ("What happens, step by step, when a Linux process forks?", r"""
The kernel creates a new process with a copy of the parent's page tables, file descriptor table, and signal settings, and marks the
shared pages copy-on-write. Both return from <code>fork</code>, the child with 0 and the parent with the child's pid. Pages are copied
only when one side writes. Only the calling thread exists in the child, so locks held by other threads stay locked. Usually the child
then calls <code>exec</code> to load a new program. Mention that Python's reference counting writes to object pages and defeats some of
the sharing.
"""),
    ("A container exits with code 137 and no traceback. What happened and how do you confirm it?", r"""
137 is 128 + 9, so it received SIGKILL, most often from the out-of-memory killer when the container went over its memory limit. Confirm
with the container runtime's status, such as Kubernetes showing <code>OOMKilled</code>, or with the kernel log. Then measure the job's
peak memory against the limit, find what grew, and either fix the growth or raise the limit with a reason. Mention that no
<code>finally</code> blocks ran, so check for half-written outputs.
"""),
    ("Why might a service with 30% average CPU still show 80 ms latency spikes in a container?", r"""
CPU quota throttling. The container's limit is a time budget per 100 ms period, and many threads can spend it early in the period, after
which every thread is paused until the next one. Check <code>nr_throttled</code> in the cgroup's <code>cpu.stat</code>. Fix it by sizing
thread pools to the limit, raising the limit, or removing the CPU limit for latency-sensitive services while keeping a request.
"""),
    ("How do you write a file so readers never see a partial version, even after a crash?", r"""
Write to a temporary file in the same directory, flush and fsync it, then <code>os.replace</code> it over the target, which is an
atomic rename on the same filesystem. Fsync the directory so the rename survives a crash. Readers open either the old file or the new
one. On object storage, which has no rename, write to a new key and publish by updating a pointer or a table snapshot.
"""),
]

MODULE["deeper"].append(("Memory-mapped files and sharing data between processes", r"""
Twenty worker processes that each read the same 4 GB returns matrix into memory use 80 GB. If they map the file instead, the kernel
loads each page once into the page cache and every process sees the same physical pages:

```python
import numpy as np

returns = np.load("returns.npy", mmap_mode="r")   # maps the file, reads nothing yet
window = returns[-20:, :]                         # touches only those pages
```

The kernel reads a page from disk the first time any process touches it, then serves it from memory to all of them. Opening with
<code>mmap_mode="r"</code> also stops a worker from changing shared data by accident, since a write raises an error.

Layout decides how many pages a query touches. Pages are usually 4 KB. Take 5,000 stocks over 2,520 days of float64. Stored with one
row per day, the last 20 days are 20 × 5,000 × 8 bytes = 800 KB in one block. Stored with one row per stock, the same 20 days are 160
bytes at the end of each of 5,000 rows, and each sits in a different page, so the kernel reads about 5,000 pages, or 20 MB, to give you
800 KB. Store the matrix in the order your common queries read it.

Sharing also confuses monitoring. Resident set size counts shared pages in every process that touched them, so 20 workers can
each show 4 GB while the machine uses about 4 GB in total; read the proportional set size, Pss in
<code>/proc/&lt;pid&gt;/smaps_rollup</code>, to split shared pages fairly. And sharing through <code>fork</code> works for NumPy buffers,
but Python objects stop being shared as soon as the child touches them, because changing a reference count writes to the page and
the kernel copies it. Calling <code>gc.freeze()</code> before forking helps a little; a mapped file avoids the problem.
"""))

MODULE["interview"].append(("Twenty worker processes each load the same 4 GB read-only file. How do you avoid using 80 GB?", r"""
Memory-map the file read-only, for example with numpy.load(mmap_mode="r") or the mmap module, so the kernel keeps one copy in the page
cache and maps it into every process. Store it in the order the workers read it so each query touches few pages. When you check the
result, read PSS instead of RSS, because RSS counts shared pages once per process. Avoid relying on fork to share Python objects,
since reference count updates copy their pages; shared memory or a mapped file of plain arrays shares reliably.
"""))

MODULE["deeper"].append(("Waiting on many sockets: blocking I/O, select, and epoll", r"""
A blocking <code>recv</code> puts the thread to sleep until data arrives. That is simple, and it costs one thread per connection, so
10,000 mostly idle client connections need 10,000 threads and their stacks. A non-blocking socket returns at once with
<code>EAGAIN</code> when nothing is ready. The program then asks the kernel which sockets are ready, and serves only those.

The older calls for that question, <code>select</code> and <code>poll</code>, take the whole list of descriptors on every call. Each
call costs time in proportion to the number of connections, even when only one is ready, and <code>select</code> cannot watch
descriptor numbers of 1,024 or above. <code>epoll</code> on Linux, and <code>kqueue</code> on macOS and BSD, keep the list inside the
kernel. You register a socket once, and each wait returns only the ready ones, so the cost follows the number of events.

That is the engine under asyncio. Its event loop uses the <code>selectors</code> module, which picks epoll on Linux. When a coroutine
awaits a socket, the loop registers interest and runs other work. When nothing is runnable, it sleeps in <code>epoll_wait</code> until
the kernel reports a ready socket, then resumes the coroutine that was waiting for it. The same loop written by hand:

```python
import selectors, socket

sel = selectors.DefaultSelector()            # EpollSelector on Linux
srv = socket.create_server(("0.0.0.0", 9000))
srv.setblocking(False)
sel.register(srv, selectors.EVENT_READ)

while True:
    for key, _ in sel.select(timeout=1.0):   # only ready sockets come back
        if key.fileobj is srv:
            conn, _ = srv.accept()
            conn.setblocking(False)
            sel.register(conn, selectors.EVENT_READ)
        else:
            data = key.fileobj.recv(65536)
            if not data:                     # peer closed
                sel.unregister(key.fileobj)
                key.fileobj.close()
```

Regular files do not fit this model. <code>select</code> and <code>poll</code> report a file as always ready, <code>epoll</code> refuses
to register one, and a read from a slow disk blocks the thread either way. So asyncio sends file reads and DNS lookups to a thread pool,
through <code>asyncio.to_thread</code> and <code>loop.getaddrinfo</code>.
"""))

MODULE["deeper"].append(("What a container is, and why PID 1 matters", r"""
A container is an ordinary Linux process with two kinds of fence around it. Namespaces change what it can see: its own process ids,
network interfaces, mount points, and host name. Cgroups limit what it can use: CPU time, memory, and I/O. There is no second kernel,
which is the difference from a virtual machine. So a container starts in milliseconds, and it shares the host's kernel version and its
bugs.

Inside its namespace, the first process gets pid 1, and Linux treats pid 1 differently. The kernel does not apply a signal's default
action to it, so a SIGTERM that would end any other process does nothing unless the program installed a handler. Python installs no
SIGTERM handler by default, so a Python worker running as pid 1 ignores SIGTERM until you add one with the <code>signal</code> module.
Pid 1 also adopts orphaned child processes and must reap them with <code>wait</code>. If it never does, finished children stay in the
process table as zombies.

The shell form of a Dockerfile command adds a second problem. <code>CMD python worker.py</code> runs it under <code>/bin/sh -c</code>,
and in many images the shell stays as pid 1 and does not pass SIGTERM on to Python. <code>docker stop</code> then waits 10 seconds and
sends SIGKILL, and your shutdown code never runs. Kubernetes does the same after its 30-second grace period.

```dockerfile
# shell form: /bin/sh may be pid 1, and Python may never see SIGTERM
CMD python worker.py

# exec form: Python is pid 1 and receives the signal itself
CMD ["python", "worker.py"]
```

Use the exec form and install a SIGTERM handler. If the program starts child processes, also run a small init such as tini, with
<code>docker run --init</code> or as the image's entrypoint. It forwards signals to your program and reaps zombies.
"""))

MODULE["deeper"].append(("Disks: sequential reads, random reads, and IOPS", r"""
Storage has two separate limits: bytes per second, and operations per second, called IOPS. Large sequential reads hit the first.
Small random reads hit the second long before they move many bytes. Rough numbers: a spinning disk does 100 to 200 random reads a
second and about 200 MB/s sequentially. A local NVMe SSD does hundreds of thousands of random reads a second and several GB/s. Cloud
network volumes have limits set by what you provision. An AWS gp3 volume starts at 3,000 IOPS and 125 MB/s, and it also adds a network
round trip to every read.

Suppose a job fetches 1 million random 4 KB rows from that gp3 volume. At 3,000 operations a second it takes 1,000,000 / 3,000 ≈ 333
seconds, about five and a half minutes, to move 4 GB. Read the same 4 GB in order at 125 MB/s and it takes 4,000 / 125 = 32 seconds, ten
times faster for the same bytes. That is why data platforms sort and cluster files by the key they are read by, and
read in large blocks.

To see which limit a job hits, run <code>iostat -x 1</code> and read the columns for the device. <code>r/s</code> is reads per second,
<code>rkB/s</code> is bytes read, <code>r_await</code> is the average milliseconds per read including queueing, and
<code>aqu-sz</code> is the average queue length. If <code>r/s</code> sits flat near the volume's IOPS limit while
<code>r_await</code> climbs, the job is IOPS bound. Bigger reads or a sorted layout help more than a faster CPU. Do not trust
<code>%util</code> on SSDs and network volumes, because they serve many requests at once and can show 100% with capacity to spare.
"""))

MODULE["interview"].append(("How can one asyncio thread serve 10,000 open connections?", r"""
The sockets are non-blocking, and the event loop registers them with epoll on Linux. One call to <code>epoll_wait</code> sleeps until
any of them is ready and returns only the ready ones, so the cost follows the events rather than the connection count. Each coroutine
runs until it awaits a socket that is not ready, then yields to the loop. Mention the limits: CPU work or a blocking call on the loop
thread stalls every connection, regular file reads cannot be watched by epoll, and the descriptor limit must be raised above 10,000.
"""))

MODULE["interview"].append(("Your worker's container always takes 10 seconds to stop, and its shutdown log line never appears. Why?", r"""
It is being killed by SIGKILL after Docker's 10-second grace period, so it never handled SIGTERM. Two usual causes: the Dockerfile uses
the shell form, so <code>/bin/sh</code> is pid 1 and does not forward the signal, or the program is pid 1 with no SIGTERM handler, and
the kernel does not apply the default action to pid 1. Fix it with the exec form, a SIGTERM handler that drains and exits, and an init
such as tini when the program has child processes. Confirm with the exit code: 137 means SIGKILL, 0 or 143 means the signal arrived.
"""))

MODULE["interview"].append(("A backfill on a cloud VM reads at 12 MB/s from a volume rated at 125 MB/s. What do you check?", r"""
Divide the throughput by the read size. At 4 KB per read, 12 MB/s is about 3,000 reads a second, which is the baseline IOPS of a gp3
volume, so the job is limited by operations, not bytes. Confirm with <code>iostat -x</code>: reads per second flat at the limit and
<code>r_await</code> rising. Then read in bigger blocks, sort the work by the storage layout so reads become sequential, add
read-ahead, or provision more IOPS if the access pattern cannot change.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('10-debugging-and-profiling',
     'tracemalloc tracks memory that Python itself allocates.',
     "tracemalloc shows Python memory flat at 300 MB while the process's RSS keeps rising. What can RSS count that tracemalloc does not see?",
     "RSS counts every resident page in the process: native buffers from NumPy, Arrow, or a database driver, memory the allocator has not returned to the OS after fragmentation, thread stacks, and pages of memory-mapped files that were touched. tracemalloc sees only Python's own allocations. So look at native libraries and at mapped files, and remember the OOM killer acts on the total."),
    ('06-python-internals',
     'CPython frees objects by reference counting; every object stores its own count.',
     'Sixteen forked workers only read a 2 GB table of Python objects loaded by the parent, yet memory grows toward 32 GB. Explain how reference counting causes this, and how to avoid it.',
     'Each time a worker reads a Python object, the interpreter changes its reference count, which is stored inside the object. That write touches the page, and the kernel copies the page for that worker. So sixteen workers that only read a 2 GB table of Python objects slowly copy most of it. Store shared data as raw buffers, such as a NumPy array in shared memory, which reading does not modify.'),
]
