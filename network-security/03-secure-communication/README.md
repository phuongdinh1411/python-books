# Part 3 — Secure Communication

> **Duration:** 2 days | **Priority:** 🔴 Critical
> *"Secure communication implementations"* — WorldQuant Senior Backend JD

## In 60 seconds

- **TLS** gives confidentiality, integrity, and server authentication. It does not give authorization, protect data at the endpoints, or hide metadata such as IPs and sizes.
- **TLS 1.3:** 1-RTT handshake, forward-secret AEAD cipher suites only. 0-RTT early data can be replayed, so allow it only for idempotent requests.
- **mTLS** authenticates the client by certificate for service-to-service identity; map the certificate's SAN to an identity exactly.
- **JWT** = signed, not encrypted, claims. Verify with an allowlisted algorithm plus `exp`, `iss`, `aud`. Short-lived access tokens; refresh tokens rotated on each use with reuse detection.
- **Top API risks:** BOLA (check ownership on every object), broken authentication, mass assignment, SSRF (resolve and check every IP, use an egress proxy), injection (parameterize).
- **Secrets** live in a secret manager, are injected at runtime, and are rotated — never in git or images.

**Do not confuse**

| Pair | Difference |
|---|---|
| Authentication vs authorization | Who you are vs what you may do. |
| Encoding vs encryption | JWT payloads are base64url, readable by anyone vs unreadable without the key. |
| OAuth 2.0 vs OpenID Connect | Delegated authorization (access tokens) vs identity layer on top (ID token). |
| Password hashing vs encryption | One-way and deliberately slow (Argon2id, bcrypt) vs reversible with a key. |
| CA signature vs CertificateVerify | Certificate binds a name to a public key vs proves the server holds the private key in this handshake. |

**Priority:** Must — Sections 1, 3, 5 · Should — 2, 4, 6 · Later — 7 (read once before the interview)

> **Say this in the interview:** "Access tokens are short-lived JWTs verified with a pinned algorithm, issuer, and audience. Refresh tokens are httpOnly cookies rotated on every use, and reuse of an old one revokes the whole token family."

---

## 🎯 Learning Objectives

- Explain the TLS 1.3 handshake and what changed from 1.2
- Design mTLS for service-to-service authentication
- Implement JWT correctly — including the attack vectors to avoid
- Know OAuth 2.0 flows and when to use each
- Defend against OWASP Top 10 API vulnerabilities
- Manage secrets correctly in production (never hardcode)

---

## Section 1 — TLS: How the Encrypted Channel Is Established

### TLS 1.3 Handshake (1 RTT)

```
Client                                           Server
  │                                                │
  │── ClientHello ──────────────────────────────► │
  │   - TLS version: 1.3                           │
  │   - Supported cipher suites                    │
  │   - key_share (Diffie-Hellman public key)      │
  │   - Random nonce                               │
  │                                                │
  │ ◄── ServerHello ────────────────────────────── │
  │     - Chosen cipher suite                      │
  │     - key_share (server DH public key)         │
  │   [everything below is already encrypted]      │
  │     - EncryptedExtensions                      │
  │     - Certificate (server's identity)          │
  │     - CertificateVerify (signature over the    │
  │       handshake with the server's private key) │
  │     - Finished (MAC of handshake)              │
  │                                                │
  │── Finished ──────────────────────────────────► │
  │                                                │
  │════════ Encrypted Application Data ═══════════│

Total: 1 RTT before the client can send application data

TLS 1.2 (full handshake) needed 2 RTTs — 1 RTT more than 1.3
TLS 1.3 also: removed RSA key exchange (forward secrecy is mandatory),
  removed weak ciphers, encrypts the server certificate
TLS 1.3 0-RTT: a resuming client sends "early data" together with ClientHello
  → Security note: early data is replayable — only use it for idempotent requests
```

Remember: **ClientHello + key_share → ServerHello + key_share → everything after is encrypted.** Key agreement happens in the first message pair, which is why 1.3 saves a round trip.

### What TLS Provides

```
Confidentiality: data is encrypted (AES-GCM, ChaCha20)
  → Even if attacker intercepts packets, they see ciphertext only

Integrity: data cannot be modified in transit without detection (HMAC/AEAD)
  → Any bit flip in ciphertext → decryption fails → error

Authentication: server identity verified via certificate
  → The certificate is signed by a CA's private key (the issuer vouches for
    "this public key belongs to api.example.com")
  → In the handshake, CertificateVerify is signed with the SERVER's private key
    (proves the server actually holds the key matching the certificate)
  → Client verifies: chain to a trusted root, not expired, name matches SAN

NOT provided by TLS alone:
  ✗ Client authentication (client is anonymous unless mTLS is used)
  ✗ Protection against compromised server (server has the plaintext)
  ✗ Protection if certificate authority is compromised
```

