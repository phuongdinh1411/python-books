# Part 3: Secure communication

Effort: 2 days. The job description asks for "secure communication implementations".

## In 60 seconds

- TLS gives confidentiality, integrity and server authentication. It does not give authorization, protect data once it reaches an endpoint, or hide metadata such as IPs and message sizes.
- TLS 1.3 has a 1-RTT handshake and allows only forward-secret key exchange with AEAD ciphers. 0-RTT early data can be replayed, so accept it only for idempotent requests.
- mTLS authenticates the client by certificate, which gives services an identity. Map the certificate's identity (its SAN or full subject) to permissions with an exact match.
- A JWT is signed, not encrypted. Verify it with an allowlisted algorithm and check `exp`, `iss` and `aud`. Keep access tokens short-lived, and rotate refresh tokens on every use with reuse detection.
- The API risks that come up most: BOLA (check ownership of every object), broken authentication, mass assignment, SSRF (resolve and check every IP, and use an egress proxy) and injection (use bound parameters).
- Secrets live in a secret manager, are injected at runtime and rotated, and never go into git or images.

**Do not confuse**

| Pair | Difference |
|---|---|
| Authentication vs authorization | Who you are vs what you may do. |
| Encoding vs encryption | JWT payloads are base64url, readable by anyone vs unreadable without the key. |
| OAuth 2.0 vs OpenID Connect | Delegated authorization (access tokens) vs an identity layer on top (the ID token). |
| Password hashing vs encryption | One-way and deliberately slow (Argon2id, bcrypt) vs reversible with a key. |
| CA signature vs CertificateVerify | The certificate binds a name to a public key vs proof that the server holds the private key in this handshake. |

Read sections 1, 3 and 5 first, then 2, 4 and 6. Read section 7 once before the interview.

> Say this in the interview: "Access tokens are short-lived JWTs verified with a pinned algorithm, issuer, and audience. Refresh tokens are httpOnly cookies rotated on every use, and reuse of an old one revokes the whole token family."

## Learning objectives

- Explain the TLS 1.3 handshake and what changed from 1.2.
- Design mTLS for service-to-service authentication.
- Implement JWT verification correctly and name the attacks it must resist.
- Pick the right OAuth 2.0 flow for a user-facing app and for a service.
- Defend against the OWASP API Security Top 10.
- Keep secrets out of code and rotate them in production.

## 1. TLS: setting up the encrypted channel

### The TLS 1.3 handshake (1 RTT)

```
Client                                           Server
  │                                                │
  │── ClientHello ───────────────────────────────► │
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
  │     - Finished (MAC of the handshake)          │
  │                                                │
  │── Finished ──────────────────────────────────► │
  │                                                │
  │════════ Encrypted application data ═══════════ │

Total: 1 RTT before the client can send application data.
A full TLS 1.2 handshake needs 2 RTT.
```

The client sends its Diffie-Hellman key share in the very first message, so both sides can derive keys after one exchange. Everything after the ServerHello is encrypted, including the server's certificate.

TLS 1.3 also removed RSA key exchange, so forward secrecy is mandatory: a stolen server key cannot decrypt recorded traffic. It removed weak ciphers too. A client resuming a session can send 0-RTT "early data" with its ClientHello. An attacker can replay early data, so accept it only for idempotent requests.

### What TLS provides

Confidentiality: data is encrypted (AES-GCM or ChaCha20-Poly1305), and someone capturing packets sees only ciphertext.

Integrity: the AEAD cipher authenticates every record, so a flipped bit makes decryption fail instead of delivering altered data.

Server authentication, in two steps:

1. A CA signed the server's certificate with the CA's private key, vouching that "this public key belongs to api.example.com".
2. In this handshake, the server signs CertificateVerify with its own private key, proving it holds the key that matches the certificate.

The client checks that the certificate chains to a trusted root, has not expired, and lists the hostname in its SAN.

TLS alone does not provide:

- client authentication (the client is anonymous unless you use mTLS);
- protection from a compromised server, which holds the plaintext;
- protection from a CA that issues a certificate it should not. Certificate Transparency logs make such certificates visible, but do not block them.

### The certificate chain

```
Root CA (self-signed, pre-installed in the OS or browser trust store)
  ↓ signs
Intermediate CA
  ↓ signs
Server certificate (issued for api.example.com)

The client checks, automatically:
  1. The server sends its certificate plus the intermediates. The client
     builds a chain from them that ends at a root in its own trust store,
     and checks each signature along the way
  2. A Subject Alternative Name (SAN) matches the requested hostname.
     Modern clients ignore the CN, so a certificate without a SAN fails
  3. Every certificate is inside its validity period
  4. Revocation, if checked (OCSP, OCSP stapling, CRLs). Browsers often
     skip or soft-fail this, which is one reason certificate lifetimes
     keep getting shorter

Tools:
  openssl s_client -connect api.example.com:443 -servername api.example.com   # inspect the chain
  openssl x509 -in cert.pem -text -noout                                      # decode a certificate
  curl -v --cert client.pem --key client.key https://api.internal:8443/      # present a client certificate
```

