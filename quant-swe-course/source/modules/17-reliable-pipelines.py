MODULE = {
    "id": "17-reliable-pipelines",
    "lede": "Build loads that you can rerun at any moment without losing or duplicating data, by naming what makes each record unique and walking every crash window.",
    "diagram": {
        "alt": "A sequence: the loader reads a vendor file, inserts rows into the database, commits, records the file as done in a ledger, and notifies consumers.",
        "figcaption": "Each arrow is a place the process can die. The design is right only if restarting from the top after any arrow leaves one copy of every row.",
        "spec": {
            "archetype": "sequence",
            "title": "A nightly load and its crash windows",
            "actors": ["Vendor bucket", "Loader", "Database", "Consumers"],
            "messages": [
                {"from": 1, "to": 0, "label": "read fills_0506.csv"},
                {"from": 1, "to": 2, "label": "insert 10,000 rows"},
                {"from": 1, "to": 2, "label": "commit + mark file done"},
                {"from": 1, "to": 3, "label": "publish release 0506"},
            ],
            "caption": "A crash after commit and before publish must not lose the release or load the rows twice.",
        },
    },
    "example": (
        "Suppose a nightly job loads 10,000 fills from a vendor file into Postgres and commits after every 1,000 rows. At row 6,500 the network blips and "
        "the job fails. The scheduler retries it from the start, so rows 1 to 6,000 load a second time. The positions report the next morning shows "
        "6,000 fills twice, and nobody can tell from the table which copies are the duplicates."
    ),
    "metaphor": (
        "An idempotent load works like a lift button. Pressing it once calls the lift, and pressing it five more times while you wait changes nothing, "
        "because the system knows the request is already registered. A load that is not idempotent is like a vending machine that drops a can for every "
        "press, so an impatient retry costs you money."
    ),
    "test": (
        "Change one condition: the job loads the whole file in one transaction and the table has a unique key on (venue, exec_id). Predict what a crash at "
        "row 6,500 and a full retry leave in the table now."
    ),
    "grid": [
        ("Why does a retry after a failure leave duplicate rows?",
         ["The first attempt committed part of its work before it died.",
          "The retry cannot tell which rows already made it in."]),
        ("Make every step safe to repeat, then retry freely.",
         ["A unique key turns a repeated insert into a no-op.",
          "One transaction makes a batch land completely or not at all."]),
        ("Idempotency keys, transactions, retries with backoff, and a ledger of done work.",
         ["An idempotency key names one logical operation.",
          "A ledger records which inputs were fully processed."]),
        ("At-least-once delivery plus an idempotent write gives each effect once.",
         ["Deliver with retries, and dedupe on <code>(venue, exec_id)</code>.",
          "Either half alone loses data or duplicates it."]),
        ("A 10,000-row load fails at row 6,500 and is retried.",
         ["Commits every 1,000 rows leave 6,000 rows doubled.",
          "One transaction plus a unique key leaves exactly 10,000."]),
        ("Idempotency breaks when the same key carries different content.",
         ["A resend with a changed price is a conflict, not a duplicate.",
          "Silently keeping either version hides a data problem."]),
    ],
    "teach_back": (
        "Every pipeline fails sometimes, so what matters is what a retry does. If the first attempt committed some rows, a naive retry adds them "
        "again. The fix is to make each step safe to repeat: give every record its real identity, such as venue plus execution id, enforce it with a "
        "unique key, and write each batch in one transaction. Then I walk the steps and imagine the process dying between each pair: after reading, "
        "after inserting, after committing, after notifying. A 10,000-row load that dies at row 6,500 then reruns cleanly. The approach needs care when "
        "a resent record has the same key but different content, because that is a conflict to report, not a duplicate to drop."
    ),
    "core": [
        ("Idempotency: same request, same result", """
An operation is idempotent if doing it twice has the same effect as doing it once. Setting a value is idempotent; adding to a value is not. Most
inserts are not, unless the database refuses the second copy. So give every record its real-world identity and enforce it: a unique constraint on
<code>(venue, exec_id)</code> plus <code>INSERT ... ON CONFLICT DO NOTHING</code> makes reloading a fill harmless.

For operations that are not rows, such as "publish release 0506" or "submit this order", use an idempotency key: a client-chosen id stored with the
result. A second request with the same key returns the stored result instead of acting again. If the second request carries the same key but a
different payload, reject it with an error, because the client is confused and a silent choice would hide that.
"""),
        ("Walking the crash windows", """
List every durable step in order, then imagine the process dying between each pair and restarting from the top. For the nightly load, the steps are:
read the file, insert rows, commit, record the file as done, publish the release.

Dying after the read and before the insert is harmless: the retry reads again. Dying after a partial commit doubles rows unless the key stops it.
Dying after the commit and before recording "done" makes the retry load the same file again, which the key makes harmless. Dying after "done" and
before publishing leaves loaded data that nobody announces, so the retry must check the ledger and publish if needed. Put the insert and the ledger
entry in the same transaction and that window closes too.
"""),
        ("Retries that help instead of hurt", """
Retry only failures that can succeed next time, such as timeouts and connection resets, and never a permanent error such as invalid input. Wait
longer after each attempt, and add randomness: with full jitter, the wait before attempt k is a random time between zero and
<code>min(cap, base × 2^k)</code>. Without the randomness, a thousand clients that failed together retry together, every second, and keep a
recovering service down.

Put a total deadline on the retries, and make the last failure loud. A job that retries forever looks healthy on a dashboard while producing nothing.
Keep the original error in the final exception, so whoever reads it at 7 a.m. sees the reason the vendor call failed as well as the fact that it did.
"""),
    ],
    "small_case": """
Compare two designs for the 10,000-row load that dies at row 6,500 and is retried from the start.

Design A: commit every 1,000 rows, no unique key. The first attempt commits 6 batches, 6,000 rows, before dying. The retry inserts all 10,000.
The table holds 16,000 rows, of which 6,000 are duplicates.

Design B: one transaction for the whole file, a unique key on (venue, exec_id), and the ledger entry for the file inside the same transaction. The first
attempt dies before commit, so the database rolls back and nothing is visible. The retry inserts 10,000 rows and the ledger entry together.
The table holds 10,000 rows.

Design B also survives a different failure: the vendor sends the same file twice. The second load hits the unique key on every row and adds nothing,
and the ledger shows the file was already done.
""",
    "campus": (
        "The morning positions for a desk are exactly double for one account, and the desk head is on the phone. You check the load history and find the "
        "fills job failed at 01:40 on a timeout and was retried at 01:45. The table has no unique key, and the job committed every batch. You remove the "
        "duplicates by execution id, add the key and a single transaction, and write the timeline for the postmortem."
    ),
    "boundary": (
        "Unique keys and transactions protect what lives in one database. Once an operation also sends an email, calls an exchange, or writes to another "
        "system, the database transaction cannot cover it, and you need an idempotency key at the other system or an outbox table."
    ),
    "trap": """
The tempting belief is that a retry is a safe default for any failure. It is tempting because most failures are brief, and retrying fixes them, so
"add a retry" becomes the reflex.

Design A in the small case shows the cost. The retry fixed the timeout and doubled 6,000 fills, which is worse than the original failure: a failed
load is visible, while doubled positions look like real trading until someone checks.

The repair is to make the operation idempotent before adding a retry. Write down the key that identifies each record, enforce it in the database,
put each batch in one transaction, and only then let the scheduler retry.
""",
    "moves": [
        ("decide-what-is-unique",
         "Decide what makes a record unique first. A fill is one execution at one venue, so <code>(venue, exec_id)</code> is the key, and every retry and every "
         "resent file becomes safe once the database enforces it."),
        ("walk-the-crash-windows",
         "Walk every crash window. Listing read, insert, commit, mark done, and publish, then asking what a death between each pair leaves behind, found the "
         "loaded-but-unpublished gap that a single transaction for the insert and the ledger closes."),
    ],
    "recall": [
        "What makes an operation idempotent? Give one example that is and one that is not.",
        "Why does a retry need jitter when many clients fail at once?",
        "Why reject a resent record that has the same key but different content?",
    ],
    "show": (
        "Draw the steps of a pipeline you know, such as a nightly export or a report email. Mark each gap where the process could die, write what a full "
        "restart would leave behind, and give one fix for each bad gap."
    ),
    "practice": {
        "worked": """
A service sends a confirmation email after inserting an order. If it dies after the insert and before the email, the retry finds the order exists and,
with a naive check, skips the email, so the customer never hears. If it sends the email first, a retry sends a second email. The outbox pattern fixes both:
the insert writes the order and an outbox row in one transaction, and a separate sender emails each outbox row and marks it sent, keyed by order id, so a
resend is detected.
""",
        "faded": {
            "prompt": """
A client retries a failed call 5 times with a base delay of 100 ms and a cap of 2 seconds, using full jitter. Attempt 1 waits up to min(2, 0.1 × 2^1) = 0.2 s.
Work out the maximum wait before attempts 2 to 5, and the worst-case total.
""",
            "solution": """
Attempt 2: min(2, 0.4) = 0.4 s. Attempt 3: min(2, 0.8) = 0.8 s. Attempt 4: min(2, 1.6) = 1.6 s. Attempt 5: min(2, 3.2) = 2 s. Worst-case total waiting is
0.2 + 0.4 + 0.8 + 1.6 + 2 = 5.0 seconds; the average is about half that, because each wait is random between zero and the maximum.
""",
        },
        "independent": {
            "prompt": """
A vendor resends a fills file in which one fill has the same execution id as yesterday's but a price of 101.50 instead of 101.25. Your load uses ON CONFLICT DO
NOTHING. What happens, what should happen, and how do you change the load?
""",
            "model": """
ON CONFLICT DO NOTHING keeps the old price silently, so the conflict is lost. The load should compare the new row with the stored one and, when they differ,
send the row to a quarantine table and alert, because the vendor has either corrected a fill or sent bad data. Use ON CONFLICT ... DO UPDATE only if the
contract says resends are corrections, and keep the old version in an audit table.
""",
        },
        "transfer": {
            "prompt": """
A payments app has a "Pay" button that sometimes times out, and users press it again. Design the request so a second press never charges twice.
""",
            "model": """
The app generates an idempotency key when the payment screen opens and sends it with every press. The server stores the key with the result in the same
transaction as the charge, so a second request with the key returns the first result. Different amount with the same key is rejected. It is the same
design as the fills load: a stable identity for one logical operation, enforced where the effect happens.
""",
        },
    },
    "quizzes": [
        {
            "q": "A load commits every 1,000 rows and fails at row 6,500. A full retry runs. With no unique key, what does the table hold?",
            "options": [
                "16,000 rows, since the 6,000 committed rows load a second time.",
                "10,000 rows, since the failed transaction rolls back all its work.",
                "6,500 rows, since the retry skips rows the first attempt touched.",
            ],
            "correct": 0,
            "explain": "Six batches of 1,000 were committed before the failure, and only the seventh rolled back, so the retry adds all 10,000 again. A retry has no memory of the first attempt unless you build one, with a key or a ledger.",
        },
        {
            "q": "Why add random jitter to retry delays?",
            "options": [
                "Clients that failed together would otherwise retry in sync and overload the service again.",
                "Random delays make each retry more likely to succeed than a fixed delay would on its own.",
                "Services reject retries that arrive at fixed intervals, treating them as an attack pattern.",
            ],
            "correct": 0,
            "explain": "Jitter spreads retries out in time, so a recovering service sees a trickle instead of synchronized waves. The randomness does not improve any one request's chances, and services do not inspect the regularity of retries.",
        },
        {
            "q": "A resent fill has the same execution id as a stored one but a different price. What is the right behaviour?",
            "options": [
                "Treat it as a conflict: keep both versions on record and alert instead of picking one silently.",
                "Keep the stored version and drop the new one, since the first copy to arrive is always correct.",
                "Replace the stored version with the new one, since a vendor's latest copy is always correct.",
            ],
            "correct": 0,
            "explain": "Same identity with different content means a correction or an error, and someone must decide which. Either silent choice hides the problem from the people who rely on the price. If the contract says resends are corrections, that rule belongs in code, with an audit trail.",
        },
        {
            "q": "A service inserts an order and then sends a confirmation email. Which design never loses the email and never sends it twice?",
            "options": [
                "Write the order and an outbox row in one transaction, then send from the outbox keyed by order id.",
                "Send the email first, then insert the order, so a retry can see the email has already gone out.",
                "Insert the order, send the email, and wrap both steps in a database transaction to make them atomic.",
            ],
            "correct": 0,
            "explain": "The outbox makes the intent to email durable together with the order, and the sender's key detects a resend. Sending first can email about an order that never committed. A database transaction cannot roll back an email that already left.",
        },
        {
            "q": "Which failure should a retry loop not retry?",
            "options": [
                "A 400 Bad Request from a malformed input, which will fail the same way every time.",
                "A connection reset from the server, which often succeeds on the very next attempt.",
                "A timeout from a busy service, which may succeed once the load drops in a moment.",
            ],
            "correct": 0,
            "explain": "Permanent errors fail identically on every attempt, so retrying wastes time and hides the cause. Resets and timeouts are transient and worth a bounded number of retries with backoff.",
        },
    ],
    "build": {
        "goal": "An idempotent file loader in Python and SQLite, plus a test that kills it at every step and checks the result.",
        "steps": [
            "Create a fills table with a unique key on (venue, exec_id) and a ledger table with the file name as its key.",
            "Write load(path) that inserts all rows and the ledger entry in one transaction, and skips files already in the ledger.",
            "Add a crash_at parameter that raises an exception after a chosen step, and call it with each step in turn followed by a clean retry.",
            "Assert after every crash-and-retry that the table holds exactly one copy of each fill and the ledger lists the file once.",
        ],
        "check": "every crash point followed by a retry leaves exactly 10,000 rows and one ledger entry, and loading the file a third time changes nothing.",
        "stretch": "add a resend of the file with one changed price and route that row to a quarantine table with an alert message.",
        "mine": (
            "Choose one job in your own work that a scheduler retries. Write its steps, the crash windows, what a retry leaves behind in each, and the "
            "smallest change that would make it idempotent."
        ),
        "rubric": [
            ("Identity is enforced", "The database, not the code, rejects a second copy of a fill."),
            ("Every crash point is tested", "The test kills the loader after each step and retries."),
            ("Results are exact", "Every retry leaves exactly 10,000 rows and one ledger entry."),
            ("Your job analysis is concrete", "It names each crash window and what a retry leaves there."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a loader that deletes the day's rows before each load, which looks idempotent but leaves readers with an empty table during every reload.",
        "repair": "if a retry doubles rows, check that the insert and the ledger entry share one transaction and that the unique key exists on the table.",
    },
    "glossary": [
        ("Idempotent", "An operation that has the same effect whether it runs once or many times."),
        ("Idempotency key", "A client-chosen id for one logical operation, stored with its result so a repeat returns the same result."),
        ("Crash window", "A gap between two durable steps where a process can die and leave partial work behind."),
        ("Exponential backoff", "Waiting longer after each failed attempt, usually doubling the wait."),
        ("Jitter", "Random variation added to retry delays so many clients do not retry at the same moment."),
        ("Outbox pattern", "Writing an intended message to a table in the same transaction as the change it describes, then sending it separately."),
    ],
}