### Certificate Hierarchy

```
Root CA (self-signed, pre-installed in OS/browser trust store)
  ↓ signs
Intermediate CA (issued by Root CA)
  ↓ signs
Server Certificate (issued for api.example.com)

Verification chain (client does this automatically):
  1. Is the server cert signed by an Intermediate CA I trust?
  2. Is that Intermediate CA signed by a Root CA in my trust store?
  3. Does a Subject Alternative Name (SAN) match the hostname I requested?
     (modern clients ignore CN for hostname matching — a cert without SAN fails)
  4. Is the cert within its validity period (not expired)?
  5. Is the cert revoked? (OCSP / OCSP stapling / CRL — often soft-fail in practice)

Tools:
  openssl s_client -connect api.example.com:443    # inspect cert
  openssl x509 -in cert.pem -text -noout          # decode a cert
  curl -v --cert client.pem --key key.pem ...      # client cert (mTLS)
```

### TLS in Python

```python
import ssl
import httpx

# HTTPS client (verify server cert — always do this in production)
client = httpx.Client(verify=True)  # True = use system trust store

# Custom CA (internal services with private CA)
client = httpx.Client(verify="/path/to/internal-ca.pem")

# mTLS client (present client certificate)
client = httpx.Client(
    cert=("/path/to/client.pem", "/path/to/client.key"),
    verify="/path/to/server-ca.pem",
)

# NEVER in production:
client = httpx.Client(verify=False)  # disables all certificate verification!
```

---

## Section 2 — mTLS: Mutual TLS

### What mTLS Adds

```
Standard TLS: only the server presents a certificate
  → Client verifies the server is who it claims to be
  → Server has NO idea who the client is (anonymous)

mTLS: BOTH sides present certificates
  → Client verifies server ✅ (same as TLS)
  → Server verifies client ✅ (client must present a trusted cert)

Use cases:
  ✅ Service-to-service auth in microservices (no API keys needed)
  ✅ Internal APIs that must not be accessible from outside
  ✅ Zero-trust architecture (every service proves its identity)
  ✅ Hardware/IoT devices calling a backend (device cert embedded)

Tools:
  Service mesh: Istio, Linkerd (auto-inject mTLS between services)
  DIY: generate client certs with internal CA, verify in nginx/app
```

### Setting Up mTLS

```bash
# 1. Create internal CA
openssl genrsa -out ca.key 4096
openssl req -new -x509 -days 1825 -key ca.key -out ca.pem \
    -subj "/O=WorldQuant/CN=Internal CA"

# 2. Create server certificate (signed by internal CA) — SAN is mandatory
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr -subj "/CN=api.internal"
printf "subjectAltName=DNS:api.internal\nextendedKeyUsage=serverAuth\n" > server.ext
openssl x509 -req -days 365 -in server.csr -CA ca.pem -CAkey ca.key \
    -CAcreateserial -extfile server.ext -out server.pem

# 3. Create client certificate (one per service)
openssl genrsa -out worker-service.key 2048
openssl req -new -key worker-service.key -out worker.csr \
    -subj "/CN=worker-service/O=WorldQuant"
printf "extendedKeyUsage=clientAuth\n" > client.ext
openssl x509 -req -days 365 -in worker.csr -CA ca.pem -CAkey ca.key \
    -CAcreateserial -extfile client.ext -out worker-service.pem
```

Option A — terminate mTLS in the app server. Uvicorn takes file paths, not an `SSLContext`:

```python
import ssl
import uvicorn

uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8443,
    ssl_certfile="/certs/server.pem",
    ssl_keyfile="/certs/server.key",
    ssl_ca_certs="/certs/ca.pem",        # CA that issued client certs
    ssl_cert_reqs=ssl.CERT_REQUIRED,     # handshake fails without a valid client cert
)
```

Option B — terminate mTLS at a proxy (nginx/Envoy/service mesh) and forward the verified identity:

```nginx
ssl_client_certificate /etc/nginx/certs/ca.pem;
ssl_verify_client on;
# Overwrite (never append to) the identity header so clients cannot forge it
proxy_set_header X-Client-Cert-Subject $ssl_client_s_dn;
```

```python
from fastapi import FastAPI, HTTPException, Request

app = FastAPI()

# Exact identity → permission mapping (authorization, not just authentication)
ALLOWED_CALLERS = {"CN=worker-service,O=WorldQuant": {"read:internal"}}

@app.get("/internal/data")
async def internal_data(request: Request):
    # Only trustworthy if (1) the proxy overwrites this header and
    # (2) the backend is unreachable except through the proxy (network policy).
    subject = request.headers.get("X-Client-Cert-Subject", "")
    if "read:internal" not in ALLOWED_CALLERS.get(subject, set()):
        raise HTTPException(403, "Unknown client service")
    return {"data": "sensitive internal data"}
```

