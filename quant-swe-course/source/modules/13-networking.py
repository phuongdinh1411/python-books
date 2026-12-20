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
delimiter protocol ends each message with a marker. FIX does both: a body length field near the start, and a checksum field that ends every message. Your reader keeps a buffer, appends each read, and cuts complete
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
         "Put numbers on the link before you blame it. Six hours for a copy over 10 Gbit/s looks impossible until you compute the window cap: 64 KB per 70 ms "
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
        ("Keepalive", "A small TCP probe sent on an idle connection to keep middleboxes from forgetting it and to detect a dead peer."),
        ("Layer 7 load balancer", "A load balancer that reads HTTP and routes each request, unlike a layer 4 one that routes whole TCP connections."),
    ],
}

MODULE["deeper"] = [
    ("TCP settings that change latency", r"""
TCP has defaults tuned for bulk transfer, and two of them hurt small request and reply messages. Nagle's algorithm holds back a small
packet while earlier data is still unacknowledged, hoping to combine it with more. The receiver's delayed acknowledgement waits up to
about 40 ms on Linux before sending an acknowledgement on its own, hoping to attach it to a reply. Together they can stall a small
write for tens of milliseconds. Low-latency code disables Nagle on each socket:

```python
import socket
sock = socket.create_connection(("orders.example", 9001), timeout=2.0)
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
```

Loss is the other big source of delay. When a packet is lost and no later packets arrive to trigger a fast retransmit, the sender waits
for its retransmission timer, which on Linux is at least 200 ms. On a busy link, a single lost packet can turn a 1 ms request into a
200 ms one. That is one reason tail latency on TCP is much worse than its median.

A new connection also starts slowly. The sender begins with a small congestion window and grows it with each round trip, so the first
few hundred kilobytes over a fresh connection to a far data centre take several round trips. Keep connections open and reuse them,
through a connection pool or HTTP keep-alive, rather than opening one per request.
"""),
    ("Reading framed messages from a socket", r"""
The client below applies the framing rule from the small case. <code>struct</code> packs and unpacks fixed-width integers, and
<code>&gt;H</code> means a big-endian unsigned 16-bit length.

```python
import socket, struct

MAX_LEN = 4096

def recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("peer closed mid-message")
        buf += chunk
    return bytes(buf)

def recv_message(sock: socket.socket) -> bytes:
    (length,) = struct.unpack(">H", recv_exact(sock, 2))
    if length > MAX_LEN:
        raise ValueError(f"frame length {length} exceeds {MAX_LEN}")
    return recv_exact(sock, length)

def send_message(sock: socket.socket, body: bytes) -> None:
    sock.sendall(struct.pack(">H", len(body)) + body)
```

Note <code>sendall</code>: plain <code>send</code> may write only part of the buffer and return the count, which is the same stream
property on the sending side. An empty <code>recv</code> means the peer closed the connection. A timeout set on the socket turns a
silent peer into a <code>socket.timeout</code> error instead of a hang.
"""),
    ("Market data: A and B feeds and dropped packets", r"""
Exchanges usually publish each multicast feed twice, on two separate lines often called A and B, with the same sequence numbers. A loss on
one line rarely hits the same message on the other, so the feed handler reads both and keeps the first copy of each sequence number. This
is called line arbitration:

```python
class Arbiter:
    def __init__(self, first_seq: int):
        self.next_seq = first_seq
        self.pending = {}            # seq -> message that arrived early

    def on_packet(self, seq: int, msg) -> list:
        if seq < self.next_seq or seq in self.pending:
            return []                # duplicate from the other line
        self.pending[seq] = msg
        out = []
        while self.next_seq in self.pending:
            out.append(self.pending.pop(self.next_seq))
            self.next_seq += 1
        return out                   # messages now safe to apply, in order
```

A real handler also sets a deadline. If a gap stays open for, say, a few milliseconds on both lines, it requests a retransmission or
marks the book stale, and it caps the size of <code>pending</code>.

Many drops happen on your own machine. If the application reads too slowly, the socket's receive buffer fills and the kernel discards
new packets. On Linux, <code>netstat -su</code> shows them as receive buffer errors. A larger buffer through <code>SO_RCVBUF</code>
absorbs short bursts, such as the market open, but a reader that is slower on average will drop no matter how large the buffer is.
"""),
    ("How messages are encoded", r"""
Text formats are easy to read and slow to parse. FIX, the long-standing protocol for order entry, sends tag and value pairs such as
<code>35=D</code> for a new order and <code>54=1</code> for a buy, separated by a control character, with a body length field near the
start and a checksum field at the end. JSON is common for internal and vendor web APIs. Parsing either one means scanning characters
and converting digits.

Binary formats put each field at a fixed offset with a fixed width, so decoding is a few memory reads. Many exchange feeds use formats
of this kind, and Simple Binary Encoding is a common standard for them. Python's <code>struct</code> handles a fixed layout:

```python
import struct
# seq (u64), symbol id (u32), price in ticks (i64), qty (u32), side (u8)
TRADE = struct.Struct("<QIqIB")
raw = TRADE.pack(1_001, 42, 1_874_400, 300, 1)
seq, sym, px, qty, side = TRADE.unpack(raw)
print(TRADE.size)   # 25 bytes
```

Agree on byte order, since <code>&lt;</code> and <code>&gt;</code> give different numbers from the same bytes. Plan for change, too.
Schemas with numbered fields, such as Protocol Buffers, let an old reader skip fields it does not know, so a producer can add a field
without breaking every consumer on the same day.
"""),
    ("Calls between services", r"""
Research platforms are full of request and reply calls over HTTP or gRPC: fetch a universe, submit a simulation, read a result. Each one
needs three settings chosen on purpose. A connect timeout bounds how long to wait for the connection, often about a second inside a
data centre. A read timeout bounds how long to wait for the reply, set from the slowest healthy response plus a margin. A retry policy
says which errors to retry, how many times, and with what backoff, and it applies only to requests that are safe to repeat.

```python
import requests
session = requests.Session()                 # reuses connections
resp = session.get("https://refdata.internal/universe",
                   params={"date": "2024-06-03"},
                   timeout=(1.0, 5.0))       # connect, read
resp.raise_for_status()
```

The default in <code>requests</code> is no timeout at all, so one hung server can freeze a worker forever. HTTP/2, which gRPC uses,
carries many requests over one connection at once, which removes the cost of a connection per call. It also means one slow stream on a
shared connection can make the others look slow, so watch per-call latency rather than only connection counts.
"""),
    ("Looking at the network when something is wrong", r"""
Start with the cheapest facts. <code>ping</code> gives round-trip time and loss, though some networks block it. <code>mtr</code> shows
the time and loss at each hop, which tells you whether a problem is near you or far away. A slow first request after a quiet period may
be a DNS lookup, so time <code>dig</code> on the host name too.

<code>ss -ti</code> on Linux prints, for each TCP connection, the measured round-trip time, the congestion window, and the number of
retransmissions. Retransmissions climbing on one connection point at loss on its path. A small congestion window on a long link
explains low throughput without any loss.

<code>tcpdump</code> captures packets so you can see exactly what was sent and when: <code>tcpdump -i eth0 -w cap.pcap port
9001</code>, then open the file in Wireshark. A capture settles arguments such as "we never received it" against "we sent it at
09:30:00.004", and that kind of argument comes up often between a firm and a vendor.
"""),
]

