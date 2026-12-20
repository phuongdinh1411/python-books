MODULE = {
    "id": "28-api-design",
    "lede": "Design REST and gRPC APIs that other teams can call safely, page through, retry, and keep using after you change them.",
    "diagram": {
        "alt": "A table of API changes, each marked as safe or breaking for old clients under REST with JSON and under gRPC with Protocol Buffers.",
        "figcaption": "Adding things is almost always safe. Renaming, removing, or changing the meaning of a field breaks someone, even if nobody told you they used it.",
        "spec": {
            "archetype": "matrix",
            "title": "Which API changes break old clients",
            "rows": ["Add optional field", "Rename a field", "Change int to string", "Reuse a proto tag"],
            "cols": ["REST + JSON", "gRPC + proto"],
            "cells": [["safe", "safe"], ["breaks", "code breaks"], ["breaks", "breaks"], ["n/a", "bad data"]],
            "rowTitle": "Change",
            "colTitle": "Effect on a client built last year",
            "caption": "Treat every field you ship as a promise. Add new fields; never repurpose old ones.",
        },
    },
    "example": (
        "Suppose your team owns a dataset catalog API that 40 research teams call from notebooks and nightly jobs. You rename the response field "
        "<code>as_of</code> to <code>snapshot_time</code> because the new name is clearer. The change passes your tests, since your tests use the new name. "
        "The next morning, 11 nightly jobs fail with a KeyError, and three dashboards show blank dates without any error at all."
    ),
    "metaphor": (
        "An API is like the menu and ordering window of a busy restaurant. Regulars have learned what to say and what comes back. You can add a dish "
        "whenever you like. If you rename a dish or change what comes on the plate, the regulars still order the old way and get the wrong meal, and "
        "you will hear about it only from the ones who complain."
    ),
    "test": (
        "Change one condition: instead of renaming <code>as_of</code>, you add <code>snapshot_time</code> next to it and keep both for six months. "
        "Predict which of the 11 jobs and 3 dashboards break, and what you must do before you can remove <code>as_of</code>."
    ),
    "grid": [
        ("How do you change an API that teams you have never met already depend on?",
         ["Every client was written against what you shipped.",
          "You cannot see most of them or update them."]),
        ("An API is a promise about names, types, and meaning that outlives the code behind it.",
         ["Adding to the promise is safe for old clients.",
          "Taking away or changing a part of it breaks them."]),
        ("Resources, methods, status codes, schemas, and the rules for changing them.",
         ["Methods say whether a call is safe to repeat.",
          "Schemas say exactly which fields exist and their types."]),
        ("Old clients must keep working: changes may add fields and values, never remove or redefine them.",
         ["Breaking changes need a new version and a migration period.",
          "Unknown fields must be ignored by every reader you control."]),
        ("A catalog API renames one response field from as_of to snapshot_time.",
         ["Eleven jobs fail loudly with a KeyError the next morning.",
          "Three dashboards read a missing value and show blank dates."]),
        ("Even an added field can break a client that rejects unknown fields.",
         ["Strict JSON schema validation turns additions into breaking changes.",
          "Adding a new enum value breaks clients with exhaustive switches."]),
    ],
    "teach_back": (
        "An API is a promise to people you cannot see. Once a field ships, some job somewhere reads it, so you never rename it, remove it, or change what it means. "
        "You add new fields instead, and readers ignore fields they do not know. The method tells callers what is safe: GET and PUT can be repeated, POST needs an "
        "idempotency key. Lists use a cursor so pages stay correct while the data changes, and slow work returns 202 with a job to poll. When you must break "
        "something, you ship a new version next to the old one, measure who still calls the old one, and remove it only when that number is zero."
    ),
    "core": [
        ("Resources, methods, and status codes", r"""
A REST API names things, called resources, with URLs, and acts on them with a small set of methods. <code>/datasets/eu_prices</code> is a dataset.
<code>/datasets/eu_prices/snapshots/2026-11-04.1</code> is one published version of it. The URL names a noun; the method says what to do.

The methods carry promises that clients and proxies rely on. GET reads and changes nothing, so a client may retry it or cache it. PUT replaces a
resource with the body you send, so sending it twice leaves the same state, which makes it idempotent. DELETE is idempotent too. POST creates or
triggers something, and two POSTs usually create two things. PATCH changes part of a resource, and whether it is safe to repeat depends on the patch.

Status codes tell the caller what to do next, so pick them for the caller. Use 200 for a good read, 201 with a <code>Location</code> header for a
create, and 202 for "accepted, still working". Use 400 or 422 for a bad request the caller must fix, 404 for a missing resource, 409 for a
conflict with current state, 429 for "slow down", and 503 for "try again later". A client can then retry on 429, 503, and timeouts, and never on 4xx
errors it caused itself.
"""),
        ("Changes that do not break old clients", r"""
A change is backward compatible when a client written against the old API still works without edits. Additions are compatible: a new optional
field in a response, a new optional query parameter, a new endpoint. Everything else needs care. Removing or renaming a field breaks readers.
Changing a type, for example a price from a number to a string, breaks parsers. Changing meaning breaks people silently: if <code>volume</code>
switches from shares to lots of 100, every client still parses it and every number is wrong.

Two habits make additions safe in practice. First, every reader ignores fields it does not know, which is called being a tolerant reader. Second,
new fields are optional, with a default that keeps the old behaviour, so old clients that never send them get what they got before.

When you must break something, add the new shape next to the old one. Serve both, mark the old one as deprecated in the docs and with a
<code>Deprecation</code> or <code>Sunset</code> response header, log who still calls it, and remove it only when the log shows no callers. For a
change too large to do field by field, publish <code>/v2/</code> and run both versions for a stated period, such as six months.
"""),
        ("Lists, retries, and long jobs", r"""
Three situations come up in almost every internal data API, and each has a standard answer.

Large lists need pages. Offset pages, such as <code>?offset=5000&limit=100</code>, slow down on later pages and skip or repeat rows when the data
changes between calls. A cursor fixes both: the server returns an opaque <code>next_cursor</code> that encodes the last row's sort key, and the next
query asks for rows after that key. Pages stay fast and stable.

Creates and triggers need to be safe to retry, because a timeout does not tell the client whether the server acted. The client sends an
<code>Idempotency-Key</code> header with a value it chose, such as a UUID. The server stores the key with the result, and a repeat with the same key
returns the stored result instead of acting again. A repeat with the same key and a different body gets 409 or 422.

Slow work, such as "rebuild this dataset for 2024", should not hold a request open for twenty minutes. Return 202 with a job resource,
<code>/jobs/8812</code>, that the client polls or that calls back when done. The job has a status, a progress figure, and a link to the result.
"""),
    ],
    "small_case": r"""
A client pages through a table of 5 snapshots sorted by time, 2 per page: s1, s2, s3, s4, s5. After the client reads page 1 (s1, s2), a new snapshot
s0 is inserted at the front, because it has an earlier time from a late backfill.

With offsets, page 2 is <code>offset=2, limit=2</code>. The table is now s0, s1, s2, s3, s4, s5, so page 2 returns s2 and s3. The client sees s2 twice,
and when it asks for page 3 it gets s4 and s5. It never sees s0, and it counted s2 twice.

With a cursor, page 1 returns <code>next_cursor</code> = "after s2". Page 2 asks for rows after s2 and gets s3 and s4. Page 3 gets s5. The client sees
every row that existed when it started exactly once. It misses s0, which arrived behind the cursor, and that is a documented property: a cursor
gives a consistent walk forward, and a client that needs late arrivals asks for rows updated since its last run.
""",
    "campus": (
        "A research team asks for a way to trigger a rebuild of any dataset for a date range from their notebooks. You design "
        "<code>POST /datasets/{name}/rebuilds</code> with an idempotency key, returning 202 and a job URL. You write the OpenAPI spec first and review it with "
        "two research teams, who point out they need to cancel a rebuild. You add <code>DELETE /rebuilds/{id}</code> before any code exists, which is the "
        "cheapest moment to change an API."
    ),
    "boundary": (
        "These rules are for APIs other teams call. A function inside your own service, where you can change every caller in one pull request, does not need "
        "versioning or a deprecation period. The moment a second repository or a notebook you do not control calls it, the rules apply."
    ),
    "trap": r"""
The tempting belief is that a change is safe if your own tests pass. It is tempting because tests are how you check everything else, and a green
build feels like proof.

The rename in the example shows the gap. Your tests were updated with the rename, so they agree with the new code by construction. The clients
that broke were never in your tests. A test suite checks that the server does what you meant; it cannot check what other people assumed.

The repair is to test the contract instead of the code. Keep the published schema in the repository, and in CI compare each change with the last
released schema using a breaking-change checker, such as <code>oasdiff</code> for OpenAPI or <code>buf breaking</code> for Protocol Buffers. Fail the
build on a removal, rename, or type change unless the pull request also adds a new version.
""",
    "moves": [
        ("name-the-invariant",
         "Name the invariant before the code. Writing down \"every client built against v1 keeps working\" turns review into a check of each change against that sentence, "
         "which is how the rename of <code>as_of</code> gets caught before it ships."),
        ("decide-what-is-unique",
         "Decide what makes a request unique. A rebuild is one logical operation however many times the client sends it, so the idempotency key names it, and the server "
         "stores the key with the result."),
    ],
    "recall": [
        "Which HTTP methods are idempotent, and why does that matter for retries?",
        "Name three changes that are safe for old clients and three that are not.",
        "Why does a cursor give a stable walk through a list that changes between calls?",
    ],
    "show": (
        "Take an API you call at work. Write down two fields you depend on, and say what would break in your code if each one were renamed, removed, or changed "
        "to a different unit. Then say how the owner could have made that change safely."
    ),
    "practice": {
        "worked": r"""
A client calls <code>POST /orders</code> and times out after 5 seconds. It does not know whether the order was created. Without an idempotency key, a retry may
create a second order. With one, the client generated <code>key=7f3a</code> before the first call and sends it again. The server finds 7f3a in its key table,
sees the first call committed order 991, and returns 201 with order 991. One order exists, and the client gets the same answer both times.
""",
        "faded": {
            "prompt": r"""
A snapshots table is sorted by <code>(created_at, id)</code>. The last row on page 1 has <code>created_at = 2026-11-04T02:20:00Z</code> and <code>id = 4471</code>.
Write the WHERE clause for page 2. Start from: <code>WHERE (created_at, id) > ...</code>
""",
            "solution": r"""
<code>WHERE (created_at, id) > ('2026-11-04T02:20:00Z', 4471) ORDER BY created_at, id LIMIT 100</code>. The id breaks ties, so two rows with the same time are
never skipped or repeated. An index on <code>(created_at, id)</code> makes the query read only the 100 rows it returns.
""",
        },
        "independent": {
            "prompt": r"""
Your price API returns <code>{"symbol": "VOD.L", "close": 72.31}</code>. A new vendor quotes some prices in pence and some in pounds, and you need to say which.
Design the change so no existing client breaks and new clients can read the unit.
""",
            "model": r"""
Keep <code>close</code> in the unit it has always been in, converting the new vendor's prices on the server. Add an optional <code>currency</code> field, such as
"GBP", and if clients need raw vendor prices add a separate <code>close_raw</code> and <code>close_raw_unit</code>. Never change the unit of <code>close</code>,
because every old client would still parse it and get numbers 100 times too large. Document the new fields and add them to the schema check in CI.
""",
        },
        "transfer": {
            "prompt": r"""
A shared spreadsheet template is used by 30 finance analysts, and their macros read cells by column letter. You want to insert a new column for a tax code.
Using this module's rules, how do you add it?
""",
            "model": r"""
Add the new column at the end, so every existing column keeps its letter, which is the same as adding an optional field. Never insert it in the middle, which
shifts every column after it like a rename. If the layout must change, publish a second template next to the first, tell users the date the old one stops being
updated, and check who still uses it before you remove it.
""",
        },
    },
    "quizzes": [
        {
            "q": "A client times out on PUT /datasets/eu_prices/owner with the body {\"team\": \"data-eng\"}. Is it safe to send the same request again?",
            "options": [
                "Yes, PUT replaces the resource, so a second identical call leaves the same state.",
                "No, every write method needs an idempotency key before a client may retry it.",
                "Only if the server returned a 5xx code, since a timeout means the call failed.",
            ],
            "correct": 0,
            "explain": "PUT sets the resource to the body, so applying it twice is the same as once. POST is the method that usually needs an idempotency key. A timeout tells the client nothing about whether the server acted.",
        },
        {
            "q": "Which change to a JSON response can break an old client even though no field was removed or renamed?",
            "options": [
                "Changing what a number means, such as volume moving from shares to lots of 100.",
                "Adding a new optional field that old clients never read or need to send.",
                "Adding a new endpoint under the same path prefix as the existing ones.",
            ],
            "correct": 0,
            "explain": "Clients still parse the field and get wrong numbers with no error, which is the worst kind of break. Optional fields and new endpoints are ignored by clients that do not know them.",
        },
        {
            "q": "Why do offset-based pages repeat or skip rows when the data changes between calls?",
            "options": [
                "An insert before the current page shifts every later row by one position.",
                "The database returns rows in a random order unless the query has a limit.",
                "Offsets are computed by the client, which cannot see rows the server adds.",
            ],
            "correct": 0,
            "explain": "Offset counts positions, so one insert ahead of the page moves a row from page 1 into page 2 and it appears twice. A cursor names the last key seen instead of a position, so inserts elsewhere do not shift it.",
        },
        {
            "q": "In Protocol Buffers, why must you never reuse the tag number of a field you deleted?",
            "options": [
                "Old clients still send that number, and the server would read their bytes as the new field.",
                "The protobuf compiler refuses to build a file in which any tag number appears twice.",
                "Reused numbers make each message slightly larger because the encoder cannot pack them.",
            ],
            "correct": 0,
            "explain": "The wire format carries only the tag number, so an old client's value is silently read into the new field. Mark deleted numbers as reserved so the compiler stops anyone reusing them. The compiler only catches duplicates within one version of the file.",
        },
        {
            "q": "A rebuild request takes about 20 minutes. What should POST /datasets/eu_prices/rebuilds return?",
            "options": [
                "202 Accepted with a job URL the client can poll for status and the result.",
                "200 OK after the rebuild finishes, with a long timeout set on the client side.",
                "201 Created at once, with the rebuilt dataset included in the response body.",
            ],
            "correct": 0,
            "explain": "A request held open for 20 minutes dies with any proxy timeout or network blip, and the client cannot tell what happened. A job resource survives disconnects, shows progress, and links to the result. The dataset does not exist yet when the request returns.",
        },
    ],
    "build": {
        "goal": "A small dataset catalog API in FastAPI with cursor pagination, an idempotent create, a 202 job for rebuilds, and a CI check that fails on breaking schema changes.",
        "steps": [
            "Define pydantic models for Dataset, Snapshot, and Job, and expose GET /datasets/{name}/snapshots with a limit and a cursor.",
            "Store snapshots in SQLite and page with a keyset query on (created_at, id); encode the cursor as base64 JSON.",
            "Add POST /datasets/{name}/rebuilds that requires an Idempotency-Key header, stores the key with the job id, and returns 202 with a job URL.",
            "Export the OpenAPI schema to a file, commit it, and add a CI step that compares the current schema with the committed one and fails on removals or type changes.",
        ],
        "check": "a test that inserts a row ahead of the cursor between page calls sees every original row exactly once, a repeated POST with the same key returns the same job id, and renaming a response field makes the CI step fail.",
        "stretch": "add a gRPC version of the snapshots list with a server-streaming method and a deadline, and generate a Python client from the .proto file.",
        "mine": (
            "Pick one internal API your team owns. List its endpoints, mark each method as safe to retry or not, and find one field whose meaning is undocumented. "
            "Write the change you would make to fix the worst gap, and the compatibility plan for it."
        ),
        "rubric": [
            ("Pages are stable", "Inserts between calls never cause a repeated or skipped row among the original rows."),
            ("Creates are safe to retry", "The same key returns the same job; a changed body with the same key is rejected."),
            ("Slow work does not block", "The rebuild returns 202 at once with a job URL."),
            ("The contract is checked", "CI fails on a renamed or removed field."),
        ],
        "threshold": "all four rows pass.",
        "weak": "an API that returns every snapshot in one response and creates a second job on every retried POST, with no schema file in the repository.",
        "repair": "if pages repeat rows, check that the sort includes a unique tie-breaker such as id; if retries create two jobs, check that the key and the job are written in one transaction.",
    },
    "glossary": [
        ("Resource", "A named thing an API exposes, such as a dataset or a job, identified by a URL."),
        ("Backward compatible", "A change after which clients written against the old API still work without edits."),
        ("Tolerant reader", "A client that ignores fields it does not know, so new fields do not break it."),
        ("Cursor pagination", "Paging by the last key seen instead of a row count, so pages stay stable and fast."),
        ("Protocol Buffers", "A schema language and binary format that identifies each field by a number."),
        ("Deadline", "In gRPC, the absolute time by which a call must finish, passed on to every downstream call."),
    ],
}