Pitfall: substring checks like `"worker-service" in subject` also accept `CN=evil-worker-service`. Match the full verified identity.

---

## Section 3 — JWT: JSON Web Tokens

### JWT Structure

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9    ← Header (base64)
.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6Ikpva G4iLCJpYXQiOjE2MDAwMDAwMDB9  ← Payload (base64)
.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c  ← Signature (base64)

Header: { "alg": "HS256", "typ": "JWT" }
Payload: {
    "sub": "user_123",          # Subject (who the token is about)
    "iss": "api.example.com",   # Issuer (who created it)
    "aud": "api.example.com",   # Audience (who it's for)
    "iat": 1700000000,          # Issued At (Unix timestamp)
    "exp": 1700003600,          # Expiry (Unix timestamp — always set this!)
    "roles": ["researcher"],    # Custom claims
}
Signature: HMAC-SHA256(base64(header) + "." + base64(payload), secret)
```

### Correct JWT Implementation

```python
import jwt
from datetime import datetime, timedelta, timezone
from typing import Literal

SECRET_KEY = "from-vault-not-hardcoded"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = timedelta(minutes=15)
REFRESH_TOKEN_EXPIRE = timedelta(days=7)

def create_token(
    user_id: int,
    token_type: Literal["access", "refresh"],
    extra_claims: dict | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (ACCESS_TOKEN_EXPIRE if token_type == "access" else REFRESH_TOKEN_EXPIRE)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": expire,
        "iss": "api.example.com",          # always set issuer
        "aud": "api.example.com",          # always set audience
        **(extra_claims or {}),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str, expected_type: str = "access") -> dict:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={
                "require": ["exp", "iat", "sub", "iss", "aud"],  # enforce required claims
            },
            issuer="api.example.com",
            audience="api.example.com",
        )
    except jwt.ExpiredSignatureError:
        raise ValueError("Token expired")
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token: {e}")

    if payload.get("type") != expected_type:
        raise ValueError(f"Wrong token type: expected {expected_type}")

    return payload
```

### JWT Attacks and Defenses

```
Attack 1: alg=none
  Attacker changes header to {"alg": "none"} and removes signature
  Defense: ALWAYS specify allowed algorithms in jwt.decode(algorithms=["HS256"])
           NEVER accept alg=none

Attack 2: HS256 / RS256 confusion
  If server uses RS256 (asymmetric), attacker changes to HS256 and
  signs with the PUBLIC key (which they have)
  Defense: explicitly specify algorithm, never infer from token header

Attack 3: weak secret
  For HS256, brute-force the secret if it's short/guessable
  Defense: use 256-bit random secret: python -c "import secrets; print(secrets.token_hex(32))"

Attack 4: token theft (XSS)
  Token in localStorage → JavaScript can read it → XSS attack steals token
  Defense: store access token in memory (variable), refresh token in httpOnly cookie

Attack 5: JWT stored in URL
  Token in ?token=... → logged in server logs, browser history
  Defense: always use Authorization: Bearer header

Attack 6: no expiry / no revocation
  Token valid forever → one stolen token = permanent access
  Defense: short access tokens (15 min), longer refresh tokens (7 days)
           refresh token rotation: each refresh consumes the old refresh token
           and returns a new one; reuse of a consumed token = theft signal
```

> A JWT cannot be "un-issued". Revocation always needs server-side state: a session/token-family table, a denylist of `jti`s, or very short expiry.

### Access + Refresh Token Pattern

Rotation with reuse detection. Each refresh token carries a unique `jti` and a `family` id (one family per login). The server stores the single currently valid `jti` per family.

```python
# sketch — `db` is an asyncpg-style connection; table:
#   refresh_families(family_id PK, user_id, current_jti, revoked bool, expires_at)
import uuid

def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "refresh_token", token,
        httponly=True,      # JS cannot read it (XSS cannot steal it directly)
        secure=True,        # HTTPS only
        samesite="strict",  # not sent on cross-site requests (CSRF)
        path="/auth/refresh",
        max_age=7 * 24 * 3600,
    )

@app.post("/auth/login")
async def login(credentials: LoginRequest, response: Response) -> dict:
    user = await authenticate(credentials)
    family, jti = str(uuid.uuid4()), str(uuid.uuid4())
    await db.execute(
        "INSERT INTO refresh_families (family_id, user_id, current_jti, revoked, expires_at)"
        " VALUES ($1, $2, $3, false, now() + interval '7 days')",
        family, user.id, jti,
    )
    set_refresh_cookie(response, create_token(user.id, "refresh", {"jti": jti, "family": family}))
    return {"access_token": create_token(user.id, "access")}  # client keeps it in memory


