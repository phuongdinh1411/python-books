# Network protocols and secure communication

[All books](../README.md)

How data moves across a network and how to protect it in a production backend. The course was written for the WorldQuant Senior Backend Engineer job description, which asks for a "solid grasp of network protocols, API design, and secure communication implementations".

## Parts

| # | Topic | Effort |
|---|-------|--------|
| 1 | [Network protocols](01-protocols/README.md): TCP, UDP, HTTP/1.1 to HTTP/3, DNS, WebSocket and SSE | 2 days |
| 2 | [API design](02-api-design/README.md): REST, versioning, pagination, rate limiting, gRPC, webhooks | 2 days |
| 3 | [Secure communication](03-secure-communication/README.md): TLS, mTLS, JWT, OAuth 2.0, OWASP API risks, secrets | 2 days |

That is about a week of part-time study.

## What you should be able to do afterwards

You do not need to memorize RFCs. You need to be able to diagnose a production incident (why latency is high, why connections drop), design APIs that stay correct when they are versioned and paginated at scale, and close real attack paths such as SSRF, IDOR and leaked tokens. In an interview you should be able to explain each choice with its tradeoffs.

Each part opens with a one-minute summary and a "Do not confuse" table, and ends with exercises and interview questions whose answers are folded away. Answer each question aloud before you open it.

## Map of the topics

```
┌─────────────────────────────────────────────────────────────────────┐
│                    NETWORK KNOWLEDGE MAP                            │
├─────────────────┬───────────────────────────────────────────────────┤
│ PROTOCOLS       │ TCP/IP, UDP, HTTP/1.1, HTTP/2, HTTP/3 (QUIC),     │
│                 │ WebSocket, SSE, DNS, TLS 1.2/1.3                  │
├─────────────────┼───────────────────────────────────────────────────┤
│ API DESIGN      │ REST (idempotency, versioning, pagination),       │
│                 │ gRPC (protobuf, streaming), webhooks,             │
│                 │ rate limiting (token bucket), API gateway         │
├─────────────────┼───────────────────────────────────────────────────┤
│ SECURITY        │ TLS handshake, mTLS, JWT, OAuth 2.0,              │
│                 │ OWASP API Top 10 (BOLA, SSRF), injection,         │
│                 │ secrets management (Vault, AWS Secrets Manager)   │
└─────────────────┴───────────────────────────────────────────────────┘
```

## Five-minute cheat sheet

```
TCP       → reliable, ordered, connection-based (HTTP/1.1, HTTP/2, DB connections)
UDP       → independent datagrams, no ordering or retransmission (DNS, video, QUIC)
HTTP/1.1  → one request at a time per connection (keep-alive reuses the connection)
HTTP/2    → many multiplexed streams and compressed headers on one TCP connection
HTTP/3    → HTTP semantics over QUIC (UDP-based, no TCP head-of-line blocking)
WebSocket → full-duplex messages over one upgraded TCP connection
SSE       → server-to-client event stream over plain HTTP, reconnects by itself

REST      → stateless, resource-oriented, uses HTTP methods and status codes
gRPC      → protobuf contracts, generated clients, streaming, deadlines; smaller
            and cheaper to parse than JSON (measure the gain for your messages)
GraphQL   → client names the exact fields it wants, one endpoint

TLS       → encrypts the connection and authenticates the server by certificate
mTLS      → both sides present certificates (service-to-service identity)
JWT       → signed, readable token: header.payload.signature
OAuth 2.0 → delegated authorization: an app gets a scoped token to your data
            on another service without ever seeing your password
OIDC      → identity layer on OAuth 2.0 (the ID token says who logged in)

Token bucket → average rate r, bursts up to the bucket capacity
Leaky bucket → constant output rate, no bursts
```
