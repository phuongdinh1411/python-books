PROBLEM = {
    "id": "p17-average-fine-users-angry",
    "learner_need": "Measure latency so that the slow moments users feel show up in the numbers, and fix their cause.",
    "starting_intuition": "If the average latency is low, the system is fast for everyone.",
    "prerequisite": "You can sort a list of numbers and find the value 99% of the way through it.",
    "hidden_concepts": ["the slowest few requests", "when slow requests happen", "how load tests hide stalls"],
    "expert_terms": ["tail latency", "coordinated omission"],
    "artifact": "A latency report that compares the mean with p50, p99, and p99.9 per minute, names the cause of the slow requests, and shows the numbers after the fix.",
    "extends_from": "p16-backup-takeover",
    "changed_assumption": "The engine is now correct and survives crashes; the complaint is that a few requests are very slow at the worst moments.",
    "modules": ["23-low-latency-basics"],
    "lede": "The gateway dashboard says orders take 24 microseconds on average, and traders say it freezes at the open. Find the numbers that agree with the traders and the cause behind them.",
    "learner_need_prose": (
        "You will be asked to keep services fast for the people using them, and the people notice the worst moments, not the typical ones. A dashboard that shows "
        "only the average can look healthy while one request in two hundred takes a hundred times longer, often during the busiest minutes when it matters most. "
        "Knowing how to measure and fix those moments is a standard question in interviews for trading-systems roles."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that a mean latency of 24 microseconds proves the gateway is fast, so the traders' complaint must come from their own screens or "
        "network, not from the gateway."
    ),
    "prerequisite_prose": (
        "All you need is to sort a list of numbers and find the value that 99% of them are below, which is the 9,900th value in a sorted list of 10,000."
    ),
    "scenario": """
An order gateway's dashboard shows a mean latency of about 24 µs from order received to order sent. Traders say that in the first minute after the open, orders
sometimes take what feels like a few milliseconds. You pull 10,000 latency samples from the open:

<pre><code>9,950 samples at about 12 µs
   50 samples at about 2,500 µs (2.5 ms)</code></pre>

The weekly load test, which sends one order, waits for it to go out, then sends the next, reports a p99.9 of 40 µs and has never shown a millisecond stall.
""",
    "prediction": {
        "prompt": "Before reading on, compute the mean of these samples, and say which single number would best describe what the traders feel.",
        "feedback": """
The mean is (9,950 × 12 + 50 × 2,500) / 10,000 = (119,400 + 125,000) / 10,000 ≈ 24.4 µs, the number on the dashboard. No real order took 24 µs: they took either
about 12 or about 2,500.

The traders feel the slow 50, which are 0.5% of orders. A number that describes them is the latency that 99.9% of orders beat, which here is 2.5 ms. If your
answer said "the mean hides the slow ones; look at a high percentile", you have the main idea.
""",
    },
    "worked_title": "Read the slow end and find when it happens",
    "worked": """
Sort the 10,000 samples. The 5,000th is 12 µs, so p50 is 12 µs. The 9,900th is still 12 µs, so p99 is 12 µs. The 9,990th falls among the slow 50, so p99.9 is
about 2.5 ms. The slow orders are a fraction of a percent, so even p99 misses them; p99.9 is the first number that shows the stall.

Now find when they happen. Split the samples by second: 46 of the 50 slow orders fall between 09:30:00 and 09:30:40. Correlating with the gateway's own logs, each
slow order coincides with a log line written synchronously to disk, and the disk is busy at the open because every service starts logging heavily. When the
disk's queue is full, the write blocks the gateway's thread for about 2.5 ms.

Move logging off the hot thread: the gateway puts log records into a fixed-size in-memory ring, and a separate thread writes them to disk. Rerun the open: p50
stays at 12 µs, p99.9 drops to about 30 µs, and the mean falls to about 12.1 µs. The load test never saw the stall because it sent one order at a time and waited.
During a 2.5 ms stall it sent nothing, so it recorded one slow sample where real traffic would have produced many.
""",
    "expert_name": """
The latency of the slowest requests, usually p99 and above, is called tail latency. Systems that serve people or trading strategies are judged by their tail,
because a user who sends hundreds of requests a minute will hit the slow ones often, and the slow moments usually cluster in the busiest periods.

The load test's blind spot has a name too: coordinated omission. A test that waits for each response before sending the next stops sending exactly when the
system stalls, so it under-counts the requests a stall would have delayed. Fix it by sending on a fixed schedule, say one order every 25 µs, and measuring each
from when it should have been sent.
""",
    "teach_back": (
        "The dashboard showed a mean of about 24 microseconds, a number no real order had: almost all took 12 and a few took 2,500. Sorting the samples showed p99 at "
        "12 and p99.9 at 2.5 ms, which matched the traders' complaint. Splitting by time put the slow orders at the open, and the logs tied them to disk writes on "
        "the gateway's thread. Moving logging to a separate thread brought p99.9 to about 30 microseconds. The load test had missed it because it waited for each "
        "order before sending the next, so it sent almost nothing during a stall. A high percentile needs enough samples to mean anything; p99.9 from 300 samples "
        "is just the slowest one."
    ),
    "diagram": {
        "alt": "A table of the gateway's latency before and after moving logging off the hot thread: mean, p50, p99, and p99.9.",
        "figcaption": "The fix barely changes p50 or p99, and cuts p99.9 from 2.5 ms to 30 µs. Only the tail showed the problem, and only the tail shows the fix.",
        "spec": {
            "archetype": "matrix",
            "title": "Gateway latency at the open, before and after",
            "rows": ["mean", "p50", "p99", "p99.9"],
            "cols": ["Before", "After"],
            "cells": [["24.4 µs", "12.1 µs"], ["12 µs", "12 µs"], ["12 µs", "12 µs"], ["2.5 ms", "30 µs"]],
            "rowTitle": "Statistic",
            "colTitle": "10,000 orders after 09:30",
            "caption": "Synchronous disk logging caused the 50 slow orders.",
        },
    },
    "example": (
        "Suppose a web API's dashboard shows a mean response time of 120 ms, and a customer who loads a page making 30 API calls complains it often takes over two "
        "seconds. If 1% of calls take 2 seconds, the chance that a page with 30 calls avoids all of them is 0.99^30 ≈ 0.74, so about one page load in four hits a "
        "slow call, which the mean of 120 ms gives no hint of."
    ),
    "metaphor": (
        "Judging a service by its mean is like judging a commute by its monthly average. The average says 25 minutes; the day the bridge closes and the trip takes 90 "
        "is the day you miss the meeting. The percentiles are the list of bad days, and the cause of the bad days, the bridge, is what you fix."
    ),
    "test": (
        "Change one condition: the slow orders are spread evenly through the whole day instead of clustered at the open. Predict how that changes the way you would "
        "look for their cause, and what kinds of causes it points to."
    ),
    "campus": (
        "A market-making desk escalates that quotes lag at the open, and the platform team points at a green latency dashboard. You change the dashboard to show p50, "
        "p99, and p99.9 per minute, and p99.9 jumps to milliseconds every morning at 09:30. You trace it to synchronous logging, move logging to a background thread "
        "with a bounded buffer, and the next morning's chart stays flat."
    ),
    "boundary": (
        "Tail percentiles need many samples to be meaningful, and they describe one service. A request that passes through five services feels the sum of their tails, "
        "so a slow end-to-end request can come from small tails in several services added together."
    ),
    "moves": [
        ("judge-latency-by-tail",
         "Judge latency by its tail. The mean of 24.4 µs described no real order, p99 still missed the stall, and only p99.9 per minute showed both how slow the slow "
         "orders were and when they happened."),
    ],
    "trap": """
The tempting response is to make the common path faster, for example by optimizing the order validation code, because that is where most of the time goes on a
typical order. Halving 12 µs to 6 µs would cut the mean from 24.4 to about 18 µs and help none of the 50 orders that waited 2.5 ms. Find what causes the slow
requests, which is usually something occasional such as a disk write, a garbage collection, or a full queue, and remove it from the hot path first.
""",
    "discrimination": {
        "prompt": "10,000 samples: 9,900 at 10 µs and 100 at 1 ms. Give the mean, p50, p99, and p99.9, and say which one changes if you fix the cause of the slow 100.",
        "feedback": """
Mean = (9,900 × 10 + 100 × 1,000) / 10,000 = (99,000 + 100,000) / 10,000 = 19.9 µs. p50 = 10 µs. p99 is the 9,900th value, 10 µs, right at the edge. p99.9 is the
9,990th, 1 ms. Fixing the slow 100 moves the mean and p99.9 and leaves p50 alone, which is why p50 alone can never show a tail problem.
""",
    },
    "transfer": {
        "prompt": "A mobile app's home screen loads in 400 ms on average, but app-store reviews complain it sometimes takes several seconds. Apply this problem's method.",
        "feedback": """
Collect every load time, report p50, p95, and p99 by hour and by device or network type, and find when and where the slow loads cluster, for example on slow
networks or the first launch after an update. Fix that cause, and judge the fix by the high percentile, since the average was never the complaint.
""",
    },
    "practice": {
        "worked": """
A service handles 2,000 requests a second. 0.2% take 50 ms and the rest take 2 ms. Each second, 2,000 × 0.002 = 4 requests are slow. The mean is
0.998 × 2 + 0.002 × 50 = 1.996 + 0.1 ≈ 2.1 ms, which looks fine. p99.9 is 50 ms, which is what four users a second experience.
""",
        "faded": {
            "prompt": "A closed-loop load test sends one request at a time. The service stalls for 10 ms once a second. Real traffic arrives at 5,000 requests a second. The test records one slow request per stall. Finish: how many requests would real traffic have delayed during one stall?",
            "solution": "5,000 a second is 5 per millisecond, so a 10 ms stall delays about 50 real requests, each by up to 10 ms. The closed-loop test records 1 instead of about 50, so its p99.9 understates the stall badly. Send on a fixed schedule to see the other 49.",
        },
        "independent": {
            "prompt": "Design the latency dashboard for an order gateway in four bullet points: what to record, how to store it, what to show, and when to alert.",
            "model": "Record every order's latency in a histogram with log-spaced buckets, which keeps memory fixed and merges across machines. Show p50, p99, p99.9, and max per minute, with sample counts. Alert when p99.9 stays above its target for more than a minute. A good answer stores distributions, not means, and alerts on the tail.",
        },
        "transfer": {
            "prompt": "An online game's server reports an average tick time of 8 ms, and players complain of rubber-banding, short freezes, during big fights. What would you measure?",
            "model": "Measure every tick's duration and look at p99 and the maximum during fights, alongside what happens on those ticks, such as garbage collection, physics spikes, or a full network buffer. Players feel the long ticks, so the average of 8 ms says nothing about a 120 ms tick every few seconds.",
        },
    },
    "quizzes": [
        {
            "q": "9,950 orders take 12 µs and 50 take 2,500 µs. What is the mean, and what does it describe?",
            "options": [
                "About 24.4 µs, a value that no actual order took.",
                "About 12 µs, the time that most orders take.",
                "About 2,500 µs, the time the slow orders take.",
            ],
            "correct": 0,
            "explain": "(9,950 × 12 + 50 × 2,500) / 10,000 ≈ 24.4 µs, which sits between the two groups and matches neither. The typical time is p50, and the slow time is p99.9.",
        },
        {
            "q": "Why does p99 not show the stall in this data?",
            "options": [
                "Only 0.5% of orders are slow, so p99 still lands among the fast ones.",
                "p99 is rounded to the nearest millisecond, which hides microsecond values.",
                "p99 ignores the slowest one percent, which is defined to exclude stalls.",
            ],
            "correct": 0,
            "explain": "p99 is the value 99% of orders beat, and 99.5% of these orders are fast, so p99 is 12 µs. Percentiles are not rounded or redefined to exclude anything; you need p99.9 to reach a 0.5% group.",
        },
        {
            "q": "Why did the weekly load test never show the 2.5 ms stalls?",
            "options": [
                "It waited for each reply, so it sent almost nothing during a stall.",
                "It ran on a test machine with a faster disk, which never fills its write queue at all.",
                "It measured in milliseconds, so 2.5 ms rounded to 2 ms and looked like normal noise.",
            ],
            "correct": 0,
            "explain": "A closed-loop test sends one request per response, so a stall delays one measured request instead of the many real traffic sends; this is coordinated omission. A different disk might also matter, but the method alone hides stalls even on identical hardware.",
        },
        {
            "q": "The slow orders cluster in the first 40 seconds after the open. What kind of cause does that suggest?",
            "options": [
                "Something that struggles under heavy load, such as a busy disk.",
                "Something random in the hardware, such as a memory error that strikes at arbitrary times.",
                "Something in the exchange's network, since every exchange slows its feed at the open.",
            ],
            "correct": 0,
            "explain": "Clustering at peak load points at a resource that saturates under load. Random hardware faults would spread across the day, and the latency measured here is inside the gateway, from received to sent, so the exchange's network is outside it.",
        },
        {
            "q": "Halving the common-path time from 12 µs to 6 µs is proposed. What does it do for the traders' complaint?",
            "options": [
                "Little: it lowers the mean, and the 2.5 ms orders stay just as slow.",
                "A lot: it halves every order's time, including the slow 50 at the open.",
                "Nothing: the mean cannot fall, since the slow orders dominate its value.",
            ],
            "correct": 0,
            "explain": "The slow orders are slow because of the blocking disk write, which the change does not touch, so the traders feel no difference. The mean does fall, from about 24.4 to about 18.4 µs, which is why the change can look good on a dashboard.",
        },
    ],
    "build": {
        "goal": "A latency report that compares the mean with p50, p99, and p99.9, shows when slow requests happen, and shows the numbers after the fix.",
        "steps": [
            "Write a toy handler that takes about 12 µs and, during a simulated busy minute, blocks for 2.5 ms on 0.5% of calls to imitate a disk write.",
            "Drive it on a fixed schedule for two simulated minutes, record every latency with time.perf_counter_ns, and report mean and percentiles per minute.",
            "Move the simulated write to a background thread with a bounded queue, rerun, and report the same numbers.",
            "Run the same handler with a one-at-a-time client and show how its p99.9 understates the stall.",
        ],
        "check": "the per-minute report shows p99.9 in milliseconds during the busy minute before the fix and in microseconds after, and the one-at-a-time client reports a lower p99.9 than the fixed-schedule client.",
        "stretch": "store latencies in a log-bucketed histogram instead of a list and show the percentiles stay within 1% of the exact values.",
        "mine": (
            "Find one latency number reported for a service you know. Write whether it is a mean or a percentile, how many samples it uses, how its load is generated, "
            "and what you would add so the slow moments show."
        ),
        "rubric": [
            ("Percentiles are reported", "Each minute shows p50, p99, p99.9, and the sample count."),
            ("Time is split", "The report shows when the slow requests happen as well as how many."),
            ("The fix is judged by the tail", "Success is p99.9 dropping, with the mean noted only beside it."),
            ("The load method is tested", "The one-at-a-time client is shown to hide the stall."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a report that shows the mean before and after the fix, which improves by half and never shows the 2.5 ms orders.",
        "repair": "if p99.9 does not move after the fix, check that the slow path has left the measured thread, and that you have enough samples in the busy minute.",
    },
}

PROBLEM["deeper"] = [
    ("Why latency climbs near full load", r"""
Queueing theory explains a pattern that surprises many teams: latency stays flat as load rises and then shoots up. In the simplest queue
model, with random arrivals and one server, the average wait in the queue is the service time multiplied by ρ / (1 - ρ), where ρ is how
busy the server is. At 50% busy the wait equals one service time. At 80% it is four service times. At 90% it is nine, and at 95% it is
nineteen.

Real systems are more complex, and the shape still holds. A service that answers in 2 ms at half load can answer in 20 ms at 90% load
without any code change, and the tail grows faster than the average. Keep latency-sensitive services well below full use at peak, and
measure peak in short windows, since a one-minute burst at 95% is hidden in an hourly average of 60%.
"""),
    ("Targets that match what users feel", r"""
Write the target as a percentile over a window, such as "99% of order checks complete within 50 µs over each 5-minute window". A
service-level objective like this, with an agreed share of windows allowed to miss, gives the team an error budget. When the budget is
used up, reliability work comes before new features.

Measure per user as well as overall. A system can meet its p99 overall while one strategy, whose requests hit a slow path, sees a p50 of
10 ms. Break the histogram down by caller and by request type. To find causes, attach a trace id to the slowest requests and keep their
detailed timing, then line them up with events such as garbage collection, cache misses, compactions, and deploys.
"""),
]

PROBLEM["interview"] = [
    ("Why does latency rise sharply as a service approaches full use?", r"""
Requests arrive unevenly, so as the server gets busier the chance that a new request finds others ahead of it rises steeply. In a simple
queue the wait grows with ρ / (1 - ρ), so going from 80% to 90% busy more than doubles it. Keep headroom at peak, shed or defer low
priority work under load, and watch short-window utilization.
"""),
    ("How would you set a latency target for an internal pricing service?", r"""
Start from what callers need, such as a strategy's decision deadline. Express it as a percentile over a short window, for example p99
under 5 ms per minute, with an allowed share of bad windows per month. Measure it with histograms merged across instances, not
averaged percentiles, and break it down by caller so a single unhappy client is visible.
"""),
    ("Your load test shows p99 of 1 ms, but production shows 15 ms. What might the load test be missing?", r"""
Coordinated omission, if the test waits for each response before sending the next. Also production's burstiness, since a steady test
rate hides queueing at peaks; real data sizes and cache misses; background work such as garbage collection, compaction, and logging; and
noisy neighbours. Send on a fixed schedule, replay recorded production traffic, and run long enough to include background events.
"""),
]

PROBLEM["interview"].append(('How do you run a load test that does not hide latency the way a closed loop does?', r"""
Send requests on a fixed schedule, an open loop, instead of waiting for each reply before sending the next. Measure each request's latency
from its scheduled send time, so a stall counts against every request that should have been sent during it. Tools such as wrk2 and k6's
constant-arrival-rate executor do this. Run several rates up to and past expected peak, record full histograms, and report p99 and p99.9 at
each rate, since the knee of that curve tells you how much headroom is left.
"""))

PROBLEM["recall"] = [
    'Compute the mean latency of 9,950 orders at 12 µs and 50 at 2,500 µs, and say why it describes no real order.',
    'Why does p99 hide this stall, and which percentile shows it?',
    'What is coordinated omission, and how did the weekly load test fall into it?',
]