MODULE["deeper"] = [
    ("A small FastAPI service, end to end", r"""
FastAPI builds the request parsing, validation, and OpenAPI schema from Python type hints. The sketch below is the core of this module's build
project: a list endpoint with a cursor and a create that is safe to retry.

```python
import base64, json, sqlite3, uuid
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI(title="catalog", version="1.0")
db = sqlite3.connect("catalog.db", check_same_thread=False)

class Snapshot(BaseModel):
    id: int
    dataset: str
    created_at: str

class Page(BaseModel):
    items: list[Snapshot]
    next_cursor: str | None = None

def encode(created_at: str, id_: int) -> str:
    return base64.urlsafe_b64encode(json.dumps([created_at, id_]).encode()).decode()

@app.get("/datasets/{name}/snapshots", response_model=Page)
def list_snapshots(name: str, limit: int = 100, cursor: str | None = None) -> Page:
    after = json.loads(base64.urlsafe_b64decode(cursor)) if cursor else ["", 0]
    rows = db.execute(
        "SELECT id, dataset, created_at FROM snapshots "
        "WHERE dataset = ? AND (created_at, id) > (?, ?) "
        "ORDER BY created_at, id LIMIT ?", (name, *after, limit)).fetchall()
    items = [Snapshot(id=r[0], dataset=r[1], created_at=r[2]) for r in rows]
    nxt = encode(items[-1].created_at, items[-1].id) if len(items) == limit else None
    return Page(items=items, next_cursor=nxt)

@app.post("/datasets/{name}/rebuilds", status_code=202)
def rebuild(name: str, body: dict, idempotency_key: str = Header()):
    payload = json.dumps(body, sort_keys=True)
    with db:                                          # one transaction
        row = db.execute("SELECT job_id, payload FROM idem WHERE key = ?",
                         (idempotency_key,)).fetchone()
        if row:
            if row[1] != payload:
                raise HTTPException(422, "key reused with a different body")
            return {"job": f"/jobs/{row[0]}"}
        job_id = uuid.uuid4().hex
        db.execute("INSERT INTO idem (key, job_id, payload) VALUES (?, ?, ?)",
                   (idempotency_key, job_id, payload))
        db.execute("INSERT INTO jobs (id, dataset, status) VALUES (?, ?, 'queued')",
                   (job_id, name))
    return {"job": f"/jobs/{job_id}"}
```

The primary key on <code>idem.key</code> matters as much as the SELECT. Two retries that arrive at the same moment both miss the SELECT, and the
second INSERT fails on the key instead of creating a second job, so the handler should catch that error and return the stored job. Run the app with
<code>uvicorn app:app</code> and open <code>/docs</code> to see the schema FastAPI generated from the models.
"""),
    ("gRPC and Protocol Buffers", r"""
gRPC is a remote procedure call system that runs over HTTP/2 and encodes messages with Protocol Buffers. You write the contract first, in a
<code>.proto</code> file, and generate client and server code from it:

```proto
syntax = "proto3";
package catalog.v1;

service Catalog {
  rpc GetSnapshot(GetSnapshotRequest) returns (Snapshot);
  rpc ListSnapshots(ListSnapshotsRequest) returns (stream Snapshot);
}

message Snapshot {
  string dataset = 1;
  int64 created_at_ns = 2;
  string version = 3;
  reserved 4;                 // was row_count; never reuse the number
  reserved "row_count";
}
```

Each field is identified on the wire by its number, not its name. So renaming a field is safe for the bytes but breaks code that uses the old
name, and reusing a deleted number makes old clients' data land in the wrong field. Mark deleted numbers and names as reserved.

gRPC also gives you deadlines. A client sets one, say 200 ms from now, and the server and every service it calls can see how much time is left
and stop early. Choose gRPC for service-to-service calls with high volume, streaming, or strict schemas across languages. Choose REST with JSON
when callers are browsers, notebooks, or curl, and readability matters more than bytes.
"""),
    ("Errors that callers can act on", r"""
A good error tells the caller three things: what went wrong, whether to retry, and how to find the request in your logs. A common shape is
the problem details format from RFC 9457:

```json
{
  "type": "https://catalog.internal/errors/snapshot-not-published",
  "title": "Snapshot not published",
  "status": 409,
  "detail": "eu_prices 2026-11-04.1 is still being audited",
  "request_id": "req_6b1f2c",
  "retryable": true
}
```

The <code>type</code> is a stable code that clients can branch on, so they never parse the English text. The <code>request_id</code> appears in your
logs and traces, so a user who pastes it into a chat lets you find the failing call in seconds. For 429 and 503, add a <code>Retry-After</code>
header in seconds, and well-behaved clients will wait that long.

Validate input at the edge and report every problem at once. A caller who sends five bad fields wants five messages, not one per attempt.
"""),
    ("Rate limits and quotas", r"""
A shared internal API needs limits, because one notebook in a loop can starve every nightly job. Limit per caller, using an API key or a service
identity, and return 429 with <code>Retry-After</code> when a caller goes over. Problem p18 builds the shared token bucket behind such a limit.

Publish the limits, and tell callers where they stand with headers such as <code>RateLimit-Limit</code>, <code>RateLimit-Remaining</code>, and
<code>RateLimit-Reset</code>. Give batch jobs and interactive users separate budgets, so a large backfill cannot push a researcher's query into
errors. And offer a cheaper way to do the expensive thing: a bulk export endpoint is better than a caller paging through ten million rows one
hundred at a time.
"""),
    ("Writing the contract first", r"""
Writing the OpenAPI or <code>.proto</code> file before the code lets callers review the API while it is still cheap to change. A review of a
two-page spec takes an hour; a change after ten teams have integrated takes a quarter.

Keep the spec in the repository next to the code. Generate clients from it for the main languages your callers use, so nobody hand-writes
parsing code that drifts. Add contract tests that call the running service and check each response against the schema, so the code and the
spec cannot disagree. And run a breaking-change check in CI against the last released spec, as the common trap describes.

Document behaviour the schema cannot show: which calls are idempotent, what each error type means, how pagination handles inserts, the rate
limits, and the deprecation policy. One example request and response for each endpoint saves more questions than a page of prose.
"""),
    ("Authentication and who is calling", r"""
Every internal API should know who is calling, even inside the firm's network. Service-to-service calls usually use mutual TLS, where both
sides present certificates, or short-lived tokens issued by an identity service, such as OAuth 2 client credentials or signed JWTs. Human
callers from notebooks use tokens tied to their login.

Knowing the caller pays off three ways. You can enforce rules, such as only the data team may publish a snapshot. You can rate limit per caller.
And you can answer "who still uses v1?" from your logs before you remove it. Log the caller identity with every request, and never log the token
itself.

At a quant firm, the rule you enforce most often is a data entitlement. Vendor contracts often limit a dataset to named teams, regions, or
uses, and a breach can cost the firm the licence. So the catalog API checks the caller's entitlements on every read, including the endpoint
that returns a storage location, and the storage layer checks again, because a leaked path should not be enough to read the files. Keep the
entitlement list in one service, cache it for minutes rather than hours, and write every grant and every denied read to an audit log that
the data owner can query. Secrets such as vendor passwords live in a secret store and reach the loader at run time, never in the code,
the image, or the job's logs.
"""),
]