### TLS in Python

httpx 0.28 deprecated passing a file path to `verify=` and the `cert=` argument. Build an `ssl.SSLContext` and pass that.

```python
import ssl

import httpx

# HTTPS client that verifies the server against the system trust store
client = httpx.Client()                   # verify=True is the default

# Internal services signed by a private CA
ctx = ssl.create_default_context(cafile="/path/to/internal-ca.pem")
client = httpx.Client(verify=ctx)

# mTLS client: also present a client certificate
ctx = ssl.create_default_context(cafile="/path/to/server-ca.pem")
ctx.load_cert_chain(certfile="/path/to/client.pem", keyfile="/path/to/client.key")
client = httpx.Client(verify=ctx)

# NEVER in production: turns off all certificate checks
client = httpx.Client(verify=False)
```

## 2. mTLS: mutual TLS

### What mTLS adds

In standard TLS only the server presents a certificate. The client knows who the server is, and the server knows nothing about the client.

In mTLS both sides present certificates. The client verifies the server as before, and the server also verifies the client's certificate against a CA it trusts.

Use it for:

- authenticating calls between microservices without shared API keys;
- internal APIs that nothing outside the platform should reach;
- zero-trust networks, where every service proves its identity on every call;
- devices that call a backend with a certificate built into them.

Service meshes (Istio, Linkerd) issue, rotate and verify the certificates for you. Without a mesh you run an internal CA and verify in nginx, Envoy or the application.

### Setting up mTLS

```bash
# 1. Create the internal CA
openssl genrsa -out ca.key 4096
openssl req -new -x509 -days 1825 -key ca.key -out ca.pem \
    -subj "/O=WorldQuant/CN=Internal CA"

# 2. Server certificate signed by the internal CA (the SAN is required)
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr -subj "/CN=api.internal"
printf "subjectAltName=DNS:api.internal\nextendedKeyUsage=serverAuth\n" > server.ext
openssl x509 -req -days 365 -in server.csr -CA ca.pem -CAkey ca.key \
    -CAcreateserial -extfile server.ext -out server.pem

# 3. Client certificate, one per service
openssl genrsa -out worker-service.key 2048
openssl req -new -key worker-service.key -out worker.csr \
    -subj "/CN=worker-service/O=WorldQuant"
printf "extendedKeyUsage=clientAuth\n" > client.ext
openssl x509 -req -days 365 -in worker.csr -CA ca.pem -CAkey ca.key \
    -CAcreateserial -extfile client.ext -out worker-service.pem
```

Option A is to terminate mTLS in the application server. Uvicorn takes file paths, not an `SSLContext`:

```python
import ssl

import uvicorn

uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8443,
    ssl_certfile="/certs/server.pem",
    ssl_keyfile="/certs/server.key",
    ssl_ca_certs="/certs/ca.pem",        # the CA that issued the client certificates
    ssl_cert_reqs=ssl.CERT_REQUIRED,     # the handshake fails without a valid client certificate
)
```

Option B is to terminate mTLS at a proxy (nginx, Envoy or a mesh sidecar) and forward the verified identity:

```nginx
ssl_client_certificate /etc/nginx/certs/ca.pem;
ssl_verify_client on;
# Overwrite (never append to) the identity header so clients cannot forge it
proxy_set_header X-Client-Cert-Subject $ssl_client_s_dn;
```

```python
from fastapi import FastAPI, HTTPException, Request

app = FastAPI()

# Exact identity → permissions (authorization, not only authentication)
ALLOWED_CALLERS = {"CN=worker-service,O=WorldQuant": {"read:internal"}}

@app.get("/internal/data")
async def internal_data(request: Request):
    # Trust this header only if (1) the proxy overwrites it and (2) the backend
    # cannot be reached except through the proxy (enforced by network policy).
    subject = request.headers.get("X-Client-Cert-Subject", "")
    if "read:internal" not in ALLOWED_CALLERS.get(subject, set()):
        raise HTTPException(403, "Unknown client service")
    return {"data": "sensitive internal data"}
```

A substring check such as `"worker-service" in subject` also accepts `CN=evil-worker-service`. Match the full verified identity.

## 3. JWT: JSON Web Tokens

### Structure

