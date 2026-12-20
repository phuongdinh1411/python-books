PROBLEM = {
    "id": "p18-shared-rate-limiter",
    "learner_need": "Enforce one rate limit across many processes, and decide what happens when the shared part fails.",
    "starting_intuition": "If every gateway process enforces the limit, the strategy as a whole is limited.",
    "prerequisite": "You can explain a simple per-process rate limit and multiply a rate by a number of processes.",
    "hidden_concepts": ["limits that multiply across copies", "shared state that must change atomically", "what to do when the shared state is unreachable"],
    "expert_terms": ["token bucket", "fail closed"],
    "artifact": "A design note for a shared limiter comparing three options by accuracy, latency, and failure behaviour, plus a simulation of the chosen one.",
    "extends_from": "p17-average-fine-users-angry",
    "changed_assumption": "Before, one process limited itself; now eight gateway processes on two machines must share one limit per strategy.",
    "modules": ["24-low-level-design", "19-distributed-systems"],
    "lede": "Each strategy may send 100 orders a second, and each of eight gateway processes enforces that limit. A broken strategy just sent 790 a second. Design a limit that holds across all eight.",
    "learner_need_prose": (
        "You will build safety controls for systems that run as several copies for capacity and resilience, and a control enforced separately in each copy is "
        "multiplied by the number of copies. For an order gateway, that means a runaway strategy can send many times its allowed rate, and exchanges fine firms for "
        "message floods. This design question, a limiter shared by many services, comes up often in system design and low-level design rounds."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that because every process enforces 100 orders a second, no strategy can exceed 100 a second, the same way a single process with "
        "the limit would stop it."
    ),
    "prerequisite_prose": (
        "All you need is to picture a limiter that lets a process send up to 100 orders a second, and to multiply that by the number of processes."
    ),
    "scenario": """
An order gateway runs as 8 processes on 2 machines, and a load balancer spreads each strategy's orders across all of them. Each process keeps an in-memory limiter
per strategy: a burst of up to 200 orders and then 100 orders a second, refilled continuously.

At 10:14 a strategy with a bug in its quoting loop sends orders as fast as it can. Each process's limiter allows about 100 a second for that strategy, so the gateway
as a whole passes about 8 × 100 = 800 a second; the logs show 790. The exchange's session throttle kicks in and the firm receives a warning about message rates.
""",
    "prediction": {
        "prompt": "Before reading on, describe one way to make the limit hold at 100 orders a second across all eight processes, and say what new problem your way introduces.",
        "feedback": """
The limit must count one shared total, so the processes need to agree on how many orders the strategy has sent. One way is a shared counter that every process
checks before sending; another is to give each process a share of the limit. A shared counter adds a network call per order and a new thing that can fail; fixed
shares waste capacity when the load balancer sends a strategy's orders unevenly.

If your answer said "the eight processes must share one count, which costs latency or accuracy", you have the main idea.
""",
    },
    "worked_title": "Compare three ways to share the limit",
    "worked": """
Option A, fixed shares: give each process 100 / 8 = 12.5 orders a second. Total traffic is capped at 100, with no network calls. But if the load balancer sends one
strategy's orders mostly to two processes, those two allow 25 a second in total, and the strategy is throttled at a quarter of its limit while six shares sit
unused.

Option B, one central count: keep each strategy's allowance in a shared store such as Redis, and have every process refill and take one order's worth in a single
atomic script before sending. The limit is exact at 100. Each order now waits for a round trip to the store, about 0.3 ms within a data centre, and the store sees
every order from every strategy.

Option C, borrowed batches: each process borrows 20 orders' worth from the central store at a time and spends them locally, borrowing again when it runs out. The
store sees one request per 20 orders, about 5 a second per strategy at full rate, so the extra latency hits one order in 20. The overshoot is bounded: at most 8
processes × 20 borrowed = 160 orders can be in flight beyond the strict count at one moment. For an order gateway, C keeps latency low with a known, small error, so
it is the usual choice.
""",
    "expert_name": """
The limiter in each process is a token bucket: a bucket holds up to a burst capacity of tokens, refills at a steady rate, and each order spends one. Option C keeps
a central bucket per strategy and lets each process take tokens in batches, which is how many large systems share rate limits without a network call per request.
Whatever the design, refill and take must happen as one atomic step at the store, or two processes can both take the last tokens.

The second decision is what to do when the central store cannot be reached. Rejecting orders while the safety check cannot run is called fail closed; allowing them
is fail open. For an order gateway, fail closed is usually right, because a broken strategy sending unlimited orders is worse than a short pause, while a read-only
data API might fail open. Write the choice down in the limiter's interface, so nobody discovers it during an outage.
""",
    "teach_back": (
        "Eight processes each allowing 100 orders a second together allowed 800, because nobody counted the total. To share one limit you either split it into fixed "
        "shares, which wastes capacity when traffic is uneven, or keep the count in one place. A central count checked on every order is exact and adds a round trip "
        "to each one. Borrowing tokens in batches of 20 from the central store makes the round trip rare and bounds the error at 160 orders. When the store is down, "
        "an order gateway should reject orders rather than allow them, because unlimited orders are the danger the limit exists for. Batching only works if the "
        "processes return or expire unused tokens, or a crashed process strands its batch."
    ),
    "diagram": {
        "alt": "Eight gateway processes borrow batches of 20 tokens from one central store per strategy, and the strategy's orders are spread across the processes.",
        "figcaption": "Each process spends borrowed tokens locally and asks the central store for more every 20 orders, so the shared limit holds within a known margin.",
        "spec": {
            "archetype": "topology",
            "title": "One limit shared by eight gateway processes",
            "nodes": [
                {"id": "strat", "label": "Strategy", "col": 0},
                {"id": "g1", "label": "Gateway 1", "col": 1, "row": 0},
                {"id": "g2", "label": "Gateway 2", "col": 1, "row": 1},
                {"id": "g8", "label": "Gateway 8", "col": 1, "row": 2},
                {"id": "store", "label": "Central tokens", "col": 2},
            ],
            "edges": [
                {"from": "strat", "to": "g1"}, {"from": "strat", "to": "g2"}, {"from": "strat", "to": "g8"},
                {"from": "g1", "to": "store", "label": "borrow 20"},
                {"from": "g2", "to": "store"}, {"from": "g8", "to": "store"},
            ],
            "caption": "Overshoot is at most 8 × 20 = 160 orders; the store sees one request per 20 orders.",
        },
    },
    "example": (
        "Suppose a data API runs as 20 instances and promises each customer 1,000 requests a minute. Each instance enforces 1,000 on its own, so a customer whose "
        "requests spread across all 20 can make 20,000 a minute, and one heavy customer slows everyone else's queries. A shared count, or shares of 50 per instance "
        "when traffic is balanced, brings the customer back to the promised 1,000."
    ),
    "metaphor": (
        "Separate limits per process are like a bar that lets each of its eight bartenders serve a customer two drinks: a customer who visits every bartender gets "
        "sixteen. A shared tab at the till fixes it, and letting each bartender take a few drink tokens from the till at a time saves a walk to the till for every "
        "drink, at the cost of a few drinks of slack."
    ),
    "test": (
        "Change one condition: the batch size grows from 20 tokens to 200. Predict what happens to the load on the central store, the worst-case overshoot, and the "
        "chance that a strategy is throttled while unused tokens sit in another process."
    ),
    "campus": (
        "After the exchange warning, the head of trading asks for a fix before the next open. You write a one-page note comparing fixed shares, a central count, and "
        "borrowed batches, with the latency, accuracy, and failure behaviour of each, and recommend batches of 20 with fail-closed behaviour when the store is down. "
        "The note becomes the design review, and the simulation you attach shows a runaway strategy held at about 100 orders a second."
    ),
    "boundary": (
        "A shared store adds a dependency to the order path. If the store is slow, every borrow is slow; if it is down, a fail-closed limiter stops trading, so the "
        "store itself needs high availability and its own monitoring."
    ),
    "moves": [
        ("bound-every-queue",
         "Bound every queue and buffer, including the flow of orders from each strategy. The limit is that bound; what this problem adds is that the bound must count "
         "the total across copies and must decide what happens at the limit, rejecting orders rather than queueing them, since a queued order is sent late at a price "
         "the strategy no longer wants."),
    ],
    "trap": """
The tempting fix is to divide the limit evenly and give each process 12.5 orders a second. It caps the total and needs no network, so it looks free. It breaks
whenever traffic is uneven, which load balancers make common: a strategy whose orders land mostly on two processes gets 25 a second, a quarter of its
allowance, during exactly the busy moments when it needs to trade. Fixed shares fit only when traffic is spread evenly and stays that way; otherwise share the
count.
""",
    "discrimination": {
        "prompt": "For each case, pick fixed shares, a central count per request, or borrowed batches: (a) 3 processes with perfectly even traffic, (b) a limit that must never be exceeded by even one request, (c) an order gateway where each extra millisecond costs money.",
        "feedback": """
(a) Fixed shares: with even traffic they cap the total with no network calls. (b) A central count per request, because only it is exact; the cost is a round trip
per request. (c) Borrowed batches, because most orders spend local tokens with no round trip, and the overshoot is small and bounded. Each option fits a different
priority: simplicity, exactness, or latency.
""",
    },
    "transfer": {
        "prompt": "A company's 30 web servers must together send at most 200 emails a second to an email provider that blocks accounts that exceed it. Design the limit using this problem's ideas.",
        "feedback": """
Keep one central allowance and let each server borrow a small batch, say 5 emails' worth, so the provider sees at most 200 a second plus a bounded margin of 30 × 5.
Choose a margin smaller than the provider's tolerance, or use a central count per email if the provider has none. If the store is down, queue emails rather than
send them, since a blocked account is worse than a delay.
""",
    },
    "practice": {
        "worked": """
A strategy's limit is 100 orders a second with a burst of 200. With batches of 20 across 8 processes, at full rate each process borrows about 100 / 8 / 20 ≈ 0.6
times a second if traffic is even, and the central store handles 100 / 20 = 5 borrows a second for this strategy in total. With 300 strategies trading, that is
1,500 borrows a second, a small load for one store.
""",
        "faded": {
            "prompt": "A process crashes holding 15 borrowed tokens for a strategy. The central store thinks those tokens are in use. The first step of a fix is to give every borrowed batch an expiry. Finish the fix and say what happens to the 15 tokens.",
            "solution": "Each batch expires after a short time, say one second, and the central store counts expired batches as returned, so the 15 tokens rejoin the strategy's allowance after at most one second. Live processes renew or return unused tokens before expiry. Without expiry, every crash would permanently shrink the strategy's limit.",
        },
        "independent": {
            "prompt": "Write the atomic refill-and-borrow operation the central store must run, in pseudocode, and explain why it must be atomic.",
            "model": "Read the strategy's tokens and last refill time, add rate × elapsed up to the capacity, then grant min(requested, tokens) and subtract it, all in one script or transaction. If the read and the subtract were separate, two processes could both read 20 tokens and both take 20, granting 40 from a bucket of 20. A good answer puts refill and take in one atomic step.",
        },
        "transfer": {
            "prompt": "A public API gateway runs in three regions, and a customer's limit is 10,000 requests a minute worldwide. Cross-region round trips take about 80 ms. Which option would you choose and why?",
            "model": "A central count per request would add 80 ms to many requests, which is too slow. Give each region a share proportional to its recent traffic and rebalance the shares every few seconds through the central store, which is batching across regions. The limit is approximate within the rebalance window, which a public API usually accepts.",
        },
    },
    "labs": ["token-bucket"],
    "quizzes": [
        {
            "q": "Eight processes each allow 100 orders a second for a strategy. What can the strategy send in total?",
            "options": [
                "About 800 a second, since each process counts only its own orders.",
                "About 100 a second, since each process enforces the same limit.",
                "About 12.5 a second, since the limit is split among the processes.",
            ],
            "correct": 0,
            "explain": "Separate counters do not add up to a shared limit; each process allows 100 of whatever reaches it. The limit would be 100 only if the processes shared one count, and 12.5 is the fixed-share design, which is not what they run.",
        },
        {
            "q": "Why are fixed shares of 12.5 a second per process a poor fit for a load-balanced gateway?",
            "options": [
                "Uneven routing throttles a strategy below its limit while other shares go unused.",
                "Fixed shares need a network call per order, which slows every order down.",
                "Fixed shares let the strategy exceed its limit whenever traffic is uneven.",
            ],
            "correct": 0,
            "explain": "If most orders land on two processes, the strategy gets 25 a second instead of 100. Fixed shares need no network calls and can never exceed the total, which is their appeal; their failure is wasted capacity.",
        },
        {
            "q": "With batches of 20 tokens across 8 processes, what is the most the strategy can exceed its strict count by?",
            "options": [
                "About 160 orders, since each of the 8 processes can hold 20 borrowed tokens.",
                "About 20 orders, since only one process can hold a batch of tokens at a time.",
                "Nothing at all, since the central store counts every token it has handed out.",
            ],
            "correct": 0,
            "explain": "Every process may hold a batch at once, so up to 8 × 20 tokens are out at a time, a known bound. The store counts batches, not individual orders, so it cannot prevent the in-flight slack.",
        },
        {
            "q": "The central token store is unreachable during trading. What should an order gateway's limiter do?",
            "options": [
                "Reject orders, since sending unlimited orders is the danger the limit exists to stop.",
                "Allow orders, since stopping trading costs the firm more than any message flood.",
                "Queue orders, since they can be sent safely once the store is reachable again.",
            ],
            "correct": 0,
            "explain": "Failing closed protects against exactly the runaway case the limit is for. Failing open would let a broken strategy flood the exchange during the outage. Queued orders go out late at prices the strategy no longer wants, which makes queueing dangerous for orders.",
        },
        {
            "q": "Why must refill and borrow run as one atomic step at the central store?",
            "options": [
                "Otherwise two processes can both read the same tokens and both take them.",
                "Otherwise the store refills too slowly and starves every strategy of tokens.",
                "Otherwise the borrow fails, since stores reject reads that are not inside a script.",
            ],
            "correct": 0,
            "explain": "A separate read and write lets two borrowers act on the same balance, granting more tokens than exist. Refill speed is set by the rate, not by atomicity, and stores allow plain reads; the risk is the race.",
        },
    ],
    "build": {
        "goal": "A design note for a shared limiter comparing three options, plus a simulation of borrowed batches across eight processes.",
        "steps": [
            "Write a one-page note comparing fixed shares, a central count per order, and borrowed batches by accuracy, added latency, store load, and failure behaviour.",
            "Simulate 8 processes receiving one strategy's orders unevenly from a load balancer, at a runaway rate of 2,000 orders a second for 10 seconds.",
            "Implement a central bucket with atomic borrow, processes that borrow 20 tokens at a time, and batch expiry after one second.",
            "Count orders passed per second and assert it stays within 100 plus the 160-order bound, then make the store unreachable and assert orders are rejected.",
        ],
        "check": "the simulated rate stays near 100 a second within the stated bound under uneven routing, and every order is rejected while the store is down.",
        "stretch": "kill one process while it holds a batch and show its tokens return to the strategy after the expiry.",
        "mine": (
            "Pick one limit in a system you know, such as API quotas or database connections, that is enforced per instance. Write how many instances run, the real total "
            "that can pass, and which of the three options would fix it."
        ),
        "rubric": [
            ("Options are compared with numbers", "The note gives latency, accuracy, and store load for each option."),
            ("The bound holds", "The simulated total stays within the limit plus the batch margin."),
            ("Failure is decided", "The note and simulation both fail closed when the store is down."),
            ("Your own limit is analysed", "It states instances, real total, and the chosen fix."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a design that divides the limit by the process count and stops there, which caps the total and throttles strategies whenever routing is uneven.",
        "repair": "if the simulated total exceeds the bound, check that borrowing is atomic and that expired batches are not counted as both returned and spendable.",
    },
}

PROBLEM["deeper"] = [
    ("The atomic step, as a Redis script", r"""
In Redis, a Lua script runs as one step. No other command runs in the middle of it. So refill and take can live in one script. Use the
server's clock, not each client's, so clients with skewed clocks cannot cheat:

```lua
-- KEYS[1] = bucket key; ARGV = capacity, rate per second, cost
local capacity = tonumber(ARGV[1])
local rate     = tonumber(ARGV[2])
local cost     = tonumber(ARGV[3])
local t   = redis.call("TIME")
local now = tonumber(t[1]) + tonumber(t[2]) / 1e6

local state  = redis.call("HMGET", KEYS[1], "tokens", "ts")
local tokens = tonumber(state[1]) or capacity
local ts     = tonumber(state[2]) or now
tokens = math.min(capacity, tokens + (now - ts) * rate)

local allowed = 0
if tokens >= cost then
  tokens = tokens - cost
  allowed = 1
end
redis.call("HSET", KEYS[1], "tokens", tokens, "ts", now)
redis.call("EXPIRE", KEYS[1], 3600)
return allowed
```

Each call costs one round trip, often a few hundred microseconds in one data centre. To take tokens in batches, pass a larger
<code>cost</code> and spend the batch locally.
"""),
    ("How big should a batch be?", r"""
Batches trade accuracy for speed. With the lesson's 8 processes each holding a batch of 20, up to 160 tokens can sit in local hands
at once, which is where the 160-order error bound comes from. A process that holds unused tokens also blocks the others until its batch
runs out or expires. Smaller batches shrink both problems and cost more round trips. A batch of 5 cuts the bound to 40 and needs four
times as many calls to the store.

Give each batch a short life, such as one second, so unused tokens lapse. Then the most a strategy can send in any second is its limit
plus the tokens still held. Test the limiter with many processes calling at once. Check the total allowed per second against the limit,
and check what happens when the store is slow or down.
"""),
]

PROBLEM["interview"] = [
    ("Why must refill and take be one atomic step in a shared limiter?", r"""
If two processes each read 1 token and then each write 0, both send an order on the last token. That is the classic read, then write
race. A script or transaction at the store does the read, refill, check, and write together. No other client can act between them.
"""),
    ("Should the limiter fail open or fail closed when Redis is down?", r"""
For an order gateway, fail closed, or fall back to a strict local limit. Sending unlimited orders while the safety check is blind can
break venue rules and cause losses. For a less critical limit, such as a research API, failing open with a local cap may be fine. Say the
choice in the interface and alert on the fallback.
"""),
    ("Each process takes tokens in batches of 20. What can go wrong, and how do you bound it?", r"""
Idle processes can hold tokens others need, and the total sent in a second can exceed the limit by what is held. Use small batches next
to the limit, give batches a short expiry, and return or drop unused tokens. Then the worst case is the limit plus the outstanding
batches, which you can state as a number.
"""),
]

PROBLEM["interview"].append(('Compare a token bucket with a fixed-window counter for a venue limit of 100 orders a second.', r"""
A fixed-window counter resets every second, so a client can send 100 orders at 0.99 s and 100 more at 1.01 s, 200 within 20 ms, which may
breach the venue's own measure. A token bucket refills continuously, so it caps both the burst, by bucket size, and the long-run rate, by
refill rate. A sliding window also works, at higher memory cost. Match the venue's exact definition, set the internal limit a little below
it, and do the refill and take as one atomic step in the shared store.
"""))

PROBLEM["recall"] = [
    'Why can eight processes that each allow 100 orders a second let a strategy send about 800?',
    'With batches of 20 borrowed tokens across 8 processes, how far over its limit can a strategy go?',
    "What should an order gateway's limiter do when the central store is unreachable, and why?",
]
