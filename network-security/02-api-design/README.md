# Part 2: API design

Effort: 2 days. The job description asks for "REST / gRPC, clean and well-documented interfaces".

## In 60 seconds

- REST models resources as nouns, uses HTTP methods as verbs, and returns precise status codes. An `Idempotency-Key` header makes a POST safe to retry.
- Additive changes need no new version. Removing or renaming a field, or changing what it means, does.
- Paginate with a keyset cursor (`WHERE (created_at, id) < (:c, :id) ORDER BY … LIMIT n`), not OFFSET.
- Rate limit with a token bucket per verified identity, answer 429 with `Retry-After`, and keep the shared state in Redis, updated atomically by a Lua script.
- Use gRPC between internal services (typed contracts, streaming, deadlines) and REST for public and browser APIs.
- Sign webhooks with an HMAC over the timestamp and body, retry only failures that can succeed later, and have receivers deduplicate on a stable delivery ID.

**Do not confuse**

| Pair | Difference |
|---|---|
| 401 vs 403 | Not authenticated vs authenticated but not allowed. |
| Token bucket vs leaky bucket | Allows bursts up to capacity vs drains at a constant rate. |
| Offset vs cursor pagination | Cost grows with page depth and rows shift vs index seek, stable under inserts. |
| PUT vs PATCH | Replace the whole resource (idempotent) vs partial update (not necessarily idempotent). |

Read sections 1, 3 and 4 first, then 5 and 6. Sections 2 and 7 can wait.

> Say this in the interview: "Public APIs get cursor pagination, idempotency keys on POST, and a token-bucket limit per authenticated client that returns 429 with Retry-After."

## Learning objectives

- Design REST APIs that are versioned, paginated, idempotent and documented.
- Decide when gRPC is a better fit than REST, and write a gRPC service.
- Implement token-bucket and sliding-window rate limiting.
- Design a webhook system with retries and signature verification.
- Handle pagination over large tables and changes that must stay backward compatible.

## 1. REST design

### Resources, not actions

REST (Representational State Transfer) models the domain as resources, which are nouns, and uses HTTP methods for the actions.

```
RPC style (avoid in a REST API):
  POST /getUser
  POST /createOrder
  POST /cancelOrder

Resource style:
  GET    /users/{id}
  POST   /orders
  DELETE /orders/{id}
  PATCH  /orders/{id}      # partial update
  PUT    /orders/{id}      # full replacement
  POST   /orders/{id}/cancel   # an action that is not CRUD is fine as a sub-resource

Resource naming:
  /users              → collection
  /users/{id}         → one resource
  /users/{id}/orders  → sub-collection (orders that belong to a user)
  /orders?user_id=42  → filtering with query parameters, instead of nesting

Avoid nesting deeper than two levels:
  Too deep: /users/{uid}/orders/{oid}/items/{iid}/comments
  Better:   /comments?item_id={iid}
```

### Status codes

```
2xx success:
  200 OK           → GET, PUT, PATCH succeeded
  201 Created      → POST created a resource (send Location: /resource/{id})
  202 Accepted     → async operation started (return a job id to poll)
  204 No Content   → success with no body (often DELETE)

3xx redirection:
  301 Moved Permanently → the resource has a new permanent URL
  304 Not Modified      → the client's cached copy is still valid (ETag / Last-Modified)

4xx client error:
  400 Bad Request   → malformed request
  401 Unauthorized  → not authenticated; send WWW-Authenticate with it
  403 Forbidden     → authenticated but not allowed
  404 Not Found     → no such resource (or one the caller must not know about)
  409 Conflict      → state conflict (duplicate, optimistic-lock failure)
  410 Gone          → deleted on purpose and will not come back
  422 Unprocessable Content → well-formed but fails validation
  429 Too Many Requests → rate limited (send Retry-After)

5xx server error:
  500 Internal Server Error → a bug or unexpected failure
  502 Bad Gateway           → an upstream returned an invalid response
  503 Service Unavailable   → overloaded or in maintenance (send Retry-After)
  504 Gateway Timeout       → an upstream did not answer in time

Interview traps:
  401 vs 403: 401 = "who are you?", 403 = "I know who you are, and no"
  404 vs 410: 410 says do not try again; 404 says nothing about the future
  400 vs 422: many APIs (FastAPI among them) use 422 for validation errors
              and keep 400 for requests they cannot parse
```