```
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9                                        ← header (base64url)
.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4iLCJpYXQiOjE2MDAwMDAwMDB9        ← payload (base64url)
.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c                                ← signature (base64url)

Header:  { "alg": "HS256", "typ": "JWT" }
Payload: {
    "sub": "user_123",          # subject: who the token is about
    "iss": "api.example.com",   # issuer: who created it
    "aud": "api.example.com",   # audience: who it is for
    "iat": 1700000000,          # issued at (Unix time)
    "exp": 1700003600,          # expiry (Unix time); always set it
    "roles": ["researcher"]     # custom claims
}
Signature: HMAC-SHA256(base64url(header) + "." + base64url(payload), secret)
```

### Issuing and verifying tokens

```python
import os
from datetime import datetime, timedelta, timezone
from typing import Literal

import jwt   # PyJWT

SECRET_KEY = os.environ["JWT_SECRET"]     # injected from the secret manager at runtime
ALGORITHM = "HS256"
ISSUER = AUDIENCE = "api.example.com"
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
        "iss": ISSUER,
        "aud": AUDIENCE,
        **(extra_claims or {}),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str, expected_type: str = "access") -> dict:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],                                    # never taken from the token
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},  # reject tokens missing these
            issuer=ISSUER,
            audience=AUDIENCE,
        )
    except jwt.ExpiredSignatureError as e:
        raise ValueError("Token expired") from e
    except jwt.InvalidTokenError as e:
        raise ValueError(f"Invalid token: {e}") from e

    if payload.get("type") != expected_type:      # a refresh token is not an access token
        raise ValueError(f"Wrong token type: expected {expected_type}")
    return payload
```

### JWT attacks and defenses

```
Attack 1: alg=none
  The attacker sets the header to {"alg": "none"} and drops the signature
  Defense: always pass the allowed algorithms: jwt.decode(..., algorithms=["HS256"])

Attack 2: RS256 → HS256 key confusion
  The server verifies RS256 (asymmetric). The attacker switches the header to
  HS256 and signs with the server's PUBLIC key, which anyone can download.
  A library that picks the algorithm from the header then uses the public
  key as an HMAC secret and accepts the forgery
  Defense: pin the algorithm on the server; never infer it from the token

Attack 3: weak secret
  HS256 tokens can be brute-forced offline if the secret is short or guessable
  Defense: a random 256-bit secret: python -c "import secrets; print(secrets.token_hex(32))"

Attack 4: token theft through XSS
  A token in localStorage can be read by any script on the page
  Defense: keep the access token in memory and the refresh token in an httpOnly cookie

Attack 5: token in the URL
  ?token=... ends up in server logs, proxy logs and browser history
  Defense: send it in the Authorization: Bearer header

Attack 6: no expiry, no revocation
  A token that never expires gives permanent access once stolen
  Defense: short access tokens (15 min) and longer refresh tokens (7 days),
           with rotation: each refresh consumes the old refresh token and
           returns a new one, and reuse of a consumed token signals theft
```

A JWT cannot be un-issued. Revoking one always needs state on the server: a session or token-family table, a denylist of `jti` values, or an expiry short enough to wait out.

### Access and refresh tokens

This version rotates refresh tokens and detects reuse. Each refresh token carries a unique `jti` and a `family` ID, with one family per login. The server stores the one valid `jti` for each family.

```python
# sketch: `db` is an asyncpg-style connection; authenticate and
# ensure_user_active stand for your own code. Table:
#   refresh_families(family_id PK, user_id, current_jti, revoked bool, expires_at)
import uuid

from fastapi import HTTPException, Request, Response

def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "refresh_token", token,
        httponly=True,      # scripts cannot read it, so XSS cannot steal it directly
        secure=True,        # sent over HTTPS only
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
    return {"access_token": create_token(user.id, "access")}  # the client keeps it in memory


@app.post("/auth/refresh")
async def refresh(request: Request, response: Response) -> dict:
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(401, "No refresh token")
    try:
        payload = verify_token(token, expected_type="refresh")
    except ValueError:
        raise HTTPException(401, "Invalid refresh token")
    new_jti = str(uuid.uuid4())

    # Atomic compare-and-swap: succeeds only if this jti is still the current one.
    row = await db.fetchrow(
        "UPDATE refresh_families SET current_jti = $1"
        " WHERE family_id = $2 AND current_jti = $3 AND NOT revoked AND expires_at > now()"
        " RETURNING user_id",
        new_jti, payload["family"], payload["jti"],
    )
    if row is None:
        # An already-rotated token was presented, so it was probably stolen.
        # Revoke the whole family.
        await db.execute("UPDATE refresh_families SET revoked = true WHERE family_id = $1",
                         payload["family"])
        raise HTTPException(401, "Refresh token reuse detected")

    await ensure_user_active(row["user_id"])  # disabled accounts must not refresh
    set_refresh_cookie(response, create_token(row["user_id"], "refresh",
                                              {"jti": new_jti, "family": payload["family"]}))
    return {"access_token": create_token(row["user_id"], "access")}
```

