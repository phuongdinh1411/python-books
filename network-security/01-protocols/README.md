# Part 1: Network protocols

Effort: 2 days. The job description asks for a "solid grasp of network protocols".

## In 60 seconds

- A new HTTPS request costs a DNS lookup, a TCP handshake (1 RTT) and a TLS 1.3 handshake (1 RTT) before the request goes out. Reusing connections (keep-alive, HTTP/2, connection pools) skips all three.
- TCP is a reliable, ordered byte stream with flow and congestion control. UDP sends independent datagrams with no ordering or retransmission. Market-data multicast uses UDP because a fresh price is worth more than a complete history, and adds its own sequence numbers to detect gaps.
- HTTP/2 multiplexes streams over one TCP connection, but one lost TCP segment still stalls every stream. HTTP/3 runs over QUIC (on UDP), which recovers loss per stream and sets up transport and encryption in one round trip.
- GET, HEAD and OPTIONS are safe. Those three plus PUT and DELETE are idempotent. POST and PATCH need an idempotency key before a client can retry them.
- To push from server to browser, use SSE for a one-way stream and WebSocket for two-way traffic.

**Do not confuse**

| Pair | Difference |
|---|---|
| Safe vs idempotent | No intended side effects vs the same effect however many times it is repeated. |
| HTTP-level vs TCP-level head-of-line blocking | One request blocks the next on a connection (fixed by HTTP/2) vs one lost packet blocks all streams (fixed by QUIC). |
| WebSocket vs SSE | Bidirectional, custom framing after an upgrade vs server-to-client over plain HTTP with automatic reconnect. |
| Latency vs throughput | Time for one round trip vs volume per second. More bandwidth does not shorten an RTT. |

Read sections 1, 2 and 3 first, then 4 and 5. Section 6 can wait.

> Say this in the interview: "A new HTTPS connection costs a DNS lookup plus one round trip for TCP and one for TLS 1.3 before the first byte, so connection reuse and pooling often matter more than code optimizations."

## Learning objectives

- Trace a request from browser to server: DNS, TCP, TLS, HTTP, response.
- Explain the tradeoffs between TCP and UDP with real use cases.
- Explain what HTTP/2 and HTTP/3 fix, and what each still leaves broken.
- Choose between WebSocket, SSE and long polling.
- Read `ss`, `netstat` and `tcpdump` output during an incident.

## 1. The full journey of `GET https://api.example.com/data`

Interviewers ask this often. Walk through every step.

```
1. DNS resolution
   Browser cache → OS resolver cache (and /etc/hosts) → recursive resolver →
   root NS → TLD NS (.com) → authoritative NS → A record: 93.184.216.34
   The answer is cached for its TTL (e.g. 300 s)
   Tools: dig api.example.com, dig +trace api.example.com

2. TCP three-way handshake (1 RTT)
   Client → SYN                              → Server
   Client ← SYN-ACK                          ← Server
   Client → ACK                              → Server

3. TLS 1.3 handshake (1 RTT; a full TLS 1.2 handshake takes 2)
   Client → ClientHello (cipher suites, key_share)       → Server
   Client ← ServerHello (chosen suite, key_share),
            then encrypted: Certificate, CertificateVerify,
            Finished                                      ← Server
   Client → Finished, then the HTTP request at once       → Server
   (A resumed session can send 0-RTT early data with the ClientHello)

4. HTTP request
   GET /data HTTP/1.1
   Host: api.example.com
   Authorization: Bearer eyJhb...
   Accept: application/json

5. Server processing
   Load balancer → picks a healthy backend → routes the request
   Backend: auth check → DB query → serialize → response

6. HTTP response
   HTTP/1.1 200 OK
   Content-Type: application/json
   Cache-Control: max-age=60
   {"data": [...]}

7. TCP teardown (FIN and ACK in each direction)
   Closer → FIN    → Peer
   Closer ← ACK    ← Peer
   Closer ← FIN    ← Peer
   Closer → ACK    → Peer
   The side that closed first stays in TIME_WAIT for 2×MSL, so that late
   segments of this connection cannot be mistaken for a new one.
```

`curl` reports how long each phase took:

```bash
curl -o /dev/null -s -w 'dns %{time_namelookup}  tcp %{time_connect}  tls %{time_appconnect}  ttfb %{time_starttransfer}  total %{time_total}\n' https://example.com/
```