MODULE["interview"] = [
    ("Design an API that lets researchers find datasets and fetch a specific published version.", r"""
Resources: <code>/datasets</code>, <code>/datasets/{name}</code>, and <code>/datasets/{name}/snapshots/{version}</code>, with a list endpoint filtered by time and
paged by cursor. Snapshots are immutable once published, so GETs are cacheable with ETags. Return a location in storage, not the data, for large snapshots.
Errors use stable type codes and a request id. I would write the OpenAPI spec first, review it with two research teams, and add a CI check for breaking
changes before the first client integrates.
"""),
    ("Forty internal teams call your API. How do you ship a change that removes a field?", r"""
First add the replacement next to the old field and ship that, which breaks nobody. Mark the old field deprecated in the docs and with a header, and log
every caller that still reads or sends it, by caller identity. Contact those teams with a date, and offer a client library upgrade if one exists. Remove the
field only when the logs show zero callers for a few weeks. If the change is large, publish v2 and run both for a stated period instead.
"""),
    ("When would you choose gRPC over REST for an internal service?", r"""
gRPC suits high-volume service-to-service calls where both sides are code: strict schemas, generated clients in several languages, streaming, deadlines
that propagate, and smaller binary messages. REST with JSON suits callers like notebooks, browsers, and scripts, where readability and tooling such as curl
matter more. Many teams run gRPC internally and put a REST gateway in front for humans. I would also weigh what the team already operates, since a second
stack has a cost.
"""),
    ("How do you make a POST endpoint safe for clients to retry after a timeout?", r"""
Require an idempotency key that the client generates before the first attempt. The server stores the key, a hash of the body, and the result in the same
transaction as the effect, with a unique constraint on the key. A repeat with the same key returns the stored result; the same key with a different body is
rejected. Keys expire after a window, such as 24 hours, which must be longer than any client's retry period.
"""),
    ("A client pages through a table that receives new rows every second. How do you design the pagination?", r"""
Use a cursor on a stable, unique sort key, such as <code>(created_at, id)</code>, and a keyset query with an index on that key. Each page asks for rows after the
last key seen, so inserts elsewhere do not shift it and every page costs the same. Document that rows inserted behind the cursor are not returned, and give
clients an "updated since" filter if they need to catch late rows on their next run.
"""),
]

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('17-reliable-pipelines',
     'An idempotency key gives one logical operation one identity, so a repeat changes nothing.',
     'A client retries <code>POST /orders</code> after a timeout. Where must the server store the idempotency key, and in which transaction?',
     "In the service's own database, in a table with a unique constraint on the key, written in the same transaction as the effect, such as creating the order. Store a hash of the request body and the response too, so a retry with the same key returns the stored response and a retry with a different body is rejected. Storing the key in a cache outside the transaction leaves a crash window."),
    ('18-messaging-and-streams',
     'Message schemas evolve under compatibility rules, enforced by a schema registry.',
     'Which of those compatibility rules carry over to a JSON API, and what replaces the registry as the enforcer?',
     'The same rules hold: add optional fields freely, never change the meaning or unit of an existing field, and never reuse a removed name or number. What changes is enforcement: a schema registry blocks a bad Kafka schema, while a JSON API needs a contract check in CI, such as diffing the OpenAPI spec or running consumer-driven contract tests, because nothing else stops the deploy.'),
]
