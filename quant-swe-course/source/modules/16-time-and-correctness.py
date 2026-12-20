MODULE = {
    "id": "16-time-and-correctness",
    "lede": "Keep the time something happened, the time you could use it, and every later correction apart, so no query or backtest sees the future.",
    "diagram": {
        "alt": "Four lifelines: exchange, vendor, ingest job, research store. Messages show a trade at 15:59:59, a vendor file at 16:05, receipt at 16:12, and approval at 16:20.",
        "figcaption": "One closing trade carries four timestamps. A backtest that decides at 16:15 may use only facts approved by 16:15, so this one is not usable until 16:20.",
        "spec": {
            "archetype": "sequence",
            "title": "Four clocks for one closing price",
            "actors": ["Exchange", "Vendor", "Ingest job", "Store"],
            "messages": [
                {"from": 0, "to": 1, "label": "trade 15:59:59.8"},
                {"from": 1, "to": 2, "label": "file sent 16:05"},
                {"from": 2, "to": 3, "label": "received 16:12"},
                {"from": 3, "to": 3, "label": "approved 16:20"},
            ],
            "caption": "Event time, publication time, receipt time, and availability time are four different columns.",
        },
    },
    "example": (
        "Suppose the last trade of the day in a stock happens at 15:59:59.8 New York time. The vendor sends its closing file at 16:05, "
        "your ingest job saves the file at 16:12, and a quality check approves it at 16:20. If a research job runs at 16:15 and reads "
        "that close, it used a price nobody at the firm could have trusted until five minutes later."
    ),
    "metaphor": (
        "Timestamps on market data work like postmarks on letters. The date the writer signed the letter is the event time. The postmark "
        "is when the post office took it. The day it landed in your mailbox is the receipt time, and the day you opened and checked it is "
        "when you could act on it. A detective who sorts letters by signature date, ignoring when they arrived, will think the suspect knew "
        "things he could not have known yet."
    ),
    "test": (
        "Change one condition: the quality check fails and the file is approved at 09:10 the next morning instead. Predict which research "
        "jobs that evening may use the close, and what a simulation replaying that evening years later should see."
    ),
    "grid": [
        ("Which time should a backtest sort its inputs by?",
         ["Each row carries several times that can disagree by hours.",
          "Sorting by the wrong one lets a backtest see the future."]),
        ("Record when a fact happened and when you could first use it.",
         ["Event time places the fact in market history.",
          "Availability time decides who may read it, and from when."]),
        ("Event time, receipt time, availability time, and a trading calendar.",
         ["Each timestamp needs a time zone and a stated precision.",
          "The calendar says which days and hours a market is open."]),
        ("A reader at decision time t sees a row only if available_at is at most t.",
         ["Filter on <code>available_at &lt;= t</code>, never on event time alone.",
          "Store every timestamp in UTC and keep the source zone beside it."]),
        ("A close at 16:00 that becomes usable at 16:20.",
         ["A 16:15 decision cannot use it; a 16:25 decision can.",
          "The event time is identical in both cases."]),
        ("Clocks disagree, and some sources never say when they published.",
         ["Two machines can differ by milliseconds even with time sync.",
          "Without a publication time, you must record receipt time yourself."]),
    ],
    "teach_back": (
        "Every piece of market data has more than one time attached. There is when it happened at the exchange, when the vendor sent it, "
        "when we received it, and when we checked it and let people use it. A closing price stamped 16:00 might only be usable at 16:20. "
        "Research has to filter on the usable time, because a simulation pretends to be a person making a decision at a moment, and that "
        "person could only see what had arrived. The model gets harder for sources that never tell you when they published, because then "
        "your own receipt time is the best evidence you have."
    ),
    "core": [
        ("Four timestamps, four questions", """
Event time answers "when did this happen in the market?" For a trade it is the exchange's match time, often to the microsecond.
Publication time answers "when did the source release it?" A company reports quarterly earnings that cover March but publishes them
in May. Receipt time answers "when did our system get the bytes?" Availability time answers "from when may a given reader use it?"
which includes any approval or quality checks.

These can be far apart. Take a quarterly earnings figure: event (period end) March 31, publication May 5 at 07:00, receipt May 5 at 07:03,
availability May 5 at 07:30 after checks. A model that buys on April 1 using that figure is using information from five weeks later.
So you store all four and let each query pick the one its question needs.
"""),
        ("Time zones, daylight saving, and UTC", """
Store every timestamp in UTC and keep the source's time zone in its own column. New York is UTC-5 in winter and UTC-4 in summer,
and it changes its clocks on different dates from London, so for a few weeks each spring and autumn the two cities are 4 hours apart
instead of 5. Any hand-written offset is wrong for part of the year.

Suppose your ingest code was written in July and converts New York times to UTC by adding 4 hours. In January the true offset is 5 hours,
so a price printed at 11:00 New York, which is 16:00 UTC, is stored as 15:00 UTC. A London decision at 15:30 UTC then sees a price that will
not exist for another 30 minutes, and the backtest gains half an hour of the future on every winter day. A time zone database, such as
Python's <code>zoneinfo</code>, applies the right offset for each date.
"""),
        ("Trading calendars and sessions", """
A trading calendar lists the days a market is open and its session hours, including holidays and early closes. US stock exchanges close
early, at 13:00, on some days such as the day after Thanksgiving. A job that expects a close at 16:00 on those days will either wait for
data that never comes or, worse, use a stale price.

So research code counts trading days from the calendar, never calendar days. "Five days ago" over a weekend means the previous Monday
when today is Monday, because Saturday and Sunday have no closes. If you subtract five calendar days instead, your five-day return on a
Monday covers only three trading days, so it is not the same signal on Mondays as on other days.
"""),
        ("Revisions and point-in-time joins", """
Facts get corrected. A vendor sends Q1 revenue of $120 million on May 5 and restates it as $90 million on June 10. Keep both rows, each with a
revision number and its own availability time, and never overwrite the first. A point-in-time read at time t takes, for each fact, the highest
revision with <code>available_at &lt;= t</code>. So a May 15 read sees $120 million, a June 15 read sees $90 million, and a backtest of May
still reproduces what the firm saw in May.

A point-in-time join applies that rule to every row of another table. For each decision row, say "rebalance stock X at time t", you attach the
latest eligible revision of each feature as of t. In SQL that is a window function that ranks eligible revisions per decision and keeps rank 1;
in pandas it is <code>merge_asof</code> on availability time. Either way the join key is the fact's identity plus its revision, so a late resend
of revision 1 can never beat revision 2.
"""),
    ],
    "small_case": """
Take three rows from one store, all for the same stock:

<div class="table-wrap"><table><thead><tr><th>Fact</th><th>Event time (UTC)</th><th>Available at (UTC)</th></tr></thead><tbody>
<tr><td>Close for May 6</td><td>May 6 20:00</td><td>May 6 20:20</td></tr>
<tr><td>Q1 earnings</td><td>Mar 31 23:59</td><td>May 6 11:30</td></tr>
<tr><td>Close for May 7</td><td>May 7 20:00</td><td>May 7 20:25</td></tr>
</tbody></table></div>

A decision at May 6 20:15 UTC filters <code>available_at &lt;= May 6 20:15</code>. The earnings row passes, because it became available at
11:30 that morning. The May 6 close fails, because it was not available until 20:20, five minutes after the decision. So this decision
sees the earnings and the May 5 close, and nothing newer.

A decision at May 6 20:30 sees both the earnings and the May 6 close. Filtering on event time instead would have let the 20:15 decision
use the May 6 close too, because its event time of 20:00 is before 20:15.
""",
    "campus": (
        "A teammate's backtest of a London-afternoon strategy that trades on New York prices looks great from November to March and "
        "ordinary from April to October. You compare the stored UTC times with the exchange's own timestamps and find every winter price "
        "stamped an hour early. The ingest code adds a fixed 4 hours to New York time, which is right only in summer, so all winter the "
        "strategy read prices an hour before they existed."
    ),
    "boundary": (
        "Availability time is easy to record for data you ingest live. It is hard for history you buy years later, because the vendor's "
        "file shows final values and often omits when each one was first published, so you either reconstruct it or add a stated delay."
    ),
    "trap": """
The common mistake is to filter research data on event time: "use everything with a timestamp before the decision". It feels correct
because the event time is the one printed on the row, and it is what charts use.

The earnings row in the small case shows the failure. Its event time is March 31, so an event-time filter lets an April 1 decision use it,
five weeks before anyone could read it. The same happens with any revised figure, such as GDP or a corrected price.

The repair is to give every stored row an availability time and to make it the default filter in your data access layer, so a researcher
has to opt in, by name, to an event-time query.
""",
    "moves": [
        ("ask-what-was-knowable",
         "For every input to a decision, ask what was knowable at that decision time. In the small case that one question sorted the three rows "
         "correctly, and it would have caught the earnings row that an event-time filter lets through."),
        ("decide-what-is-unique",
         "When revisions arrive, decide what makes a row unique before you store it: the fact's identity plus its revision number. With that key, a "
         "resent copy of revision 1 is a no-op, and the point-in-time read can never pick a stale copy that happened to arrive last."),
    ],
    "recall": [
        "Name four timestamps a market data row can carry and the question each answers.",
        "Why does a fixed five-hour offset between London and New York break for a few weeks a year?",
        "Why should research count trading days from a calendar instead of subtracting calendar days?",
    ],
    "show": (
        "Pick a dataset you know, such as daily closes or company earnings. For three rows, write the event time, your best guess at publication "
        "time, receipt time, and availability time. Then write the filter a backtest deciding at 09:00 on a given day should use, and give one row "
        "it would wrongly include if it filtered on event time."
    ),
    "practice": {
        "worked": """
A decision runs at 13:00 UTC on June 3. Rows: a price with event 12:58 and availability 12:59; a price with event 12:59 and availability
13:02 because of a slow feed; a news flag with event 12:30 and availability 12:31. The filter <code>available_at &lt;= 13:00</code>
keeps the first and third rows and drops the second, even though its event time is before 13:00.
""",
        "faded": {
            "prompt": """
A company's annual revenue for 2023 has event time December 31, 2023. It was published March 1, 2024, and revised on June 10, 2024.
A decision on April 15, 2024 can see the original figure. Which figure does a decision on July 1, 2024 see, and which does a decision on
February 1, 2024 see?
""",
            "solution": """
July 1 sees the revised figure, because both versions are available by then and the revision is newer. February 1 sees nothing, because
the first publication came on March 1. Same event time, three different answers, each decided by availability time.
""",
        },
        "independent": {
            "prompt": """
Your stock signal uses "the close five trading days ago". Today is Tuesday, May 28, 2024, and Monday May 27 was a US market holiday.
Which date's close should the signal use? Show your counting.
""",
            "model": """
Count back trading days: Friday May 24 (1), Thursday May 23 (2), Wednesday May 22 (3), Tuesday May 21 (4), Monday May 20 (5). So the signal
uses the May 20 close. Subtracting five calendar days would give May 23, which is only two trading days back. A good answer skips both the
weekend and the holiday.
""",
        },
        "transfer": {
            "prompt": """
A weather vendor sends hourly temperature readings for a power-trading desk. Each reading has a measurement time, and the vendor sometimes
corrects readings two days later. Describe the timestamps you would store and the filter a model forecasting tomorrow's demand should use.
""",
            "model": """
Store measurement time, the vendor's send time, your receipt time, and availability time, plus a revision number for corrections.
A forecast made at time t filters on availability at or before t and takes the latest revision available by then. The surface changed from
stock prices to temperatures, but the rule is the same: a forecast may only use readings it could have received by its decision time.
""",
        },
    },
    "quizzes": [
        {
            "q": "A close with event time 16:00 is approved at 16:20. Which decisions may use it?",
            "options": [
                "Decisions at 16:20 or later, because approval is when the firm may first use it.",
                "Decisions at 16:00 or later, because that is when the price was set on the exchange.",
                "Decisions the next day or later, because closes are always used with delay one.",
            ],
            "correct": 0,
            "explain": "Availability time decides access, so the earliest user is a decision at 16:20. The event time says when the price was set, not when anyone could see it. Delay one is a simulation setting some strategies choose; it is not a rule about when data exists.",
        },
        {
            "q": "Q1 earnings have event time March 31 and were published May 5. A backtest filters on event time. What happens on April 2?",
            "options": [
                "It uses the Q1 figure five weeks before publication, so it trades on future information.",
                "It ignores the Q1 figure until May 5, because the store hides unpublished rows by default.",
                "It uses the Q4 figure from last year, because event-time filters always lag one quarter.",
            ],
            "correct": 0,
            "explain": "An event-time filter only asks whether the period ended before the decision, and March 31 is before April 2. Nothing hides unpublished rows unless the filter uses availability time, which is the whole point of storing it.",
        },
        {
            "q": "Your code converts London time to New York time by subtracting 5 hours. When is it wrong?",
            "options": [
                "In the weeks when only one country has switched to daylight saving, when the gap is 4 hours.",
                "In winter only, because both cities move their clocks back and the gap grows to 6 hours.",
                "Never, because both cities observe daylight saving and always shift by the same hour.",
            ],
            "correct": 0,
            "explain": "Both cities shift by an hour, but on different dates, so for a few weeks each year the gap is 4 hours. The gap never reaches 6. Storing UTC and converting with a time zone database avoids hand-written offsets entirely.",
        },
        {
            "q": "A five-day return computed by subtracting five calendar days behaves differently on Mondays. Why?",
            "options": [
                "Five calendar days back from Monday spans a weekend, so it covers only three trading days.",
                "Monday closes are revised more often, so the calendar method picks up a corrected price.",
                "Weekend news moves Monday prices, so any five-day return is noisier on that one day.",
            ],
            "correct": 0,
            "explain": "Monday minus five calendar days is the previous Wednesday, three trading days back, while Thursday minus five is the previous Friday, which is five trading days. So the signal measures different horizons on different weekdays. Counting from the trading calendar fixes it.",
        },
        {
            "q": "You bought ten years of history from a vendor, and the file has no publication times. What is the honest way to backtest with it?",
            "options": [
                "Add a stated delay to each event time and test how results change as the delay grows.",
                "Use the event times as they are, because the vendor's final values are the most accurate.",
                "Use your purchase date as the availability time for every row, since that is when you got it.",
            ],
            "correct": 0,
            "explain": "Without publication times you must assume a lag and show the result is not sensitive to it. Using event times leaks the future. Using the purchase date makes all ten years available on one day, so every past decision would see nothing.",
        },
        {
            "q": "Revenue was published as $120 million on May 5 and restated as $90 million on June 10. What does a point-in-time read on May 20 return?",
            "options": [
                "$120 million, since the restatement was not available until June 10.",
                "$90 million, since the restated value is the true figure for that quarter.",
                "Both rows, since a point-in-time read returns every revision it finds.",
            ],
            "correct": 0,
            "explain": "A point-in-time read takes the highest revision available at or before the read time, and on May 20 only the first revision exists. The restated value is better for a report about the quarter today, but a backtest of May must see what May saw. Returning both pushes the choice onto every caller.",
        },
    ],
    "build": {
        "goal": "A Python function as_known(rows, t) that returns only the rows a decision at time t may use, plus tests that prove it.",
        "steps": [
            "Represent rows as dicts with fact, event_time, and available_at, all timezone-aware datetimes in UTC.",
            "Write as_known to keep rows with available_at at or before t, and reject a naive datetime for t with an error.",
            "Load the three rows from the small case and assert what decisions at 20:15 and 20:30 on May 6 see.",
            "Write a second function that counts back n trading days using a list of holidays, and test it on May 28, 2024.",
        ],
        "check": "your asserts pass for both decision times and for the May 20 answer, and passing a naive datetime raises an error.",
        "stretch": "add a revision number to rows and make as_known return only the latest revision of each fact available at t.",
        "mine": (
            "Take one real source you use at work or in a project, such as a database table or an API. Write which of the four timestamps it "
            "already records, which it lacks, and the smallest schema change that would let a backtest filter on availability."
        ),
        "rubric": [
            ("Filters on availability", "as_known never reads event_time when deciding whether to include a row."),
            ("Time zones are explicit", "Every datetime carries a zone, and naive input is rejected."),
            ("Trading days come from a calendar", "Your count skips weekends and the listed holiday."),
            ("Your schema note is concrete", "It names the missing column and where its value would come from."),
        ],
        "threshold": "all four rows pass. A filter that reads event time fails the course, because that is the bug this module exists to prevent.",
        "weak": "a function that sorts rows by event time and takes everything before t, which passes the close rows and leaks the earnings row.",
        "repair": "if your 20:15 decision sees the May 6 close, reread the small case and print available_at next to each row before filtering.",
    },
    "glossary": [
        ("Event time", "When something happened at its source, such as the exchange's match time for a trade."),
        ("Receipt time", "When your system received the data, recorded by your own clock."),
        ("Availability time", "The earliest time a given reader may use a fact, after any approval or checks."),
        ("Publication time", "When a source released a fact, which can be weeks after its event time."),
        ("Trading calendar", "The list of days and hours a market is open, including holidays and early closes."),
        ("UTC", "Coordinated Universal Time, the single time zone used to store timestamps from every market."),
    ],
}