To log out, set `revoked = true` for the family. Access tokens already issued stay valid until they expire, which is why they must be short-lived.

Two browser tabs refreshing at the same moment both send the same token, and the slower one looks like reuse. Either let only one tab refresh (a lock in `localStorage` or a `BroadcastChannel`), or accept the previous `jti` for a few seconds after a rotation.

## 4. OAuth 2.0

### Delegated authorization

A user wants App B to read their data on Service A without giving App B their Service A password. With OAuth 2.0 the user approves limited access, and Service A's authorization server gives App B a token restricted to specific scopes.

The roles:

| Role | Who it is |
|---|---|
| Resource owner | The user, who owns the data |
| Resource server | Service A's API, which holds the data (GitHub, Google) |
| Client | App B, which wants the data |
| Authorization server | Issues the tokens; often run by the same company as the resource server |

OAuth only authorizes. To learn who the user is, use OpenID Connect, which adds an ID token on top of the same flows.

### Authorization code flow with PKCE (user-facing apps)

```
1. App B creates a random code_verifier and sends its SHA-256 hash as the
   code_challenge, then redirects the user to the authorization server:
   GET https://github.com/login/oauth/authorize
       ?client_id=abc
       &redirect_uri=https://app-b.com/callback
       &scope=read:user%20repo          ← scopes are space-separated
       &state=random_csrf_token         ← required, to stop CSRF on the callback
       &code_challenge=...&code_challenge_method=S256   ← PKCE

2. The user logs in to GitHub and approves the request

3. GitHub redirects back to App B:
   GET https://app-b.com/callback?code=xyz&state=random_csrf_token
   App B checks that state matches the value it stored

4. App B's backend exchanges the code for a token (form-encoded POST):
   POST https://github.com/login/oauth/access_token
   code=xyz&client_id=abc&client_secret=SECRET&redirect_uri=...&code_verifier=...
   A stolen code is useless without the code_verifier

5. GitHub returns: {"access_token": "gho_...", "scope": "read:user,repo", ...}

6. App B calls the API with the token:
   GET https://api.github.com/user
   Authorization: Bearer gho_...
```

PKCE was designed for public clients (mobile and single-page apps) that cannot keep a client secret. Current guidance (RFC 9700, the OAuth 2.0 Security Best Current Practice) recommends it for every client.

### Client credentials flow (service to service)

No user is involved. The service authenticates with its own `client_id` and `client_secret`, or with a certificate.

```python
# sketch
import asyncio
import time

import httpx

async def get_service_token(
    auth_server_url: str,
    client_id: str,
    client_secret: str,
    scope: str = "read:signals",
) -> dict:
    """Get an access token for this service itself (no user)."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{auth_server_url}/oauth/token",
            data={"grant_type": "client_credentials", "scope": scope},
            auth=(client_id, client_secret),     # HTTP Basic, the method RFC 6749 recommends
        )
        response.raise_for_status()
        return response.json()                   # access_token, expires_in, token_type

# Cache the token; do not fetch a new one for every request.
_token_cache: dict = {}
_token_lock = asyncio.Lock()

async def get_cached_token() -> str:
    global _token_cache
    if _token_cache.get("expires_at", 0) > time.monotonic() + 60:  # refresh 60 s early
        return _token_cache["token"]
    async with _token_lock:                     # one refresh, not N concurrent ones
        if _token_cache.get("expires_at", 0) > time.monotonic() + 60:
            return _token_cache["token"]        # another task refreshed while we waited
        data = await get_service_token(AUTH_URL, CLIENT_ID, CLIENT_SECRET)
        _token_cache = {
            "token": data["access_token"],
            "expires_at": time.monotonic() + data["expires_in"],
        }
        return _token_cache["token"]
```

### Which flow to use

| Flow | Use when | Example |
|------|----------|---------|
| Authorization code with PKCE | A web or mobile app acts for a user | "Log in with Google" |
| Client credentials | A service calls another service, with no user | A backend calling an internal API |
| Device code | The device has no browser or keyboard (TV, CLI) | `gh auth login` in a terminal |
| Implicit | Do not use. It returned tokens in the URL fragment and is deprecated | |
| Resource owner password | Do not use. The client sees the user's password; RFC 9700 forbids it | |

## 5. OWASP API Security Top 10

The 2023 list covers ten risks. The five below come up most in backend interviews. Of the rest, also know API5 (broken function-level authorization: a normal user can call an admin endpoint), API6 (unrestricted access to sensitive business flows), API9 (improper inventory management: forgotten old versions and test hosts) and API10 (unsafe consumption of APIs: trusting what a third-party API returns). Injection and security misconfiguration follow; injection is no longer on the API list, but it is on the general OWASP Top 10.