## 2. TCP and UDP

### TCP (Transmission Control Protocol)

TCP guarantees delivery (it retransmits lost segments), order, and no duplicates. It also controls flow (the receiver advertises how much buffer it has) and congestion (slow start, then additive increase and multiplicative decrease).

The costs are a handshake of 1 RTT before any data, head-of-line blocking (one lost segment holds back everything behind it), and extra latency whenever a retransmission is needed.

Use it for HTTP/1.1 and HTTP/2, database connections, SSH, SMTP, and anything where a missing byte is worse than a late one.

### UDP (User Datagram Protocol)

UDP gives no delivery guarantee, no ordering and no flow control. In exchange there is no handshake, no head-of-line blocking, and multicast works.

Common uses:

- DNS: one small request and response, and the client retries if needed.
- Video and audio calls: a stale frame is worse than a missing one.
- Online games, where latency matters more than completeness.
- QUIC and HTTP/3, which build reliability on top of UDP in user space.
- Market-data multicast, where one tick feed reaches many consumers at once.

### When UDP makes sense in finance

```
Market data feeds (exchanges such as Nasdaq, CME):
  - Ticks are broadcast by UDP multicast to every subscriber at once
  - Each message has a sequence number; a gap means a lost packet
  - Gaps are filled from a separate recovery channel (often TCP), or the
    consumer waits for the next snapshot
  - Latency matters more than receiving every packet the first time

Low-latency trading:
  - The kernel network stack adds microseconds per message
  - Kernel bypass (Solarflare Onload/ef_vi, DPDK) moves packet handling into
    user space and cuts that to around a microsecond; it is used for UDP
    feeds and also for TCP order entry
  - Order entry still needs reliable delivery, so it stays on TCP

Control plane (REST APIs, databases): TCP
Market-data plane: often UDP multicast
```

### TCP flow control and congestion control

```
Flow control (set by the receiver):
  The receiver advertises a window: how much free buffer it has
  The sender never has more unacknowledged data in flight than the window
  As the receiver's buffer fills, the window shrinks: this is backpressure
  Window = 0: the sender stops until the receiver reads and reopens it

Congestion control (set by the sender's view of the network):
  Slow start: begin with a small congestion window, double it each RTT
  AIMD: add about one segment per RTT, halve the window on loss
  CUBIC (the Linux default) grows faster on paths with high bandwidth × RTT;
  BBR models bandwidth and RTT instead of reacting to loss

What a backend engineer tunes:
  - Buffer sizes: SO_RCVBUF and SO_SNDBUF for high-throughput, high-RTT links
  - Nagle's algorithm holds back small writes to batch them; TCP_NODELAY
    turns it off for latency-sensitive request/response traffic
  - TIME_WAIT pile-up from many short connections: reuse connections with
    a pool. SO_REUSEADDR is a different fix: it lets a restarted server bind
    its port while old connections are still in TIME_WAIT
```

## 3. HTTP versions

### HTTP/1.1

A connection carries one request at a time. Pipelining exists in the spec but is broken in practice, so a slow response blocks the next request on that connection (HTTP-level head-of-line blocking). Browsers work around it by opening about six connections per host.

HTTP/1.1 improved on 1.0 with keep-alive by default (one TCP connection reused for many requests), chunked transfer encoding, the `Host` header (several sites on one IP) and range requests. Headers are uncompressed text and are repeated on every request.

### HTTP/2

```
Improvements:
  - Multiplexing: many requests interleaved over ONE TCP connection
  - Header compression (HPACK): repeated headers shrink to a few bytes
  - Binary framing, cheaper to parse than text
  - Server push existed but is gone in practice: Chrome removed it in 2022.
    Use 103 Early Hints or preload links instead

Still has:
  - TCP head-of-line blocking: one lost TCP segment stalls ALL streams,
    because they share one ordered TCP byte stream

Where HTTP/2 helps:
  - APIs with many small requests (header overhead dominates)
  - Browsers loading many assets from one host
  - Anything where a new TLS connection per request would be expensive
  - gRPC, which requires it
```

### HTTP/3 (QUIC)