MODULE["deeper"] = [
    ("Clocks on real machines", r"""
A computer has two kinds of clock. The wall clock, <code>time.time()</code>, tells you the date and time, and it can jump forwards or
backwards when the machine syncs with a time server. The monotonic clock, <code>time.monotonic_ns()</code> or
<code>time.perf_counter_ns()</code>, only moves forward and has no meaning across machines. Use the monotonic clock to measure how long
something took, and the wall clock to stamp when it happened.

Two machines never agree exactly. NTP, the usual network time protocol, keeps servers within about a millisecond of each other on a
good network, and sometimes much worse. PTP, the precision time protocol, with hardware support in the network cards, gets to well
under a microsecond and is common in trading data centres, partly because rules such as Europe's MiFID II require trading timestamps
to be traceable to UTC within stated limits.

So do not order events from two hosts by comparing their local timestamps when the gap is smaller than the clock error. If the order
gateway stamps a send at 09:30:00.000120 and the market data host stamps a quote at 09:30:00.000100, you cannot conclude the quote came
first. Use the exchange's own timestamps or sequence numbers for ordering, and use local stamps to measure your own delays.
"""),
    ("Python datetime traps", r"""
A <code>datetime</code> without <code>tzinfo</code> is naive: it has no zone, and Python cannot convert it correctly. Mixing naive and
aware values raises an error on comparison, which is the good outcome. The bad outcome is a naive value treated as local time on a
server whose zone you did not choose. <code>datetime.utcnow()</code> returns a naive value and is deprecated since Python 3.12. Use
<code>datetime.now(timezone.utc)</code>.

Local times near a daylight saving change are not unique. In New York on 3 November 2024 the clock ran from 01:59 back to 01:00, so
01:30 happened twice. On 10 March 2024 it jumped from 02:00 to 03:00, so 02:30 never happened. Python resolves these with the
<code>fold</code> attribute and does not raise:

```python
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
ny = ZoneInfo("America/New_York")
first = datetime(2024, 11, 3, 1, 30, tzinfo=ny)            # fold=0
second = datetime(2024, 11, 3, 1, 30, fold=1, tzinfo=ny)
print(first.astimezone(timezone.utc))    # 05:30 UTC
print(second.astimezone(timezone.utc))   # 06:30 UTC
print(datetime(2024, 3, 10, 2, 30, tzinfo=ny).astimezone(timezone.utc))  # 07:30, a time that never existed
```

pandas raises by default when you <code>tz_localize</code> such values, and makes you choose with <code>ambiguous=</code> and
<code>nonexistent=</code>. The lesson is the same as before: convert to UTC as close to the source as possible, from a timestamp that
already carries its offset if the vendor provides one.
"""),
    ("Bars, buckets, and which end gets the label", r"""
A one-minute bar summarizes trades in an interval, and that interval needs a label. If the bar covering 09:30:00 to 09:31:00 is labelled
09:30, a reader at 09:30:30 who asks for "the latest bar at or before now" gets a bar whose close is not known until 09:31. That is a
one-minute leak on every bar, and short-horizon research is very sensitive to it.

Label bars by their end time, or store both start and end and make the availability time the end plus any processing delay. In pandas,
<code>resample("1min", label="right", closed="left")</code> groups trades from 09:30:00 up to but excluding 09:31:00 and labels the bar
09:31.

The same question comes up for daily data. A daily close is known after the close, and an earnings report released at 16:05 New York
time, after the market closes, can first be acted on in the next session. A platform setting such as "delay 1" encodes that rule for
the whole system, so each feature author does not have to remember it.
"""),
    ("Bitemporal tables", r"""
A table that tracks corrections needs two time axes. Valid time says when a fact was true in the world, such as the quarter an earnings
figure covers. Transaction time, which this course has called availability or knowledge time, says when your system learned that
version. A table with both is called bitemporal:

```sql
CREATE TABLE fundamentals (
    instrument_id  bigint      NOT NULL,
    field          text        NOT NULL,
    period_end     date        NOT NULL,     -- valid time
    value          numeric     NOT NULL,
    revision       int         NOT NULL,
    available_at   timestamptz NOT NULL,     -- knowledge time
    PRIMARY KEY (instrument_id, field, period_end, revision)
);

-- What did we believe at 2024-05-15 about Q1 revenue?
SELECT DISTINCT ON (instrument_id) instrument_id, value, revision
FROM fundamentals
WHERE field = 'revenue' AND period_end = '2024-03-31'
  AND available_at <= '2024-05-15T00:00:00Z'
ORDER BY instrument_id, revision DESC;
```

Two questions now have clear answers. "What was Q1 revenue?" uses the latest revision. "What did we know on 15 May?" filters on
<code>available_at</code> first. Rows are only inserted, never updated, so every past answer can be reproduced.
"""),
    ("A point-in-time join in pandas", r"""
<code>merge_asof</code> does the join for you, as long as you join on the availability time and not the event time:

```python
features = features.sort_values("available_at")
decisions = decisions.sort_values("decision_time")
joined = pd.merge_asof(
    decisions, features,
    left_on="decision_time", right_on="available_at",
    by="stock", direction="backward",
)
```

With the default <code>allow_exact_matches=True</code>, a feature that became available at exactly the decision time is used. If your
system cannot act on a value in the same instant it arrives, set it to False, and a value stamped 20:15 is not used by a 20:15 decision.
Pick the rule once and write it in the platform docs.

Revisions need one more step. If the feature table holds several revisions with different availability times, <code>merge_asof</code>
picks the row with the latest <code>available_at</code>, which is the right answer only if a later revision always arrives later. A
vendor that resends revision 1 after revision 2 breaks that. Drop resends of older revisions before the join, or rank by revision
within the eligible rows, as the SQL version does.
"""),
    ("Auditing a dataset for leaks", r"""
Prevent leaks where you can and detect the rest. For every feature row used in a simulation, record the availability time of
each input it was built from, and assert that none is later than the decision time. That one assertion, run in the platform rather than
in each researcher's code, catches most leaks the day they are introduced.

Three more checks are cheap. Compare a feature's values computed today for last year with the values stored last year; a difference
means something was revised, backfilled, or recomputed with data that did not exist then. Look at how a signal's performance changes
with an added delay: a signal whose Sharpe drops from 3 to 0.5 when you delay it one day was probably feeding on information it should
not have had. Watch for features that improve when the data vendor backfills history, since a backfill written with today's knowledge
often carries the future into the past.
"""),
]

