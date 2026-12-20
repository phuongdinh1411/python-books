PROBLEM = {
    "id": "p20-stale-prices-shipped",
    "learner_need": "Lead the first hour of a data incident calmly, then make sure the same failure cannot ship silently again.",
    "starting_intuition": "The first job in an incident is to find the bug in the code and fix it.",
    "prerequisite": "You have followed the modules on reliable pipelines and leadership, or know how a nightly load and a release work.",
    "hidden_concepts": ["stopping the damage before diagnosing", "telling people what is known", "checks on content instead of task status"],
    "expert_terms": ["incident commander", "publication gate"],
    "artifact": "An incident timeline for the first hour, a status message, and a blameless review with three actions, each with an owner and a check that proves it works.",
    "extends_from": "p19-simulation-platform",
    "changed_assumption": "The platform exists and something has gone wrong in production; the task now is to lead the response and prevent a repeat.",
    "modules": ["27-leading-as-senior", "17-reliable-pipelines"],
    "lede": "At 08:12 a researcher notices that today's European prices are identical to yesterday's. Simulations and a morning report have already used them. Run the first hour, then make sure it cannot happen again.",
    "learner_need_prose": (
        "As a senior or lead engineer you will be the person people look to when data is wrong and the trading day has started. What you do in the first hour "
        "decides how far the damage spreads and how much trust the platform keeps. Interviewers at quant firms ask for exactly this story, and they listen for "
        "whether you stop the damage before hunting for the cause, and whether your fixes change the system rather than blame a person."
    ),
    "starting_intuition_prose": (
        "The natural first instinct, especially for a strong engineer, is to open the loader's code and logs at once, find the bug, and fix it, because fixing the "
        "cause feels like the fastest way to make the problem go away."
    ),
    "prerequisite_prose": (
        "You need to know that a nightly job loads a vendor file and publishes a data release that simulations and reports read. The rest of the lesson builds from there."
    ),
    "scenario": """
At 08:12 a researcher messages the platform channel: every European stock's close for today is identical to yesterday's. You check one stock and confirm it.

What you know so far: the nightly load ran at 02:00 and was marked successful. Its release, <code>eu_prices/2026-11-04.1</code>, was published at 02:20. Since then,
40 research simulations have read it, the 07:00 risk report used it, and a strategy's morning signal job ran at 07:30. Trading in Europe opened at 08:00.
""",
    "prediction": {
        "prompt": "Before reading on, write the first three things you would do, in order, and say what you would not do yet.",
        "feedback": """
First stop the damage: pause publication of anything built on the bad release and tell the strategy owner to stop trading on this morning's signal. Second, make
sure people know: post a short message with what is known, what is paused, and when the next update comes. Third, assess who is affected: the 40 simulations, the
risk report, the signal, and anything else that read the release.

What not to do yet is dive into the loader's code. Diagnosis comes after the bleeding stops. If your list started with stopping and telling before fixing, you
have the main idea.
""",
    },
    "worked_title": "Run the first hour minute by minute",
    "worked": """
08:12 to 08:15: acknowledge in the channel, declare an incident, and name roles, even if it is only you and one colleague: one person coordinates and talks, one
investigates. Mark the release as suspect in the catalog so new reads warn or fail. Ask the strategy owner to pause the strategy that uses the 07:30 signal.

08:15 to 08:25: post a status: "EU prices in release 2026-11-04.1 are a copy of yesterday's. Downstream publication is paused and strategy S paused. 40 simulations
and the 07:00 risk report are affected. Next update at 08:45." Then assess: compare checksums of today's and yesterday's input files, which are identical, and list
every consumer of the release from the access log.

08:25 to 09:10: investigate and repair. The vendor's bucket shows today's file under a new name, and a fallback added last month to reduce paging loads the most
recent known file when the expected name is missing, so it loaded yesterday's. Load today's real file into a new release, 2026-11-04.2, check its dates, row count,
and checksum against yesterday's, publish it, rerun the risk report and the 40 simulations, and tell the strategy owner the signal can be regenerated. Post the
next update with the new release id and the list of rerun results.

Afterwards, write the review. The trigger was the vendor's rename. The cause was a fallback that turned a loud failure into silent wrong data, and a "success"
status that measured whether the job ran, not whether the data was today's.
""",
    "expert_name": """
The person who coordinates an incident, decides priorities, and keeps people informed while others investigate is the incident commander. Separating that role
from the hands-on fixing keeps someone looking at the whole picture: who is affected, what is paused, and when the next update is due. In a small team one person
may hold both roles at first; naming the role is what matters.

The fix that stops a repeat is a publication gate: a check on the data itself that must pass before a release is published. For this feed it checks that the dates
inside the file equal the run's date, that the file's checksum differs from the previous day's, and that the row count sits in an expected range, and it fails
loudly when any of them breaks. The blameless review also removes the silent fallback and changes the freshness alert to watch the newest date in the published
data instead of the job's exit status.
""",
    "teach_back": (
        "When the stale prices came to light, I stopped the damage first: marked the release suspect, paused downstream publication, and asked the strategy owner to "
        "pause. Then I told people what we knew and when the next update would come, and only then investigated. A vendor rename plus a fallback that loaded the "
        "previous file had shipped yesterday's prices under today's date. I reloaded the right file into a new release, reran what was affected, and wrote a blameless "
        "review: remove the fallback, add a gate that checks the dates and checksum inside the file, and alert on the newest published date. The gate only helps if "
        "it blocks publication when it fails; a warning nobody reads at 02:00 would have changed nothing."
    ),
    "diagram": {
        "alt": "A timeline of the first hour: 08:12 notice and declare, 08:15 pause and mark suspect, 08:25 status and assess, 09:10 reload, republish, and rerun.",
        "figcaption": "Contain, communicate, assess, then repair. The cause was found in the third step and fixed in the fourth, after the damage had stopped spreading.",
        "spec": {
            "archetype": "pipeline",
            "title": "The first hour of the stale-price incident",
            "boxes": [
                {"label": "08:12", "sub": "declare, name roles"},
                {"label": "08:15", "sub": "pause, mark suspect"},
                {"label": "08:25", "sub": "status, list consumers"},
                {"label": "09:10", "sub": "reload, rerun, update"},
            ],
            "caption": "The loader's code was read only after downstream use had been paused.",
        },
    },
    "example": (
        "Suppose a corporate-actions feed ships a split factor of 10 for a stock that split 2-for-1, so adjusted prices for that stock fall by 90% in every research "
        "dataset. The engineer who notices first pauses publication of adjusted-price releases, posts what is affected, and then traces the wrong factor to a parsing "
        "change; the review adds a gate that flags any split factor not seen in the exchange's own announcement feed."
    ),
    "metaphor": (
        "Leading a data incident is like handling a contaminated batch in a food factory. You stop the line and recall what has shipped before anyone studies the "
        "contamination, you tell stores what to pull and when you will update them, and only then do you find the faulty valve. The review asks why the line had no "
        "test that would have caught a bad batch, not who opened the valve."
    ),
    "test": (
        "Change one condition: instead of identical prices, the file is complete but 3% of its rows are missing, scattered across stocks. Predict which of the gate's "
        "checks would catch it, and which checks you would add."
    ),
    "campus": (
        "In a lead interview, the panel asks for an incident you handled. You tell this story in the order you acted: what you paused at 08:15, the message you posted, "
        "how you found every consumer, the repair, and the three actions from the review with their owners. When a panel member asks who added the fallback, you say the "
        "fallback was a reasonable answer to noisy paging, and that the action items fixed the paging noise as well as the silent failure."
    ),
    "boundary": (
        "This sequence fits incidents where wrong data or wrong orders are spreading. For an outage where nothing is wrong but something is unavailable, containment matters "
        "less and restoring service fast matters more, so the order of the first steps shifts."
    ),
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window in the failed path, in the review. Listing the loader's steps showed that each one trusted the step before: the fallback trusted the "
         "file name, the release trusted the job's status, and the consumers trusted the release, so the gate belongs at the point of publication."),
    ],
    "move_choice": (
        "<strong>Moves I chose and why:</strong> I walked the crash windows to find where a check would have stopped the bad release, and I asked what was knowable to "
        "decide which consumers had used the stale prices and when. I did not start by measuring performance, because nothing here was slow; it was wrong."
    ),
    "trap": """
The tempting first move is to fix the loader, because a strong engineer can find the bug in twenty minutes. In those twenty minutes, more simulations read the bad
release, the strategy keeps trading on a signal built from yesterday's prices, and nobody outside the platform team knows anything is wrong. Pausing and telling
people takes three minutes and stops all of that, and the bug is just as easy to find afterwards.
""",
    "discrimination": {
        "prompt": "Rank these review actions from most to least useful, and say why the last one is weak: (a) a gate that checks the dates inside each file against the run date, (b) a freshness alert on the newest published date, (c) a reminder to engineers to be more careful with fallbacks, (d) removing the silent fallback.",
        "feedback": """
(a) and (d) prevent the failure directly: the gate blocks the bad release, and without the fallback the job fails loudly. (b) detects anything the gate misses by
watching the data's own date. (c) is weak because it depends on people remembering under pressure, changes no system, and leaves the same gap for the next fallback
someone adds. Good actions change the system and can be tested.
""",
    },
    "transfer": {
        "prompt": "An online shop's nightly job publishes prices for the next day, and one morning every price is zero for a whole category. Apply this problem's first-hour sequence and the gate idea.",
        "feedback": """
Contain first: take the category's prices offline or revert to yesterday's, so customers cannot buy at zero. Communicate to support and sales what is affected and
when the next update comes. Assess which orders were placed at zero. Then find the cause, and add a gate that blocks publishing any price list where a whole
category is zero or changes by more than a set share overnight.
""",
    },
    "practice": {
        "worked": """
A status message that works: "Impact: EU prices in release 2026-11-04.1 are yesterday's values; 40 simulations, the 07:00 risk report, and strategy S's signal used
them. State: downstream publication paused, strategy S paused. Next: loading the correct file into release .2. Next update: 08:45." It says what is affected, what has
been done, what happens next, and when people will hear more, with no guessing about the cause.
""",
        "faded": {
            "prompt": "Write the publication gate's three checks for the EU prices feed. The first is done: the dates inside the file must all equal the run's date. Write the other two with a threshold each.",
            "solution": "The file's checksum must differ from the previous trading day's file, which catches a copy. The row count must sit within a band, for example 95% to 105% of the trailing 20-day median, which catches a truncated or bloated file. Each failure blocks publication and pages the owner with the check's result.",
        },
        "independent": {
            "prompt": "Write the three action items for the blameless review, each with an owner role, a due date, and the test that will prove it works.",
            "model": "Remove the fallback; owner ingestion engineer; this week; test: a renamed file makes the job fail and page. Add the publication gate; owner platform engineer; two weeks; test: a copied file and a truncated file are both blocked in staging. Alert on newest published date; owner on-call lead; two weeks; test: a release dated yesterday triggers the alert. A good answer makes every action testable.",
        },
        "transfer": {
            "prompt": "A colleague tells an incident story in an interview that starts with \"I spent an hour debugging the parser\". What would you suggest they change, using this problem's sequence?",
            "model": "Start with what they did to stop the damage and who they told, even if it was brief, and then the diagnosis. Interviewers for senior roles listen for containment and communication first; an hour of debugging while bad data spread sounds like a missed step, even if the fix was clever.",
        },
    },
    "quizzes": [
        {
            "q": "What should happen first when you confirm the prices are stale?",
            "options": [
                "Pause downstream publication and the affected strategy, so the damage stops spreading.",
                "Open the loader's code and logs, so the bug is found before anything else changes.",
                "Write the review document, so the timeline is captured while it is still fresh.",
            ],
            "correct": 0,
            "explain": "Containment comes first because every minute more consumers use bad data. Diagnosis can wait until the spread has stopped, and the review comes after recovery.",
        },
        {
            "q": "Which status message is most useful at 08:20?",
            "options": [
                "Affected: release .1 and its 40 consumers. Paused: publication and S. Next update 08:45.",
                "We think the vendor broke something overnight; we will look into it and get back to you.",
                "Prices are wrong because of a fallback bug that Sam added last month to the nightly loader.",
            ],
            "correct": 0,
            "explain": "A useful update says what is affected, what has been done, and when people will hear more. The second gives no facts or time, and the third guesses at a cause early and blames a person, which a blameless process avoids.",
        },
        {
            "q": "Why did the nightly job report success while shipping yesterday's prices?",
            "options": [
                "Its status said whether the job ran, and nothing checked whether the data was today's.",
                "Its status was cached from yesterday, so the dashboard showed the previous day's run.",
                "Its status was set by the vendor, so it reflected the vendor's view of the delivery.",
            ],
            "correct": 0,
            "explain": "The fallback loaded a file and the job finished without error, so a process-level status was green while the content was wrong. The status was current and came from your own job, not the vendor.",
        },
        {
            "q": "Which review action is weakest?",
            "options": [
                "A reminder to engineers to be more careful when adding fallbacks to loaders.",
                "A gate that blocks any release whose file dates differ from the run date.",
                "An alert when the newest date in the published data falls behind the calendar.",
            ],
            "correct": 0,
            "explain": "A reminder changes no system and cannot be tested, so the same gap stays open. The gate and the alert each catch this failure automatically and can be proven in staging.",
        },
        {
            "q": "In the review, a manager asks who added the fallback. What is the best response?",
            "options": [
                "Explain it was a reasonable fix for noisy paging, and that the actions fix both problems.",
                "Name the engineer, since knowing who did it helps prevent the same mistake again.",
                "Say it is unknown, since reviews should never discuss how a change came to exist.",
            ],
            "correct": 0,
            "explain": "A blameless review explains why the system allowed the failure, including the pressure that led to the fallback, and fixes that pressure too. Naming a person teaches people to hide mistakes, and refusing to discuss the change hides a real cause.",
        },
    ],
    "build": {
        "goal": "An incident timeline for the first hour, a status message, and a blameless review with three tested actions.",
        "steps": [
            "Write the first-hour timeline in four time blocks, each with what you did, who did it, and why it came in that order.",
            "Write the first status message and the second one, an hour later, with the new release id and the list of reruns.",
            "Write the review: trigger, causes, what detected it, what would have detected it sooner, and three actions with owners and dates.",
            "Implement the publication gate's three checks as a small Python function and test it on a copied file, a truncated file, and a good file.",
        ],
        "check": "the gate blocks the copied and truncated files and passes the good one, and a reader of your timeline can tell what was paused before anyone read the loader's code.",
        "stretch": "add a fourth check that compares the file's median price change with the market's index move that day and flags files that look frozen.",
        "mine": (
            "Write an incident from your own work in the same shape: containment, communication, assessment, repair, and a blameless review with testable actions. Tell it "
            "aloud in five minutes, and ask a colleague which step they would have wanted earlier."
        ),
        "rubric": [
            ("Containment comes first", "The timeline pauses consumers before any diagnosis."),
            ("Communication is concrete", "Each status gives impact, state, next step, and next update time."),
            ("Actions change the system", "All three actions are system changes with tests, not reminders."),
            ("The gate works", "It blocks the copied and truncated files in your tests."),
        ],
        "threshold": "all four rows pass, and your own incident story follows the same order.",
        "weak": "a timeline that starts with debugging and ends with \"fixed the bug\", with no pause, no status message, and no action that would catch the next one.",
        "repair": "if your timeline starts with diagnosis, rewrite the first fifteen minutes as containment and communication, and move the code reading after them.",
    },
}