```
Built on UDP instead of TCP:
  - No TCP head-of-line blocking: each QUIC stream is ordered independently
  - Transport and TLS 1.3 handshakes are combined: 1 RTT for a new
    connection (TCP + TLS 1.3 needs 2), 0-RTT when resuming
  - Connection migration: a connection is identified by a connection ID,
    not by IP and port, so it survives a phone moving from Wi-Fi to 4G
  - Always encrypted, including most of the transport headers

QUIC runs in user space (in the application or a library), not in the
kernel, so it can evolve faster but costs more CPU per byte than kernel TCP.

Real-world use: browsers and the big CDNs (Google, Cloudflare, Fastly) support it,
and it carries a large share of browser traffic to them.

Backend implications:
  - Most teams get HTTP/3 by enabling it on the CDN or edge proxy
  - Between internal services HTTP/2 is still the norm, and gRPC runs on it
  - Some corporate firewalls block UDP 443; clients fall back to HTTP/2
```

### HTTP methods: safety and idempotency

```
Safe       = no intended change to server state (can be cached, prefetched, retried)
Idempotent = sending it N times has the same effect on state as sending it once

Method    Safe?    Idempotent?    Use for
GET       yes      yes            Retrieve a resource
HEAD      yes      yes            Same as GET, headers only
OPTIONS   yes      yes            CORS preflight, capability check
DELETE    no       yes            Delete (deleting twice leaves it deleted)
PUT       no       yes            Replace the whole resource
PATCH     no       not by default Partial update (depends on the patch format)
POST      no       no             Create a resource or trigger an action
```

Two common traps: DELETE is idempotent even though the second call returns 404, because the state is the same. PUT is idempotent and POST is not.

## 4. DNS

```
Resolution chain:
  Browser cache → OS stub resolver (checks /etc/hosts and its cache) →
  recursive resolver (ISP, corporate, or 8.8.8.8) → root nameserver (.) →
  TLD nameserver (.com) → authoritative nameserver →
  A record (IPv4) or AAAA record (IPv6)

Record types:
  A     → hostname to IPv4 address
  AAAA  → hostname to IPv6 address
  CNAME → alias to a canonical name (api.example.com → lb.example.com)
  MX    → mail servers for the domain
  TXT   → arbitrary text (SPF, DKIM, domain verification)
  NS    → nameservers responsible for the domain
  SRV   → service location (_sip._tcp.example.com → host:port)

TTL: how long resolvers may cache the answer
  High TTL (3600 s): fewer queries, survives a DNS outage, slow to change
  Low TTL (60 s): fast failover and migrations, more queries, more
  dependence on DNS; some clients and JVMs cache longer than the TTL anyway

DNS and load balancing:
  Round-robin DNS: return several A records, the client picks one
  GeoDNS: return the nearest site for the resolver's location
  Weighted DNS: return some IPs more often than others

Attack: cache poisoning
  A forged answer sends users to the attacker's IP
  Defenses: DNSSEC signs records; HTTPS means the forged server still
  cannot present a valid certificate for the name

Practical:
  $ dig api.example.com            # answer plus TTL, from your resolver
  $ dig +short api.example.com     # just the addresses
  $ dig +trace api.example.com     # follow the chain from the root
  $ dig api.example.com @8.8.8.8   # ask a specific resolver
```

## 5. WebSocket, SSE and long polling

### When to use each

```
                Server push   Client sends      Overhead per message        Stays open
Polling         on next poll  each poll         a full HTTP request         no
Long polling    when ready    each poll         a full HTTP request         per request
SSE             yes           separate requests a small text frame          yes
WebSocket       yes           yes, same socket  2 to 14 bytes of header     yes

Rules of thumb:
  Server-to-client only:     SSE (plain HTTP, auto-reconnect, Last-Event-ID)
  Two-way, low latency:      WebSocket
  Rare updates, simple infra: long polling
  Over HTTP/1.1, browsers allow about 6 connections per host, so many SSE
  tabs can exhaust them; over HTTP/2 the streams share one connection
```

### Long polling

```python
import asyncio

# The server holds the request open until data arrives or the timeout passes.
@app.get("/updates")
async def long_poll(last_id: int, timeout: float = 30):
    """Return when new data arrives or after timeout."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    while loop.time() < deadline:
        new_data = await db.fetch_since(last_id)
        if new_data:
            return new_data
        await asyncio.sleep(0.5)   # a real server would wait on a notification instead
    return []  # timeout: the client reconnects immediately

# The client sends the next request as soon as it gets a response.
# Each "push" costs a full HTTP request and response.
```