### API1: broken object level authorization (BOLA, also called IDOR)

```python
# INSECURE: trusts the ID from the URL without checking who owns the order
@app.get("/orders/{order_id}")
async def get_order(order_id: int, user_id: int = Depends(get_current_user)):
    return await db.fetchrow("SELECT * FROM orders WHERE id = $1", order_id)
    # The attacker changes order_id=123 to 456 and reads another user's order

# SECURE: check ownership in the query
@app.get("/orders/{order_id}")
async def get_order(order_id: int, user_id: int = Depends(get_current_user)):
    order = await db.fetchrow(
        "SELECT * FROM orders WHERE id = $1 AND user_id = $2",
        order_id, user_id,
    )
    if not order:
        raise HTTPException(404)   # 404, not 403: do not confirm the order exists
    return order
```

### API2: broken authentication

```python
# INSECURE: plaintext passwords, no rate limit on /login
@app.post("/auth/login")
async def login(email: str, password: str):
    user = await db.fetchrow("SELECT * FROM users WHERE email = $1", email)
    if user and user["password"] == password:  # plaintext comparison
        return create_token(user["id"], "access")

# SECURE
@app.post("/auth/login")
async def login(credentials: LoginRequest, _: RateLimited):   # Redis-backed limit per account and per IP
    user = await db.fetchrow("SELECT * FROM users WHERE email = $1", credentials.email)
    # A slow, salted password hash: Argon2id preferred, bcrypt acceptable.
    # Never plaintext, and never MD5 or SHA-256 on their own.
    # Verify against a dummy hash when the user does not exist, so the response
    # time does not reveal which emails are registered.
    hashed = user["hashed_password"] if user else DUMMY_HASH
    if not verify_password(credentials.password, hashed) or not user:
        # One error message for both cases, so the API does not reveal which emails exist
        raise HTTPException(401, "Invalid credentials")
    # After repeated failures, slow down or require MFA rather than locking the
    # account outright; a hard lockout lets anyone lock out any user.
    return {"access_token": create_token(user["id"], "access")}
```

### API3: broken object property level authorization (mass assignment)

```python
# sketch
# INSECURE: accepts any field from the client, including is_admin
@app.patch("/users/{user_id}")
async def update_user(user_id: int, data: dict):
    # The attacker sends {"is_admin": true} and becomes an admin
    await update_columns("users", user_id, data)   # writes every key the client sent

# SECURE: a Pydantic model lists the fields a client may change
class UserUpdate(BaseModel):
    full_name: str | None = None
    email: str | None = None
    # is_admin is not here, so it cannot be mass-assigned

@app.patch("/users/{user_id}")
async def update_user(user_id: int, data: UserUpdate, me: int = Depends(get_current_user)):
    if user_id != me:                          # the object-level check is still needed
        raise HTTPException(404)
    changes = data.model_dump(exclude_unset=True)  # PATCH: only the fields actually sent
    await update_columns("users", user_id, changes)
```

The same risk applies to responses: return a response model with the allowed fields, not the whole database row with its password hash.

### API4: unrestricted resource consumption

```python
# INSECURE: no limits on an expensive operation
@app.get("/reports/generate")
async def generate_report(start_date: str, end_date: str):
    # The attacker asks for 50 years of data: out of memory, or a timeout
    df = await load_all_data(start_date, end_date)
    return df.to_dict()

# SECURE: validate the inputs, cap the result size, set a timeout
@app.get("/reports/generate")
async def generate_report(
    start_date: date,
    end_date: date,
    _: RateLimited,
    limit: int = Query(1000, le=10000),  # at most 10,000 rows
):
    if (end_date - start_date).days > 365:  # at most one year
        raise HTTPException(400, "Date range too large")

    async with asyncio.timeout(30):  # give up after 30 s
        df = await load_data(start_date, end_date, limit=limit)
    return df.to_dict()
```

Also cap request body size, upload size and page size, and the number of items in a batch request.

### API7: server-side request forgery (SSRF)