@app.post("/auth/refresh")
async def refresh(request: Request, response: Response) -> dict:
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(401, "No refresh token")
    payload = verify_token(token, expected_type="refresh")
    new_jti = str(uuid.uuid4())

    # Atomic compare-and-swap: succeeds only if this jti is still the current one.
    row = await db.fetchrow(
        "UPDATE refresh_families SET current_jti = $1"
        " WHERE family_id = $2 AND current_jti = $3 AND NOT revoked AND expires_at > now()"
        " RETURNING user_id",
        new_jti, payload["family"], payload["jti"],
    )
    if row is None:
        # Old (already rotated) token presented → likely stolen. Kill the whole family.
        await db.execute("UPDATE refresh_families SET revoked = true WHERE family_id = $1",
                         payload["family"])
        raise HTTPException(401, "Refresh token reuse detected")

    await ensure_user_active(row["user_id"])  # disabled accounts must not refresh
    set_refresh_cookie(response, create_token(row["user_id"], "refresh",
                                              {"jti": new_jti, "family": payload["family"]}))
    return {"access_token": create_token(row["user_id"], "access")}
```

Logout = set `revoked = true` for the family. Access tokens already issued stay valid until they expire (15 min), which is why they must be short.

---

## Section 4 — OAuth 2.0

### Core Concept: Delegated Authorization

```
Problem: User wants to let App B access their data on Service A
         WITHOUT giving App B their Service A password

OAuth 2.0 solution:
  User grants App B limited access to Service A, without sharing credentials
  Service A issues App B a token with specific scopes

Roles:
  Resource Owner   = User (owns the data)
  Resource Server  = Service A (has the data: GitHub, Google, etc.)
  Client           = App B (wants access to data)
  Authorization Server = issues tokens (often same as Resource Server)
```

### Authorization Code Flow (for user-facing apps)

```
1. App B redirects User to Service A's login:
   GET https://github.com/login/oauth/authorize
       ?client_id=abc
       &redirect_uri=https://app-b.com/callback
       &scope=read:user,repo
       &state=random_csrf_token    ← MUST include to prevent CSRF
       &code_challenge=...         ← PKCE (for public clients)

2. User logs in to GitHub, grants permission

3. GitHub redirects back to App B:
   GET https://app-b.com/callback?code=xyz&state=random_csrf_token

4. App B exchanges code for token (server-to-server, secret included):
   POST https://github.com/login/oauth/access_token
   {code: xyz, client_id: abc, client_secret: SECRET, redirect_uri: ...}

5. GitHub returns: {"access_token": "gho_...", "scope": "read:user,repo"}

6. App B uses token to call GitHub API:
   GET https://api.github.com/user
   Authorization: Bearer gho_...
```

### Client Credentials Flow (for service-to-service)

```python
# No user involved — machine-to-machine authentication
# Service authenticates with its own client_id + client_secret

import httpx