MODULE["interview"] = [
    ("How would you design a store for fundamentals data that vendors revise?", r"""
Insert-only rows keyed by instrument, field, period, and revision, each with a period end and an availability time. Never update in
place. Point-in-time reads filter on availability time at or before the read time and take the highest revision. Latest reads take the
highest revision. Index on instrument and field with availability time. Mention vendor resends of old revisions, time zones stored as
UTC, and a test that reproduces a past read exactly.
"""),
    ("A strategy's backtest is great in winter and ordinary in summer. What would you check?", r"""
A fixed time zone offset somewhere in the pipeline, correct in one season and wrong by an hour in the other, so in one half of the year
features see prices that arrive an hour later. Check every conversion to UTC for hand-written offsets and replace them with zone-aware
conversion. Then rerun with a strict availability check that asserts no input was available after the decision time.
"""),
    ("What is the difference between event time and processing time, and which do you use for a 1-minute bar?", r"""
Event time is when the trade happened at the exchange, and processing time is when your system handled it. Bars are built on event
time, so a replay gives the same bars as live and a delayed message lands in the right minute. Then you need a rule for late messages,
such as holding a bar open for a short grace period before closing it, and you label the bar by its end time.
"""),
    ("Why can't you use timestamps from two servers to decide which event came first?", r"""
Their clocks differ by the synchronization error, which is around a millisecond with NTP and less than a microsecond with good PTP. Any
two events closer together than that error have an unknown order. Use a single source of order instead, such as the exchange's sequence
numbers or a sequencer in your own system, and keep local timestamps for measuring latency within one host.
"""),
]