PROBLEM["deeper"] = [
    ("Finding everything the bad data touched", r"""
The first hour needs a list of what is affected, and lineage gives it. If every job records which dataset versions it read, one query
lists every feature build, simulation, report, and model that used the bad release. Without lineage, you search logs by time window and
guess, and you will miss something.

Sort the list by harm. Live trading inputs come first, since they can lose money today. Reports sent outside the team come next. Research
results come after that, because they can be rerun. Mark the bad dataset version as unsafe in the catalog, so new jobs refuse it, and
tell owners of affected results by name rather than with a general notice.
"""),
    ("Roll back or fix forward", r"""
Rolling back means publishing yesterday's good version again as current. It is fast and safe when consumers can tolerate one day of
staleness. Fixing forward means loading the corrected file and publishing a new version. It is right when stale data is itself harmful,
for example for a risk system that must see today's prices.

Often you do both: roll back at once to stop the damage, then fix forward once the correct file arrives and passes every check. Write
down which one you chose and why in the incident channel. The review will ask, and so will the next person who faces the same choice.
"""),
]

PROBLEM["interview"] = [
    ("A bad dataset was published six hours ago. How do you find what used it?", r"""
Query lineage for every job that read that dataset version since publication: features, simulations, reports, and trading inputs. Rank
them by harm, starting with anything that feeds live trading. Mark the version unsafe so new jobs refuse it. Notify owners directly with
the list of their affected results and a rerun plan. If lineage does not exist, search logs by time window, and add lineage as a
follow-up action.
"""),
    ("When would you fix forward instead of rolling back?", r"""
When stale data does more harm than waiting, such as for risk or margin systems that must see today's prices, and when the corrected
data is available and passes checks quickly. Otherwise roll back first to stop the damage, then fix forward. State the choice and the
reason in the incident record.
"""),
    ("What checks would have stopped yesterday's prices shipping as today's?", r"""
A publication gate on the data itself. It checks that dates inside the file match the run date. It checks that the file's checksum
differs from the previous day's. It checks that row counts and price changes fall in expected ranges. It blocks the release and alerts
when any check fails. Add freshness monitoring on the published dataset, and a regression test using the bad file.
"""),
]

PROBLEM["interview"].append(('How do you tell consumers that a dataset they already used was bad?', r"""
Mark the version as bad in the catalog, so new reads fail or warn, and publish a corrected version with a new version id. Use lineage to
find every job and person that read the bad version, notify them directly with the time range, the fields affected, and the fixed
version, and rerun or flag the derived outputs. Say plainly what is known and what is still being checked. Afterwards, add the missing
check to the pipeline and record the incident with the date range, so future backtests can exclude it.
"""))

PROBLEM["recall"] = [
    'What is the first action once you confirm the prices are stale, and why does it come before finding the cause?',
    'Write the three parts of a useful status message from memory.',
    "Why did the job report success while it shipped yesterday's prices, and which gate would have stopped it?",
]