### Server-sent events (SSE)

```python
import json

from fastapi import FastAPI
from fastapi.responses import StreamingResponse

app = FastAPI()

@app.get("/stream/prices")
async def stream_prices(symbol: str):
    """Push price updates as they arrive."""
    async def event_generator():
        async for price in subscribe_to_prices(symbol):
            # SSE wire format: "id: ...\ndata: <payload>\n\n"
            yield f"id: {price['seq']}\ndata: {json.dumps(price)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # stop nginx from buffering the stream
        },
    )

# Browser client:
# const es = new EventSource('/stream/prices?symbol=AAPL');
# es.onmessage = e => console.log(JSON.parse(e.data));
# EventSource reconnects by itself and sends the last id in the
# Last-Event-ID header, so the server can resume from there.
```

### WebSocket

```python
import asyncio

from fastapi import WebSocket, WebSocketDisconnect

@app.websocket("/ws/market")
async def market_websocket(ws: WebSocket, token: str):
    # Authenticate before accepting. A token in the query string ends up in
    # access logs; a short-lived, single-use ticket limits the damage.
    user = verify_token(token)
    if not user:
        await ws.close(code=4001)   # before accept(): the handshake is rejected
        return

    await ws.accept()
    try:
        await ws.send_json({"type": "snapshot", "data": await get_snapshot()})

        # Two tasks: one reads subscriptions, one sends updates.
        async with asyncio.TaskGroup() as tg:
            tg.create_task(_receive_subscriptions(ws, user))
            tg.create_task(_send_updates(ws, user))
    except* WebSocketDisconnect:
        pass   # TaskGroup wraps errors in an ExceptionGroup, so use except*
    finally:
        cleanup(user)

async def _receive_subscriptions(ws: WebSocket, user):
    async for msg in ws.iter_json():          # ends quietly on a normal close
        if msg["type"] == "subscribe":
            user.subscriptions.add(msg["symbol"])
    raise WebSocketDisconnect()                # stop the sender task too

async def _send_updates(ws: WebSocket, user):
    async for update in price_feed():
        if update["symbol"] in user.subscriptions:
            await ws.send_json(update)
```

When either task fails, `TaskGroup` cancels the other one, so a disconnected client does not leave a sender running.

## 6. The OSI model, as far as a backend engineer needs it

```
Layer 7  Application   HTTP, gRPC, WebSocket, DNS, SMTP
Layer 6  Presentation  encodings (JSON, protobuf); TLS is often placed here
Layer 5  Session       mostly folded into layer 7 in practice
Layer 4  Transport     TCP, UDP: ports, reliability, flow control
Layer 3  Network       IP: addressing and routing
Layer 2  Data link     Ethernet, Wi-Fi: frames, MAC addresses
Layer 1  Physical      cables, fibre, radio

What you work with:
  L7: your code, HTTP headers, gRPC metadata
  L4: TCP and UDP, ports, connections, load balancers that do not read HTTP
  L3: IP routing, NAT, subnets, security groups
  L2/L1: infrastructure's job, but they matter for low-latency trading
  (NIC choice, cable length, switch hops)

Interview shortcut: "I work mostly at L7 and L4, and know enough L3
  to debug routing, NAT and firewall problems."

Debugging by layer:
  curl -v https://api.example.com    # L7: HTTP status, headers, TLS details
  nc -vz api.example.com 443         # L4: can a TCP connection be opened?
  ping api.example.com               # L3: ICMP reachability (often blocked)
  traceroute api.example.com         # L3: the routing path
  ss -tnp state established          # L4: open connections and their process
  ss -tlnp                           # L4: listening ports
  tcpdump -i eth0 port 443           # packets on the wire
```

## Exercises

### Exercise 1: trace a slow request

An API endpoint takes 800 ms instead of 50 ms. Work out how you would find the slow step: DNS, the TCP handshake, TLS, server processing, or the database. Use the `curl -w` timing command from section 1, `tcpdump`, and the application's traces.

### Exercise 2: connection pooling

Write a Python script that:

- makes 100 HTTP requests without connection reuse (a new `httpx.Client` per request) and measures the time;
- makes 100 requests through one `httpx.Client`, which keeps a connection pool, and measures again;
- explains the difference in terms of TCP and TLS handshakes saved.