async def get_service_token(
    auth_server_url: str,
    client_id: str,
    client_secret: str,
    scope: str = "read:signals",
) -> str:
    """Get an access token for this service (not on behalf of a user)."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{auth_server_url}/oauth/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
                "scope": scope,
            },
        )
        response.raise_for_status()
        return response.json()["access_token"]

# Token caching (don't fetch a new token on every request):
import asyncio
import time

_token_cache: dict = {}
_token_lock = asyncio.Lock()

async def get_cached_token() -> str:
    global _token_cache
    if _token_cache.get("expires_at", 0) > time.monotonic() + 60:  # refresh 60s early
        return _token_cache["token"]
    async with _token_lock:                     # one refresh, not N concurrent ones
        if _token_cache.get("expires_at", 0) > time.monotonic() + 60:
            return _token_cache["token"]        # another task refreshed while we waited
        token_data = await fetch_token_from_auth_server()
        _token_cache = {
            "token": token_data["access_token"],
            "expires_at": time.monotonic() + token_data["expires_in"],
        }
        return _token_cache["token"]
```

### OAuth Flows Summary

| Flow | Use when | Example |
|------|----------|---------|
| Authorization Code + PKCE | Web/mobile app acting on behalf of user | "Login with Google" |
| Client Credentials | Service-to-service (no user) | Backend calling an API |
| Device Code | Input-constrained devices (TV, CLI) | `gh auth login` in terminal |
| Implicit | ⚠️ Deprecated — tokens in URL fragment | (don't use) |
| Password | ⚠️ Deprecated — user sends password to client | (don't use) |

---

## Section 5 — OWASP API Security Top 10

> These are the most common real-world API vulnerabilities. Know them cold.

### 1. Broken Object Level Authorization (BOLA / IDOR)

```python
# INSECURE: trusting user-provided ID without ownership check
@app.get("/orders/{order_id}")
async def get_order(order_id: int, user_id: int = Depends(get_current_user)):
    return await db.fetch("SELECT * FROM orders WHERE id = $1", order_id)
    # Attacker changes order_id=123 → order_id=456 → reads another user's order!

# SECURE: always verify ownership
@app.get("/orders/{order_id}")
async def get_order(order_id: int, user_id: int = Depends(get_current_user)):
    order = await db.fetchrow(
        "SELECT * FROM orders WHERE id = $1 AND user_id = $2",  # ownership check!
        order_id, user_id
    )
    if not order:
        raise HTTPException(404)   # 404, not 403 (don't reveal order exists)
    return order
```

### 2. Broken Authentication

```python
# INSECURE: weak password policy, no rate limiting on /login
@app.post("/auth/login")
async def login(email: str, password: str):
    user = await db.fetchrow("SELECT * FROM users WHERE email = $1", email)
    if user and user["password"] == password:  # plaintext comparison!
        return create_token(user["id"])

# SECURE:
@app.post("/auth/login")
async def login(credentials: LoginRequest, _: RateLimited):
    user = await db.fetchrow("SELECT * FROM users WHERE email = $1", credentials.email)
    # 1. Slow, salted password hash: Argon2id preferred, bcrypt acceptable.
    #    Never MD5/SHA-256 alone, never plaintext.
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        # Same error for both cases: prevent user enumeration
        raise HTTPException(401, "Invalid credentials")
    # 2. Rate limiting on login (use Redis-backed, not in-process)
    # 3. Lock account after N failed attempts
    return {"access_token": create_token(user["id"])}
```

### 3. Broken Object Property Level Authorization (Mass Assignment)

```python
# sketch
# INSECURE: accepting any field from client, including is_admin
@app.patch("/users/{user_id}")
async def update_user(user_id: int, data: dict):
    # Attacker sends {"is_admin": true} in body → gains admin!
    await update_columns("users", user_id, data)   # writes every key the client sent

# SECURE: use Pydantic schema to whitelist allowed fields
class UserUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    # is_admin is NOT here — can't be mass-assigned

@app.patch("/users/{user_id}")
async def update_user(user_id: int, data: UserUpdate, me: int = Depends(get_current_user)):
    if user_id != me:                          # object-level check still required
        raise HTTPException(404)
    changes = data.model_dump(exclude_unset=True)  # PATCH: only fields actually sent
    await update_columns("users", user_id, changes)
```

### 4. Unrestricted Resource Consumption (Resource Exhaustion)

```python
# INSECURE: no limits on expensive operations
@app.get("/reports/generate")
async def generate_report(start_date: str, end_date: str):
    # Attacker requests 50 years of data → OOM / timeout
    df = await load_all_data(start_date, end_date)
    return df.to_dict()

# SECURE: validate inputs, limit result size, timeout
@app.get("/reports/generate")
async def generate_report(
    start_date: date,
    end_date: date,
    _: RateLimited,
    limit: int = Query(1000, le=10000),  # max 10,000 rows
):
    if (end_date - start_date).days > 365:  # max 1 year range
        raise HTTPException(400, "Date range too large")

    async with asyncio.timeout(30):  # kill after 30s
        df = await load_data(start_date, end_date, limit=limit)
    return df.to_dict()
```

### 5. SSRF — Server-Side Request Forgery

```python
# INSECURE: fetching user-supplied URLs from your server
@app.post("/webhooks/test")
async def test_webhook(url: str):
    # Attacker submits: url="http://169.254.169.254/latest/meta-data/iam/credentials"
    # → Your server fetches AWS metadata service → leaks AWS credentials!
    async with httpx.AsyncClient() as client:
        return await client.get(url)

# SECURE (layer 1): validate the scheme AND every address the host resolves to
import ipaddress
import socket
from urllib.parse import urlparse

class UnsafeURL(ValueError):
    pass

def _is_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped                     # ::ffff:10.0.0.1 is really 10.0.0.1
    return ip.is_global and not ip.is_multicast  # rejects private, loopback,
                                                 # link-local (169.254.x), reserved

def resolve_public_addresses(url: str) -> list[str]:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise UnsafeURL("Only HTTPS URLs allowed")
    if not parsed.hostname:
        raise UnsafeURL("Missing host")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443,
                                   type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise UnsafeURL("Host does not resolve") from e
    addrs = {info[4][0] for info in infos}
    for addr in addrs:                          # ALL addresses must be public
        if not _is_public(ipaddress.ip_address(addr)):
            raise UnsafeURL(f"Non-public address: {addr}")
    return sorted(addrs)
```

Why the old version failed: it wrapped its own `raise ValueError(...)` inside `try/except ValueError: pass`, so private IPs were silently accepted. Keep "is this an IP?" parsing separate from the rejection decision.

Validation alone is not enough:

- **DNS rebinding.** The name can resolve to a public IP during the check and a private IP when the HTTP client connects. Connect to the IP you validated (pin it, sending the original `Host`/SNI), or route all outbound fetches through an egress proxy that enforces the policy.
- **Redirects.** `https://good.example` can 302 to `http://169.254.169.254`. Disable automatic redirects (`follow_redirects=False`) or re-validate every hop.
- **Network layer.** The strongest control is an egress firewall: the fetcher service simply has no route to internal ranges or the metadata endpoint (also require IMDSv2 on AWS).

### 6. SQL Injection

```python
# INSECURE: string concatenation in SQL
@app.get("/users")
async def search_users(email: str):
    # Attacker: email = "' OR '1'='1" → returns all users
    # Attacker: email = "'; DROP TABLE users; --" → destroys DB!
    query = f"SELECT * FROM users WHERE email = '{email}'"
    return await db.fetch(query)

# SECURE: ALWAYS use parameterized queries
@app.get("/users")
async def search_users(email: str):
    # $1 is a parameter — never interpolated into SQL string
    return await db.fetch(
        "SELECT * FROM users WHERE email = $1",
        email  # passed separately, never embedded in SQL
    )

# asyncpg, psycopg3, SQLAlchemy: ALL support parameterized queries
# asyncpg: $1, $2, $3
# psycopg3: %s, %(name)s
# SQLAlchemy: bindparam(), text().bindparams()
# RULE: never use f-strings or .format() to build SQL queries
```

### 7. Security Misconfiguration

```python
# Common misconfigurations:
# 1. Debug mode in production (stack traces leak internals)
# 2. Default credentials (admin/admin, postgres/postgres)
# 3. Verbose error messages (expose DB schema, file paths)
# 4. Missing security headers
# 5. CORS misconfiguration (allow_origins=["*"] on internal APIs)

# FastAPI: hide details in production
app = FastAPI(
    debug=False,          # never True in production
    docs_url=None,        # disable Swagger in production
    redoc_url=None,
    openapi_url=None,
)

# Catch all errors and return generic message
@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    # Log the full error internally
    logger.error("unhandled exception", exc_info=exc, extra={"path": request.url.path})
    # Return generic message to client (don't leak internals)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "request_id": get_request_id()}
    )

# Security headers middleware (see python-mastery capstone)
# X-Content-Type-Options: nosniff
# X-Frame-Options: DENY
# Strict-Transport-Security: max-age=31536000
# Content-Security-Policy: default-src 'self'
```

---

## Section 6 — Secrets Management

### Never Do This

```python
# BAD: hardcoded secret
DATABASE_URL = "postgresql://user:ACTUAL_PASSWORD@prod-db:5432/mydb"
JWT_SECRET = "my-super-secret"
API_KEY = "sk-1234567890abcdef"

# BAD: secret in environment variable set in Dockerfile
# ENV DATABASE_PASSWORD=mysecret  ← visible in docker history, image layers

# BAD: secret in git (even deleted commits can be found with git log --all)
```

### Environment Variables (Minimum Viable)

```python
# OK for small projects: environment variables
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")  # local dev only — .env is gitignored

    database_url: SecretStr     # read from DATABASE_URL env var
    jwt_secret: SecretStr       # SecretStr hides the value in repr()/logs
    api_key: SecretStr

# .env file (NEVER commit to git)
# DATABASE_URL=postgresql://user:pass@localhost/db
# JWT_SECRET=random-256-bit-hex-here

# In CI/CD: inject as environment variables from a secret store
# In Kubernetes: inject from Kubernetes Secrets. By default these are only
#   base64-encoded in etcd — encryption at rest must be enabled explicitly
#   (EncryptionConfiguration / KMS provider), and RBAC must restrict who can read them.
```

### HashiCorp Vault (Production Standard)

```python
# Vault: centralized secret management
# - Secrets encrypted at rest and in transit
# - Dynamic secrets: Vault generates DB credentials on demand, auto-rotates
# - Audit log: every secret access is logged
# - Leases: secrets expire automatically

import hvac

client = hvac.Client(url="https://vault.internal:8200", token=os.getenv("VAULT_TOKEN"))

# Read a static secret
secret = client.secrets.kv.v2.read_secret_version(path="myapp/database")
db_password = secret["data"]["data"]["password"]

# Dynamic database credentials (Vault creates a temporary user, auto-revokes)
db_creds = client.secrets.database.generate_credentials(name="myapp-db-role")
# Returns: {"username": "v-token-abc123", "password": "A1b2c3d4...", "lease_duration": 3600}
# Vault automatically revokes this user after 1 hour
# No shared long-lived credentials!

# AWS Secrets Manager alternative (simpler for AWS shops):
import boto3
import json

secrets = boto3.client("secretsmanager", region_name="us-east-1")
secret_string = secrets.get_secret_value(SecretId="prod/myapp/database")["SecretString"]
db_config = json.loads(secret_string)
```

### Secret Rotation Pattern

```python
# Problem: rotating a secret requires redeploying all services
# Solution: support TWO valid versions during rotation window

class DualKeyVerifier:
    """
    During key rotation, accept tokens signed with either old or new key.
    1. Deploy new key (both keys valid)
    2. Wait for old tokens to expire (or force re-login)
    3. Remove old key
    """
    def __init__(self, current_secret: str, previous_secret: str | None = None):
        self._keys = [current_secret]
        if previous_secret:
            self._keys.append(previous_secret)

    def verify(self, token: str) -> dict:
        for key in self._keys:
            try:
                return jwt.decode(token, key, algorithms=["HS256"])
            except jwt.InvalidSignatureError:
                continue
        raise ValueError("Token signature invalid with any known key")
```

---

## Section 7 — Interview Scenarios (WorldQuant-Specific)

### Scenario 1: Internal Microservices Communication

```
Question: "How would you secure service-to-service calls within your platform?"

Answer framework:
  1. mTLS for transport security (Istio service mesh or manual)
     - Each service has a certificate issued by internal CA
     - Certificate CN = service name → identity from cert, not shared secret
  
  2. Authorization at the application layer
     - Even authenticated service shouldn't have all permissions
     - Check: does "worker-service" have permission to call "settlement-service"?
  
  3. Secret management
     - No hardcoded service accounts
     - Vault with Kubernetes service account injection
  
  4. Network policies
     - Kubernetes NetworkPolicy: service A can only talk to service B, not C
```

### Scenario 2: Securing the Research Platform API

```
Question: "How would you auth researchers using your signal API?"

Answer framework:
  External researchers → OAuth 2.0 Authorization Code + PKCE
    - Researcher logs in via company SSO (SAML/OIDC)
    - Receives short-lived JWT (15 min access, 7 day refresh)
    - API key as alternative for programmatic access

  Internal services (Airflow, Spark jobs) → Client Credentials
    - Each service has client_id + client_secret in Vault
    - Tokens scoped to specific operations (read:signals, write:results)

  Rate limiting:
    - Researcher tier: 100 req/min
    - Premium researcher tier: 1000 req/min
    - Internal services: unlimited (but monitored)
```

---

## 🏋️ Exercises

### Exercise 1 — TLS Certificate Inspection
Using `openssl` or Python's `ssl` module, inspect the certificate of any HTTPS site:
- What CA signed it?
- When does it expire?
- What Subject Alternative Names does it have?

### Exercise 2 — Build a JWT Auth System
Implement a complete auth flow:
- `POST /auth/register` → hash password with argon2
- `POST /auth/login` → verify, return access + refresh tokens
- `GET /me` → verify access token
- `POST /auth/refresh` → verify refresh token, rotate it (single use), return new access
- `POST /auth/logout` → revoke the refresh-token family server-side
- Test: presenting an already-rotated refresh token returns 401 and revokes the family

### Exercise 3 — SSRF Defense
Write `validate_external_url(url: str)` and tests proving that it:
- Rejects non-HTTPS URLs
- Rejects private, loopback, link-local (incl. 169.254.169.254) and IPv4-mapped IPv6 addresses
- Resolves the hostname and rejects if ANY resolved address is non-public
- Then explain why this still is not enough (rebinding between check and connect, redirects) and how IP pinning or an egress proxy closes the gap

---

## ✅ Interview Q&A

Answer aloud first, then open the answer.

1. What does TLS provide? What does it NOT provide?
   <details><summary>Answer</summary>

   Provides: confidentiality (encryption), integrity (tamper detection), and authentication of the server (and of the client with mTLS) through certificates. Does not provide: authorization, protection of data once it reaches an endpoint (logs, databases), protection against a compromised endpoint or disabled certificate validation, or hiding of metadata (IPs, timing, sizes, and the SNI hostname unless ECH is used).

   </details>

2. What changed between TLS 1.2 and TLS 1.3? Why does it matter for latency?
   <details><summary>Answer</summary>

   TLS 1.3 cut the full handshake from 2 RTT to 1 RTT (the client sends its key share in the ClientHello), added 0-RTT resumption (replayable), removed RSA key exchange and weak ciphers (only ephemeral Diffie-Hellman, so forward secrecy is mandatory, with AEAD ciphers), and encrypts more of the handshake, including the certificate. For latency, it saves one round trip per new connection, which is noticeable across regions.

   </details>

3. What is mTLS and when would you use it?
   <details><summary>Answer</summary>

   Both sides present certificates, and the server verifies the client's certificate against a trusted CA. Use it for service-to-service authentication in zero-trust networks, partner/B2B APIs, and service meshes (Istio, Linkerd), which issue and rotate certificates automatically. It requires certificate issuance, rotation, and revocation processes.

   </details>

4. What are the three parts of a JWT? What does the signature verify?
   <details><summary>Answer</summary>

   `header.payload.signature`, each base64url-encoded. The header holds `alg`, `typ`, and `kid`; the payload holds claims (`sub`, `exp`, `iss`, `aud`, …); the signature covers header + payload. It proves the holder of the signing key produced exactly this header and payload. Anyone can read the payload: it is not encrypted.

   </details>

5. What is the `alg=none` JWT attack and how do you prevent it?
   <details><summary>Answer</summary>

   The attacker sets `alg: none` and removes the signature. A library that trusts the header's algorithm then accepts an unsigned token. Always pass an explicit algorithm allowlist to the verifier (`algorithms=["RS256"]`) and never take it from the token; this also blocks RS256→HS256 key-confusion attacks.

   </details>

6. Why should refresh tokens be stored in httpOnly cookies, not localStorage?
   <details><summary>Answer</summary>

   JavaScript cannot read httpOnly cookies, so an XSS bug cannot steal the long-lived refresh token, whereas any script on the page can read localStorage. Also set `Secure`, `SameSite`, a narrow `Path` (e.g. `/auth/refresh`), and CSRF protection on the refresh endpoint.

   </details>

7. What is BOLA/IDOR? Give an example and the fix.
   <details><summary>Answer</summary>

   Broken Object Level Authorization (also called IDOR): the API trusts an object id from the client without checking ownership. Example: user 123 calls `GET /accounts/124` and receives someone else's account. Fix: authorize every object access against the authenticated principal (`WHERE id = :id AND owner_id = :user_id`) and return 404 otherwise. Unguessable ids help but are not the fix.

   </details>

8. What is SSRF? Why is the AWS metadata endpoint dangerous?
   <details><summary>Answer</summary>

   Server-Side Request Forgery: an attacker makes your server send requests to a URL they choose, reaching internal services. The cloud metadata endpoint (169.254.169.254) can hand out temporary credentials for the instance's IAM role, which can mean full cloud access. Mitigate with destination allowlists, resolving and checking every IP, blocking or re-validating redirects, an egress proxy, and IMDSv2 (session tokens with a hop limit).

   </details>

9. What is the difference between OAuth Authorization Code and Client Credentials flows?
   <details><summary>Answer</summary>

   Authorization Code (with PKCE) involves a user: the app redirects them to the authorization server, receives a code, and exchanges it for tokens; it is for user-delegated access from web and mobile apps. Client Credentials involves no user: a service authenticates with its own credentials (secret or certificate) to get a token for machine-to-machine calls.

   </details>

10. How do you rotate a JWT secret without logging out all users simultaneously?
   <details><summary>Answer</summary>

   Accept two keys during a rotation window. Tokens carry a key id (`kid`). Add the new key, sign new tokens with it, keep verifying with both old and new keys until every token signed with the old key has expired (the maximum access-token lifetime), then remove the old key. With asymmetric keys, verifiers only need the published public keys (JWKS).

   </details>

11. What is SQL injection and what is the one rule that prevents it?
   <details><summary>Answer</summary>

   Untrusted input concatenated into SQL changes the query's structure (`' OR 1=1 --`). The rule: never build SQL by string formatting with input; use bound parameters (driver placeholders or an ORM). Identifiers such as an `ORDER BY` column cannot be parameters, so check them against an allowlist.

   </details>

12. Where should production secrets be stored? What is a Vault dynamic secret?
   <details><summary>Answer</summary>

   In a secret manager (Vault, AWS Secrets Manager/SSM, GCP Secret Manager), injected at runtime with least-privilege access and audit logs, and rotated regularly. A Vault dynamic secret is a credential Vault creates on demand with a TTL (e.g. a unique database user) and revokes on expiry, so leaked credentials expire and each consumer is traceable.

   </details>

---

## 🔗 Key Links

- https://hpbn.co/transport-layer-security-tls/ — TLS deep dive (free)
- https://jwt.io/ — JWT debugger + libraries
- https://owasp.org/www-project-api-security/ — OWASP API Security Top 10
- https://developer.okta.com/blog/2019/10/21/illustrated-guide-to-oauth-and-oidc — OAuth illustrated
- https://developer.hashicorp.com/vault/docs — HashiCorp Vault docs
- https://cheatsheetseries.owasp.org/ — OWASP cheat sheets
