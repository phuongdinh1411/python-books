"""Interactive labs. Each lab is a small calculator with a point: a scenario,
steps to try, an interpretation of the output, and where the model misleads.
Formulas are JavaScript expressions over the input ids."""

LABS = [
    {
        "id": "spread-cost",
        "module": "20-orders-and-the-book",
        "title": "What crossing the spread costs",
        "description": "Turn a quoted spread into a cost per trade and per year.",
        "scenario": "A strategy buys and sells 2,000 shares of a stock about 40 times a day. Each time it crosses the spread, it pays half the spread on the way in and half on the way out.",
        "experiment": [
            "Run the defaults: a 1 cent spread on a $50 stock.",
            "Widen the spread to 5 cents, which is common in a smaller stock, and run it again.",
            "Halve the trades per day and see whether the yearly cost halves too.",
        ],
        "metaphor": "Crossing the spread is like a currency exchange booth: you buy euros a little above the middle rate and sell them back a little below it, so a round trip always loses the gap.",
        "insight": "The cost in basis points tells you how much edge each trade needs before it makes money. If your signal expects 2 bps per trade and the spread costs 2 bps, you are working for the market maker.",
        "tryNext": [
            "Find the spread at which the yearly cost passes $500,000.",
            "Set the price to $5 and keep a 1 cent spread. The basis-point cost jumps tenfold, which is why low-priced stocks are expensive to trade.",
        ],
        "reflectionPrompts": [
            "Why does the cost in basis points depend on price when the spread in cents does not change?",
            "When would a strategy post passive orders instead of crossing, and what does it risk by waiting?",
        ],
        "realWorld": "Execution desks report every strategy's cost in basis points of traded value. A research simulation that ignores this number will overstate profit for any strategy that trades often.",
        "inputs": [
            {"id": "spread", "label": "Quoted spread", "unit": "cents", "min": 0.01, "max": 100, "value": 1, "step": 0.01},
            {"id": "price", "label": "Share price", "unit": "$", "min": 0.5, "max": 5000, "value": 50, "step": 0.01},
            {"id": "shares", "label": "Shares per trade", "unit": "", "min": 1, "max": 1000000, "value": 2000, "step": 1},
            {"id": "trades", "label": "Round trips per day", "unit": "", "min": 0, "max": 10000, "value": 40, "step": 1},
        ],
        "outputs": [
            {"label": "Cost per round trip", "formula": "spread / 100 * shares", "unit": "$", "digits": 2},
            {"label": "Cost as basis points of traded value", "formula": "(spread / 100) / price * 10000 / 2", "unit": "bps per side", "digits": 2},
            {"label": "Cost per year (252 days)", "formula": "spread / 100 * shares * trades * 252", "unit": "$", "digits": 0},
        ],
    },
    {
        "id": "amdahl",
        "module": "10-debugging-and-profiling",
        "title": "How much faster can the whole job get?",
        "description": "Amdahl's law: the speedup of a job when you speed up one part of it.",
        "scenario": "A nightly feature job takes 40 minutes. You can make one stage faster, and you want to know if it is worth a week of work.",
        "experiment": [
            "Run the defaults: the stage is 80% of the job and you make it 4 times faster.",
            "Keep the share at 80% and raise the stage speedup to 100. Watch the total flatten out.",
            "Drop the share to 30% and see how little even a big stage speedup gives.",
        ],
        "metaphor": "Speeding up one stage is like widening one road on a commute. If most of your drive is on that road, you save a lot. If it is a short stretch, the rest of the route still sets your arrival time.",
        "insight": "The part you do not speed up sets a ceiling. With 80% optimized, the job can never get more than 5 times faster, because the other 20% still takes 8 of the 40 minutes.",
        "tryNext": [
            "Find the stage share needed for a 10 times total speedup with an infinitely fast stage.",
            "Compare a 2 times speedup on 90% of the job with a 10 times speedup on 50%. Say which you would pick before you run it.",
        ],
        "reflectionPrompts": [
            "Why must you measure the stage share before you choose what to optimize?",
            "What happens to the ceiling when the job runs on more data and a different stage starts to dominate?",
        ],
        "realWorld": "In a design review, this number decides whether a proposed rewrite is worth the risk. A profiler gives you the share; Amdahl's law gives you the best case.",
        "inputs": [
            {"id": "share", "label": "Share of time in the stage", "unit": "%", "min": 0, "max": 100, "value": 80, "step": 1},
            {"id": "speedup", "label": "Stage speedup", "unit": "times", "min": 1, "max": 1000, "value": 4, "step": 0.1},
            {"id": "minutes", "label": "Current job time", "unit": "minutes", "min": 0.1, "max": 100000, "value": 40, "step": 0.1},
        ],
        "outputs": [
            {"label": "Total speedup", "formula": "1 / ((1 - share / 100) + (share / 100) / speedup)", "unit": "times", "digits": 2},
            {"label": "New job time", "formula": "minutes * ((1 - share / 100) + (share / 100) / speedup)", "unit": "minutes", "digits": 1},
            {"label": "Best possible speedup (stage takes zero time)", "formula": "1 / (1 - share / 100)", "unit": "times", "digits": 2},
        ],
    },
    {
        "id": "bandwidth-delay",
        "module": "13-networking",
        "title": "How fast can one TCP connection go?",
        "description": "Throughput of one connection is capped by its window size divided by the round-trip time.",
        "scenario": "A research cluster in New York copies a day of tick data from a vendor in London over one TCP connection. The round trip is 70 ms and the link is 10 Gbit/s, but the copy crawls.",
        "experiment": [
            "Run the defaults: a 64 KB window over a 70 ms round trip.",
            "Raise the window to 16 MB, which modern kernels reach with window scaling, and run again.",
            "Keep 64 KB and drop the round trip to 0.5 ms, as inside one data centre.",
        ],
        "metaphor": "A TCP window is like a courier who may carry only a fixed number of boxes before waiting for a signed receipt from the other city. However wide the road, the courier's speed is boxes per round trip.",
        "insight": "With a 64 KB window and a 70 ms round trip, one connection moves at most about 7.5 Mbit/s, under 0.1% of a 10 Gbit/s link. The window, not the link, is the limit, which is why long-distance copies use bigger windows or many connections.",
        "tryNext": [
            "Find the window size that would fill the 10 Gbit/s link at 70 ms. That number is the bandwidth-delay product.",
            "Set the round trip to 0.5 ms. Predict whether the 64 KB window still limits a 10 Gbit/s link before you run it.",
        ],
        "reflectionPrompts": [
            "Why does adding parallel connections speed up a long-distance copy?",
            "What else, besides the window, can cap one connection's speed on a real network?",
        ],
        "realWorld": "Cross-region data copies, vendor downloads, and replication between data centres all hit this limit. Engineers who know it check the round trip and the window before they blame the link or the disk.",
        "inputs": [
            {"id": "window", "label": "Window size", "unit": "KB", "min": 1, "max": 1048576, "value": 64, "step": 1},
            {"id": "rtt", "label": "Round-trip time", "unit": "ms", "min": 0.01, "max": 1000, "value": 70, "step": 0.01},
            {"id": "link", "label": "Link speed", "unit": "Gbit/s", "min": 0.001, "max": 400, "value": 10, "step": 0.001},
        ],
        "outputs": [
            {"label": "Throughput cap from the window", "formula": "window * 1024 * 8 / (rtt / 1000) / 1e6", "unit": "Mbit/s", "digits": 1},
            {"label": "Share of the link used", "formula": "Math.min(100, window * 1024 * 8 / (rtt / 1000) / (link * 1e9) * 100)", "unit": "%", "digits": 3},
            {"label": "Window needed to fill the link (bandwidth-delay product)", "formula": "link * 1e9 * (rtt / 1000) / 8 / 1048576", "unit": "MB", "digits": 1},
        ],
    },
    {
        "id": "littles-law",
        "module": "26-system-design-round",
        "title": "How many requests are in flight?",
        "description": "Little's law: items in a system equal arrival rate times time spent inside.",
        "scenario": "A pricing service receives 2,000 requests a second and each takes 50 milliseconds. You need to size its worker pool and its connection pool.",
        "experiment": [
            "Run the defaults and read the number of requests in flight.",
            "Double the latency to 100 ms, as happens when a downstream database slows down.",
            "Set the pool size below the in-flight number and read the queue that builds.",
        ],
        "metaphor": "A restaurant that seats 2 parties a minute, each staying 30 minutes, has about 60 tables busy at once. Seat them faster or let them linger and you need more tables.",
        "insight": "Concurrency equals throughput times latency. When latency doubles at the same arrival rate, you need twice the workers, which is why a slow dependency can exhaust a pool that looked generous.",
        "tryNext": [
            "Find the latency at which 64 workers are no longer enough for 2,000 requests a second.",
            "Keep the latency fixed and raise the rate tenfold. Predict the pool size first.",
        ],
        "reflectionPrompts": [
            "Why does Little's law hold regardless of how request times are distributed?",
            "What should a service do when arrivals exceed what its pool can hold: queue, reject, or shed?",
        ],
        "realWorld": "Interviewers ask for this number in system design rounds to size thread pools, database connections, and queues. It also explains outages where a slow dependency backs up every caller.",
        "inputs": [
            {"id": "rate", "label": "Arrival rate", "unit": "requests/s", "min": 0, "max": 10000000, "value": 2000, "step": 1},
            {"id": "latency", "label": "Time per request", "unit": "ms", "min": 0.001, "max": 600000, "value": 50, "step": 0.001},
            {"id": "pool", "label": "Worker pool size", "unit": "", "min": 1, "max": 1000000, "value": 128, "step": 1},
        ],
        "outputs": [
            {"label": "Requests in flight", "formula": "rate * latency / 1000", "unit": "", "digits": 1},
            {"label": "Pool utilization", "formula": "rate * latency / 1000 / pool * 100", "unit": "%", "digits": 1},
            {"label": "Highest rate this pool can serve", "formula": "pool / (latency / 1000)", "unit": "requests/s", "digits": 0},
        ],
    },
    {
        "id": "token-bucket",
        "module": "24-low-level-design",
        "title": "How many orders can slip through?",
        "description": "A token bucket rate limit: a burst allowance plus a steady refill rate.",
        "scenario": "A gateway allows each strategy a burst of 50 orders and refills 20 tokens a second. A bug makes one strategy try to send orders as fast as it can for a few seconds.",
        "experiment": [
            "Run the defaults for a 3 second runaway.",
            "Raise the burst to 500 and see how much the first second changes.",
            "Cut the refill rate to 5 a second and compare the total that gets through.",
        ],
        "metaphor": "A token bucket works like a parking garage with a fixed number of spaces that frees one space every few seconds. A rush fills it at once, then cars trickle in only as spaces free up.",
        "insight": "The burst size decides how much damage happens in the first instant, before any human or alarm can react. The refill rate decides how fast the damage keeps growing afterwards.",
        "tryNext": [
            "Find a burst and rate that keep a 10 second runaway under 150 orders.",
            "Set the burst to 1. Explain what a normal strategy that sends 5 orders at once would now experience.",
        ],
        "reflectionPrompts": [
            "Why should a rate limit reject excess orders rather than queue them?",
            "What should happen after the rate limit rejects many orders in a row from one strategy?",
        ],
        "realWorld": "Exchanges throttle sessions and fine members for message floods, and regulators expect pre-trade controls. The rate limit is one layer; a kill switch and position limits are the next ones.",
        "inputs": [
            {"id": "burst", "label": "Burst allowance", "unit": "orders", "min": 1, "max": 100000, "value": 50, "step": 1},
            {"id": "refill", "label": "Refill rate", "unit": "orders/s", "min": 0, "max": 100000, "value": 20, "step": 1},
            {"id": "seconds", "label": "Runaway duration", "unit": "s", "min": 0, "max": 3600, "value": 3, "step": 0.1},
        ],
        "outputs": [
            {"label": "Orders that get through", "formula": "Math.floor(burst + refill * seconds)", "unit": "orders", "digits": 0},
            {"label": "Share sent in the first instant", "formula": "burst / (burst + refill * seconds) * 100", "unit": "%", "digits": 1},
        ],
    },
]
