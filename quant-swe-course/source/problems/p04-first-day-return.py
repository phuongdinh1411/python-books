PROBLEM = {
    "id": "p04-first-day-return",
    "learner_need": "Catch vectorized code that silently mixes rows from different stocks, before it feeds a research signal.",
    "starting_intuition": "A percentage change on the close column gives each stock's daily return.",
    "prerequisite": "You can compute a daily return from two closing prices and read a small pandas table.",
    "hidden_concepts": ["row order", "boundaries between stocks", "per-stock calculation"],
    "expert_terms": ["groupby"],
    "artifact": "A per-stock return function with a slow loop version and a test that compares the two on random tables.",
    "extends_from": "p03-default-list-remembers",
    "changed_assumption": "Instead of two names sharing one object, many stocks share one table, and an operation runs across the border between them.",
    "modules": ["07-vectorized-research-code"],
    "lede": "A one-line return calculation looks right on every stock except one row each. Find the row and the reason.",
    "learner_need_prose": (
        "You will write and review research code that computes returns, moving averages, and lags on tables holding thousands of stocks stacked together. A "
        "calculation that crosses from one stock into the next produces plausible numbers with no error, and a signal built on them can look predictive in a "
        "backtest because of rows that compare two unrelated companies."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that <code>df['close'].pct_change()</code> computes each stock's daily return, because the table is sorted by stock and "
        "date and every row's return is its close over the previous close, minus one."
    ),
    "prerequisite_prose": (
        "All you need is to compute a return from two closes, such as 105 over 100 minus one is 5%, and to read a table with stock, date, and close columns."
    ),
    "scenario": """
A table holds daily closes for two stocks, sorted by stock and then date:

<div class="table-wrap"><table><thead><tr><th>stock</th><th>date</th><th>close</th></tr></thead><tbody>
<tr><td>A</td><td>day 1</td><td>98</td></tr>
<tr><td>A</td><td>day 2</td><td>100</td></tr>
<tr><td>B</td><td>day 1</td><td>50</td></tr>
<tr><td>B</td><td>day 2</td><td>51</td></tr>
</tbody></table></div>

The code <code>df["ret"] = df["close"].pct_change()</code> returns NaN, +2.04%, -50.00%, +2.00%. The researcher's chart shows stock B losing half its value
on its first day, a day when B's price did not move at all.
""",
    "prediction": {
        "prompt": "Before reading on, explain in a sentence or two where the -50% came from. Then predict what the row should show instead.",
        "feedback": """
pct_change compares each row with the row above it, whatever stock that row belongs to. B's day 1 row sits right under A's day 2 row, so pandas computed
50 / 100 - 1 = -50%, a return from stock A's price to stock B's price.

B's first row has no earlier B price, so its return should be missing, NaN. If your guess said "it compared B with A because they sit next to each other",
you have the main idea.
""",
    },
    "worked_title": "Compute it one stock at a time",
    "worked": """
Write the slow version: loop over the stocks, take each stock's rows in date order, and compute returns only within them.

<pre><code>out = []
for stock in sorted(df["stock"].unique()):
    closes = df[df["stock"] == stock].sort_values("date")["close"].tolist()
    out += [None] + [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]</code></pre>

For A: None, then 100 / 98 - 1 = +2.04%. For B: None, then 51 / 50 - 1 = +2.00%. The four results are None, +2.04%, None, +2.00%, which differ from the
one-line version only in B's first row. With 3,000 stocks, the one-line version has 2,999 such rows, one at every border, each a return between two companies.

The loop is correct and slow: with 3,000 stocks and 2,500 days it filters the table 3,000 times. Keep it as the reference answer and find a vectorized
version that agrees with it.
""",
    "expert_name": """
The vectorized tool for "do this within each stock" is groupby. <code>df.groupby("stock")["close"].pct_change()</code> splits the table by stock, computes
returns inside each piece in row order, and puts the results back in the original rows. The first row of each stock gets NaN, which is exactly what the loop
produced.

Two rules come with it. Sort by stock and date first, because pct_change, shift, diff, and rolling all follow row order inside each group. And choose the
grouping on purpose: time-series features such as returns and moving averages group by stock, while cross-sectional features, such as ranking all stocks on
one day, group by date.
""",
    "teach_back": (
        "A long table puts many stocks one after another, and operations like pct_change just look at the row above. At the border between two stocks, the row "
        "above belongs to a different company, so B's first return compared A's price with B's: -50%. The fix is to compute returns inside each "
        "stock, which a loop does slowly and groupby does quickly, and to sort by stock and date first. Any calculation that uses neighbouring rows has this "
        "risk. A per-stock grouping is wrong, though, when the feature compares stocks on the same day, which needs a grouping by date instead."
    ),
    "diagram": {
        "alt": "A table of four rows showing each row's close, the return pct_change computes without grouping, and the correct per-stock return.",
        "figcaption": "Only one row differs: B on day 1, where the ungrouped calculation divides by A's close. Every stock border in a long table has one such row.",
        "spec": {
            "archetype": "matrix",
            "title": "Where an ungrouped return goes wrong",
            "rows": ["A, day 1", "A, day 2", "B, day 1", "B, day 2"],
            "cols": ["close", "ungrouped", "per stock"],
            "cells": [["98", "NaN", "NaN"], ["100", "+2.04%", "+2.04%"], ["50", "-50.00%", "NaN"], ["51", "+2.00%", "+2.00%"]],
            "rowTitle": "Row",
            "colTitle": "Daily return",
            "caption": "B's first return compared B's price with A's: 50 / 100 - 1.",
        },
    },
    "example": (
        "Suppose a researcher builds a mean-reversion signal that buys stocks after a big one-day drop. On a table of 3,000 stocks, the ungrouped return creates "
        "2,999 fake moves, one at each stock border, many of them drops of 50% or more. The backtest buys those \"drops\" and then sees ordinary next-day returns, "
        "so the fake rows add noise and occasional large fake trades that make the signal's history look stranger than it is."
    ),
    "metaphor": (
        "A long table of many stocks is like a shelf of diaries placed end to end. Asking for \"the previous entry\" works inside one diary, but on the first page "
        "of the second diary you would read the last page of someone else's. Grouping puts a divider between the diaries before anyone reads backwards."
    ),
    "test": (
        "Change one condition: the table is sorted by date first and stock second. Predict how many rows the ungrouped pct_change gets wrong now, and whether the "
        "grouped version still needs a sort."
    ),
    "campus": (
        "You are asked to review a researcher's feature library before it is shared with the team. One function computes 20-day momentum with "
        "<code>df['close'].pct_change(20)</code> on a table sorted by date. You run the loop version on a random sample of 50 stocks, it disagrees on almost every "
        "row, and you send the researcher the comparison along with the grouped and sorted fix."
    ),
    "boundary": (
        "Grouping by stock fixes calculations along one stock's history. It does not fix gaps inside one stock's history, such as a missing trading day, where "
        "a one-row return silently spans two days."
    ),
    "moves": [
        ("write-the-slow-version",
         "Write the slow version first and compare. The loop over stocks is too slow for production and obviously correct, so comparing it with the vectorized "
         "line on random tables finds the border rows in one run."),
    ],
    "trap": """
The tempting check is to look at the first few rows of the result with <code>df.head()</code>. They usually belong to the first stock and look fine, because the
first border is hundreds or thousands of rows down. The bug hides exactly where nobody looks. Compare against the loop on a random sample of stocks, or check
that the first row of every stock is NaN, which tests the borders directly.
""",
    "discrimination": {
        "prompt": "Which of these features should group by stock and which by date: daily return, 20-day moving average, rank of today's return among all stocks, a stock's return minus today's average return, yesterday's close?",
        "feedback": """
Daily return, the 20-day moving average, and yesterday's close look along one stock's history, so they group by stock. The rank among all stocks today and the
return minus today's average compare stocks on the same day, so they group by date. The question to ask is whether the feature looks back in time or across
the market at one moment.
""",
    },
    "transfer": {
        "prompt": "A shop's sales table holds daily sales for 200 stores stacked together. A manager's report shows week-over-week growth, and one store per region looks like it collapsed. Diagnose it.",
        "feedback": """
The week-over-week growth was computed with a shift of seven rows on the whole table, so each store's first week compares with the previous store's last week,
a cross-store comparison at every border. Group by store, sort by date, and compute the change within each store. Same bug, different table.
""",
    },
    "practice": {
        "worked": """
Table rows: A closes 10, 11, 12; B closes 40, 42. Ungrouped <code>diff()</code> gives NaN, 1, 1, 28, 2. Grouped by stock it gives NaN, 1, 1, NaN, 2. The 28 was
40 - 12, B's first close minus A's last.
""",
        "faded": {
            "prompt": "A 3-row moving average with <code>df['close'].rolling(3).mean()</code> on the same table gives NaN, NaN, 11, 21, 31.33. Which values are wrong, and what should they be?",
            "solution": "Row 4 averages 11, 12, and 40, and row 5 averages 12, 40, and 42, so both mix A's closes with B's. Grouped by stock, B has only two closes, fewer than the three a window needs, so both rows should be NaN. Writing out each window's contents row by row is how you catch it.",
        },
        "independent": {
            "prompt": "Write an assertion you could add to any feature pipeline that would fail on the ungrouped return bug without a loop version.",
            "model": "<code>assert df.groupby('stock').head(1)['ret'].isna().all()</code>: the first row of every stock must have a missing return. A good answer tests the borders directly, because that is where the bug lives.",
        },
        "transfer": {
            "prompt": "A monitoring script computes the change in each server's error count per minute from one table of all servers' counters. One server per rack shows a huge negative spike. Explain and fix.",
            "model": "The change was computed across the whole table, so each server's first minute subtracts the previous server's last count. Group by server and sort by time before diffing. The rack pattern appears because servers are listed rack by rack.",
        },
    },
    "quizzes": [
        {
            "q": "On a table sorted by stock and date, which rows does an ungrouped pct_change get wrong?",
            "options": [
                "Each later stock's first row, compared with the stock above it.",
                "Every row of every stock, because pct_change needs a groupby to compute anything.",
                "No rows, because pandas notices the change of stock and returns NaN at each border.",
            ],
            "correct": 0,
            "explain": "Inside one stock, consecutive rows are consecutive days, so returns are right; only the border rows mix stocks. pandas knows nothing about stocks unless you group, so it never inserts NaN for you.",
        },
        {
            "q": "Why should you sort by stock and date before a grouped pct_change?",
            "options": [
                "Within each group it compares neighbouring rows, so they must be in date order.",
                "Grouping fails with an error on unsorted data, so sorting is needed to run at all.",
                "Sorting makes the grouping faster, which matters for tables with thousands of stocks.",
            ],
            "correct": 0,
            "explain": "groupby keeps each group's rows in their existing order, and pct_change uses that order, so unsorted dates give wrong returns. Grouping works on unsorted data without error, which is why the bug is silent.",
        },
        {
            "q": "Which feature should group by date rather than by stock?",
            "options": [
                "Each stock's rank among all stocks on the same day.",
                "Each stock's 20-day moving average of closing prices.",
                "Each stock's return from yesterday's close to today's.",
            ],
            "correct": 0,
            "explain": "A rank compares stocks at one moment, so it groups by date. The moving average and the daily return look along one stock's history, so they group by stock.",
        },
        {
            "q": "Why does checking df.head() fail to reveal the ungrouped return bug?",
            "options": [
                "The first rows all belong to stock one; the border is far below.",
                "head() shows only rounded values, so the wrong returns look like the right ones.",
                "head() hides NaN values, so the missing returns at each border never appear.",
            ],
            "correct": 0,
            "explain": "The bug lives only at stock borders, and the first one is usually hundreds of rows down. head() shows values as stored and displays NaN plainly; the problem is where it looks.",
        },
        {
            "q": "A loop version and a grouped version agree on 500 random tables. Which situation could still hide a bug?",
            "options": [
                "A missing trading day, which both versions treat as one day.",
                "A table with exactly two stocks, which random tests cannot generate on purpose.",
                "A table sorted by stock, which random tests always shuffle before comparing.",
            ],
            "correct": 0,
            "explain": "Both versions compare neighbouring rows of the same stock, so a gap in dates fools both, which is a shared misunderstanding of the spec. A random generator can make two-stock tables and any sort order if you write it to.",
        },
    ],
    "build": {
        "goal": "A per-stock return function with a slow loop version and a test that compares them on random tables.",
        "steps": [
            "Write a generator that builds random tables of 2 to 30 stocks over 5 to 60 days, shuffled into random row order.",
            "Write returns_slow(df) with the loop from this page and returns_fast(df) with a sort and a grouped pct_change.",
            "Compare the two on 300 random tables, treating NaN as equal to NaN, and stop at the first difference.",
            "Add the border assertion: the first row of each stock must have a missing return.",
        ],
        "check": "all 300 comparisons pass, the border assertion passes, and removing the groupby or the sort makes the comparison fail.",
        "stretch": "add random missing days and make both versions return NaN for any return that spans more than one trading day.",
        "mine": (
            "Take one feature from your own work or a paper you have read. Write which grouping it needs and why, implement it both ways, and run the comparison."
        ),
        "rubric": [
            ("The loop is obviously right", "returns_slow handles one stock at a time in date order."),
            ("Random tables are shuffled", "The generator scrambles row order so the sort is tested."),
            ("The comparison catches the bug", "Removing the groupby or the sort makes it fail."),
            ("Borders are checked", "The first row of each stock is asserted to be NaN."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a grouped version tested only on the four-row example, which would pass even if the sort were missing.",
        "repair": "if the comparison fails after the fix, print the first mismatching stock's rows from both versions and check the sort order of its dates.",
    },
}

PROBLEM["deeper"] = [
    ("The same leak through other operations", r"""
Anything that reads neighbouring rows can cross from one stock into the next when the group is missing. <code>rolling(20).mean()</code>
on a long table blends the last 19 days of one stock into the first day of the next. <code>ffill</code> carries the last price of one
company into the first missing row of another. <code>cumsum</code> keeps adding across the boundary. And <code>shift(1)</code> used to
lag a signal puts one stock's yesterday onto another stock's today.

Order matters as much as grouping. Concatenating two files, one for January and one for February, and forgetting to sort gives rows in
file order, so a groupby by stock still computes a February return from the wrong neighbour if the files overlap. Duplicate rows for one
stock and date, often from a vendor resend, turn a return into 0% followed by the real move.
"""),
    ("Guard rails that catch it every time", r"""
Put the checks in the function that builds features, so they run on every call:

```python
def check_panel(df: pd.DataFrame) -> None:
    dup = df.duplicated(subset=["stock", "date"]).sum()
    if dup:
        raise ValueError(f"{dup} duplicate (stock, date) rows")
    if not df.groupby("stock")["date"].is_monotonic_increasing.all():
        raise ValueError("dates are not sorted within each stock")
```

Then add a sanity report on outputs. List the largest absolute daily returns each day with the stock and date. A -50% day in a large,
liquid stock is almost always a data problem: a missing group, a split that was not adjusted, or a ticker that now points at a different
company. A human glancing at the top ten each morning catches what no unit test was written for.
"""),
]

PROBLEM["interview"] = [
    ("Compute a 5-day moving average of close per stock from a long table. What can go wrong?", r"""
Sort by stock and date, then <code>df.groupby("stock")["close"].transform(lambda s: s.rolling(5).mean())</code> or the groupby rolling
form with the extra index level dropped. Things that go wrong: no group, so windows span two stocks; unsorted dates; duplicates; missing
days counted as rows; and prices not adjusted for splits. Mention <code>min_periods</code> for the first rows.
"""),
    ("How would you detect this class of bug in a dataset that is already in production?", r"""
Scan for returns on the first row of each stock and for extreme daily returns, and list them. Check uniqueness of (stock, date) and
sorting within stock. Recompute a sample of features with a slow per-stock loop and compare. Then add those checks to the pipeline so
they run on every load.
"""),
    ("When do you group by date instead of by stock?", r"""
For cross-sectional features that compare stocks on the same day, such as ranks, z-scores, or subtracting the day's average. Time-series
features such as returns, lags, and rolling windows group by stock. Mixing them up gives numbers that look plausible and mean something
else, so name the grouping in the feature's docstring.
"""),
]

PROBLEM["interview"].append(('How do you compute returns correctly when a stock has missing days, such as a trading halt?', r"""
Decide what the return should cover. pct_change on rows gives the move since the last available close, so a return after a five-day halt
covers five days, which may be right for P&L and wrong for a daily volatility estimate. To get one-day returns, reindex each stock onto the
trading calendar first, so missing days become NaN and the return after the gap is NaN too. Never forward-fill prices before computing
returns, since that invents zero returns. Group by stock in both cases so one stock's last price never meets the next stock's first.
"""))

PROBLEM["recall"] = [
    'On a long table sorted by stock and date, which rows does an ungrouped <code>pct_change</code> get wrong, and why does <code>df.head()</code> hide them?',
    'Which features group by stock and which group by date? Give one example of each.',
    'Why must the table be sorted by date within each stock before a grouped <code>pct_change</code>?',
]
