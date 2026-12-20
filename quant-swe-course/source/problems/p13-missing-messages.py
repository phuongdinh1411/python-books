PROBLEM = {
    "id": "p13-missing-messages",
    "learner_need": "Keep a live view of the market correct when network messages arrive late, twice, or not at all.",
    "starting_intuition": "The network delivers messages in the order they were sent, so the handler can apply each one as it arrives.",
    "prerequisite": "You can follow a list of numbered messages and keep track of the next number you expect.",
    "hidden_concepts": ["numbered messages", "holding early arrivals", "asking for what was lost"],
    "expert_terms": ["sequence gap", "multicast"],
    "artifact": "A message tracker that releases messages in order, drops duplicates, buffers early ones up to a limit, and reports what is missing.",
    "extends_from": "p12-backtest-too-good",
    "changed_assumption": "Data now arrives live over the network instead of sitting in a file, so it can come out of order, twice, or not at all.",
    "modules": ["13-networking", "18-messaging-and-streams"],
    "lede": "A feed handler's order book drifts away from the exchange's during the busiest minutes. The packet log shows numbers out of order and one never arriving. Make the handler notice and recover.",
    "learner_need_prose": (
        "You will build or debug systems that consume live data: exchange feeds, trade streams, price updates between services. Those messages sometimes arrive "
        "out of order, twice, or never, and a consumer that applies each one as it comes ends up with a wrong view of the world and no error. Every trading firm "
        "asks how you would detect and repair this, because a book that is silently wrong is worse than one that is known to be stale."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that the network behaves like a pipe, so messages arrive in the order the exchange sent them, and the handler can update its "
        "order book with each message the moment it arrives."
    ),
    "prerequisite_prose": (
        "All you need is to read a list of numbered messages and keep one counter for the next number you expect to see."
    ),
    "scenario": """
An exchange sends every update for its order books as a numbered message over UDP, one packet per message, to every firm listening. During the open, your feed
handler's log shows this arrival order for one channel:

<pre><code>101  102  104  103  106  107  ...  (105 never arrives)</code></pre>

The handler applies each message as it arrives. By 09:31 its book for one stock shows an order that the exchange cancelled in message 105, and a strategy quotes
against that ghost order for two minutes.
""",
    "prediction": {
        "prompt": "Before reading on, describe what the handler should do when 104 arrives right after 102, and what it should do once it is clear 105 is not coming.",
        "feedback": """
When 104 arrives and 103 has not, the handler should hold 104 instead of applying it, and wait briefly for 103. When 103 arrives, it applies 103 and then the
held 104, so the book changes in the same order as the exchange's.

When 105 stays missing past a short limit, the handler should ask the exchange's recovery service to resend it, or rebuild the book from a snapshot, and mark
the stock as stale until then, so strategies stop trusting it. If your answer included "hold early messages, then recover the missing one and flag the book",
you have the main idea.
""",
    },
    "worked_title": "Track the next expected number",
    "worked": """
Keep one counter, <code>expected</code>, and a small buffer of early messages. Walk the log:

101 equals expected: apply it, expected becomes 102. 102: apply, expected 103. 104 is above expected: put it in the buffer. 103 equals expected: apply it, then
apply 104 from the buffer, expected 105. 106 is above expected: buffer it. 107: buffer it. 105 does not come.

Now decide how long to wait and how much to hold. At 200,000 messages a second, waiting 5 ms means up to 200,000 × 0.005 = 1,000 messages pile up in the buffer.
So cap the buffer at 1,000 and the wait at 5 ms. When either limit is hit, request 105 from the recovery service, mark the affected stocks stale, and keep
buffering up to the cap. When 105 arrives, apply it and drain 106, 107, and the rest in order. A message whose number is below expected is a duplicate, and the
handler ignores it.
""",
    "expert_name": """
A missing number in a stream of numbered messages is a sequence gap. Exchanges number every message per channel so consumers can detect gaps, duplicates, and
reordering with one counter, and they run a recovery service that resends missing messages and a snapshot channel that publishes the full book every few seconds.

The way the exchange sends to everyone at once is multicast: one UDP packet sent to a group address, which the network copies to every subscriber. It is fast and
fair, since every firm gets the same packet at the same moment, and it has no retries, which is exactly why the sequence numbers exist. Many exchanges also send
the same feed twice over two separate network paths, and handlers take whichever copy of each number arrives first.
""",
    "teach_back": (
        "The exchange broadcasts numbered messages with no retries, so a few arrive out of order and some never arrive. A handler that applies messages as they come "
        "drifts away from the exchange's book without knowing it. Instead, I keep the next number I expect, hold any message that arrives early, apply messages "
        "strictly in order, and ignore numbers I have already seen. If a missing number does not show up within a few milliseconds, or the held messages pass a "
        "limit such as 1,000, I ask for a resend and mark the book stale. The approach depends on the source numbering every message; data without numbers needs "
        "another way to detect loss."
    ),
    "diagram": {
        "alt": "A sequence: the exchange sends 101 to 107; the handler holds 104 until 103 arrives, holds 106 and 107 while 105 is missing, and requests 105 from recovery.",
        "figcaption": "The handler applies messages only in order, holds early ones, and asks the recovery service for the one that never came.",
        "spec": {
            "archetype": "sequence",
            "title": "Holding early messages and recovering a lost one",
            "actors": ["Exchange", "Handler", "Recovery"],
            "messages": [
                {"from": 0, "to": 1, "label": "101, 102, then 104"},
                {"from": 0, "to": 1, "label": "103 late: apply 103, 104"},
                {"from": 0, "to": 1, "label": "106, 107: hold"},
                {"from": 1, "to": 2, "label": "after 5 ms: resend 105"},
                {"from": 2, "to": 1, "label": "105: drain 106, 107"},
            ],
            "caption": "Book marked stale from the gap until 105 is applied.",
        },
    },
    "example": (
        "Suppose your trade recorder consumes executions from an internal stream where each message carries a per-account number. After a broker's network "
        "blip, account 17's numbers jump from 4,410 to 4,413. Because the recorder checks numbers, it flags the gap, requests 4,411 and 4,412 from the broker's "
        "drop copy, and the day's positions reconcile; without the check, two fills would have been missing until the end-of-day break report."
    ),
    "metaphor": (
        "A numbered feed works like the pages of a long fax. If the pages arrive as 1, 2, 4, 3, you can sort them, and if page 5 never arrives, the numbering tells "
        "you exactly which page to ask the sender to resend. Without page numbers you would not even know a page was missing."
    ),
    "test": (
        "Change one condition: the exchange sends every message twice, over two separate network paths, and each path loses about one packet in a million on its "
        "own. Predict how often the handler now has to call the recovery service, and what it does with the second copy of each message."
    ),
    "campus": (
        "A strategy team reports that its quotes sometimes sit on prices the exchange no longer shows. You replay the morning's packet capture through the feed "
        "handler and find it applies messages in arrival order, with no check on numbers. You add the expected-number tracker, a 5 ms wait, a 1,000-message cap, "
        "and a stale flag that strategies read, and replay the capture again: the ghost orders disappear and three recoveries are logged."
    ),
    "boundary": (
        "Holding and recovering works when gaps are rare and recovery is fast. During a large outage the buffer cap is reached in milliseconds, so the handler must "
        "rebuild from a snapshot instead of waiting for thousands of individual resends."
    ),
    "moves": [
        ("bound-every-queue",
         "Bound every queue and buffer, including the buffer of early messages. Without a cap, one lost packet during the open makes the handler hold every later "
         "message while it waits, and at 200,000 messages a second that is a memory problem within seconds; 1,000 messages and 5 ms is a decision you can defend."),
    ],
    "trap": """
The tempting shortcut is to skip the missing message and carry on, on the theory that one update out of millions changes little. One lost message can be the
cancel of a large order or a trade that removed a price level, so the book can show liquidity that does not exist, and every later update for that stock is
applied to a wrong starting point. Mark the stock stale and recover it; a book known to be stale is safer than one that looks fresh and is wrong.
""",
    "discrimination": {
        "prompt": "Expected is 500. For each arrival, say what the handler does: 500, 498, 502, 501, 501.",
        "feedback": """
500: apply it, expected 501. 498: below expected, a duplicate or late copy, ignore it. 502: above expected, hold it. 501: apply it, then apply the held 502,
expected 503. The second 501: below expected now, ignore it. The rule is one comparison with expected: equal applies, below ignores, above holds.
""",
    },
    "transfer": {
        "prompt": "A mobile banking app syncs a user's transactions from a server, and users sometimes see a missing transaction until they refresh. Design the sync using this problem's ideas.",
        "feedback": """
Have the server number each user's transactions, and have the app store the highest number it has applied. On each sync the app asks for everything after that
number, and if it ever receives a number above the next expected one, it asks for the missing range before showing the list as complete. The numbering turns an
invisible loss into a detectable gap.
""",
    },
    "practice": {
        "worked": """
Arrivals: 10, 11, 13, 14, 12, 15. Expected 10: apply 10, expected 11; apply 11, expected 12; 13 held; 14 held; 12 arrives: apply 12, then drain 13 and 14,
expected 15; 15: apply. Output order is 10 to 15 exactly, and the buffer never held more than two messages.
""",
        "faded": {
            "prompt": "A feed runs at 50,000 messages a second, and recovery normally answers within 20 ms. You want to keep holding messages until recovery answers. Work out the buffer size you need. Start with messages per millisecond.",
            "solution": "50,000 / 1,000 = 50 messages a millisecond, so 20 ms is 1,000 messages. A cap of about 2,000 gives room for slow answers; past it, rebuild from a snapshot instead of waiting.",
        },
        "independent": {
            "prompt": "Write the logic of the tracker's on_message(seq, payload) function in pseudocode, including duplicates, holding, draining, and the limit.",
            "model": "If seq < expected: ignore. If seq == expected: apply, expected += 1, then while expected is in the buffer: apply it and remove it, expected += 1. If seq > expected: add to buffer; if the buffer size passes the cap or the oldest held message has waited too long: request recovery of expected, mark stale. A good answer drains the buffer in a loop after each in-order message.",
        },
        "transfer": {
            "prompt": "An internal Kafka topic carries trades between two services. Kafka itself does not lose messages, yet the downstream service finds a gap in the per-account numbers the upstream service assigns. Where would you look?",
            "model": "Kafka keeps order only within a partition, so if one account's trades are split across partitions by a bad key, they can arrive out of order at the consumer. Also check whether the upstream service skipped a number after a crash. The tracker logic is the same; the cause is in keying or in the producer.",
        },
    },
    "quizzes": [
        {
            "q": "The handler expects 103 and receives 104. What should it do?",
            "options": [
                "Hold 104 until 103 arrives, then apply both in order.",
                "Apply 104 at once, since one missing update rarely matters.",
                "Drop 104, since a message after a gap is probably corrupted.",
            ],
            "correct": 0,
            "explain": "Applying out of order can change the book in ways the exchange never did, and dropping 104 loses a valid update. Holding early messages and draining them in order keeps the book identical to the exchange's.",
        },
        {
            "q": "Why do exchanges number every market data message?",
            "options": [
                "UDP broadcast has no retries, so numbers are how receivers detect loss and order.",
                "Numbers let the exchange charge each firm per message received from the feed.",
                "Numbers compress better than timestamps, so the feed uses less bandwidth.",
            ],
            "correct": 0,
            "explain": "Without retries in the transport, the application must detect gaps itself, and a per-channel number does that with one counter. Fees and compression are not the reason; timestamps are sent too.",
        },
        {
            "q": "At 200,000 messages a second, how many messages pile up during a 5 ms wait for a missing one?",
            "options": [
                "About 1,000, since 200,000 × 0.005 is 1,000.",
                "About 40, since 200,000 / 5,000 is 40.",
                "About 200, since 200,000 / 1,000 is 200.",
            ],
            "correct": 0,
            "explain": "Messages per second times seconds waited gives 200,000 × 0.005 = 1,000. The other two divide instead of multiplying, or use the wrong unit for 5 ms.",
        },
        {
            "q": "A message arrives with a number below expected. What is it, and what does the handler do?",
            "options": [
                "A duplicate or late copy of a message already applied, so the handler ignores it.",
                "A new message from a restarted channel, so the handler resets expected to that number.",
                "A corrupted message, so the handler requests a snapshot and rebuilds the whole book.",
            ],
            "correct": 0,
            "explain": "Numbers below expected have already been applied, so applying them again would double an update. A channel reset is signalled explicitly, usually with a new session id, and a duplicate is normal, not a reason to rebuild.",
        },
        {
            "q": "Why mark a stock stale during a gap instead of continuing to apply later messages?",
            "options": [
                "Later messages build on the missing one, so the book may show orders that are gone.",
                "Stale stocks are skipped by the exchange, so it stops sending updates for them.",
                "Marking stale lowers latency, since the handler can skip work for that stock.",
            ],
            "correct": 0,
            "explain": "A missing cancel or trade leaves the book wrong for every later update, so strategies must know not to trust it. The exchange keeps sending regardless, and the stale flag exists for safety, not speed.",
        },
    ],
    "build": {
        "goal": "A message tracker that releases messages in order, drops duplicates, buffers early ones up to a limit, and reports what is missing.",
        "steps": [
            "Write Tracker(cap) with on_message(seq, payload) returning the payloads released in order, and a list of gaps it gave up waiting for.",
            "Ignore numbers below expected, hold numbers above it, and drain the buffer after each in-order message.",
            "When the buffer passes cap, record expected as a gap, mark stale, and skip ahead to the smallest held number.",
            "Test it on 10,000 numbers shuffled within small windows, with some removed and some duplicated.",
        ],
        "check": "released numbers are strictly increasing, no number is released twice, every removed number is reported as a gap, and the buffer never exceeds its cap.",
        "stretch": "add a second input path with its own independent losses, and release whichever copy of each number arrives first.",
        "mine": (
            "Pick one stream of messages you consume at work, such as a queue, a webhook, or a feed. Write whether messages carry a number, what your code does with a "
            "duplicate or a gap today, and what it would need to detect each."
        ),
        "rubric": [
            ("Order is exact", "Released numbers never go backwards and never repeat."),
            ("Loss is reported", "Every removed number appears in the gap list."),
            ("The buffer is bounded", "The held-message count never passes the cap."),
            ("Your stream note is concrete", "It says how duplicates and gaps are handled today."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a tracker that sorts each batch of arrivals, which hides reordering inside a batch and never notices a number that is missing for good.",
        "repair": "if a removed number is not reported, check that skipping ahead records every number between expected and the smallest held number.",
    },
}

PROBLEM["deeper"] = [
    ("What the handler does while a gap is open", r"""
Detecting a gap is easy. Deciding what to do in the next few milliseconds is the real design. A typical handler buffers the messages
that arrive after the gap, in order, instead of applying them. It waits a short time for the other line to fill the gap. If the gap is
still open, it asks the exchange's retransmission service for the missing range, which usually has a rate limit and a maximum range per
request. While it waits, it marks the affected instruments stale so strategies do not trade on a book that may be wrong.

If the gap is large or the retransmission fails, the handler gives up on filling it. It drops the buffered messages, takes the next
snapshot from the snapshot channel, and replays buffered messages with sequence numbers after the snapshot. Each path should be counted,
so the team can see how often each one happens and how long books stay stale.
"""),
    ("Finding where packets are lost", r"""
Loss can happen at the exchange, on the network, in the card, in the kernel, or in your application, and each has its own counter. The
network team's switch counters show drops on the path. On the host, <code>ethtool -S eth0</code> lists the card's own drops, such as a
full receive ring. <code>netstat -su</code> shows UDP receive buffer errors, which mean the kernel had a packet but the socket buffer
was full. A gap that appears in your handler with none of those counters rising points at the application, for example a bug in
arbitration.

Most host-side loss comes from a reader that falls behind during bursts. Pin the feed handler to its own core, keep its loop free of
logging and allocation, raise the socket and ring buffer sizes, and measure gaps at the open, when message rates are highest.
"""),
]

PROBLEM["interview"] = [
    ("Your feed handler sees a gap of 50 messages on one line. Walk through what it does.", r"""
Buffer later messages without applying them, check whether the other line has the missing range, and fill from it if so. If not, mark
the affected books stale and request a retransmission within the venue's limits. On success, apply the filled range and the buffer in
order and clear the stale flag. On failure or timeout, rebuild from a snapshot and apply buffered messages after its sequence. Count and
time every step.
"""),
    ("Both A and B lines show the same gap. What does that tell you?", r"""
The loss is probably upstream of the split between the two lines, at the exchange or on a shared part of the path, or in your own host
after both feeds arrive, such as a full socket buffer on a shared reader. Check host counters first, since that is under your control,
then ask the network team and the exchange.
"""),
    ("Why is a growing UDP receive buffer error count a sign of an application problem?", r"""
The kernel received the packets and had nowhere to put them because the socket buffer was full, which means the application did not read
fast enough. A bigger buffer absorbs short bursts, but a reader that is slower on average will drop no matter the buffer size, so profile
the read loop and move work off it.
"""),
]

PROBLEM["interview"].append(('Why not switch the market data feed to TCP so nothing is ever lost?', r"""
TCP turns loss into delay. One lost packet holds back every message behind it until the retransmit arrives, which can be many
milliseconds, and a slow subscriber makes the sender buffer for it. For a feed sent to thousands of subscribers, multicast UDP sends each
packet once and keeps every subscriber equally current. So exchanges keep UDP and add sequence numbers, A and B lines, and a retransmit or
snapshot service for gaps. TCP is used for the recovery channel, where reliability matters more than delay.
"""))

PROBLEM["recall"] = [
    'The handler expects 103 and receives 104. What does it do, and when does it mark the book stale?',
    'Why does an exchange number every market data message?',
    'How many messages pile up during a 5 ms wait at 200,000 messages a second, and where do they wait?',
]