### Exercise 3: WebSocket or SSE

Choose one for each scenario and explain why:

1. A live stock ticker that pushes prices to a dashboard.
2. A collaborative code editor where several users edit at once.
3. Streaming logs from a running job.
4. A chat application.

## Interview questions

Answer aloud first, then open the answer.

1. What happens between typing a URL and seeing the first byte of response?
   <details><summary>Answer</summary>

   DNS resolution (local caches, then a recursive resolver), the TCP three-way handshake (1 RTT), the TLS 1.3 handshake with certificate validation (1 RTT), sending the HTTP request (possibly through a load balancer or proxies), server processing, and the first response byte. On a reused connection only the request and processing remain.

   </details>

2. When would you choose UDP over TCP in a financial system?
   <details><summary>Answer</summary>

   When a fresh value matters more than a complete history and a late retransmission is useless: market-data feeds, often UDP multicast to many subscribers, with sequence numbers to detect gaps and a recovery channel or snapshots to fill them. Orders and anything else that must arrive use TCP.

   </details>

3. What problem does HTTP/2 multiplexing solve? What problem does it NOT solve?
   <details><summary>Answer</summary>

   It removes HTTP/1.1's one-request-at-a-time limit per connection (HTTP-level head-of-line blocking, which forced browsers to open many parallel connections) by multiplexing streams over one connection, and it compresses headers. It does not solve TCP-level head-of-line blocking: one lost packet stalls every stream on that connection.

   </details>

4. What is HTTP/3 / QUIC and what does it fix that HTTP/2 couldn't?
   <details><summary>Answer</summary>

   HTTP over QUIC, a transport built on UDP with TLS 1.3 built in. A lost packet stalls only its own stream, a new connection takes 1 RTT for transport and encryption together (0-RTT on resumption), and connections survive IP changes because they are identified by connection IDs.

   </details>

5. Which HTTP methods are idempotent? Which are safe?
   <details><summary>Answer</summary>

   Safe (no state change intended): GET, HEAD, OPTIONS, TRACE. Idempotent: all safe methods plus PUT and DELETE. POST and PATCH are neither by default.

   </details>

6. What is the difference between WebSocket and SSE? When would you pick each?
   <details><summary>Answer</summary>

   WebSocket is full-duplex messaging over one upgraded connection: use it for interactive two-way traffic (a trading UI sending orders, chat). SSE is a server-to-client event stream over plain HTTP with automatic reconnect and `Last-Event-ID`. It is simpler and passes through proxies more easily, so it suits price feeds and notifications where the client only listens.

   </details>

7. What is DNS TTL and what is the tradeoff of setting it very low vs very high?
   <details><summary>Answer</summary>

   How long resolvers may cache a record. A low TTL allows fast failover and migrations but means more lookups and more dependence on DNS availability (and some clients ignore it). A high TTL means fewer lookups and resilience to DNS outages, but changes propagate slowly.

   </details>

8. What is TCP head-of-line blocking?
   <details><summary>Answer</summary>

   TCP delivers bytes strictly in order, so when one segment is lost, all later data waits in the receive buffer until the retransmission arrives, even data belonging to unrelated HTTP/2 streams.

   </details>

9. What does `TCP_NODELAY` do and when would you set it?
   <details><summary>Answer</summary>

   It disables Nagle's algorithm, which holds back small writes to combine them while it waits for ACKs. Set it for latency-sensitive small messages (trading, interactive RPC). Most HTTP clients and servers already set it.

   </details>

10. At which OSI layer does TLS operate?
    <details><summary>Answer</summary>

    It does not fit the OSI model neatly. TLS sits on top of TCP and below the application protocol. It is often placed at layer 6 (presentation) or described as "between 4 and 7". In the TCP/IP model it is part of the application layer.

    </details>

## Further reading

- [High Performance Browser Networking](https://hpbn.co/), a free book by Ilya Grigorik on TCP, TLS, HTTP/2 and WebSocket performance.
- [HTTP/3 explained](https://http3-explained.haxx.se/), a free book by Daniel Stenberg, the author of curl.
- [Cloudflare: what is TCP/IP?](https://www.cloudflare.com/learning/ddos/glossary/tcp-ip/)
- [MDN: an overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview)