```python
# INSECURE: the server fetches whatever URL the user sends
@app.post("/webhooks/test")
async def test_webhook(url: str):
    # The attacker submits url="http://169.254.169.254/latest/meta-data/iam/security-credentials/"
    # and your server fetches the AWS metadata service, which hands out credentials
    async with httpx.AsyncClient() as client:
        return (await client.get(url)).text

# SECURE (first layer): check the scheme AND every address the host resolves to
import ipaddress
import socket
from urllib.parse import urlparse

class UnsafeURL(ValueError):
    pass

def _is_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped                     # ::ffff:10.0.0.1 is really 10.0.0.1
    return ip.is_global and not ip.is_multicast  # rejects private, loopback,
                                                 # link-local (169.254.x) and reserved

def resolve_public_addresses(url: str) -> list[str]:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise UnsafeURL("Only HTTPS URLs allowed")
    if not parsed.hostname:
        raise UnsafeURL("Missing host")
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443,
                                   type=socket.SOCK_STREAM)
    except (socket.gaierror, ValueError) as e:  # ValueError: a port outside 0-65535
        raise UnsafeURL("Host does not resolve") from e
    addrs = {info[4][0] for info in infos}
    for addr in addrs:                          # ALL addresses must be public
        if not _is_public(ipaddress.ip_address(addr)):
            raise UnsafeURL(f"Non-public address: {addr}")
    return sorted(addrs)
```

A common bug wraps the check in `try: ... except ValueError: pass` to skip hostnames that are not IP literals. The `raise ValueError` for a private IP lands in the same `except`, and private IPs are silently accepted. That is why `UnsafeURL` is its own class here, and why parsing an address and rejecting it stay separate.

Validation is not enough on its own:

- DNS rebinding: the name can resolve to a public IP during the check and to a private IP when the HTTP client connects. Connect to the IP you validated (pin it, and send the original `Host` and SNI), or send all outbound fetches through an egress proxy that enforces the policy.
- Redirects: `https://good.example` can answer 302 with `http://169.254.169.254`. Turn off automatic redirects (`follow_redirects=False`) or validate every hop.
- The network layer is the strongest control. Give the fetching service no route to internal ranges or the metadata endpoint, and on AWS require IMDSv2.

### Injection (SQL)

```python
# INSECURE: user input formatted into the SQL string
@app.get("/users")
async def search_users(email: str):
    # email = "' OR '1'='1" returns every user
    # email = "'; DROP TABLE users; --" destroys data on drivers that run several statements
    query = f"SELECT * FROM users WHERE email = '{email}'"
    return await db.fetch(query)

# SECURE: bound parameters
@app.get("/users")
async def search_users(email: str):
    # $1 is a placeholder; the value travels separately and is never parsed as SQL
    return await db.fetch("SELECT * FROM users WHERE email = $1", email)

# Placeholder syntax by driver:
#   asyncpg:    $1, $2, $3
#   psycopg 3:  %s, %(name)s
#   SQLAlchemy: text("... WHERE email = :email").bindparams(email=...)
# Never build SQL with f-strings or .format() from input. Identifiers such as an
# ORDER BY column cannot be parameters: check them against an allowlist.
```

### Security misconfiguration (API8)

```python
# Common misconfigurations:
# 1. Debug mode in production (stack traces leak internals)
# 2. Default credentials (admin/admin, postgres/postgres)
# 3. Verbose error messages that expose the schema or file paths
# 4. Missing security headers
# 5. Over-broad CORS: allow_origins=["*"], or reflecting any Origin with credentials allowed

# FastAPI: hide details in production
app = FastAPI(
    debug=False,          # never True in production
    docs_url=None,        # turn off the Swagger UI on public deployments
    redoc_url=None,
    openapi_url=None,
)

# Catch everything else and return a generic message
@app.exception_handler(Exception)
async def generic_handler(request: Request, exc: Exception):
    # Log the full error internally
    logger.error("unhandled exception", exc_info=exc, extra={"path": request.url.path})
    # The client gets a generic message and an ID to quote to support
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "request_id": get_request_id()},
    )

# Security headers for responses:
# X-Content-Type-Options: nosniff
# Strict-Transport-Security: max-age=31536000; includeSubDomains
# Content-Security-Policy: default-src 'self'; frame-ancestors 'none'
#   (frame-ancestors replaces X-Frame-Options: DENY; send both for old browsers)
```

## 6. Secrets management

### Where secrets must not go

```python
# BAD: hardcoded
DATABASE_URL = "postgresql://user:ACTUAL_PASSWORD@prod-db:5432/mydb"
JWT_SECRET = "my-super-secret"
API_KEY = "sk-1234567890abcdef"

# BAD: set in the Dockerfile
# ENV DATABASE_PASSWORD=mysecret   ← stored in the image; docker history shows it
# Build arguments end up in the image metadata too. For secrets needed at
# build time, use BuildKit: RUN --mount=type=secret,id=...

# BAD: committed to git. Deleting it later does not help: it stays in history
# (git log --all -p). Treat it as leaked and rotate it.
```

### Environment variables (the minimum)