### Request and response format

Pick one envelope and use it everywhere.

```python
# Success (one resource)
{
    "data": {
        "id": "ord_abc123",
        "status": "completed",
        "total": "150.00",                     # money as a decimal string, not a float
        "created_at": "2024-01-15T09:30:00Z"  # always UTC, ISO 8601
    }
}

# Success (collection with cursor pagination)
{
    "data": [...],
    "meta": {
        "has_next": true,
        "next_cursor": "eyJpZCI6MTAwfQ"        # opaque to the client
    }
}
# A "total" count needs COUNT(*) over the whole filter, which gets expensive
# on large tables. Return it only when clients need it, or return an estimate.

# Error (always include a machine-readable code)
{
    "error": {
        "code": "VALIDATION_ERROR",          # for programs
        "message": "title is required",       # for people
        "details": [                          # one entry per field
            {"field": "title", "message": "must not be empty"},
            {"field": "priority", "message": "must be between 1 and 5"}
        ],
        "request_id": "req_7f9b2c3d"         # to find the request in logs
    }
}
```

RFC 9457 ("Problem Details for HTTP APIs", `application/problem+json`) standardizes an error body with `type`, `title`, `status` and `detail`. It is a good default for a new API.

## 2. API versioning

### Which changes break clients

Changes that keep backward compatibility (no new version needed):

- adding an optional field to a response, as long as clients ignore fields they do not know;
- adding an optional query parameter or a new endpoint;
- accepting input that used to be rejected.

Breaking changes (need a new version):

- removing or renaming a field, or changing its type (string to integer);
- making an optional field required;
- changing the behavior, status codes or error format of an existing endpoint;
- removing an endpoint;
- adding a value to an enum that clients switch on, which breaks strict clients. Document that clients must handle unknown values.

### Versioning strategies

```
Strategy 1: URL path versioning (most common)
  GET /v1/orders/{id}
  GET /v2/orders/{id}
  Pros: visible, cacheable, easy to test and to route in a gateway
  Cons: clients must change URLs to migrate

Strategy 2: header (media type) versioning
  GET /orders/{id}
  Accept: application/vnd.example.v2+json
  Pros: clean URLs
  Cons: invisible in a browser, caches need Vary: Accept, awkward to test

Strategy 3: query parameter versioning
  GET /orders/{id}?version=2
  Pros: easy to test in a browser
  Cons: mixes versioning with filtering, easy to forget

Recommendation:
  URL versioning (/v1/, /v2/), with v1 and v2 running side by side during migration.
  Announce the end of v1 with the Deprecation and Sunset headers:
    Deprecation: @1735603200
    Sunset: Tue, 31 Dec 2024 23:59:59 GMT

Gateway routing:
  /v1/* → v1-service:8080
  /v2/* → v2-service:8080
  Both run at once while clients migrate.
```

## 3. Pagination at scale

### Offset pagination: simple, slow on deep pages

```sql
-- GET /orders?page=5&per_page=50
SELECT * FROM orders
ORDER BY created_at DESC
LIMIT 50 OFFSET 200;  -- skip 200 rows, take the next 50

-- Problems:
-- 1. OFFSET still reads and discards the skipped rows, so cost grows with the offset.
--    Page 10,000 × 50 rows: OFFSET 500,000 reads 500K rows and throws them away
-- 2. Page drift: a row inserted while the user pages through shifts the rest,
--    so page N+1 may repeat or skip items
-- 3. Poor fit for data that changes constantly

-- Fine for: small tables, admin screens, a "jump to page N" requirement
```

### Cursor pagination