MODULE["deeper"].append(("Storing time as numbers, and where the ranges end", r"""
Under the hood, most systems store a timestamp as an integer count since 1970-01-01 UTC. The unit decides the range. pandas' default
<code>datetime64[ns]</code> counts nanoseconds in an int64, which reaches from 1677-09-21 to 2262-04-11. That is wide enough for market
data and too narrow for one common habit: bitemporal tables often mark an open-ended row with <code>valid_to = 9999-12-31</code>.

pandas 3 parses that string to a microsecond column, which has room for year 9999. Code that forces nanoseconds, such as
<code>astype("datetime64[ns]")</code>, raises <code>OutOfBoundsDatetime</code>, and older pandas versions raised it on plain parsing.
Mixing a microsecond column with a nanosecond one in a join can also fail or convert in ways that surprise you. Pick one unit per
dataset, write it in the schema, and use NULL for "no end" if your tools allow it.

Floats are a worse choice. Epoch seconds today are about 1.7 × 10^9, and a float64 at that size has a spacing of about 2.4 × 10^-7
seconds, so float seconds cannot hold nanoseconds at all and drift at the microsecond level. Exchange feeds send nanoseconds, so store
them as int64 nanoseconds, or as a timestamp type with nanosecond unit in Parquet.

Python's <code>datetime</code> holds microseconds, so converting a nanosecond timestamp to a <code>datetime</code> drops the last three
digits. Two events 400 ns apart become equal, and a sort by that field may reorder them. Keep the integer, or keep a sequence number
next to the timestamp, wherever order inside one microsecond matters.
"""))