MODULE["interview"] = [
    ("Why do exchanges publish market data over UDP multicast instead of TCP?", r"""
One send reaches every subscriber, so the exchange's cost does not grow with the number of firms, and every firm receives the data at
the same moment. There is no per-receiver acknowledgement or retransmission, so one slow or lossy receiver cannot slow the others, and
there is no head-of-line blocking. Reliability moves to the receiver: sequence numbers to detect gaps, redundant A and B lines to fill
most of them, and a recovery service or snapshot for the rest.
"""),
    ("A small request over TCP sometimes takes 40 ms instead of 0.2 ms. What could it be?", r"""
Nagle's algorithm interacting with delayed acknowledgements: the client holds back its small write until the previous one is acked, and
the server delays the ack. Setting <code>TCP_NODELAY</code> on the client usually fixes it. If the spikes are about 200 ms instead,
suspect packet loss and the minimum retransmission timeout, and check retransmission counters with <code>ss -ti</code>.
"""),
    ("Write code that reads length-prefixed messages from a TCP socket.", r"""
Keep reading until you have the full 2- or 4-byte length, decode it with <code>struct</code>, check it against a maximum, then read
exactly that many body bytes, looping because <code>recv</code> can return less. Treat an empty read as the peer closing. Set a socket
timeout. For a non-blocking or async version, keep a buffer, append every read, and cut off as many complete frames as the buffer holds.
"""),
    ("How much data can one TCP connection move between London and New York per second?", r"""
Throughput is capped at window divided by round-trip time. With a 70 ms round trip and a 64 KB window that is about 7.5 Mbit/s. To fill
1 Gbit/s you need a window of about 1 × 10^9 × 0.07 / 8 ≈ 8.75 MB in flight, which modern kernels reach with window scaling if the
buffers are large enough. Any packet loss shrinks the congestion window and cuts throughput sharply, so bulk copies over long links
often use several parallel connections.
"""),
]

