PROBLEM = {
    "id": "p21-rename-broke-jobs",
    "learner_need": "Change an API that other teams depend on without breaking clients you cannot see, and catch unsafe changes before they merge.",
    "starting_intuition": "If every test passes and the field has a better name, the change is safe to ship.",
    "prerequisite": "You can read a JSON response and a small Python client that parses it.",
    "hidden_concepts": ["clients you cannot see", "tests that only check the new code", "adding instead of replacing"],
    "expert_terms": ["backward compatibility", "consumer-driven contract"],
    "artifact": "A schema check in CI that fails on removed or renamed fields, plus a migration plan that ships the rename without breaking any client.",
    "extends_from": "p20-stale-prices-shipped",
    "changed_assumption": "The data is right now; the change that hurt people is to the shape of the API that serves it.",
    "modules": ["28-api-design", "08-testing-money-code"],
    "lede": "A one-word rename in a catalog API passed review and every test. By 07:00 the next morning, eleven nightly jobs had failed and three dashboards showed blank dates. Find out why the tests saw nothing.",
    "learner_need_prose": (
        "As a senior engineer on a platform team, you will own APIs that dozens of other teams call from jobs, notebooks, and dashboards you have never seen. "
        "Every one of them was written against what you shipped. Knowing which changes are safe, and building checks that stop the unsafe ones before they "
        "merge, is what lets you keep improving an API without a trail of broken jobs behind you."
    ),
    "starting_intuition_prose": (
        "The natural belief is that tests are the safety net: if the test suite is green after a change, the change works, and a clearer field name only makes "
        "the API better for everyone."
    ),
    "prerequisite_prose": (
        "All you need is to read a JSON response such as <code>{\"dataset\": \"eu_prices\", \"as_of\": \"2026-11-04\"}</code> and a few lines of Python that pull a "
        "field out of it."
    ),
    "scenario": r"""
The dataset catalog returns snapshots like this:

<pre><code>{"dataset": "eu_prices", "version": "2026-11-04.1", "as_of": "2026-11-04T02:20:00Z"}</code></pre>

A pull request renames <code>as_of</code> to <code>snapshot_time</code>, because several users were confused about what "as of" meant. The change updates the model,
the handler, and the 14 tests that touch the field. Review approves it, CI is green, and it deploys at 17:00.

At 02:00 the nightly jobs start. Eleven of them fail with <code>KeyError: 'as_of'</code>. Three dashboards show blank date columns with no error at all, because
their code does <code>row.get("as_of")</code>. Nobody on the catalog team knew those jobs or dashboards existed.
""",
    "prediction": {
        "prompt": "Before reading on, write why the 14 tests did not catch the problem, and one check that would have failed before the merge.",
        "feedback": r"""
The tests were edited in the same pull request to use the new name, so they check that the new code agrees with itself. The clients that broke were never part of
the test suite. A check that compares the new response schema with the last released one, and fails when a field disappears, would have stopped the merge. So
would a test that runs a real client's expectations against the new server.

If your answer said the tests only knew about the new name, you have the main idea.
""",
    },
    "worked_title": "Ship the rename in steps nobody notices",
    "worked": r"""
Step 1: add <code>snapshot_time</code> next to <code>as_of</code>, with the same value, and deploy. No client breaks, because readers ignore fields they do not know, and
every old field is still there.

Step 2: mark <code>as_of</code> as deprecated in the docs, and send a <code>Deprecation</code> header on responses. Log the caller identity of every request whose
client still reads the old field; if you cannot see reads, log callers of the endpoint and ask them.

Step 3: the log shows 14 callers. Contact each team with a date six weeks out. Ship a new client library version that reads <code>snapshot_time</code>.

Step 4: when the log has shown zero callers using the old field for two weeks, remove <code>as_of</code>. Total: four deploys over two months, and no broken job.

Step 5: add a CI step that exports the API schema, compares it with the last released one, and fails on removed fields, renamed fields, and changed types unless
the pull request is labelled as a new version.
""",
    "expert_name": r"""
The property the rename broke is called backward compatibility: a server change is backward compatible when every client written against the old version still
works without edits. Additions are compatible; removals, renames, type changes, and changes of meaning are not.

The tests missed it because they checked the provider against itself. A consumer-driven contract turns that around. Each important client writes down the parts of
the response it relies on, such as "a snapshot has <code>as_of</code>, a string in ISO 8601 format", and those expectations run in the provider's CI. Tools such as
Pact store the contracts and check them on every provider build. A schema diff in CI, with <code>oasdiff</code> for OpenAPI or <code>buf breaking</code> for
Protocol Buffers, catches the same class of change without needing each client to write a contract.
""",
    "teach_back": (
        "The rename broke eleven jobs because those jobs read the old field name, and the catalog team's tests had been changed to use the new name, so they could not "
        "notice. Tests check that your code does what you meant; they cannot check what other people assumed. The safe way is to add the new field next to the old "
        "one, mark the old one deprecated, watch who still uses it, and remove it only at zero. To stop it happening again, compare each new schema with the released "
        "one in CI, and for the clients that matter most, run their written expectations against every build."
    ),
    "diagram": {
        "alt": "A sequence: the catalog team merges a rename, the CI schema check compares the new schema with the released one, finds as_of removed, and blocks the merge until the field is restored next to the new one.",
        "figcaption": "The schema check compares with what clients already have, not with what the pull request changed, so it sees the removal the tests could not.",
        "spec": {
            "archetype": "sequence",
            "title": "A rename caught before merge",
            "actors": ["Pull request", "CI check", "Released"],
            "messages": [
                {"from": 0, "to": 1, "label": "rename as_of"},
                {"from": 1, "to": 2, "label": "diff against v1.8"},
                {"from": 2, "to": 1, "label": "as_of removed"},
                {"from": 1, "to": 0, "label": "fail: add, do not rename"},
            ],
            "caption": "Adding snapshot_time next to as_of passes the same check.",
        },
    },
    "example": (
        "Suppose a vendor file format you load every night changes a column header from <code>close_px</code> to <code>close</code> without warning. Your loader reads the "
        "column by name, so it fails at 02:00 on the first night. A worse loader reads columns by position, and the vendor also inserted a new column before it, so it "
        "loads opening prices as closes without any error."
    ),
    "metaphor": (
        "Renaming a field is like a city renaming a street overnight and changing every sign. People who live there adapt in a day. Delivery drivers with old maps, "
        "taxis with saved routes, and letters already in the post all go astray, and the city hears about it only from the ones who complain."
    ),
    "test": (
        "Change one condition: the catalog had added <code>snapshot_time</code> and kept <code>as_of</code>, but changed <code>as_of</code> from a UTC time to the "
        "local time in London. Predict which clients break, and whether any of them raise an error."
    ),
    "campus": (
        "A research lead asks you to rename three confusing fields in the factor API before a new team starts using it. You add the new names next to the old ones, "
        "ship a client library release, and log which callers still read each old field. Two teams still read one of them after six weeks; you pair with them for an "
        "hour each, and remove the old fields in the next quarter with no broken jobs."
    ),
    "boundary": (
        "These steps are for APIs whose clients you cannot change yourself. If the only callers live in your repository and deploy with your service, change them in the "
        "same pull request and skip the deprecation period."
    ),
    "moves": [
        ("name-the-invariant",
         "Name the invariant before the code. \"Every client built against the released schema keeps working\" is a sentence a tool can check on every pull request, "
         "and the rename fails it at once."),
    ],
    "trap": r"""
The tempting shortcut is to version the whole API for every breaking change: ship <code>/v2/</code> with the new name and leave <code>/v1/</code> alone. It feels safe
because v1 clients are untouched. For one renamed field it creates a second API to run, test, and document, and v1 never dies because nobody has a reason to
move. Add the new field next to the old one, deprecate, measure, and remove. Save a new version for changes too large to make field by field.
""",
    "discrimination": {
        "prompt": "For each change to a JSON response, say whether old clients keep working: (a) add an optional field; (b) change a price from a number to a string; (c) add a new value to an enum field; (d) change volume from shares to lots of 100.",
        "feedback": r"""
(a) Safe for clients that ignore unknown fields. (b) Breaks parsers that expect a number. (c) Safe for clients that handle unknown values, and breaks clients with
an exhaustive match that raises on an unknown value, so document that new values may appear. (d) Every client keeps parsing and every number is wrong, which is the
most dangerous break because nothing fails.
""",
    },
    "transfer": {
        "prompt": "A shared Python library used by 30 repositories wants to rename a function argument from px to price. How do you do it without breaking callers?",
        "feedback": r"""
Accept both names for a while: add <code>price</code>, keep <code>px</code> as a keyword that still works and emits a <code>DeprecationWarning</code>, and release it as a
minor version. Search the 30 repositories, or the package index logs, for callers that pass <code>px</code>, and help them move. Remove <code>px</code> in the next major
version, and say so in the changelog.
""",
    },
    "practice": {
        "worked": r"""
A gRPC message has <code>int64 row_count = 4;</code>. A developer deletes it and adds <code>string region = 4;</code>. Old clients still send field 4 as an integer, and the
new server tries to read it as a string, which fails or yields garbage. The fix is to give <code>region</code> a new number, such as 5, and mark 4 as
<code>reserved</code> so nobody reuses it.
""",
        "faded": {
            "prompt": "Your OpenAPI schema check reports three differences between the released and new schema: a new optional query parameter, a response field changed from integer to number, and a removed endpoint. Finish the verdict for each.",
            "solution": "The new optional parameter is safe. Integer to number can break clients in strict languages that parse into an integer type, so treat it as breaking. The removed endpoint breaks every caller of it, so it needs a deprecation period and caller logs first.",
        },
        "independent": {
            "prompt": "Write a consumer-driven contract, in plain words, for a nightly job that reads the catalog's snapshot list. Include only what the job relies on.",
            "model": "GET /datasets/eu_prices/snapshots returns 200 with a JSON body that has an items list. Each item has dataset, a string; version, a string; and as_of, an ISO 8601 UTC time. The list is ordered by as_of ascending. Anything else in the response may change. A good contract leaves out fields the job does not read, so the provider stays free to change them.",
        },
        "transfer": {
            "prompt": "A shared spreadsheet feeds a monthly report, and the finance team wants to merge two columns into one. Using this problem's ideas, how do you make the change?",
            "model": "Add the merged column next to the two old ones and fill it, so every existing formula keeps working. Tell the people who own reports built on the sheet, check which reports still use the old columns, and remove them only when none do. Writing down which columns each report needs is a small contract.",
        },
    },
    "quizzes": [
        {
            "q": "Why did 14 passing tests fail to catch the rename?",
            "options": [
                "They were edited to use the new name, so they checked the new code against itself.",
                "They ran against a mock server, so the real handler code was never exercised by any of them.",
                "They covered only the request side, so response fields were never checked at all.",
            ],
            "correct": 0,
            "explain": "Tests changed in the same pull request agree with the change by construction. The clients that broke were never part of the suite, so only a check against the released schema or a client's expectations could see the removal.",
        },
        {
            "q": "Which change can break clients without any of them raising an error?",
            "options": [
                "Changing the unit of an existing numeric field, such as shares to lots.",
                "Removing a field that some clients read with a plain key lookup.",
                "Changing a field from an integer to a string in the JSON response.",
            ],
            "correct": 0,
            "explain": "Clients still parse the number and silently compute wrong results. A removed field raises KeyError in plain lookups, and a type change usually fails parsing, so both are at least noticed.",
        },
        {
            "q": "What does a consumer-driven contract add that the provider's own tests lack?",
            "options": [
                "Each client's real expectations of the response, run in the provider's CI on every build.",
                "Faster tests, because each contract replaces many of the provider's own unit tests.",
                "Coverage of the provider's database layer, which unit tests usually leave out.",
            ],
            "correct": 0,
            "explain": "The contract records what a client relies on, so the provider learns before merging that a change breaks it. It does not replace unit tests or test the database.",
        },
        {
            "q": "When is it safe to remove the deprecated as_of field?",
            "options": [
                "When caller logs show nobody has used it for a few weeks after the stated date.",
                "When the new field has been in production for at least one full release cycle of the service.",
                "When the documentation has marked the old field as deprecated for six weeks.",
            ],
            "correct": 0,
            "explain": "Only evidence of zero use tells you removal breaks nobody. Time in production and documentation do not tell you whether a job you have never seen still reads the field.",
        },
        {
            "q": "Last quarter a teammate deleted field 4, <code>as_of</code>, from a .proto message. Now they add <code>venue = 4</code>. What goes wrong, and what prevents it?",
            "options": [
                "Old clients still send 4 as a date, which is read as venue; marking 4 reserved stops reuse.",
                "Nothing goes wrong, since the compiler renumbers fields so that old and new clients agree.",
                "The new field is ignored until every client upgrades, so it should be added as field 40.",
            ],
            "correct": 0,
            "explain": "On the wire a field is only its number, so old clients that still send 4 as a date get their bytes read as venue, or fail to parse. Writing <code>reserved 4; reserved \"as_of\";</code> makes the compiler reject reuse. The compiler never renumbers fields, and a new field works for new clients at once, at any unused number.",
        },
    ],
    "build": {
        "goal": "A schema check in CI that fails on removed or renamed fields, plus a migration plan that ships the rename without breaking any client.",
        "steps": [
            "Export the OpenAPI schema of a small FastAPI service to openapi.json and commit it as the released schema.",
            "Write a script, or use oasdiff, that compares the current schema with the released one and exits non-zero on a removed field, a removed endpoint, or a changed type.",
            "Make the as_of rename in one commit and show the check failing; then add snapshot_time next to as_of instead and show it passing.",
            "Write the migration plan: deprecation header, caller logging, the date, and the removal condition.",
        ],
        "check": "the rename commit fails CI with a message naming as_of, the additive commit passes, and the plan states how you will know the old field has no callers.",
        "stretch": "write one consumer-driven contract with Pact or a plain pytest file that a client team owns, and run it against the provider in CI.",
        "mine": (
            "Find one field in an API or file format you depend on whose meaning or unit is not written down. Write what you assume about it, and send that assumption "
            "to the owner as a contract they can check."
        ),
        "rubric": [
            ("Removal is caught", "CI fails on the rename and names the field."),
            ("Addition passes", "The two-field version passes the same check."),
            ("Removal has a condition", "The plan ends on measured zero use, not on a date alone."),
            ("Your contract is minimal", "It lists only what your code relies on."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a migration plan that says \"announce the rename in the team channel and ship it next week\".",
        "repair": "if the check passes the rename, check that it compares against the committed released schema and not against a schema generated from the same commit.",
    },
}

PROBLEM["deeper"] = [
    ("Tolerant readers and strict validators", r"""
Additions are safe only if readers ignore what they do not know. Most JSON clients do, but some validate responses against a schema with
<code>additionalProperties: false</code>, or use a pydantic model with <code>extra="forbid"</code>. Those clients break on any new field, which turns every addition
into a breaking change.

Keep client models tolerant, with <code>extra="ignore"</code>, the pydantic default, and keep strict validation for requests coming in, where rejecting unknown
fields catches typos in what callers send. Enums need the same care. A client that raises on an unknown enum value breaks the day you add one, so treat unknown
values as a known fallback, such as "other", and say in the docs that new values may appear.
"""),
    ("Finding the clients you cannot see", r"""
Before you can remove anything, you need to know who uses it. Require every caller to identify itself, with a service identity or an API key tied to a team, so
the access log can answer "who called this endpoint in the last 30 days?". For a field, the server cannot see reads, so use a proxy: ask callers to send a client
library version header, and track which versions still read the old field.

For files and tables, the same question goes to lineage and query logs. Warehouses record which queries read which columns, and table formats record which jobs
read which snapshots. A dataset column with no reads in 90 days is a safe removal; one with reads needs the same deprecation steps as an API field.
"""),
]

PROBLEM["interview"] = [
    ("How do you rename a field in an API that 40 teams call?", r"""
Add the new field next to the old one with the same value, mark the old one deprecated in docs and with a header, and ship a client library that reads
the new one. Track which callers still use the old field by caller identity and client version. Contact them with a date. Remove the old field only after
the logs show zero use for a few weeks, and add a schema check in CI so the next rename cannot skip these steps.
"""),
    ("What is a consumer-driven contract, and when is it worth the effort?", r"""
It is a test written by a client team that records only the parts of a provider's response the client relies on, run in the provider's CI. It is worth it
for the few clients whose breakage is expensive, such as jobs that feed trading or risk, because it catches changes a schema diff allows but that still
break that client, such as an ordering or a format. For everyone else, a schema diff against the released version covers most breaking changes.
"""),
    ("Is adding a new value to an enum a breaking change?", r"""
It depends on the clients. Clients that handle unknown values with a fallback keep working; clients with an exhaustive match that raises on unknown
values break. I would document from the start that new values may appear, generate client code that maps unknown values to a fallback, and announce
new values before they ship, so the answer becomes "no" by design.
"""),
    ("Your team wants to put a v2 in front of every breaking change. What do you think?", r"""
A version per change multiplies the APIs you run, test, and document, and old versions rarely die because nobody is forced to move. I would make most
changes additive with deprecation and measured removal, and reserve a new major version for redesigns too big to do field by field, with a published
end date for the old one.
"""),
]

PROBLEM["recall"] = [
    'Why did 14 passing tests fail to catch a field rename that broke eleven jobs?',
    'Name a change that breaks clients without any of them raising an error.',
    'Describe the steps to remove a field safely, and the evidence you need before the last step.',
]