MODULE["interview"].append(("A vendor file uses 9999-12-31 for rows with no end date. What can break when you load it?", r"""
Any step that stores the column as nanoseconds in int64, such as pandas datetime64[ns], overflows, because that type ends in April 2262;
the load raises OutOfBoundsDatetime or, in some tools, wraps to a wrong date. pandas 3 parses it to microseconds, but a later cast or a
join with a nanosecond column can still fail. Choose one unit for the dataset, map the sentinel to NULL or to a documented maximum, and
add a load test with that exact row so a library upgrade cannot change the behavior silently.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('01-quant-firm-pipeline',
     "In a delay-1 simulation, positions for a day use data up to the previous day's close.",
     'Restate the delay-1 rule using the time a value became available, and say what that version handles that "use yesterday\'s data" does not.',
     "A value may be used for a decision only if it was available to the firm at or before the decision time: <code>available_at &lt;= decision_time</code>. For a Wednesday position set before the open, the Tuesday close became available Tuesday evening, so it qualifies, and Wednesday's close does not exist yet. Stating it as availability, not event date, also handles revisions and late files."),
    ('07-vectorized-research-code',
     '<code>merge_asof</code> joins each row to the nearest earlier, later, or closest row by time.',
     'Which <code>merge_asof</code> settings make a join point-in-time, and which timestamp must the right table be keyed on?',
     '<code>direction="backward"</code>, which only attaches the most recent row at or before each left timestamp, and <code>allow_exact_matches</code> set to suit whether a quote at the same instant was known. The right table must be keyed by the time the value became available, not its event time, and sorted by it, or the backward join still sees revised or late data.'),
]