```python
# sketch: `db.fetch` stands for your driver (psycopg-style named parameters here)
# GET /orders                         → first page and next_cursor
# GET /orders?cursor=eyJpZCI6MTAwfQ   → next page

import base64
import json

def encode_cursor(last_id: int, last_ts: str) -> str:
    raw = json.dumps({"id": last_id, "ts": last_ts}).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()   # safe in a URL

def decode_cursor(cursor: str) -> dict:
    padded = cursor + "=" * (-len(cursor) % 4)
    try:
        return json.loads(base64.urlsafe_b64decode(padded))
    except ValueError as e:                # bad base64 or bad JSON
        raise InvalidCursor() from e       # → 400, not 500

async def get_orders(cursor: str | None, limit: int = 50) -> dict:
    if cursor:
        pos = decode_cursor(cursor)
        # The composite key (created_at, id) breaks ties on created_at
        rows = await db.fetch("""
            SELECT * FROM orders
            WHERE (created_at, id) < (%(ts)s::timestamptz, %(id)s)
            ORDER BY created_at DESC, id DESC
            LIMIT %(limit)s
        """, {"ts": pos["ts"], "id": pos["id"], "limit": limit + 1})
    else:
        rows = await db.fetch("""
            SELECT * FROM orders
            ORDER BY created_at DESC, id DESC
            LIMIT %(limit)s
        """, {"limit": limit + 1})

    has_next = len(rows) > limit      # fetched one extra row to find out
    items = rows[:limit]
    next_cursor = None
    if has_next:
        last = items[-1]
        next_cursor = encode_cursor(last["id"], last["created_at"].isoformat())

    return {"data": items, "meta": {"next_cursor": next_cursor, "has_next": has_next}}
```

Advantages:

- The cost does not grow with page depth. The query seeks into the index (O(log N)) and reads `limit` rows. It needs a matching composite index on `(created_at, id)`.
- New rows do not shift pages the client has already seen.

Disadvantages:

- There is no "jump to page N"; clients page forward one page at a time.
- "Opaque" only means clients should not build cursors themselves. Base64 is not encryption, and anyone can decode and edit a cursor. Validate it like any other input, or sign it with an HMAC if it carries anything the client must not change, such as a tenant ID or filters.

### Keyset pagination with explicit keys

The cursor above is keyset pagination with the key wrapped in a token. Exposing the keys directly is handy for ordered exports.

```sql
-- Financial time series: page by (symbol, valid_date)
-- GET /prices?after_symbol=AAPL&after_date=2024-01-15

SELECT *
FROM prices
WHERE (symbol, valid_date) > ('AAPL', '2024-01-15')  -- keyset condition
ORDER BY symbol ASC, valid_date ASC
LIMIT 100;

-- With an index on (symbol, valid_date): an O(log N) seek, then a range scan of 100 rows
-- Good for ordered financial data and time-series exports
```

## 4. Rate limiting

### Token bucket

```python
import time
from dataclasses import dataclass
from threading import Lock

@dataclass
class TokenBucket:
    """
    Tokens refill at `rate` per second up to `capacity`.
    Each request spends `cost` tokens; without enough tokens it is rejected.
    After 10 s with no requests the bucket is full again, so a burst of
    `capacity` requests can pass at once.
    """
    rate: float      # tokens per second
    capacity: float  # maximum tokens (the burst size)

    def __post_init__(self):
        self._tokens = self.capacity
        self._last_refill = time.monotonic()
        self._lock = Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        self._tokens = min(self.capacity, self._tokens + (now - self._last_refill) * self.rate)
        self._last_refill = now

    def consume(self, cost: float = 1.0) -> bool:
        """True if the request is allowed, False if it is rate limited."""
        with self._lock:
            self._refill()
            if self._tokens >= cost:
                self._tokens -= cost
                return True
            return False

    def wait_time(self, cost: float = 1.0) -> float:
        """Seconds until `cost` tokens are available (a value for Retry-After)."""
        with self._lock:
            self._refill()
            return max(0.0, (cost - self._tokens) / self.rate)
```

With several API servers the bucket must live in shared storage. The Lua script runs atomically inside Redis, so two servers cannot both spend the last token. It reads the clock from Redis itself: if each API server passed its own `time.time()`, clock differences between servers would add or remove tokens.

