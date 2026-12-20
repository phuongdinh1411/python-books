MODULE = {
    "id": "23-low-latency-basics",
    "lede": "Explain where the microseconds go on a hot path, which hardware and software effects dominate, and how to measure latency so the slow cases cannot hide.",
    "diagram": {
        "alt": "A latency distribution with most requests near 12 microseconds and a long tail; markers show p50 at 12 microseconds, p99 at 12, and p99.9 at 3 milliseconds.",
        "figcaption": "Most requests are fast and a few are very slow. The mean of 29.9 microseconds describes no real request; the percentiles describe what users feel.",
        "spec": {
            "archetype": "curve",
            "title": "Latency of 1,000 risk checks",
            "xlabel": "latency (log scale)",
            "ylabel": "number of requests",
            "shape": "gauss",
            "points": [
                {"x": 0.3, "y": 0.9, "label": "p50 = 12 µs"},
                {"x": 0.5, "y": 0.45, "label": "mean = 29.9 µs"},
                {"x": 0.9, "y": 0.1, "label": "p99.9 = 3 ms"},
            ],
            "caption": "994 requests at 12 µs and 6 at 3 ms: the mean hides the six that hurt.",
        },
    },
    "example": (
        "Suppose a pre-trade risk check takes 12 microseconds on 994 of every 1,000 orders and 3 milliseconds on the other 6, when a garbage collection or "
        "a cache miss storm hits. The mean is 29.9 microseconds, which looks fine on a dashboard. But a market maker sends thousands of orders a second, so "
        "several orders every second wait 3 milliseconds, and those are often the ones sent during the busiest, most profitable moments."
    ),
    "metaphor": (
        "Latency on a hot path is like a commute through a city. Most days the trip takes 20 minutes, and the average over a month says 24. The number "
        "that decides whether you miss the meeting is the one day a bridge closes and it takes 90. Planning by the average is how people end up late at "
        "the moments that matter."
    ),
    "test": (
        "Change one condition: the load test sends each order only after the previous one returns. Predict what happens to the measured p99.9 when the "
        "engine stalls for 3 ms, compared with a test that sends orders on a fixed schedule."
    ),
    "grid": [
        ("Why do traders complain about lag when the average latency looks fine?",
         ["Averages hide the rare slow requests that hurt the most.",
          "A few causes produce most of the slow requests."]),
        ("Budget latency hop by hop and remove whatever is slow and unpredictable.",
         ["Memory access, allocation, system calls, and the network all cost time.",
          "Predictable code is often worth more than slightly faster code."]),
        ("Cache lines, memory allocation, system calls, context switches, and percentiles.",
         ["A cache line is the 64-byte block the CPU moves at once.",
          "A percentile says how slow the worst share of requests is."]),
        ("Report p50, p99, and p99.9 instead of the mean.",
         ["p99 is the latency that 99% of requests beat.",
          "You need thousands of samples before p99.9 means anything."]),
        ("994 checks at 12 µs and 6 at 3 ms.",
         ["The mean is (994 × 12 + 6 × 3,000) / 1,000 = 29.9 µs.",
          "The p50 and p99 are 12 µs, and p99.9 is 3 ms."]),
        ("Microsecond tricks matter only where microseconds matter.",
         ["Pinning and kernel bypass help a trading path, not a nightly report.",
          "Python code on a microsecond path is usually the wrong choice."]),
    ],
    "teach_back": (
        "On a fast trading path, the delays come from memory, allocation, the operating system, and the network. Reading from main memory costs about 100 "
        "nanoseconds, a hundred times an L1 cache hit; a system call or a thread switch costs a microsecond or more; creating objects invites garbage "
        "collection pauses. So hot paths keep data packed together, allocate nothing in steady state, avoid system calls, and pin threads to cores. You "
        "measure with percentiles, because 994 requests at 12 microseconds and 6 at 3 milliseconds average 29.9, a number that describes nobody. Most of "
        "this does not apply to research jobs and reports, where throughput matters and milliseconds are invisible."
    ),
    "core": [
        ("Where the time goes", """
Rough costs to keep in your head: an L1 cache hit is about 1 ns, an L3 hit about 15 ns, a main-memory access about 100 ns, a system call around 100 ns to
1 µs, a context switch a few microseconds, a network hop in one rack a few microseconds, and a kernel UDP send or receive several microseconds. Software
tick-to-trade at a fast firm is in single-digit to tens of microseconds, and FPGA paths go below one.

So the budget on a hot path is dominated by what you touch and what you wait for. Walking a linked list of 1,000 nodes scattered in memory can cost 1,000
cache misses, about 100 µs; walking an array of the same values costs a few microseconds because the CPU prefetches the next lines. Two threads writing
different counters that sit on the same 64-byte cache line make the line bounce between cores, called false sharing; padding each counter to its own line
fixes it.
"""),
        ("Removing unpredictable delays", """
Low-latency systems care about the worst cases as much as the typical one, so they remove sources of rare long pauses. They allocate memory up front, in
object pools and ring buffers, so the steady state creates nothing and no garbage collector or general allocator runs. They pin hot threads to dedicated
cores that the operating system does not schedule anything else on, and they busy-poll queues and network cards instead of sleeping, trading a burned core
for no wake-up delay.

They also skip the kernel. Kernel-bypass networking libraries read packets straight from the network card into user space, avoiding system calls and
copies, which cuts a receive from several microseconds to around one. And they warm up: the first run of any path is slow because caches are cold and
branches are unpredicted, so systems send dummy traffic through the path before the market opens.
"""),
        ("Measuring latency honestly", """
Record every latency in a histogram, not a running mean, and report p50, p99, and p99.9 side by side. A histogram with log-spaced buckets, as in
HdrHistogram, keeps a fixed small error at every scale and can be merged across machines by adding counts. Check the sample size: a p99.9 from 300
samples is one request.

Watch for coordinated omission. A load generator that waits for each response before sending the next one stops sending exactly when the system stalls,
so a 3 ms stall delays one measured request instead of the dozens that real traffic would have sent during it. Send on a fixed schedule and measure from
when each request should have been sent. And for end-to-end numbers, measure at the network card with hardware timestamps, because timestamps inside your
own code miss the time spent in the kernel and the queue.
"""),
    ],
    "small_case": """
A risk check is measured 1,000 times: 994 take 12 µs and 6 take 3,000 µs.

Mean = (994 × 12 + 6 × 3,000) / 1,000 = (11,928 + 18,000) / 1,000 = 29.9 µs.

Sort the samples. The 500th is 12 µs, so p50 = 12 µs. The 990th is still 12 µs, so p99 = 12 µs. The 999th is 3,000 µs, so p99.9 = 3 ms.

Now count harm. At 5,000 orders a second, 0.6% of orders is 30 orders a second waiting 3 ms each. Halving the typical 12 µs to 6 µs would move the mean
from 29.9 to about 24 µs and help none of those 30. Finding and removing the cause of the 3 ms stalls, often a garbage collection, a page fault, or a log
call that blocks on disk, helps all of them.
""",
    "campus": (
        "Traders on a market-making desk say quotes lag during the first minute after the open, and the latency dashboard shows a mean of 18 µs all morning. "
        "You switch the dashboard to percentiles per minute and see p99.9 jump to 4 ms at 09:30. A memory profile shows the quote engine creating a new "
        "Python dict per update, so the garbage collector runs in bursts exactly when update rates peak. Reusing preallocated objects brings p99.9 down to 60 µs."
    ),
    "boundary": (
        "These techniques fit paths where microseconds change outcomes, such as quoting and order routing. For research platforms and batch jobs, throughput "
        "and correctness dominate, and pinning cores or busy-polling there wastes hardware without changing anything anyone notices."
    ),
    "trap": """
The tempting habit is to optimize the average: make the typical request faster and report the new mean. It is tempting because the mean is one number,
it moves when you improve the common path, and dashboards show it by default.

The small case shows the miss. Halving the 12 µs path takes the mean from 29.9 to about 24 µs, a 20% improvement on paper, while the 30 orders a second that
wait 3 ms are untouched. Traders keep complaining, and the team cannot explain why the numbers improved and nothing felt better.

The repair is to make the high percentiles the target: report p99 and p99.9 per minute, find when the slow samples happen, and fix their cause before
shaving the typical path.
""",
    "moves": [
        ("judge-latency-by-tail",
         "Judge latency by its tail. The 29.9 µs mean described no real request, while p99.9 showed the 3 ms stalls that cost the desk money, and splitting it by "
         "minute showed they happened at the open."),
        ("measure-before-tuning",
         "Measure where the time goes first. A memory profile of the quote engine at the open pointed at dict allocation per update, which no amount of shaving "
         "the arithmetic would have found."),
    ],
    "recall": [
        "Roughly how much slower is a main-memory access than an L1 cache hit?",
        "What is false sharing, and how do you fix it?",
        "What is coordinated omission, and how does a load generator avoid it?",
    ],
    "show": (
        "Write a Python benchmark that measures 100,000 calls of a small function, stores every latency, and prints the mean, p50, p99, and p99.9. Add a rare "
        "pause, such as allocating a large list every 500 calls, and show how each statistic changes."
    ),
    "practice": {
        "worked": """
An engine processes 100,000 messages a second, and a closed-loop load test measures p99.9 at 40 µs. During the test the engine stalls once for 5 ms.
The closed-loop client was waiting for one reply, so it recorded one slow sample. Real traffic at 100,000 a second would have sent about 0.005 × 100,000 =
500 messages during the stall, each delayed by up to 5 ms. An open-loop test that sends on schedule records those 500, and the p99.9 rises to milliseconds.
""",
        "faded": {
            "prompt": """
Two threads each increment their own counter 100 million times. The counters are adjacent fields in one object, 8 bytes apart. The run takes 3 times longer
than with one thread. The cause is that both counters share one 64-byte cache line. Finish the explanation and give the fix.
""",
            "solution": """
Each write by one core invalidates the line in the other core's cache, so the line moves back and forth between cores on almost every increment. Pad each
counter to its own 64-byte line, for example with unused fields between them or alignment to 64 bytes, or keep per-thread counters in separate objects and
add them at the end.
""",
        },
        "independent": {
            "prompt": """
A gateway's latency histogram shows p50 = 8 µs, p99 = 15 µs, and p99.9 = 2.1 ms, and the slow samples cluster every 10 seconds. Name two likely causes and
how you would confirm each.
""",
            "model": """
A periodic task such as a log flush or a metrics export that blocks the hot thread, confirmed by correlating slow samples with that task's timer; or a garbage
collection on a regular cycle, confirmed with GC logs or allocation profiling. A good answer uses the 10-second pattern as evidence of something scheduled.
""",
        },
        "transfer": {
            "prompt": """
An online shop's product pages have a mean load time of 300 ms and a p99 of 6 seconds. Which ideas from this module apply, and why does the tail matter for
the business?
""",
            "model": """
The same percentile reasoning applies: the mean hides the 1% of page loads that take 6 seconds, and those users are often the ones on a large basket or a slow
network who were about to buy. A user who loads 20 pages in a session is likely to hit the p99 at least once, so the tail decides how most sessions feel.
""",
        },
    },
    "quizzes": [
        {
            "q": "994 requests take 12 µs and 6 take 3 ms. Which number best describes what the slowest users feel?",
            "options": [
                "The p99.9 of 3 ms, since it shows the latency of the worst one in a thousand.",
                "The mean of 29.9 µs, since it weights every single request in the sample equally.",
                "The p99 of 12 µs, since it already covers the slowest one percent of requests.",
            ],
            "correct": 0,
            "explain": "The six slow requests are 0.6% of the sample, so p99 still lands on 12 µs and only p99.9 reaches them. The mean mixes the two groups into a value no request had.",
        },
        {
            "q": "Two threads update separate counters and run slower together than one thread alone. What is the likely cause?",
            "options": [
                "The counters share a 64-byte cache line, so each write invalidates the other core's copy.",
                "The counters are protected by the GIL, so only one thread can run at any one time.",
                "The counters overflow at a billion, so the CPU must switch to slower big integers.",
            ],
            "correct": 0,
            "explain": "False sharing makes independent writes contend for one cache line. The question describes separate counters on separate cores in native code, so the GIL is not involved, and 64-bit counters do not overflow at a billion.",
        },
        {
            "q": "A closed-loop load test reports p99.9 of 40 µs, yet the engine stalled for 5 ms during the test. Why does the test miss it?",
            "options": [
                "The client waited for each reply, so the stall delayed one sample instead of the hundreds real traffic sends.",
                "The client measured in microseconds, so a 5 ms stall overflowed the timer and was dropped from the results.",
                "The client ran on another machine, so the network hid the stall inside its own round-trip time.",
            ],
            "correct": 0,
            "explain": "This is coordinated omission: the generator slows down exactly when the system does. Sending on a fixed schedule records every request that would have waited. Timer overflow and network delay are not what hides the stall here.",
        },
        {
            "q": "Why do low-latency systems allocate objects up front instead of creating them per message?",
            "options": [
                "Allocation in steady state triggers allocator work and garbage collection at unpredictable moments.",
                "Objects created per message use more memory, so the machine runs out of RAM within minutes.",
                "Objects created up front are always faster to read, since they never leave the CPU registers.",
            ],
            "correct": 0,
            "explain": "The cost of allocation shows up as rare, long pauses, which are what high percentiles measure. Per-message objects are usually freed, so memory need not run out. Preallocated objects still live in memory, not registers; their benefit is predictability.",
        },
        {
            "q": "Which technique cuts a network receive from several microseconds to about one?",
            "options": [
                "Kernel bypass, reading packets from the card into user space without system calls.",
                "TCP_NODELAY, which removes the delay Nagle's algorithm adds to each received packet.",
                "Larger socket buffers, which let the kernel accept packets faster than the card sends.",
            ],
            "correct": 0,
            "explain": "Bypass skips the kernel's network stack and the copy into kernel memory. TCP_NODELAY affects sending small writes, not receiving. Bigger buffers prevent drops under bursts but do not make each receive faster.",
        },
    ],
    "build": {
        "goal": "A latency measurement tool in Python that records every sample, reports percentiles, and shows how a closed-loop test hides stalls.",
        "steps": [
            "Write a function under test that takes about 10 µs and, once every 1,000 calls, sleeps 3 ms to simulate a stall.",
            "Call it 100,000 times in a closed loop, record each latency with <code>time.perf_counter_ns</code>, and print mean, p50, p99, p99.9, and max.",
            "Simulate an open-loop test: schedule calls every 20 µs, and measure each latency from its scheduled start, not its actual start.",
            "Write both sets of percentiles side by side and explain the difference in two sentences.",
        ],
        "check": "the closed-loop p99.9 understates the stall compared with the open-loop p99.9, and your explanation names coordinated omission.",
        "stretch": "store latencies in a log-bucketed histogram instead of a list, and show the percentiles stay within 1% of the exact values.",
        "mine": (
            "Find one latency number your team reports, such as an API's response time. Write whether it is a mean or a percentile, how many samples it uses, and "
            "how the load is generated, and propose one change that would make it more honest."
        ),
        "rubric": [
            ("Every sample is kept", "Percentiles come from all samples or a histogram, never a running mean."),
            ("Percentiles are reported", "The output shows p50, p99, p99.9, and max."),
            ("Open and closed loops differ", "The open-loop test shows the stall that the closed loop hides."),
            ("Your note is concrete", "It names the statistic, the sample size, and the load method."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a benchmark that prints only the mean of 100,000 calls, which shows the stall as a small bump and hides how bad it is.",
        "repair": "if both tests show the same p99.9, check that the open-loop version measures from the scheduled time and keeps scheduling during the stall.",
    },
    "glossary": [
        ("Latency", "How long one operation takes, from request to response."),
        ("Percentile", "The value a given share of samples falls below; p99 is beaten by 99% of samples."),
        ("Tail latency", "The latency of the slowest requests, usually p99 and above."),
        ("Cache line", "The 64-byte block of memory the CPU moves between memory and its caches at once."),
        ("False sharing", "Slowdown when threads write different variables that sit on the same cache line."),
        ("Coordinated omission", "A measurement error where a load generator sends less while the system is slow, hiding the slow period."),
        ("Kernel bypass", "Reading and writing network packets directly from user space, skipping the operating system's network stack."),
    ],
}

MODULE["deeper"] = [
    ("Lay data out for the cache", r"""
The CPU reads memory in 64-byte cache lines and guesses which lines you will want next. Code that walks memory in order gets the next
line before it asks. Code that jumps around waits about 100 ns for each miss. So the layout of your data often matters more than the
number of instructions.

Compare two layouts for a million orders. An array of structures stores each order's fields together: id, price, quantity, side, time,
and flags, maybe 48 bytes. A loop that sums quantities reads every line and uses 8 bytes of each 48. A structure of arrays keeps one
array per field, so the same loop reads only the quantity array, eight values per cache line, and the hardware prefetcher keeps it fed.
That is the column-store idea from Module 15 applied inside one process.

Two more effects show up in interviews. Branch prediction: a branch that goes the same way most of the time is nearly free, and one
that is random costs around 15 cycles each time it is mispredicted. Virtual memory: each page needs a translation, cached in a small TLB.
A large table spread over many 4 KB pages misses the TLB often, and huge pages of 2 MB cut those misses. On machines with two CPU
sockets, memory attached to the other socket is slower to reach, so hot threads and their memory are kept on the same socket.
"""),
    ("Passing messages between threads", r"""
A hot path is often a chain of threads: one reads the network, one decodes, one runs the strategy, one sends orders. They hand work
along through queues, and a general queue with a lock and a condition variable costs microseconds per handoff when a thread has to wake.

The usual replacement is a single-producer single-consumer ring buffer. It is a fixed array with a write index owned by the producer and
a read index owned by the consumer. Because each index has one writer, no lock is needed, only careful ordering of memory writes so the
consumer never sees an index before the data it points to. The consumer spins on the write index instead of sleeping. The LMAX
Disruptor made this design well known, and it also batches: a consumer that falls behind reads every waiting item in one pass, which
lets it catch up.

Keep the two indexes on different cache lines, or every write by the producer evicts the consumer's line, the false sharing problem
from earlier in this module. In Python you cannot build a useful lock-free ring, but you should be able to describe one and say why it
beats a locked queue.
"""),
    ("Python and the hot path", r"""
Python is rarely on the microsecond path at a trading firm. A Python function call costs tens of nanoseconds, a dict lookup about as
much, and every intermediate value is a heap object. A strategy loop written in pure Python lands in the tens of microseconds at best,
with garbage collection pauses on top. Firms use C++, Rust, Java, or FPGAs for the tick-to-trade path, and Python for research,
configuration, monitoring, and the slower control paths.

Where Python does sit in a latency-sensitive loop, such as a feed recorder or a risk monitor that must keep up, the same principles
apply at a larger scale. Allocate up front and reuse buffers. Use NumPy arrays and <code>struct.unpack_from</code> on a preallocated
<code>bytearray</code> instead of building objects per message. Call <code>gc.freeze()</code> after start-up and consider disabling the
cyclic collector during the session with <code>gc.disable()</code>, running <code>gc.collect()</code> at quiet moments. Measure with
<code>time.perf_counter_ns()</code>, which itself costs tens of nanoseconds per call, so time batches rather than single operations.
"""),
    ("Where a packet spends its time", r"""
A market data packet goes through several stages before your code sees it. The network card receives it and may wait a few
microseconds to batch interrupts. The kernel's network stack processes it and copies it into the socket buffer. Your thread wakes up, if
it was sleeping, and copies it again with <code>recv</code>. Each stage adds microseconds and, worse, adds variation.

Teams remove the stages one by one. They turn off interrupt batching on the card for latency-sensitive traffic. They busy-poll the
socket so no wake-up is needed. They move to kernel bypass, where a library such as DPDK, or a vendor's stack for its own cards, maps the
card's receive ring into the application and the thread polls it directly. They read hardware timestamps from the card to measure
arrival time without software delay.

Distance still wins over all of that. Firms put servers in the exchange's data centre, called colocation, so the wire to the matching
engine is metres long. Between Chicago and New Jersey, the straightest fibre routes have a round trip of about 13 ms, while microwave
links, which travel in a straighter line through air, have brought it down to about 8 ms.
"""),
    ("Why the tail gets worse with fan-out", r"""
A request that calls one service sees that service's p99 latency one time in a hundred. A request that calls 100 services in parallel
and waits for all of them is slow whenever any one of them is slow. The chance that all 100 come back faster than their own p99 is
0.99^100, about 37%. So nearly two thirds of the fanned-out requests see at least one p99 response, and the service's p99 becomes the
caller's median.

This matters for research platforms as much as for trading. A simulation that reads 500 Parquet files from object storage in parallel
finishes when the slowest read finishes. Two techniques help. Hedged requests send a second copy of a request that has not answered
by, say, the p95 time and take whichever answer comes first, which cuts the tail for a few percent of extra load. Reducing fan-out,
for example by reading fewer, larger files, removes slow chances altogether.

When you set a latency target for a system with fan-out, set it on the components at a much higher percentile than the target for the
whole request.
"""),
    ("A histogram you can write in an interview", r"""
HdrHistogram keeps counts in buckets whose width grows with the value, so the relative error is the same at 10 µs and at 10 ms. A
simple version uses logarithmic buckets with 1% width:

```python
import math

class LogHistogram:
    def __init__(self, precision: float = 0.01):
        self.base, self.counts, self.n = 1 + precision, {}, 0

    def record(self, value_ns: int) -> None:
        b = int(math.log(max(value_ns, 1), self.base))
        self.counts[b] = self.counts.get(b, 0) + 1
        self.n += 1

    def percentile(self, p: float) -> float:
        target, seen = math.ceil(p / 100 * self.n), 0
        for b in sorted(self.counts):
            seen += self.counts[b]
            if seen >= target:
                return self.base ** (b + 1)      # upper edge of the bucket
        return float("nan")

    def merge(self, other: "LogHistogram") -> None:
        for b, c in other.counts.items():
            self.counts[b] = self.counts.get(b, 0) + c
        self.n += other.n
```

Run the small case through it: 994 samples of 12,000 ns and 6 of 3,000,000 ns give a p50 and p99 of about 12.0 µs and a p99.9 of about
3.0 ms, each within 1%, while storing two buckets instead of a thousand samples. Merging adds counts, so you can combine histograms
from many machines and still read correct percentiles. You cannot do that with percentiles themselves: the average of ten machines'
p99 values is not the fleet's p99.
"""),
]

MODULE["interview"] = [
    ("Our order path has a p50 of 8 µs and a p99.9 of 2 ms. Where do you look for the 2 ms?", r"""
Something that happens rarely and stops the thread: garbage collection or allocator work, a page fault on memory touched for the first
time, a log call that hits a full buffer or a disk, a lock shared with a slower thread, the OS scheduling another task on the core, a
CPU frequency change, or a lost packet with a retransmit. Correlate the slow samples with GC logs, page fault counters, and context
switch counts. Then pin and isolate the core, preallocate and pre-touch memory, move logging off the hot thread, and warm up the path.
"""),
    ("What is false sharing and how do you fix it?", r"""
Two threads write different variables that happen to sit on the same 64-byte cache line. Each write invalidates the line in the other
core's cache, so it bounces between cores and both threads slow down, even though they share no data. Fix it by padding or aligning
each hot variable to its own cache line, or by giving each thread its own copy and combining them later.
"""),
    ("Why is the average of p99s from ten servers not the fleet's p99?", r"""
Percentiles do not combine by averaging, because each server's distribution and request count differ. A server with few requests and a
bad tail affects the fleet's p99 differently from a busy one. Collect histograms, merge them by adding bucket counts, and compute the
percentile from the merged histogram.
"""),
    ("A service calls 50 back ends in parallel for each request. Each has a p99 of 10 ms. What do you expect?", r"""
The chance that all 50 are under their p99 is 0.99^50, about 60%, so roughly 40% of requests wait for at least one tail response, and
the caller's p60 or so is already near 10 ms. Reduce fan-out, set back-end targets at p99.9 or higher, add hedged requests after a
short delay, and set a timeout with a partial answer if the product allows it.
"""),
]

MODULE["deeper"].append(("Logging on the hot path", r"""
Logging causes many of the latency spikes in trading code. It formats a string, takes a lock, and may write to a file,
and any one of those can stall. On one laptop with CPython 3.15, these lines cost, per call:

```python
log.info("sent %s", order)       # FileHandler at INFO: about 7.7 µs
log.debug(f"sent {order}")       # DEBUG disabled, f-string: about 0.45 µs
log.debug("sent %s", order)      # DEBUG disabled, lazy args: about 0.08 µs
```

The f-string builds the text before <code>debug</code> can check the level, so even a disabled line costs over five times as much as
the lazy form. Use <code>%s</code> arguments, or guard expensive messages with <code>log.isEnabledFor(logging.DEBUG)</code>.

A <code>QueueHandler</code> moves the file write to a listener thread, but it measured about 4.5 µs per call, because it formats the
record before putting it on the queue. For the order path, record raw fields and build the text somewhere else:

```python
import collections, time

events = collections.deque(maxlen=1_000_000)     # bounded; drops the oldest when full

def on_order_sent(order_id: int, qty: int, px_ticks: int) -> None:
    events.append((time.time_ns(), order_id, qty, px_ticks))   # about 0.07 µs
```

A background thread pops tuples and writes formatted lines in large batches. A deque with <code>maxlen</code> drops old
entries without telling anyone, which suits debugging context and is wrong for an audit trail; for audit records, use a bounded queue,
count drops, and alarm on them. The writer thread still competes for the GIL, so under a strict latency target, move the writer to a separate process
and pass it records through a pipe or shared memory. Your numbers will differ by machine, so measure them in your own environment with the same
timing harness you use for the order path.
"""))

MODULE["interview"].append(("The order path logs every order with the logging module. What does it cost and what would you change?", r"""
Each call formats a string, takes the handler's lock, and writes, which costs microseconds on a good day and milliseconds when the disk
or a lock stalls, and it shows up in the tail. Use lazy %s arguments so disabled levels cost almost nothing. On the hot path, append raw
fields to a bounded in-memory buffer and let another thread or process format and write them in batches. Count anything dropped, keep
audit records on a path that cannot drop, and measure the before and after with a latency histogram, not an average.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('12-python-concurrency',
     'Under the GIL, only one thread runs Python code at a time, and threads hand the lock back and forth.',
     'Why do low-latency Python services often run the hot path on one thread, and what do they move off it?',
     'One thread with no locks has no lock waits, no GIL hand-offs, and no context switches in the hot path, which keeps the tail short and predictable. Logging, metrics, disk writes, and anything that may block move to other threads or processes through a bounded queue. Garbage collection pauses are another tail source, so allocate up front and consider <code>gc.freeze()</code> after start-up.'),
    ('13-networking',
     "Nagle's algorithm can hold small TCP writes for tens of milliseconds.",
     "How would a latency histogram show that Nagle's algorithm is delaying some orders, and how do you prove the fix?",
     'The median stays at microseconds, because most writes leave at once, while p99 or p99.9 jumps to around 40 ms, the delayed-acknowledgement timer. A bimodal histogram with a second peak at a round number of milliseconds points at a timer, not slow code. Setting <code>TCP_NODELAY</code> removes the second peak, and the histogram before and after is your evidence.'),
]