MODULE["deeper"].append(("What a new HTTPS connection costs", r"""
A request on a fresh HTTPS connection waits for several round trips before the first byte of the answer. TCP's handshake takes one.
TLS 1.3 adds one more to agree on keys, and TLS 1.2 adds two. Then the request and response take one. With TLS 1.3 that is about three
round trips for the first request, against one for a request on a connection that is already open. Add a DNS lookup if the name is not
cached, and a few milliseconds of CPU for the key exchange and certificate checks.

Inside one data centre the round trip is about 0.5 ms, so a new connection costs a millisecond or two, which matters only at high rates.
Between London and New York the round trip is about 70 ms, so a fresh connection makes each request cost about 210 ms instead of 70 ms.
A loop of 1,000 calls takes 1,000 × 0.21 s = 210 seconds, about three and a half minutes, on new connections and 70 seconds on one kept-alive
connection. Twenty pooled connections in parallel bring it to about 1,000 / 20 × 0.07 = 3.5 seconds.

```python
import requests
from requests.adapters import HTTPAdapter

session = requests.Session()
session.mount("https://", HTTPAdapter(pool_connections=4, pool_maxsize=20))
# reuse session for every call; one thread pool of 20 workers shares it
```

Some clients open a new connection on every call by default, including <code>urllib.request.urlopen</code> and a bare
<code>requests.get</code>. Opening thousands of short connections causes a second problem: each closed connection sits in TIME_WAIT on the
side that closed it for a minute or more, and a busy client can run out of local ports. Keep connections in a pool, set timeouts for
connecting and reading separately, and measure connection setup apart from server time when a call is slow.
"""))

MODULE["interview"].append(("A job makes 1,000 HTTPS calls to an API in another region and takes over three minutes. What do you check?", r"""
Whether each call opens a new connection. With a 70 ms round trip, TCP and TLS 1.3 setup add about two round trips, so each call costs
about 210 ms and 1,000 calls take 210 seconds in series. Reuse connections with a session and a pool, which brings each call to about one
round trip, then run calls concurrently, for example 20 at a time, which brings the job to a few seconds. Also check DNS caching, the
vendor's rate limit, and whether a batch endpoint exists, since one call for 1,000 items beats any client tuning.
"""))

MODULE["deeper"].append(("DNS and load balancers", r"""
Before any connection, the client turns a name into an address. The resolver checks a local cache, then asks a DNS server, and every
answer carries a time to live, the number of seconds it may be cached. Failover by DNS is only as fast as that TTL and the clients that
respect it. A record with a 300-second TTL can send clients to a dead address for five minutes after you change it, and a process that
resolved the name once and kept its connection open never looks again. Python's <code>socket</code> module asks the operating system
for each new connection and keeps no cache of its own, so caching depends on the host.

Containers add a surprise. Kubernetes writes <code>ndots:5</code> into each pod's <code>/etc/resolv.conf</code>, so a name with fewer
than five dots, such as <code>api.vendor.com</code>, is first tried with each cluster search domain appended. One lookup becomes several,
and a slow DNS server turns into slow first requests. Writing the name with a trailing dot, <code>api.vendor.com.</code>, skips the
search list.

A load balancer then picks a backend. A layer 4 balancer forwards TCP connections: it chooses a backend when the connection opens and
passes bytes through, so every request on one long-lived connection goes to the same server. A layer 7 balancer reads HTTP. It can route
each request by path or header, retry on another backend, and terminate TLS. The difference shows up with gRPC, which keeps one HTTP/2
connection open and sends every call over it. Behind a layer 4 balancer, all of one client's calls land on one server while the others
sit idle. Use a balancer that understands HTTP/2, or balance on the client across several connections.

Balancers also decide what happens in a deploy. They stop sending new work to a backend that fails its health check, and a good rollout
drains each backend first: no new connections, in-flight requests finish, then the process gets SIGTERM and exits, as in the operating
systems module.
"""))