```python
# Acceptable for small projects
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")  # local development only; .env is gitignored

    database_url: SecretStr     # read from the DATABASE_URL environment variable
    jwt_secret: SecretStr       # SecretStr hides the value in repr() and logs
    api_key: SecretStr

# .env file (never commit it)
# DATABASE_URL=postgresql://user:pass@localhost/db
# JWT_SECRET=random-256-bit-hex-here

# In CI/CD: inject them as environment variables from the CI secret store.
# In Kubernetes: inject them from Secrets. By default a Secret is only base64-encoded
#   in etcd. Enable encryption at rest explicitly (EncryptionConfiguration with a
#   KMS provider) and restrict who can read Secrets with RBAC.
```

### HashiCorp Vault

Vault encrypts secrets at rest and in transit, logs every access, and gives each secret a lease after which it expires. It can also generate dynamic secrets, such as a database user created on demand and revoked when its lease ends.

```python
import json
import os

import hvac

# In Kubernetes, log in with the pod's service account (client.auth.kubernetes.login)
# rather than handing the pod a long-lived VAULT_TOKEN.
client = hvac.Client(url="https://vault.internal:8200", token=os.environ["VAULT_TOKEN"])

# A static secret from the KV version 2 engine
secret = client.secrets.kv.v2.read_secret_version(path="myapp/database")
db_password = secret["data"]["data"]["password"]

# Dynamic database credentials: Vault creates a temporary user and revokes it later
resp = client.secrets.database.generate_credentials(name="myapp-db-role")
username, password = resp["data"]["username"], resp["data"]["password"]
ttl_seconds = resp["lease_duration"]   # e.g. 3600; Vault drops the user after that
# Every consumer gets its own short-lived user, so no long-lived password is shared.

# AWS Secrets Manager, a simpler option on AWS:
import boto3

secrets = boto3.client("secretsmanager", region_name="us-east-1")
secret_string = secrets.get_secret_value(SecretId="prod/myapp/database")["SecretString"]
db_config = json.loads(secret_string)
```

### Rotating a signing key

If every service has to be redeployed at the same moment to change a key, nobody rotates it. Keep two keys valid during a rotation window instead, and put a key ID (`kid`) in each token's header so the verifier knows which key to use.

```python
import jwt

class RotatingKeyVerifier:
    """
    Rotation in three steps:
    1. Add the new key and start signing with it; both keys still verify.
    2. Wait until every token signed with the old key has expired
       (the longest token lifetime).
    3. Remove the old key.
    """
    def __init__(self, keys: dict[str, str]):   # kid → secret
        self._keys = keys

    def verify(self, token: str) -> dict:
        kid = jwt.get_unverified_header(token).get("kid")
        key = self._keys.get(kid)
        if key is None:
            raise ValueError("Unknown signing key")
        return jwt.decode(
            token, key, algorithms=["HS256"],
            issuer="api.example.com", audience="api.example.com",   # PyJWT rejects a token
        )                                                           # with aud if none is given

# Sign with the current key: jwt.encode(payload, keys[current_kid], algorithm="HS256",
#                                       headers={"kid": current_kid})
```

Reading the `kid` before verification is safe because it only selects a key from your own table; the algorithm stays pinned. With asymmetric keys (RS256, ES256) the issuer publishes its public keys as a JWKS, and verifiers pick a key by `kid` from it without ever holding a signing key.

## 7. Interview scenarios

### Scenario 1: calls between internal microservices

Question: "How would you secure service-to-service calls within your platform?"

1. Use mTLS for transport security, through a service mesh such as Istio or set up by hand. Each service gets a certificate from the internal CA, and its identity comes from the certificate (a SPIFFE ID in the URI SAN, such as `spiffe://corp/ns/prod/sa/worker`, or the full subject), not from a shared secret.
2. Authorize at the application layer as well. An authenticated service should not get every permission: check whether `worker-service` may call `settlement-service`, and which operations.
3. Keep service credentials out of code. Vault, with logins tied to Kubernetes service accounts, issues them at runtime.
4. Restrict the network. Kubernetes NetworkPolicy lets service A reach service B and nothing else.

### Scenario 2: securing the research platform API

Question: "How would you authenticate researchers who use your signal API?"

Researchers log in through the company SSO (OIDC or SAML) using the authorization code flow with PKCE. They get a short-lived access token (15 minutes) and a refresh token (7 days). For scripts and notebooks, offer API keys that are scoped, can be revoked, and are stored only as hashes on the server.

Internal services (Airflow, Spark jobs) use the client credentials flow. Each service keeps its `client_id` and `client_secret` in Vault, and its tokens are limited to specific scopes such as `read:signals` and `write:results`.

Rate limits differ by tier: 100 requests per minute for researchers and 1,000 for the premium tier. Internal services get high limits rather than none, with alerts, so a runaway job cannot take the API down for everyone.

## Exercises

### Exercise 1: inspect a TLS certificate

