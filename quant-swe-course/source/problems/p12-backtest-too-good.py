PROBLEM = {
    "id": "p12-backtest-too-good",
    "learner_need": "Find out when a backtest used information that did not exist yet on the day it pretended to trade.",
    "starting_intuition": "A backtest that uses real historical data gives a realistic result.",
    "prerequisite": "You can read a timeline of dates and join two tables on a key and a date.",
    "hidden_concepts": ["when a fact happened versus when it was known", "joining on the time a fact became usable", "testing that the past does not change"],
    "expert_terms": ["lookahead bias", "point-in-time"],
    "artifact": "A corrected join for one feature, plus a test that changes future data and asserts past signals stay the same.",
    "extends_from": "p11-one-day-query-slow",
    "changed_assumption": "Reading the data is fast now; the question is whether the backtest read facts it could not have had on the day it traded.",
    "modules": ["16-time-and-correctness", "01-quant-firm-pipeline"],
    "lede": "An earnings signal shows a Sharpe ratio of 2.8 in its backtest and 0.2 in its first live quarter. Trace which dates the backtest used, and when the firm could have known them.",
    "learner_need_prose": (
        "You will build or review the data layer that every backtest reads, and the most expensive bug a research platform can have is one that lets a simulation "
        "see the future. It produces results that look brilliant, gets a strategy approved, and then loses money live. Interviewers at quant firms ask about it "
        "in almost every research-platform round, because catching it is a large part of the job."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that the backtest is honest because it uses real prices and real company earnings, so a strong result means a strong signal, "
        "and the weak live quarter is bad luck."
    ),
    "prerequisite_prose": (
        "All you need is to read a short timeline and to join two tables on a company and a date. No finance background is required."
    ),
    "scenario": """
A researcher's signal buys companies whose quarterly earnings beat the previous quarter. The earnings table looks like this:

<div class="table-wrap"><table><thead><tr><th>company</th><th>quarter_end</th><th>eps</th></tr></thead><tbody>
<tr><td>X</td><td>2024-03-31</td><td>1.40</td></tr>
<tr><td>Y</td><td>2024-03-31</td><td>0.85</td></tr>
</tbody></table></div>

The backtest joins each day's prices to the earnings row whose quarter_end is on or before that day, so from April 1 it uses Q1 earnings. Company X
published its Q1 results on May 5 at 07:00. The backtest shows a Sharpe ratio of 2.8; the first live quarter shows 0.2.
""",
    "prediction": {
        "prompt": "Before reading on, explain in two or three sentences what the backtest knew on April 1 that the firm did not. Then predict what happens to the backtest when you fix it.",
        "feedback": """
On April 1 the backtest used X's Q1 earnings, which nobody outside the company knew until May 5. So it bought X five weeks before the announcement and earned the
jump in X's price on May 5, a move no live strategy could have traded before the news.

When the join uses the date the earnings became available, the strategy can only buy after May 5, after the jump, and the Sharpe ratio falls toward what the
live quarter showed. If your answer said "it used a date that describes the quarter, not the date the numbers came out", you have the main idea.
""",
    },
    "worked_title": "Re-key the join to when each fact was usable",
    "worked": """
Add the time each earnings row became available to the firm. For X's Q1 row that is the publication time, May 5 at 07:00, plus the time the ingest job stored and
approved it, say 07:30. Now join each trading decision to the latest earnings row whose <code>available_at</code> is at or before the decision time, not the row
whose quarter_end is.

Trace X through April and May. From April 1 to May 4, the corrected join returns X's Q4 2023 earnings, because Q1 was not yet available, so the signal has no
reason to buy X. On May 5 the decision at the 09:30 open sees the Q1 row, available since 07:30, but the price has already jumped by about 8% at the open, so the
strategy captures only what happens after that. Suppose that is about 1% over the following weeks; the trade that looked like 9% now looks like 1%.

Rerun the whole backtest with the corrected join. Its Sharpe ratio drops from 2.8 to about 0.5, close to the live result. The signal was mostly the earnings
announcement itself, which the old join let the backtest see weeks early.
""",
    "expert_name": """
Using information in a backtest before it was available is called lookahead bias. It is the most common reason a backtest looks brilliant and then loses money
live, and it hides in date columns that describe a period, such as quarter_end, revised figures, and joins that pick the nearest match instead of the latest
earlier one.

A store and a join that return only what was known at each decision time are called point-in-time. A point-in-time read filters on availability time,
<code>available_at &lt;= decision_time</code>, and keeps every revision so a past date always gets the value known then. A simple test proves it: change every row
after some date t, rerun, and assert that every signal up to t is identical.
""",
    "teach_back": (
        "The backtest joined each day to the earnings for the quarter that had just ended, which looked right but used numbers the company published weeks later. "
        "So on April 1 it already knew X's Q1 earnings, bought before the May 5 announcement, and earned the jump. Re-keying the join to the time each row became "
        "available made the backtest wait until May 5, and the Sharpe ratio fell from 2.8 to about 0.5, close to live. The same check applies to any feature: ask "
        "when each input became usable, not what date it describes. It is harder for history you buy later, where the vendor may not record when each value was "
        "first published."
    ),
    "diagram": {
        "alt": "A timeline: the quarter ends March 31, results are published May 5 at 07:00, stored and approved at 07:30, and the earliest honest trade is the May 5 open.",
        "figcaption": "The old join used the March 31 date and traded from April 1. The fact did not exist for the firm until 07:30 on May 5.",
        "spec": {
            "archetype": "pipeline",
            "title": "When X's Q1 earnings could be used",
            "boxes": [
                {"label": "Mar 31", "sub": "quarter ends"},
                {"label": "May 5 07:00", "sub": "results published"},
                {"label": "May 5 07:30", "sub": "stored, approved"},
                {"label": "May 5 09:30", "sub": "first honest trade"},
            ],
            "caption": "Join on the time a row became available, never on the period it describes.",
        },
    },
    "example": (
        "Suppose a macro signal uses monthly employment figures, which a statistics agency publishes about five weeks after the month ends and revises twice in the "
        "following two months. A backtest that joins each month's final revised figure to the first day of the next month sees both the number five weeks early and "
        "the revisions that came three months later, so it trades on a value that did not exist anywhere on the day it pretends to trade."
    ),
    "metaphor": (
        "Lookahead in a backtest is like a sports bettor who places bets with tomorrow's newspaper in his pocket. His record is astonishing, and the moment he has "
        "to bet with today's paper, his edge disappears. Checking the date printed on each paper he used is the whole investigation."
    ),
    "test": (
        "Change one condition: the signal uses daily closing prices instead of earnings, and the backtest trades at each day's close using that day's close. Predict "
        "whether this is honest, and what the decision time and availability time are for a closing price."
    ),
    "campus": (
        "A researcher asks you to approve a new signal for the shared library because its backtest beats everything the team runs. You pick one company and one date, "
        "list every input the signal used for that row with the time each became available to the firm, and find an analyst-estimate field stamped with the period "
        "it covers. Re-keying it to its publication time cuts the result in half, and you add the change-the-future test to the library's checks."
    ),
    "boundary": (
        "Availability time is easy to record for data you ingest live. For history bought years later, vendors often supply only final values without first-publication "
        "times, so you either reconstruct them from release calendars or add a stated delay and show the result does not depend on it."
    ),
    "moves": [
        ("ask-what-was-knowable",
         "Ask what was knowable at decision time, for every input, before trusting a result. For X on April 1, the honest answer was \"Q4 2023 earnings only\", and "
         "that one question would have caught the bug before the strategy went live."),
    ],
    "trap": """
The tempting fix is to shift the earnings by a fixed number of days, such as 45 days after quarter end, because most companies report within that window. It
helps on average and is still wrong for every company that reports later than 45 days, which tend to be the ones with surprises, and it never handles revisions.
Store the real availability time of each row, and fall back to a stated, tested delay only for history where no publication time exists.
""",
    "discrimination": {
        "prompt": "Which of these joins can leak future information into a backtest: (a) prices joined on trade date, decision at the next day's open; (b) earnings joined on quarter_end; (c) quotes joined with merge_asof direction='nearest'; (d) analyst estimates joined on their latest revision with no revision time?",
        "feedback": """
(b), (c), and (d) can leak. Quarter_end describes the period, not publication; nearest can pick a quote from after the trade; and the latest revision may come
months after the decision. (a) is honest: yesterday's close is known by today's open. The question for each is whether the joined value existed when the decision
was made.
""",
    },
    "transfer": {
        "prompt": "A credit-scoring model is trained on loans with features that include \"number of late payments in the next 6 months\". It scores almost perfectly in testing and poorly in production. Explain using this problem's idea.",
        "feedback": """
The feature describes the future relative to the loan decision, the same mistake as using Q1 earnings on April 1. At decision time, the lender cannot know future
late payments, so the model learned from information it will never have. Rebuild every feature as of the decision date and rerun the evaluation.
""",
    },
    "practice": {
        "worked": """
A signal uses each stock's 20-day average volume and trades at the close. The feature on day t averages volume from day t - 19 to day t, including today's full
volume, which is only known at the close. If the backtest trades at the close using it, the decision and availability coincide, and it is honest only if the order
can still be placed after the final volume is known. Using the average up to day t - 1 removes the doubt.
""",
        "faded": {
            "prompt": "Company Z's Q2 earnings are published August 7 at 16:30, after the market closes, and revised on September 2. Decisions are made at each day's 09:30 open. The first decision that may use the August 7 value is August 8 at 09:30. Finish: which value does a September 1 decision see, and which does a September 3 decision see?",
            "solution": "September 1 sees the original August 7 value, because the revision does not exist yet. September 3 sees the revised value, available since September 2. Each decision gets the latest revision available at or before its own time.",
        },
        "independent": {
            "prompt": "Write the test you would add to the backtest library to catch any lookahead, in words or pseudocode, and say why it works for features you have never seen.",
            "model": "Pick a random date t, copy the input data, change every row whose availability is after t, rerun the features, and assert every feature value for decisions at or before t is unchanged. It works for any feature because a correct feature cannot depend on data that did not exist yet, so changing that data must not change it.",
        },
        "transfer": {
            "prompt": "A sales forecast for a retailer uses each store's \"final monthly sales\", which accounting closes 10 days after month end. A backtest of the forecast looks very accurate. What would you check?",
            "model": "Check that each forecast made on a given date used only months whose final sales had closed by then, which means waiting 10 days after each month ends. A backtest that uses last month's final number on the first of the month is using a value that did not exist yet.",
        },
    },
    "quizzes": [
        {
            "q": "Why did joining earnings on quarter_end let the backtest see the future?",
            "options": [
                "Quarter_end describes the period, but the numbers came out weeks later.",
                "Quarter_end is stored in UTC, so the join shifts every row by one day.",
                "Quarter_end is often missing, so the join fills gaps with later rows.",
            ],
            "correct": 0,
            "explain": "The date says which period the earnings cover, not when anyone could read them, so April decisions used numbers published in May. Time zones shift timestamps by hours, not weeks, and the scenario has no missing quarter_end values.",
        },
        {
            "q": "On which date may an honest backtest first use X's Q1 earnings, if decisions happen at the 09:30 open?",
            "options": [
                "May 5, at the open, since the row was stored and approved at 07:30 that day.",
                "April 1, since the quarter ended on March 31 and the results then exist.",
                "May 6, since a backtest must always wait one full day after any filing.",
            ],
            "correct": 0,
            "explain": "The first decision after availability, 07:30 on May 5, is the 09:30 open the same day. On April 1 the results existed only inside the company. A one-day wait is a conservative choice some teams make, not a rule.",
        },
        {
            "q": "Which test catches lookahead in any feature, including ones you have not seen?",
            "options": [
                "Change all data after a date t and check that features up to t do not change.",
                "Run the backtest twice with the same data and check that the results match.",
                "Compare the backtest's Sharpe ratio with live results after three months.",
            ],
            "correct": 0,
            "explain": "A correct feature cannot depend on data from after its decision time, so changing that data must leave it alone. Running twice checks determinism, not lookahead, and waiting for live results finds the bug only after it costs money.",
        },
        {
            "q": "A teammate proposes shifting every earnings row by 45 days after quarter end. What does that miss?",
            "options": [
                "Companies that report later than 45 days, and every revision after the first.",
                "Companies that report earlier than 45 days, which the shift makes look late.",
                "Nothing, since nearly every company files its quarterly results in 45 days.",
            ],
            "correct": 0,
            "explain": "Late reporters still leak, and they are often the ones with surprises, and a fixed shift ignores revisions entirely. Early reporters are delayed by the shift, which loses some signal but leaks nothing, so it is the safer error. Many companies do file later than 45 days.",
        },
        {
            "q": "A merge_asof join of trades to quotes uses <code>direction=\"nearest\"</code>. Why is that a lookahead risk?",
            "options": [
                "It can attach a quote from just after the trade when that quote is closer in time.",
                "It drops trades that have no quote within the tolerance, which biases the sample.",
                "It joins on the trade's date only, so all quotes from that day are treated as one.",
            ],
            "correct": 0,
            "explain": "nearest picks the closest quote in either direction, including the future. Dropping unmatched trades is a separate effect of the tolerance setting, and merge_asof joins on the full timestamp, not the date.",
        },
    ],
    "build": {
        "goal": "A corrected point-in-time join for one feature, plus a test that changes future data and asserts past signals stay the same.",
        "steps": [
            "Build a small earnings table with quarter_end, published_at, and available_at for 20 companies over 8 quarters, including two revisions.",
            "Write the leaky join on quarter_end and a corrected join on available_at that picks the latest row at or before each decision time.",
            "Compute the signal for every company and trading day with both joins.",
            "Write the change-the-future test and show it fails for the leaky join and passes for the corrected one.",
        ],
        "check": "the test fails for the quarter_end join and passes for the available_at join on 50 random cut-off dates.",
        "stretch": "add a revision that arrives after a decision and assert the corrected join returns the original value for that decision and the revised value later.",
        "mine": (
            "Pick one feature from a model or report you know. List each input, the date column it is joined on, and the time it became available. Mark any "
            "input where those differ and write the corrected join condition."
        ),
        "rubric": [
            ("The join uses availability", "The corrected join filters on available_at, never on quarter_end."),
            ("Revisions are respected", "A decision gets the latest revision available at its own time."),
            ("The test catches leaks", "The change-the-future test fails on the leaky join."),
            ("Your feature review is concrete", "Each input lists its join column and its availability time."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a backtest whose result drops after a 45-day shift, reported as fixed, with no availability column and no test.",
        "repair": "if the corrected join still fails the test, print the rows it returns for one company around the publication date and compare them with available_at.",
    },
}

PROBLEM["deeper"] = [
    ("A catalog of leaks", r"""
Lookahead hides in more places than date columns. Back-adjusted prices are one. Adjusting history for splits divides old prices by
factors that were only known later, so a filter such as "price below $5" applied to adjusted prices selects stocks by a price nobody saw
at the time. Use raw prices for anything that depends on the price level, and adjusted prices for returns.

Normalizing with the whole history is another. A z-score that subtracts the mean and divides by the standard deviation of ten years of
data gives every past day knowledge of later years. Use rolling or expanding statistics that end on the decision day.

Universe membership is a third. Today's index members, applied to the past, are survivors. And trading assumptions can leak: a signal
that uses today's close and also trades at today's close assumes you could compute it and trade in the same instant.
"""),
    ("Too good because of the future, or too good because of luck", r"""
A backtest can also look great with no leak at all, because the researcher tried many variants and kept the best one. Try 200 random
signals and a handful will show a Sharpe ratio above 1 over a few years by chance alone. The two problems need different checks.

For lookahead, perturb the future, as in the test above, and see if the past changes. Delay the signal by a day and see whether its
performance collapses. For overfitting, keep a period the researcher never looked at and test the final choice there once. Count how many
variants were tried, and discount the best result for that number; methods such as the deflated Sharpe ratio do this formally.

A platform can help with both. It can run the perturbation test on every submitted alpha, record every variant a researcher simulates,
and report the number alongside the winning result.
"""),
]

PROBLEM["interview"] = [
    ("Name five ways a backtest can use information it would not have had.", r"""
Joining on the period a figure covers instead of when it was published. Using revised data instead of the first-published value.
Today's universe membership applied to the past. Price-level filters on back-adjusted prices. Normalizing with full-sample statistics.
Also: trading at the same close used to compute the signal, time zone offsets that stamp prices early, and <code>bfill</code> or
nearest-match joins that pull later values backwards.
"""),
    ("How can you tell a lookahead bug from plain overfitting?", r"""
Lookahead fails a mechanical test: change data after a date and earlier signals change, or delay the signal and its edge disappears.
Overfitting passes those tests but fails on a held-out period and weakens as you account for how many variants were tried. So run the
perturbation and delay tests first, then the out-of-sample check.
"""),
    ("What would you build into a research platform to prevent lookahead?", r"""
A point-in-time data layer that filters every read on availability time, with revisions stored. Operators that can only look backwards,
each declaring its lookback. A platform-wide delay setting. An automatic perturbation test on submitted alphas. And lineage that records
which data versions each simulation used, so a later fix can find affected results.
"""),
]

PROBLEM["interview"].append(('An alpha uses quarterly earnings. Which timestamp do you join on, and why?', r"""
The time the number became available to you, such as the filing or announcement time plus your vendor's delay, not the end of the fiscal
quarter it describes. A quarter ending 31 March may be reported in late April and revised later, so joining on the period end gives the
backtest results weeks before anyone knew them. Use a point-in-time store with the first-available time and later revisions, join with
available_at <= decision_time, and apply your market's session rules to after-close announcements.
"""))

PROBLEM["recall"] = [
    'Which date must a backtest join earnings on, and why is the quarter end the wrong one?',
    'Describe the test that catches lookahead in any feature, including ones you have not seen yet.',
    'Why is a fixed 45-day shift after quarter end not an honest substitute for publication times?',
]