MODULE["deeper"].append(("Connections that die while idle", r"""
Between your service and its database sit NAT gateways, firewalls, and load balancers. Each one tracks open connections in a table with
an idle timeout. An AWS Application Load Balancer drops a connection after 60 idle seconds by default, and a Network Load Balancer after
350. When the entry expires, the device forgets the connection and tells neither end. Your pool still holds the socket as open. The
next query on it either disappears, and the client waits through retransmissions for many minutes, or comes back as a reset:
"connection reset by peer". The usual victims are pools that sit quiet overnight, consumers that wait between batches, and long SQL
queries that send no bytes while they run.

A reset is different from a clean close. A clean close sends FIN, which your reader sees as an empty <code>recv</code>. A reset, RST,
means the other side, or a device in between, received a packet for a connection it does not know.

TCP keepalive sends a small probe on an idle connection. That keeps the middlebox entry alive and detects a dead peer. Linux waits 7,200
seconds by default before the first probe, far longer than those timeouts, so set it per socket. The option names below are the Linux
ones:

```python
import socket
s = socket.create_connection(("db.internal", 5432))
s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60)   # first probe after 60 s idle
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 10)  # then every 10 s
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 3)     # give up after 3 misses
```

Drivers and pools expose the same controls. PostgreSQL's libpq accepts <code>keepalives_idle</code> in the connection string.
SQLAlchemy's <code>pool_pre_ping</code> tests each connection before handing it out, and <code>pool_recycle</code> replaces connections
older than a set age, which you set below the shortest idle timeout on the path.
"""))

MODULE["interview"].append(("Walk through what happens when a Python service calls https://refdata.internal/universe.", r"""
DNS first: the resolver checks its cache and asks a DNS server, which returns an address with a TTL. Then a TCP handshake to port 443,
one round trip, and a TLS 1.3 handshake, one more, which checks the server's certificate against the name. The client sends the HTTP
request, often through a layer 7 load balancer that terminates TLS, picks a healthy backend, and forwards it. The server reads framed
HTTP, runs the handler, and replies. Finish with what a senior engineer adds: reuse the connection from a pool so later calls cost one
round trip, set connect and read timeouts, and know which hop to measure when the call is slow.
"""))

MODULE["interview"].append(("Every morning the first requests from a service to its database fail with \"connection reset by peer\". Why?", r"""
Pooled connections sat idle overnight, and a NAT gateway, firewall, or load balancer on the path dropped them from its table after its
idle timeout. Neither end was told, so the first query on each stale socket gets a reset. Fix it on the client: TCP keepalive with a
first probe well under the shortest idle timeout, a pool that tests connections before use, such as <code>pool_pre_ping</code>, and
<code>pool_recycle</code> below the timeout. Make the first call retryable for safe reads. Confirm by finding the idle timeout of each
device on the path.
"""))

MODULE["interview"].append(("A gRPC service has six replicas, but one runs at 90% CPU while the others are idle. Why?", r"""
gRPC keeps a long-lived HTTP/2 connection and sends many calls over it. A layer 4 load balancer chooses a backend per connection, so
each client's connection, and every call on it, sticks to one replica. With a few clients, the load lands on one or two servers. Use a
layer 7 balancer that balances per request, such as Envoy, or client-side balancing over connections to every replica, and set a
maximum connection age so clients reconnect and spread out after a scale-up.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('12-python-concurrency',
     'A bounded queue makes a fast producer wait for a slow consumer: backpressure.',
     'A reader pulls messages from a TCP socket into a bounded queue. When the queue is full, how does the slowdown reach the sender, and what changes if the feed is UDP?',
     "TCP has flow control: the receiver advertises how much buffer space it has, and the sender stops when it fills. If your reader stops calling recv because its bounded queue is full, the kernel buffer fills, the window shrinks to zero, and the sender's writes block. So bounding the queue pushes back all the way to the producer. UDP has no such mechanism, so a slow UDP reader drops packets instead."),
    ('11-operating-systems',
     'Every open socket uses a file descriptor, and a process has a limit on how many it can hold.',
     'A service opens a new HTTPS connection for every request. What two costs does that create, and what fixes both?',
     'Each open connection holds a socket descriptor, so a burst of slow requests can hit the descriptor limit and fail with "Too many open files", and each closed one lingers in TIME_WAIT, holding a local port. Each new connection also pays a TCP and TLS handshake of one or more round trips. A connection pool fixes both: it reuses a few long-lived sockets, which saves descriptors and round trips.'),
]