Use `openssl` or Python's `ssl` module to inspect the certificate of any HTTPS site and answer three questions: which CA signed it, when it expires, and which Subject Alternative Names it lists.

### Exercise 2: build a JWT authentication system

Implement the full flow:

- `POST /auth/register` hashes the password with Argon2.
- `POST /auth/login` verifies the password and returns an access token and a refresh token.
- `GET /me` verifies the access token.
- `POST /auth/refresh` verifies the refresh token, rotates it (each one works once) and returns a new access token.
- `POST /auth/logout` revokes the refresh-token family on the server.

Test that presenting an already-rotated refresh token returns 401 and revokes the family.

### Exercise 3: defend against SSRF

Write `validate_external_url(url: str)` with tests that show it:

- rejects URLs that are not HTTPS;
- rejects private, loopback and link-local addresses (including 169.254.169.254) and IPv4-mapped IPv6 addresses;
- resolves the hostname and rejects it if ANY resolved address is not public.

Then explain why that is still not enough (rebinding between the check and the connection, and redirects), and how IP pinning or an egress proxy closes the gap.

## Interview questions

Answer aloud first, then open the answer.

1. What does TLS provide? What does it NOT provide?
   <details><summary>Answer</summary>

   Provides: confidentiality (encryption), integrity (tamper detection), and authentication of the server (and of the client with mTLS) through certificates. Does not provide: authorization, protection of data once it reaches an endpoint (logs, databases), protection against a compromised endpoint or disabled certificate validation, or hiding of metadata (IPs, timing, sizes, and the SNI hostname unless ECH is used).

   </details>

2. What changed between TLS 1.2 and TLS 1.3? Why does it matter for latency?
   <details><summary>Answer</summary>

   TLS 1.3 cut the full handshake from 2 RTT to 1 RTT (the client sends its key share in the ClientHello) and added 0-RTT resumption, whose early data can be replayed. It removed RSA key exchange and weak ciphers: only ephemeral Diffie-Hellman with AEAD ciphers remains, so forward secrecy is mandatory. It also encrypts more of the handshake, including the certificate. For latency, it saves one round trip per new connection, which is noticeable across regions.

   </details>

3. What is mTLS and when would you use it?
   <details><summary>Answer</summary>

   Both sides present certificates, and the server verifies the client's certificate against a trusted CA. Use it for service-to-service authentication in zero-trust networks, partner (B2B) APIs, and service meshes (Istio, Linkerd), which issue and rotate certificates automatically. It requires processes for issuing, rotating and revoking certificates.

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

   Broken Object Level Authorization (also called IDOR): the API trusts an object ID from the client without checking ownership. Example: user 123 calls `GET /accounts/124` and receives someone else's account. Fix: authorize every object access against the authenticated principal (`WHERE id = :id AND owner_id = :user_id`) and return 404 otherwise. Unguessable IDs help but are not the fix.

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

    Accept two keys during a rotation window. Tokens carry a key ID (`kid`). Add the new key, sign new tokens with it, keep verifying with both old and new keys until every token signed with the old key has expired (the maximum token lifetime, which for refresh tokens is days), then remove the old key. With asymmetric keys, verifiers only need the published public keys (JWKS).

    </details>

11. What is SQL injection and what is the one rule that prevents it?
    <details><summary>Answer</summary>

    Untrusted input concatenated into SQL changes the query's structure (`' OR 1=1 --`). The rule: never build SQL by string formatting with input; use bound parameters (driver placeholders or an ORM). Identifiers such as an `ORDER BY` column cannot be parameters, so check them against an allowlist.

    </details>

12. Where should production secrets be stored? What is a Vault dynamic secret?
    <details><summary>Answer</summary>

    In a secret manager (Vault, AWS Secrets Manager or SSM Parameter Store, GCP Secret Manager), injected at runtime with least-privilege access and audit logs, and rotated regularly. A Vault dynamic secret is a credential Vault creates on demand with a TTL (e.g. a unique database user) and revokes on expiry, so leaked credentials expire and each consumer is traceable.

    </details>

## Further reading

- [High Performance Browser Networking: TLS](https://hpbn.co/transport-layer-security-tls/)
- [jwt.io](https://jwt.io/), a token debugger and a list of libraries.
- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
- [OWASP Cheat Sheet Series](https://cheatsheetseries.owasp.org/), especially the JWT, SSRF and password storage sheets.
- [RFC 9700: OAuth 2.0 Security Best Current Practice](https://www.rfc-editor.org/rfc/rfc9700)
- [An illustrated guide to OAuth and OpenID Connect](https://developer.okta.com/blog/2019/10/21/illustrated-guide-to-oauth-and-oidc)
- [HashiCorp Vault documentation](https://developer.hashicorp.com/vault/docs)