```python
import redis.asyncio as aioredis

BUCKET_SCRIPT = """
local key      = KEYS[1]
local rate     = tonumber(ARGV[1])   -- tokens per second
local capacity = tonumber(ARGV[2])   -- maximum tokens
local cost     = tonumber(ARGV[3])   -- tokens this request costs

local t   = redis.call('TIME')       -- {seconds, microseconds} from the Redis server
local now = tonumber(t[1]) + tonumber(t[2]) / 1e6

local data   = redis.call('HMGET', key, 'tokens', 'last_refill')
local tokens = tonumber(data[1]) or capacity
local last   = tonumber(data[2]) or now

tokens = math.min(capacity, tokens + math.max(0, now - last) * rate)

local allowed = 0
if tokens >= cost then
    tokens = tokens - cost
    allowed = 1
end
redis.call('HSET', key, 'tokens', tokens, 'last_refill', now)
-- A full bucket needs no state, so expire the key once it would have refilled
redis.call('EXPIRE', key, math.ceil(capacity / rate) + 1)
return allowed
"""

async def is_allowed(redis: aioredis.Redis, bucket: str,
                     rate: float = 10, capacity: float = 100) -> bool:
    script = redis.register_script(BUCKET_SCRIPT)   # cache this; it runs by SHA (EVALSHA)
    return bool(await script(keys=[f"ratelimit:{bucket}"], args=[rate, capacity, 1]))
```

### Sliding-window log

A sliding-window log counts requests in the last `window_seconds` exactly, so it has no boundary problem like a fixed window ("100 per minute" letting 200 through around 12:00:59 and 12:01:00). It still allows all `limit` requests in one instant; to smooth bursts, use a leaky bucket.

```python
import random
import time

# Sliding-window log in a Redis sorted set (score = timestamp).
# Rejected requests are recorded too, so a client that keeps hammering
# stays blocked. Memory is O(requests in the window) per key.
async def sliding_window_check(
    redis: aioredis.Redis,
    key: str,
    limit: int,
    window_seconds: int,
) -> bool:
    now = time.time()
    window_start = now - window_seconds
    request_id = f"{now}-{random.random()}"

    async with redis.pipeline(transaction=True) as pipe:
        pipe.zremrangebyscore(key, 0, window_start)   # drop entries older than the window
        pipe.zadd(key, {request_id: now})             # record this request
        pipe.zcard(key)                               # count the window
        pipe.expire(key, window_seconds + 1)
        results = await pipe.execute()

    return results[2] <= limit

# Leaky bucket: requests leave at a constant rate; the excess waits in a queue or is dropped.
# Unlike a token bucket it allows no bursts.
```

### Rate-limit middleware in FastAPI

```python
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

app = FastAPI()

@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    # Bucket by a VERIFIED identity. If you bucket by the raw X-API-Key header,
    # an attacker sends a new random key with each request and never hits the limit.
    api_key = request.headers.get("X-API-Key")
    client_id = await lookup_client_id(api_key) if api_key else None   # None if unknown
    bucket = f"key:{client_id}" if client_id else f"ip:{request.client.host}"

    if not await is_allowed(request.app.state.redis, bucket, rate=10, capacity=100):
        # Middleware runs outside FastAPI's exception handlers, so raising
        # HTTPException here would become a 500. Return the response directly.
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded"},
            headers={"Retry-After": "1"},
        )
    return await call_next(request)
```

