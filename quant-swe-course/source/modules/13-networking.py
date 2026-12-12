MODULE = {
    "id": "13-networking",
    "lede": "Reason about how bytes move between machines: TCP and UDP, multicast market data, message framing, and the numbers that cap speed and latency.",
    "diagram": {
        "alt": "A sequence diagram: exchange multicasts packets 101, 102, and 104 to a feed handler, which sees the gap at 103 and requests a retransmission.",
        "figcaption": "UDP multicast delivers packets fast and without retries. The feed handler checks sequence numbers, notices 103 is missing, and asks a recovery service for it.",
        "spec": {
            "archetype": "sequence",
            "title": "Multicast feed with a gap",
            "actors": ["Exchange", "Feed handler", "Recovery"],
            "messages": [
                {"from": 0, "to": 1, "label": "seq 101"},
                {"from": 0, "to": 1, "label": "seq 102"},
                {"from": 0, "to": 1, "label": "seq 104 (gap!)"},
                {"from": 1, "to": 2, "label": "resend 103"},
                {"from": 2, "to": 1, "label": "seq 103"},
            ],
            "caption": "Hold 104 until 103 arrives, or mark the book stale if recovery takes too long.",
        },
    },
    "example": (
        "Suppose your feed handler receives an exchange's market data over UDP multicast at 200,000 messages a second during the open. One packet in "
        "a million goes missing, so about every five seconds a sequence number is skipped. If the handler applies messages as they come, its copy of "
        "the order book silently drifts from the exchange's. If it checks sequence numbers, it notices the gap in microseconds and repairs it."
    ),
    "metaphor": (
        "TCP is a registered letter service: every letter is numbered, signed for, and resent if lost, and letters reach you in order, so you wait "
        "while a lost one is resent. UDP is a radio broadcast: everyone tuned in hears it at once with no delay for retries, and if your radio crackles "
        "for a moment, the broadcaster never knows. You choose by whether a missing word costs more than a late one."
    ),
    "test": (
        "Change one condition: the same feed comes over a TCP connection instead of multicast, one connection per client. Predict what a lost packet does "
        "to every message behind it, and what happens to the exchange's server when 500 clients connect."
    ),
    "grid": [
        ("Why does a trading firm care which protocol carries its data?",
         ["Each protocol trades reliability, order, and delay differently.",
          "A choice that suits order entry can be wrong for market data."]),
        ("TCP gives a reliable ordered stream; UDP gives fast, unreliable datagrams.",
         ["TCP retransmits lost bytes, so later bytes wait behind them.",
          "UDP never waits, so the application must notice what was lost."]),
        ("Round trips, bandwidth, windows, sequence numbers, and message framing.",
         ["A round trip is the time for a message there and back.",
          "Framing says where one message ends inside a byte stream."]),
        ("One TCP connection moves at most its window size per round trip.",
         ["Throughput cap is <code>window / rtt</code>, whatever the link speed.",
          "A 64 KB window over 70 ms caps out near 7.5 Mbit/s."]),
        ("Two messages, \"AB\" and \"CDE\", each with a two-byte length prefix.",
         ["The stream is 9 bytes, arriving in reads of 3, 5, and 1.",
          "A buffer and the length prefixes recover both messages exactly."]),
        ("Rules of thumb fail when the path, the kernel, or the load changes.",
         ["A busy switch queue adds microseconds that the average hides.",
          "A wide-area link can lose packets that a local link never drops."]),
    ],
    "teach_back": (
        "TCP gives you a reliable stream of bytes in order, so a lost packet makes everything after it wait for the resend. UDP sends independent "
        "packets with no retries, which is why exchanges broadcast market data over UDP multicast and put a sequence number in every packet, so you "
        "can spot a gap and ask for the missing one. TCP is a stream, not messages, so you need framing, such as a length before each message, to cut "
        "the bytes back into messages however the reads arrive. One TCP connection's speed is capped by its window divided by the round trip, so a "
        "64 KB window across the Atlantic moves about 7.5 Mbit/s. These rules hold for normal networks; under heavy load, queues inside switches add "
        "delay that no formula predicts."
    ),
    "core": [
        ("TCP, UDP, and multicast", """
TCP sets up a connection with a three-way handshake, which costs one round trip before any data. It numbers every byte, acknowledges what arrived,
resends what was lost, and delivers bytes in order. The order guarantee has a price: if one packet is lost, every byte behind it waits for the resend,
which is called head-of-line blocking. Order entry to an exchange uses TCP, because a lost or reordered order is unacceptable and a few microseconds
of delay are tolerable.

UDP sends datagrams with no connection, no acknowledgement, and no retry. Multicast sends one UDP packet to a group address, and the network copies it
to every subscriber, so the exchange sends each update once whether 10 or 500 firms listen. Exchanges use it for market data and add a sequence number
to every message. Your feed handler checks each number; on a gap it requests a resend from a recovery service, or rebuilds its book from a snapshot,
and marks the affected symbols stale meanwhile.
"""),
        ("Bytes are a stream: framing", """
TCP delivers a stream of bytes, not messages. One <code>recv()</code> call can return half a message, exactly one, or three and a half. Code that
assumes one read equals one message works on a quiet test network and breaks under load, when the kernel batches bytes differently.

So every protocol defines framing. A length prefix puts the message size first, for example two bytes in network byte order, then the body. A
delimiter protocol ends each message with a marker, as FIX does with a checksum field. Your reader keeps a buffer, appends each read, and cuts complete
messages off the front. It must also reject an absurd length, such as a corrupted prefix claiming 2 GB, instead of waiting forever for bytes that never come.
"""),
        ("Numbers that cap speed and latency", """
Light in fibre travels about 200 km per millisecond, so London to New York, about 5,600 km, takes at least 28 ms one way; real round trips are about
70 ms. Inside one data centre a round trip is about 0.1 to 0.5 ms, and between two machines in one rack, a few microseconds. Every protocol that needs
a round trip per request, such as a TCP handshake or a request-reply call, pays this distance each time.

Bandwidth and latency combine through the window. One TCP connection can have only its window size of data unacknowledged, so its throughput is at most
window / round trip. With a 64 KB window and a 70 ms round trip that is 64 × 1,024 × 8 / 0.07 ≈ 7.5 Mbit/s, however fast the link. Filling a 10 Gbit/s
link at 70 ms needs a window of 10 × 10^9 × 0.07 / 8 ≈ 87.5 MB, called the bandwidth-delay product. Modern kernels scale windows that large, and long copies
also use several connections in parallel.
"""),
    ],
    "small_case": """
Two messages, "AB" and "CDE", are framed with a two-byte big-endian length. The stream is 9 bytes:

<pre><code>00 02 41 42 00 03 43 44 45
len=2 "A" "B" len=3 "C" "D" "E"</code></pre>

The kernel delivers them in three reads: [00 02 41], [42 00 03 43 44], and [45].

After read 1, the buffer holds 3 bytes. The length says 2, and 2 + 2 = 4 bytes are needed, so wait. After read 2, the buffer holds 8 bytes. Cut off
4 for "AB", leaving [00 03 43 44]: the length says 3, so 5 bytes are needed and 4 are there, so wait. After read 3, the buffer holds 5, so cut off "CDE".
Both messages come out whole. A reader that treated each <code>recv()</code> as one message would have produced three garbled messages.
""",
    "campus": (
        "A research team in New York complains that copying a day of tick data from a vendor's London server takes six hours over a 10 Gbit/s link. You "
        "check the transfer: one TCP connection with a 64 KB window and a 70 ms round trip, which caps it near 7.5 Mbit/s. Switching to a tool that uses 32 "
        "parallel connections with large windows brings the copy under 20 minutes."
    ),
    "boundary": (
        "These numbers describe ordinary data centre and wide-area networks. Low-latency trading uses kernel bypass, special network cards, microwave links, "
        "and co-location next to the exchange, where the costs that matter are nanoseconds inside the host rather than the round trips here."
    ),
    "trap": """
The tempting assumption is that each <code>recv()</code> returns one message. It is tempting because on a laptop, talking to a local test server, small
messages do arrive one per read almost every time.

The small case shows what happens in production. The same 9 bytes came as reads of 3, 5, and 1, which is normal behaviour for TCP, and a
one-read-one-message parser produces three broken messages. Worse, the bug may appear only under load, when the kernel coalesces bytes.

The repair is to buffer and frame. Test the parser by splitting a known stream at every possible point, or at random points thousands of times, and
assert that the messages come out identical each time.
""",
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the link before you blame it. Six hours for a copy over 10 Gbit/s is impossible until you compute the window cap: 64 KB per 70 ms "
         "round trip is about 7.5 Mbit/s, which matches what you saw."),
        ("judge-latency-by-tail",
         "Judge latency by its tail. A feed handler with a mean delay of 8 microseconds can still be 2 milliseconds late during a gap recovery, and the "
         "trades made in those milliseconds are the ones that lose money."),
    ],
    "recall": [
        "Why does a lost packet delay later data on TCP but not on UDP?",
        "Why does a TCP reader need framing, and what does a length prefix do?",
        "What caps one TCP connection's throughput on a long-distance link?",
    ],
    "show": (
        "Write a length-prefixed framer in Python with a feed(bytes) method that returns complete messages. Test it by splitting a stream of 1,000 random "
        "messages at random points and asserting the output matches the input, including when a single read contains many messages."
    ),
    "practice": {
        "worked": """
A multicast feed sends sequence numbers 501, 502, 504, 503, 505. The handler expects 503 after 502, so 504 is a gap: buffer it. When 503 arrives, apply it,
then apply the buffered 504, and expect 505 next. When 505 arrives, apply it. Output order: 501, 502, 503, 504, 505. If 503 had not arrived within, say,
5 ms, the handler would request it from the recovery service and mark the book stale.
""",
        "faded": {
            "prompt": """
An order gateway sends many small orders over TCP, and each order waits about 40 ms before leaving the machine. The cause is Nagle's algorithm, which holds
small writes to combine them. What socket option turns it off, and what does that cost?
""",
            "solution": """
Set <code>TCP_NODELAY</code> on the socket, which sends each write at once. The cost is more, smaller packets on the network, which order entry accepts
because latency matters far more than packet count there.
""",
        },
        "independent": {
            "prompt": """
A service in Tokyo calls a pricing service in London once per request, three calls in sequence. The round trip is about 230 ms. Estimate the network time per
request and propose two changes.
""",
            "model": """
Three sequential round trips cost about 3 × 230 = 690 ms, before any computation. Batch the three calls into one request to save about 460 ms, or run a copy
of the pricing data near Tokyo so the calls stay local. A good answer multiplies round trips and attacks their count, since the distance cannot shrink.
""",
        },
        "transfer": {
            "prompt": """
A video call app sends voice over UDP rather than TCP. Explain the choice using this module's ideas.
""",
            "model": """
A late piece of voice is useless, because the conversation has moved on, so waiting for a TCP resend makes the call worse. UDP lets the app skip a lost
packet and keep playing, the same reasoning as a market data feed, where a stale update is worth less than the next fresh one.
""",
        },
    },
    "labs": ["bandwidth-delay"],
    "quizzes": [
        {
            "q": "Why do exchanges send market data over UDP multicast instead of a TCP connection per client?",
            "options": [
                "One packet reaches every subscriber at once, and no client waits for another's resends.",
                "UDP guarantees delivery of every packet, so clients never need to check for gaps.",
                "TCP cannot carry binary data, so market data must use a datagram protocol instead.",
            ],
            "correct": 0,
            "explain": "Multicast scales to any number of listeners at the same cost and avoids head-of-line blocking. UDP guarantees nothing, which is why every packet carries a sequence number. TCP carries any bytes, including binary.",
        },
        {
            "q": "A TCP reader treats each <code>recv()</code> call as one message. What goes wrong under load?",
            "options": [
                "A read can hold part of a message or several messages, so messages get cut in the wrong place.",
                "TCP drops messages larger than one read, so long messages vanish without any error at all.",
                "Each read reorders the bytes it returns, so messages arrive scrambled when the load is high.",
            ],
            "correct": 0,
            "explain": "TCP delivers a byte stream with no message boundaries, so framing must recover them. TCP never drops data it acknowledged, and it delivers bytes in order, so neither loss nor reordering is the issue.",
        },
        {
            "q": "One TCP connection with a 64 KB window crosses a 70 ms round trip. Roughly what is its maximum throughput?",
            "options": [
                "About 7.5 Mbit/s, from 64 KB divided by 0.07 seconds.",
                "About 10 Gbit/s, the full speed of the link it runs on.",
                "About 64 Mbit/s, one window delivered every millisecond.",
            ],
            "correct": 0,
            "explain": "Only a window's worth of data can be in flight per round trip: 64 × 1,024 × 8 bits / 0.07 s ≈ 7.5 Mbit/s. The link speed is a ceiling the window never reaches here, and a window takes a full round trip, not a millisecond.",
        },
        {
            "q": "A feed handler receives sequence numbers 101, 102, then 104. What should it do?",
            "options": [
                "Hold 104, request 103, and mark the book stale if recovery takes too long.",
                "Apply 104 at once, since a single missing update rarely changes the book.",
                "Drop 104 and wait for 105, since packets after a gap are usually corrupt.",
            ],
            "correct": 0,
            "explain": "Applying out of order or skipping a message leaves the book wrong in ways you cannot see. Holding later messages, recovering the gap, and flagging staleness keeps the book honest. Packets after a gap are fine; one packet was lost.",
        },
        {
            "q": "Small orders sent over TCP each wait about 40 ms before leaving the host. What is the usual cause?",
            "options": [
                "Nagle's algorithm holds small writes to combine them; TCP_NODELAY turns it off.",
                "The TCP handshake runs again for every write, costing a round trip each time.",
                "The kernel compresses each small packet, and compression takes about 40 ms.",
            ],
            "correct": 0,
            "explain": "Nagle's algorithm delays small segments while earlier data is unacknowledged, and with delayed acknowledgements that can add tens of milliseconds. The handshake happens once per connection, and the kernel does not compress TCP data.",
        },
    ],
    "build": {
        "goal": "A length-prefixed framer and a sequence-gap tracker in Python, both tested against random splits and shuffles.",
        "steps": [
            "Write Framer.feed(data) that buffers bytes and returns every complete message, using a 4-byte big-endian length.",
            "Reject any length over 1 MB with an error, so a corrupted prefix cannot make the reader wait forever.",
            "Write GapTracker that accepts (seq, payload), releases payloads in order, buffers early ones, and reports gaps it cannot fill.",
            "Test the framer on 1,000 messages split at random points 100 times, and the tracker on shuffled sequences with a few numbers removed.",
        ],
        "check": "every random split gives the original messages, an oversized length raises, and the tracker outputs strictly increasing numbers and reports each removed one as a gap.",
        "stretch": "make the framer avoid copying the whole buffer after each message, for example by keeping a read offset and compacting rarely.",
        "mine": (
            "Look at one network call your code makes. Write its round-trip time, how many round trips one user request costs, and the throughput cap of the "
            "connection if it moves bulk data. Propose one change that cuts the round trips."
        ),
        "rubric": [
            ("Framing survives any split", "All 100 random splittings reproduce the exact messages."),
            ("Bad lengths are rejected", "A 2 GB prefix raises at once instead of waiting."),
            ("Gaps are detected", "Removed sequence numbers are reported, and output never goes backwards."),
            ("Your network note has numbers", "It states the round-trip time and the count of round trips."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a framer tested only with one message per read, which passes locally and fails the first time two messages share a packet.",
        "repair": "if a split test fails, print the buffer after each feed call for the failing split and check the arithmetic of length plus header.",
    },
    "glossary": [
        ("TCP", "A protocol that delivers a reliable, ordered stream of bytes between two machines."),
        ("UDP", "A protocol that sends independent packets with no delivery or ordering guarantee."),
        ("Multicast", "Sending one packet to a group address so the network delivers a copy to every subscriber."),
        ("Round-trip time", "The time for a message to reach another machine and for a reply to come back."),
        ("Framing", "The rule for where one message ends inside a stream of bytes, such as a length prefix."),
        ("Head-of-line blocking", "When one lost or slow item makes everything behind it wait."),
    ],
}
