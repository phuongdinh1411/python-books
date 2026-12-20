PROBLEM = {
    "id": "p10-double-counted-rows",
    "learner_need": "Design loads that can be retried at any moment without doubling or losing data.",
    "starting_intuition": "A retry after a failure redoes the failed work, so it can only fix the problem.",
    "prerequisite": "You can read a short loading script and know what a database transaction is.",
    "hidden_concepts": ["the real identity of a record", "steps that can be repeated safely", "gaps between steps"],
    "expert_terms": ["idempotency", "unique constraint"],
    "artifact": "A loader that survives a crash at any step, with a test that kills it at each step and checks the row count.",
    "extends_from": "p09-query-slower-monthly",
    "changed_assumption": "The queries are fast now; the data itself is wrong, because a retry loaded the same rows a second time.",
    "modules": ["17-reliable-pipelines", "14-databases"],
    "lede": "A nightly load crashed, the scheduler retried it, and every execution from that file now appears twice. Find the gap that let it happen and close every gap like it.",
    "learner_need_prose": (
        "Every pipeline you own will fail sometimes, and schedulers retry failed jobs automatically. If a load is not safe to repeat, each retry can double "
        "positions, P&L, or volumes, and the doubled numbers look like real trading until someone reconciles them. Designing loads that are safe to retry is one "
        "of the first things senior interviewers probe in data-platform rounds."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that a retry runs the job again, so if the first run failed, the second run does the work properly and the data ends "
        "up correct."
    ),
    "prerequisite_prose": (
        "All you need is to follow a script that inserts rows and then records that a file is done, and to know that a transaction makes several changes happen "
        "together or not at all."
    ),
    "scenario": """
A nightly job loads the day's executions from a vendor file of 8,000 rows:

<pre><code>for row in read_file(path):
    db.execute("INSERT INTO executions VALUES (...)", row)   # autocommit
db.execute("INSERT INTO loaded_files VALUES (?)", path)          # mark done</code></pre>

At 01:42 the job inserts all 8,000 rows and then loses its database connection before it marks the file as loaded. The scheduler sees a failure and retries at
01:47. The retry finds the file not marked, loads all 8,000 rows again, and marks it. The morning positions report shows every execution twice.
""",
    "prediction": {
        "prompt": "Before reading on, describe in two or three sentences what the retry did wrong, and name one change that would make the retry harmless.",
        "feedback": """
The retry could not tell which rows were already in the table. The first run had committed all 8,000 rows, row by row, and the only record of progress, the
"file loaded" row, was written last, so the crash between them left loaded rows with no marker. The retry treated the file as new.

Two changes each help: make the database refuse a second copy of the same execution, and put the inserts and the "loaded" marker in one transaction so they
succeed or fail together. If your answer mentioned either, you have the main idea.
""",
    },
    "worked_title": "Walk every place the job can die",
    "worked": """
List the durable steps in order: read the file, insert rows one by one, mark the file loaded. Now imagine the process dying between each pair and the scheduler
restarting it from the top.

Dying while reading leaves nothing written, so a retry is harmless. Dying after some inserts leaves part of the file loaded, and the retry inserts those rows
again. Dying after all inserts and before marking leaves the whole file loaded and unmarked, which is what happened, and the retry doubles all 8,000. Dying after
marking is harmless: the retry sees the marker and skips the file.

Fix both bad gaps. First, give each execution its real identity, the venue plus the execution id the venue assigned, and make the database reject a second row
with the same pair. Second, do all inserts and the marker in one transaction, so a crash anywhere before commit leaves nothing. Replay the night: the first run
dies before commit, the database rolls everything back, and the retry loads 8,000 rows and the marker once. A third, accidental load of the same file would hit
the identity rule on every row and add nothing.
""",
    "expert_name": """
An operation that has the same effect whether it runs once or many times has the property called idempotency. A load becomes idempotent when repeating it cannot
add a second copy of anything, and that is what lets a scheduler retry it freely. Retries without idempotency are the most common cause of doubled data.

The database rule that refuses a second row with the same key is a unique constraint, here <code>UNIQUE (venue, exec_id)</code>, used with
<code>INSERT ... ON CONFLICT DO NOTHING</code> so a repeat is skipped instead of failing. It belongs in the database rather than in the loader's code, because
every program that writes to the table, including next year's backfill script, then obeys it.
""",
    "teach_back": (
        "The load doubled because the first run committed all 8,000 rows and died before writing the marker showing the file was done, so the retry loaded "
        "them again. I walk each gap between durable steps and ask what a restart from the top leaves behind. The fixes are to give each execution its real "
        "identity, venue plus execution id, and make the database refuse duplicates, and to write the rows and the marker in one transaction. Then any number of "
        "retries leaves exactly 8,000 rows. The one case this does not handle is a resent row with the same identity but different content, which is a conflict "
        "to report, not a duplicate to skip."
    ),
    "diagram": {
        "alt": "A sequence: the loader inserts 8,000 rows, the connection drops before it marks the file loaded, and the retry inserts the same rows again.",
        "figcaption": "The gap between the last insert and the marker is where the night went wrong. A unique key and one transaction close it.",
        "spec": {
            "archetype": "sequence",
            "title": "How one retry doubled 8,000 executions",
            "actors": ["Scheduler", "Loader", "Executions", "loaded_files"],
            "messages": [
                {"from": 1, "to": 2, "label": "insert 8,000 (committed)"},
                {"from": 1, "to": 3, "label": "mark done: connection lost"},
                {"from": 0, "to": 1, "label": "retry at 01:47"},
                {"from": 1, "to": 2, "label": "insert 8,000 again"},
            ],
            "caption": "Nothing told the retry that the rows were already there.",
        },
    },
    "example": (
        "Suppose a fills service receives each fill from a message queue that delivers at least once, so about one fill in ten thousand arrives twice after a "
        "network blip. On a day with 3 million fills, about 300 arrive twice. Without a rule on venue plus execution id, those 300 become duplicate rows, and "
        "the positions of the accounts they belong to are off by those fills every time."
    ),
    "metaphor": (
        "A safe retry works like a lift call button. Pressing it once calls the lift, and pressing it five more times while you wait changes nothing, because the "
        "system already has your request. An unsafe load is like a vending machine that drops a can for every press, so an impatient retry costs you money."
    ),
    "test": (
        "Change one condition: the vendor resends one execution with the same execution id and a different price. Predict what the unique rule plus ON CONFLICT DO "
        "NOTHING does with it, and whether that is the behaviour you want."
    ),
    "campus": (
        "A portfolio manager calls because one account's morning position is exactly double. You compare the load log with the table and find the 01:42 failure and "
        "the 01:47 retry. You remove duplicates by venue and execution id, add the unique rule and the single transaction, write a test that kills the loader after "
        "each step, and put the timeline and the test in the incident review."
    ),
    "boundary": (
        "A unique rule and a transaction protect what lives in one database. When the same load also sends a message to another system or calls an API, the "
        "database transaction cannot cover that call, and the other system needs its own idempotency key."
    ),
    "moves": [
        ("decide-what-is-unique",
         "Decide what makes a record unique before you write the loader. An execution is one fill at one venue, so venue plus execution id is its identity; the "
         "auto-increment row id the table generated was no identity at all, which is why the duplicates looked like new rows."),
        ("walk-the-crash-windows",
         "Walk every crash window. Listing read, insert, and mark, and asking what a restart after each one leaves, found both bad gaps in a minute, including the "
         "partial-load gap that had not caused trouble yet."),
    ],
    "trap": """
The tempting fix is to delete the day's rows before every load, so a retry always starts clean. It seems to make the job safe to repeat, and it is quick to
write. It opens a new gap instead: between the delete and the reload, every reader of the table sees no executions for the day, and a crash in that window leaves
the day empty. Make the insert itself safe to repeat, with the unique rule and one transaction, and readers always see either the old state or the new one.
""",
    "discrimination": {
        "prompt": "Which of these keys can identify an execution so that a resend is recognised: an auto-increment id assigned by your database, the file's line number, the venue plus the venue's execution id, the symbol plus the timestamp?",
        "feedback": """
Only the venue plus the venue's execution id names the real fill. An auto-increment id is new for every insert, so a resend gets a new one. A line number changes
if the vendor reorders or adds rows. Symbol plus timestamp can collide for two genuine fills in the same microsecond. The key must come from the source of the
fact, not from your system or the file layout.
""",
    },
    "transfer": {
        "prompt": "A payments service charges a card when a user presses Pay, and timeouts make users press twice. Using this problem's ideas, design the request so the second press never charges again.",
        "feedback": """
Generate an idempotency key when the payment screen opens and send it with every press. The server stores the key with the payment result in the same transaction
as the charge record, and a second request with the same key returns the stored result. The key plays the role of venue plus execution id: one logical operation,
one identity.
""",
    },
    "practice": {
        "worked": """
A loader commits every 1,000 rows of a 5,000-row file and dies at row 3,400. With no unique rule, the retry inserts all 5,000, so rows 1 to 3,000 appear twice:
8,000 rows in total. With the unique rule and ON CONFLICT DO NOTHING, the retry skips the 3,000 already present and inserts the other 2,000: 5,000 in total.
With one transaction for the file, the first run's 3,000 committed rows would never have existed, because nothing commits until the end.
""",
        "faded": {
            "prompt": "A job loads a file, then sends a \"data ready\" message to researchers. It has the unique rule and one transaction for the load. It dies after the commit and before the message. Finish the crash-window analysis and propose a fix.",
            "solution": "The retry finds the file already loaded and skips it, so if it also skips the message, researchers are never told. Write the message into an outbox table in the same transaction as the load, and have a separate sender deliver outbox rows and mark them sent, so a crash before or after sending is recovered by the sender.",
        },
        "independent": {
            "prompt": "Write the SQL for the executions table and the insert statement that make the scenario's load safe to repeat, and say what happens on a third load of the same file.",
            "model": "<code>CREATE TABLE executions (venue TEXT, exec_id TEXT, ..., UNIQUE (venue, exec_id));</code> and <code>INSERT INTO executions (...) VALUES (...) ON CONFLICT (venue, exec_id) DO NOTHING;</code> inside one transaction with the loaded_files insert. A third load conflicts on every row and adds nothing. A good answer names the key and the transaction.",
        },
        "transfer": {
            "prompt": "An email service sends a daily report, and a crashed job sometimes sends it twice. Apply this problem's method to stop double emails.",
            "model": "Walk the steps: build the report, send it, record that it was sent. Give each send an identity, such as report name plus date, record it in a sent table before or with the send through an outbox, and have the sender skip identities already sent. The identity of the effect, not the job run, decides whether to act.",
        },
    },
    "quizzes": [
        {
            "q": "Why did the retry load all 8,000 executions a second time?",
            "options": [
                "The rows were committed, but the marker saying so was lost, so the file looked new.",
                "The database rolled back the first run, so the rows had to be inserted once again.",
                "The scheduler restarted two copies of the job, so each copy loaded the file once.",
            ],
            "correct": 0,
            "explain": "Each insert committed on its own, and the crash came before the marker, so the retry had no way to know the rows existed. Nothing was rolled back, which is the problem, and the log shows one retry, not two parallel runs.",
        },
        {
            "q": "Which key lets the database recognise a resent execution?",
            "options": [
                "The venue plus the venue's execution id.",
                "The auto-increment id your table assigns.",
                "The line number of the row in the file.",
            ],
            "correct": 0,
            "explain": "The key must name the real fill, and only the venue's own id does. Your table's id is new on every insert, and line numbers change when files are reordered or regenerated.",
        },
        {
            "q": "Why put the inserts and the 'file loaded' marker in one transaction?",
            "options": [
                "A crash before commit then leaves neither, so a retry starts from a clean state.",
                "A transaction makes the inserts faster, so the job finishes before it can crash.",
                "A transaction locks the file on disk, so no other job can read it during loading.",
            ],
            "correct": 0,
            "explain": "Atomicity removes the gap between the data and the marker. Batching in a transaction can be faster, but that is not why it fixes the bug, and a database transaction does not lock files on disk.",
        },
        {
            "q": "A teammate proposes deleting the day's rows before each load. What new problem does that create?",
            "options": [
                "Readers see no executions for the day between the delete and the reload.",
                "The table runs out of ids, because each reload uses new auto-increment ids.",
                "The delete is slow, because the database must scan every row in the table.",
            ],
            "correct": 0,
            "explain": "Delete-then-reload opens a window where the day is empty, and a crash there leaves it empty. Running out of 64-bit ids is not realistic, and deleting one day by an indexed date need not scan the whole table.",
        },
        {
            "q": "A resent execution has the same venue and execution id but a different price. What should the loader do?",
            "options": [
                "Report it as a conflict and keep both versions on record, instead of choosing one silently.",
                "Skip it with ON CONFLICT DO NOTHING, since the first version to arrive is always correct.",
                "Overwrite the stored row with the new price, since the latest version is always correct.",
            ],
            "correct": 0,
            "explain": "Same identity with different content is a correction or an error, and someone must decide which. Silently keeping either one hides the problem. If the vendor's contract says resends are corrections, encode that rule explicitly, with an audit trail.",
        },
    ],
    "build": {
        "goal": "A loader that survives a crash at any step, with a test that kills it at each step and checks the row count.",
        "steps": [
            "Create executions with UNIQUE (venue, exec_id) and a loaded_files table, in SQLite.",
            "Write load(path, crash_after=None) that inserts all rows and the marker in one transaction, and can raise after a chosen step.",
            "For each step, run load with a crash there, then run it again with no crash, and count the rows.",
            "Run load a third time on the same file and assert nothing changes.",
        ],
        "check": "after every crash point and retry the table holds exactly 8,000 rows and one marker, and the third load adds nothing.",
        "stretch": "add a resend with one changed price, and route that row to a conflicts table with both versions.",
        "mine": (
            "Pick one job in your own work that a scheduler retries. List its durable steps, say what a crash after each leaves, and write the identity key and "
            "transaction boundary that would make it safe to repeat."
        ),
        "rubric": [
            ("Identity is enforced in the database", "The unique rule on venue and execution id is in the schema."),
            ("Every crash point is tested", "The test crashes after each step and retries."),
            ("Counts are exact", "Each retry leaves 8,000 rows and one marker."),
            ("Your job analysis is concrete", "It names each gap and the key that closes it."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a loader that checks in Python whether each row exists before inserting, which races with a second loader and still doubles under concurrency.",
        "repair": "if a retry doubles rows, check that the unique rule exists on the table and that the inserts and marker share one transaction.",
    },
}

PROBLEM["deeper"] = [
    ("Cleaning up duplicates that already exist", r"""
You cannot add a unique constraint while the table holds duplicates, so clean first. Find them with a window function, keep one row per
key by a stated rule, such as the earliest <code>loaded_at</code>, and delete the rest inside a transaction after saving them to a side
table:

```sql
BEGIN;
CREATE TABLE fills_dupes_20240604 AS
SELECT * FROM (
    SELECT f.*, ROW_NUMBER() OVER (PARTITION BY venue, exec_id ORDER BY loaded_at) AS rn
      FROM fills f
) t WHERE rn > 1;

DELETE FROM fills f
 USING fills_dupes_20240604 d
 WHERE f.ctid = d.ctid;         -- ctid: PostgreSQL's physical row id, needed because the rows are otherwise identical
COMMIT;

CREATE UNIQUE INDEX CONCURRENTLY fills_venue_exec ON fills (venue, exec_id);
```

Check the saved count against your estimate before you commit, and recompute any positions or reports built from the doubled rows. The
side table is your undo if the rule was wrong.
"""),
    ("When the data has no natural key", r"""
Some sources do not give each record an id. Ask the source to add one first, since the producer is the only place that knows whether two
identical rows are a resend or two real events. Two trades of 100 shares at the same price in the same millisecond can both be real.

If that is not possible, build a key from the file and position: vendor, file name, and line number identify a row uniquely as long as
the vendor never rewrites a file under the same name. A hash of the row's content only works when identical content truly means
the same event, and for trades it often does not. Whatever you choose, write the rule down next to the constraint.
"""),
]

PROBLEM["interview"] = [
    ("How do you make an order submission API safe to retry?", r"""
The client generates an idempotency key, such as a client order id, and sends it with each attempt. The server stores the key with the
result in the same transaction that creates the order, under a unique constraint. A retry with the same key returns the stored result.
A retry with the same key and a different payload is rejected, because it means the client is confused.
"""),
    ("You find 6,000 duplicated fills in production. What are your steps?", r"""
Stop the source of new duplicates, for example by pausing the retrying job. Measure which reports and positions used the doubled rows.
Save the duplicates to a side table, delete them by a stated rule in a transaction, then add the unique index concurrently. Recompute
affected positions and reports, tell their users what changed, and add the retry test that would have caught it.
"""),
    ("Why put the uniqueness rule in the database instead of in the loader code?", r"""
Every writer obeys a database constraint, including scripts written next year and manual fixes. A check in one loader protects only that
loader and races with concurrent writers that check at the same moment. The database also enforces it atomically with the insert.
"""),
]

PROBLEM["interview"].append(('Two loaders insert the same fill at the same moment. Does a unique constraint still stop the duplicate?', r"""
Yes. The unique index is checked at insert time inside the database, so when two transactions insert the same key, the second waits for
the first to commit and then fails with a unique violation, or does nothing if you wrote INSERT ... ON CONFLICT DO NOTHING. A check in the
loader such as "select, and insert if missing" does not give this guarantee, because both loaders can run the select before either inserts.
Handle the conflict as a normal outcome and count it, so retries stay quiet but a surge of duplicates is visible.
"""))

PROBLEM["recall"] = [
    'List the durable steps of the original loader and say what a crash after each one leaves behind.',
    'Which key identifies an execution, and why do an auto-increment id and a line number both fail?',
    "Why is deleting the day's rows before each load a worse fix than a unique key plus one transaction?",
]