Behind a load balancer, `request.client.host` is the proxy's address unless the server trusts the proxy's `X-Forwarded-For` (Uvicorn's `--proxy-headers` with `--forwarded-allow-ips`). Trust it only from your own proxies, or every client can claim any IP.

## 5. REST and gRPC

### When gRPC is the better fit

Advantages of gRPC:

- Protobuf's binary encoding is usually several times smaller than JSON and cheaper to parse. The exact ratio depends on the message, so measure it.
- The `.proto` file is the contract, and clients in a dozen languages are generated from it. Generated code catches type errors at compile time. It does not catch wire-breaking changes such as reusing a field number; run a checker like `buf breaking` in CI for that.
- It supports four call types: unary, server streaming, client streaming and bidirectional streaming.
- Deadlines and cancellation travel with the call to every downstream service.
- Many calls share one HTTP/2 connection.

Disadvantages:

- The binary format is hard to read with curl or a browser (use `grpcurl`).
- It needs HTTP/2 end to end. Browsers cannot call it directly; gRPC-Web goes through a proxy.
- One long-lived HTTP/2 connection defeats a layer-4 load balancer: every call goes to the same backend. Balance per request with an L7 proxy (Envoy) or on the client side.

Choose gRPC for calls between internal services, high-throughput paths where JSON costs show up in profiles, streaming (price feeds, logs), and systems written in several languages that share one API.

Choose REST for public APIs used by browsers, mobile apps and third parties, simple CRUD that maps well onto HTTP, and cases where easy debugging and HTTP caching matter.

### gRPC in Python

```protobuf
// 1. The contract: signals.proto
syntax = "proto3";

service SignalService {
    rpc GetSignal(SignalRequest) returns (SignalResponse);
    rpc StreamPrices(PriceStreamRequest) returns (stream PriceUpdate);
    rpc BatchCompute(stream SignalRequest) returns (stream SignalResponse);
}

message SignalRequest {
    string symbol = 1;
    string from_date = 2;
    string to_date = 3;
}

message SignalResponse {
    string symbol = 1;
    repeated double values = 2;
    string computed_at = 3;
}

message PriceStreamRequest {
    string symbol = 1;
}

message PriceUpdate {
    string symbol = 1;
    double price = 2;
}
```

```bash
# 2. Generate the Python modules signals_pb2.py and signals_pb2_grpc.py
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. signals.proto
```

```python
# sketch: compute_signal and subscribe_to_prices stand for your own code
# 3. Server
import asyncio
from datetime import datetime, timezone

import grpc
import signals_pb2
import signals_pb2_grpc

class SignalServicer(signals_pb2_grpc.SignalServiceServicer):
    async def GetSignal(self, request, context):
        values = await compute_signal(request.symbol, request.from_date, request.to_date)
        return signals_pb2.SignalResponse(
            symbol=request.symbol,
            values=values,
            computed_at=datetime.now(timezone.utc).isoformat(),
        )

    async def StreamPrices(self, request, context):
        """Server streaming: send each price as it arrives."""
        # If the client disconnects or its deadline passes, grpc.aio cancels
        # this coroutine, so the loop ends with CancelledError.
        async for price in subscribe_to_prices(request.symbol):
            yield signals_pb2.PriceUpdate(symbol=request.symbol, price=price)

    # BatchCompute is not implemented, so callers get status UNIMPLEMENTED.

async def serve() -> None:
    server = grpc.aio.server()
    signals_pb2_grpc.add_SignalServiceServicer_to_server(SignalServicer(), server)
    server.add_insecure_port("[::]:50051")   # use add_secure_port with TLS credentials in production
    await server.start()
    await server.wait_for_termination()

# 4. Client
async def main() -> None:
    async with grpc.aio.insecure_channel("localhost:50051") as channel:
        stub = signals_pb2_grpc.SignalServiceStub(channel)
        response = await stub.GetSignal(
            signals_pb2.SignalRequest(symbol="AAPL", from_date="2024-01-01", to_date="2024-12-31"),
            timeout=2.0,   # the deadline; always set one
        )
        print(response.values[:5])

        # Streaming call: still inside the `async with`, so the channel is open
        async for update in stub.StreamPrices(signals_pb2.PriceStreamRequest(symbol="AAPL")):
            print(update.price)

if __name__ == "__main__":
    asyncio.run(serve())
```

## 6. Webhooks

### Designing a webhook system

Your service notifies a client's server when something happens (an order completed, a signal computed, a job finished). You call them, so they do not have to poll you.

The pieces are:

1. Registration: the client registers a URL and the events it wants.
2. Publishing: your service records events internally, for example in an outbox table written in the same transaction as the change.
3. A dispatcher that picks up events and calls the client URLs.
4. Retries with backoff, and a dead-letter store for deliveries that keep failing.
5. A signature that lets the receiver prove the request came from you.

The URL is user input that your servers will fetch, which makes it an SSRF risk. Validate it and send deliveries through an egress proxy, as described in [Part 3](../03-secure-communication/README.md#api7-server-side-request-forgery-ssrf).

```python
# Webhook dispatcher with retries and a signature
import hashlib
import hmac
import json
import time

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential


def _retryable(exc: BaseException) -> bool:
    """Retry network errors, timeouts, 429 and 5xx. Never retry other 4xx."""
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == 429 or code >= 500
    return isinstance(exc, httpx.TransportError)


def sign(secret: str, timestamp: str, payload: bytes) -> str:
    """HMAC-SHA256 over "<timestamp>.<body>", the scheme Stripe uses."""
    message = timestamp.encode() + b"." + payload
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


class WebhookDispatcher:
    def __init__(self, client: httpx.AsyncClient):
        self._client = client     # one shared client, so connections are pooled

    async def deliver(self, webhook: Webhook, event: dict) -> None:
        # One logical delivery has one stable ID, reused by every retry, so the
        # receiver can deduplicate. An ID generated inside the retried function
        # would change on each attempt.
        delivery_id = event["event_id"]
        await self._send(webhook, event, delivery_id)

    @retry(
        retry=retry_if_exception(_retryable),
        stop=stop_after_attempt(5),
        wait=wait_exponential(min=1, max=60),
        reraise=True,                # the final error reaches the caller, which dead-letters it
    )
    async def _send(self, webhook: Webhook, event: dict, delivery_id: str) -> None:
        payload = json.dumps(event, sort_keys=True).encode()
        timestamp = str(int(time.time()))      # fresh per attempt, and signed with the body
        response = await self._client.post(
            webhook.url,
            content=payload,
            timeout=10.0,
            follow_redirects=False,
            headers={
                "Content-Type": "application/json",
                "X-Webhook-Signature": f"sha256={sign(webhook.secret, timestamp, payload)}",
                "X-Webhook-Timestamp": timestamp,
                "X-Webhook-Event": event["type"],
                "X-Delivery-ID": delivery_id,
            },
        )
        response.raise_for_status()   # 429/5xx are retried; other 4xx fail at once


# Receiver side: how your users check that a webhook came from you
def verify_webhook(payload: bytes, signature: str, timestamp: str, secret: str) -> bool:
    try:
        sent_at = int(timestamp)
    except ValueError:
        return False
    # Reject webhooks older than 5 minutes to limit replays
    if abs(time.time() - sent_at) > 300:
        return False
    expected = f"sha256={sign(secret, timestamp, payload)}"
    # compare_digest takes the same time wherever the strings differ (no timing leak)
    return hmac.compare_digest(expected, signature)
    # The time window limits replays, but duplicates inside it still arrive
    # (retries do exactly that). Receivers must also deduplicate on X-Delivery-ID.
```

Verify the signature over the raw request body, before any JSON parsing. Parsing and re-serializing can change bytes and break the signature.

## 7. API gateway

An API gateway handles the concerns every request shares:

- routing (`/v1/*` to service-v1, `/v2/*` to service-v2);
- authentication, such as validating a JWT before the request reaches a service;
- per-client rate limits at the edge;
- request and response changes such as stripping internal headers and adding a correlation ID;
- TLS termination, load balancing across instances, and request logs and latency metrics.

Keep business logic, heavy computation and database queries out of the gateway. It should stay a thin, fast router; once it holds domain logic, every team's release depends on it.

Common choices are Kong, AWS API Gateway, nginx, Envoy and Traefik.

A common interview question asks how an API gateway differs from a reverse proxy. Both route traffic. A gateway adds API concerns on top: authentication, rate limiting, request transformation and API keys. nginx is a reverse proxy; Kong, which is built on nginx, is an API gateway.

## Exercises

### Exercise 1: design a financial signals API

Design a REST API that serves computed alpha signals. Cover:

- the versioning strategy and how v1 clients move to v2;
- cursor pagination over millions of records;
- rate limits for different tiers (researcher and algorithmic trader);
- the error response format.

### Exercise 2: implement the token-bucket limiter

Implement it in Python and Redis, using the Lua script from section 4, with a rate of 10 tokens per second and a capacity of 20.

Check that a burst of 100 requests sent at once lets exactly 20 through. Then check that a steady 100 requests per second for 5 seconds lets through about 20 + 10 × 5 = 70.

### Exercise 3: gRPC or REST

Decide for each pair and explain why:

1. A public API for external hedge-fund partners who consume signals.
2. An internal call from order management to risk calculation, at high frequency.
3. A Python service calling a real-time model-scoring endpoint.
4. An admin dashboard calling the user-management service.

## Interview questions

Answer aloud first, then open the answer.

1. What is idempotency? Which HTTP methods are idempotent?
   <details><summary>Answer</summary>

   Repeating a request has the same effect on server state as sending it once (the response may differ, e.g. a second DELETE returns 404). Idempotent methods: GET, HEAD, OPTIONS, PUT, DELETE. POST and PATCH are not; add an `Idempotency-Key` header whose result the server stores and replays.

   </details>

2. What is the difference between 401 and 403?
   <details><summary>Answer</summary>

   401 means not authenticated: credentials are missing, invalid, or expired, and the client should authenticate (the response carries `WWW-Authenticate`). 403 means authenticated but not permitted. For resources the caller should not know exist, return 404 instead.

   </details>

3. Why is offset pagination broken at scale? What's the alternative?
   <details><summary>Answer</summary>

   `OFFSET n` makes the database read and discard n rows, so deep pages get slower (cost grows with the offset). Rows inserted or deleted between requests also shift pages, causing duplicates or skipped items. Use keyset/cursor pagination instead.

   </details>

4. How does a token bucket differ from a leaky bucket?
   <details><summary>Answer</summary>

   A token bucket refills tokens at rate r up to capacity b, and each request spends one: bursts up to b are allowed while the average stays at r. A leaky bucket queues requests and lets them out at a constant rate (or drops the excess), so the output is smooth, with no bursts.

   </details>

5. What does `Retry-After` header communicate to clients?
   <details><summary>Answer</summary>

   How long the client should wait before retrying (seconds or an HTTP date), sent with 429 or 503. Clients that honor it avoid retry storms.

   </details>

6. When would you choose gRPC over REST?
   <details><summary>Answer</summary>

   For internal calls where you control both sides: strict protobuf schemas with generated code, smaller payloads, bidirectional streaming, and propagated deadlines and cancellation. Keep REST for public APIs, browsers (gRPC-Web needs a proxy), and easy debugging and caching.

   </details>

7. What is the purpose of an HMAC signature on a webhook?
   <details><summary>Answer</summary>

   It proves the payload came from someone holding the shared secret and was not modified. Sign a timestamp together with the body, reject old timestamps to limit replay, and compare signatures in constant time. It does not stop duplicate deliveries; deduplicate on the delivery ID.

   </details>

8. What breaks backward compatibility in a REST API?
   <details><summary>Answer</summary>

   Removing or renaming fields, changing a field's type or meaning, making optional input required, changing status codes or error formats, and changing URLs or default behavior. Adding optional fields or new endpoints is compatible, provided clients ignore unknown fields.

   </details>

9. What is cursor-based pagination and why does its cost not grow with page depth?
   <details><summary>Answer</summary>

   The client sends an opaque cursor encoding the last row's sort key, e.g. `(created_at, id)`. The query `WHERE (created_at, id) < (:c, :id) ORDER BY created_at DESC, id DESC LIMIT n` seeks straight into a composite index: about O(log N) to find the start plus the page size, independent of depth, and stable under inserts.

   </details>

10. What should and should NOT go into an API gateway?
    <details><summary>Answer</summary>

    Should: edge concerns such as TLS termination, token validation, coarse rate limiting, routing, request-size limits, CORS, logging and metrics. Should not: business logic, per-domain data transformations, or fine-grained authorization that needs domain data. Those belong in the services; a gateway full of logic becomes a bottleneck and couples every team to it.

    </details>

## Further reading

- [IANA HTTP status code registry](https://www.iana.org/assignments/http-status-codes/)
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
- [gRPC Python basics](https://grpc.io/docs/languages/python/basics/)
- [Stripe: webhook signatures](https://docs.stripe.com/webhooks#verify-events), a widely copied design.
- [OpenAPI specification](https://swagger.io/specification/)
