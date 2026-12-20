MODULE = {
    "id": "07-vectorized-research-code",
    "lede": "Write pandas and NumPy code that keeps groups, dates, and missing values straight, and check it against a plain loop.",
    "diagram": {
        "alt": "Pipeline: sort by stock and date, group by stock for time features, group by date for cross-sectional features, join quotes backward in time.",
        "figcaption": "Time features run inside each stock's history. Cross-sectional features run inside each day. Joins look only backward. Mixing these up is where research code goes wrong.",
        "spec": {
            "archetype": "pipeline",
            "title": "Three groupings in one feature pipeline",
            "boxes": [
                {"label": "Sort", "sub": "by stock, then date"},
                {"label": "By stock", "sub": "shift, rolling"},
                {"label": "By date", "sub": "rank, demean, z-score"},
                {"label": "As-of join", "sub": "backward only"},
            ],
            "caption": "groupby('stock') for time, groupby('date') for the cross-section, merge_asof backward for joins.",
        },
    },
    "example": (
        "Suppose your table holds daily closes for 3,000 stocks over ten years, all in one long DataFrame. You write "
        "<code>df['ret'] = df['close'].pct_change()</code> and the numbers look sensible. But on each stock's first row, pandas divided by the "
        "previous stock's last close, so 3,000 rows carry returns between two unrelated companies, some of them plus or minus 90%."
    ),
    "metaphor": (
        "A long DataFrame of many stocks is like one shelf holding many people's diaries back to back. Reading \"the previous entry\" is fine "
        "inside one diary, but at the border you read the last page of someone else's diary. Grouping by stock puts dividers between the diaries, "
        "and grouping by date lines up the same page from every diary side by side."
    ),
    "test": (
        "Change one condition: the table is sorted by date first and stock second instead of stock first. Predict what <code>groupby('stock')['close'].pct_change()</code> "
        "returns now, and whether you still need the sort."
    ),
    "grid": [
        ("Why does fast pandas code give wrong numbers that look right?",
         ["Operations like shift follow row order, not stock or date.",
          "A missing groupby leaks values across stocks with no error."]),
        ("Say which grouping each feature needs before you write it.",
         ["Time-series features group by stock and follow date order.",
          "Cross-sectional features group by date and compare stocks."]),
        ("A sorted table, groupby, transform, rolling windows, and as-of joins.",
         ["transform keeps one output per input row.",
          "merge_asof attaches the latest earlier row from another table."]),
        ("Each output row may use only its own stock's earlier rows.",
         ["Write <code>df.groupby('stock')['close'].shift(1)</code>, never a bare shift.",
          "Compare with a loop that slices one stock at a time."]),
        ("Two dates, three stocks, demean returns within each date.",
         ["Date one: A 2%, B -1%, C 5%, mean 2%.",
          "So A becomes 0%, B becomes -3%, and C becomes 3%."]),
        ("Vector code breaks on missing rows, NaN, and duplicate keys.",
         ["A missing day makes three rows span more than three days.",
          "Duplicate keys in a merge multiply rows without warning."]),
    ],
    "teach_back": (
        "Research tables usually stack many stocks in one long frame, so every feature has to say which group it runs in. Returns, moving "
        "averages, and lags run inside each stock, in date order, so you sort and group by stock. Ranks and demeaning compare stocks on the "
        "same day, so you group by date. Joins to quotes or news look only backward in time. If you skip the grouping, pandas happily "
        "computes across the border between two stocks, and the result looks normal. For example, a missing groupby turns one stock's first "
        "return into a jump from another stock's price. Vector code also breaks when days are missing, because a three-row window then covers "
        "more than three days."
    ),
    "core": [
        ("Time features: sort, then group by stock", """
<code>shift</code>, <code>pct_change</code>, <code>diff</code>, and <code>rolling</code> all work on row order. So the first line of any
time-series feature is a sort by stock and date, and the second is a group by stock:

<pre><code>df = df.sort_values(["stock", "date"])
df["ret"] = df.groupby("stock")["close"].pct_change()
df["ret_next"] = df.groupby("stock")["ret"].shift(-1)</code></pre>

The first row of each stock now gets NaN instead of a return measured from another company's price. Notice <code>shift(-1)</code>: it pulls
the next day's return onto today's row. That is a label for evaluating a signal, and it must never be an input to one, because it is the future.
"""),
        ("Cross-sectional features: group by date", """
A cross-sectional feature compares stocks on the same day, such as a rank or a return minus the day's average. Use
<code>groupby("date")</code> with <code>transform</code>, which returns one value per input row, aligned to the original index:

<pre><code>df["ret_dm"] = df["ret"] - df.groupby("date")["ret"].transform("mean")
df["ret_rank"] = df.groupby("date")["ret"].rank(pct=True)</code></pre>

Use <code>agg</code> instead when you want one row per group, such as a daily average for a chart. If you assign an <code>agg</code> result back
to the long table, pandas aligns on the index and fills most rows with NaN, so the choice between the two is a real one.
"""),
        ("Windows and joins that respect time", """
<code>rolling(3)</code> means the last three rows, and <code>rolling("3D")</code> means the rows whose date is within three days before the
current one, a window that is open on the left. On a stock with a missing day, the two differ. Pick rows when you mean "the last three
observations" and time when you mean "the last three days".

To attach the latest quote to each trade, <code>pd.merge_asof(trades, quotes, on="ts", by="stock", direction="backward", tolerance=pd.Timedelta("30s"))</code>
takes the most recent quote at or before each trade, within 30 seconds. Both tables must be sorted by <code>ts</code>. The default direction is
backward; <code>direction="nearest"</code> can attach a quote from after the trade, which is lookahead in one argument.
"""),
    ],
    "small_case": """
Demean returns within each date for three stocks over two dates.

<div class="table-wrap"><table><thead><tr><th>Date</th><th>A</th><th>B</th><th>C</th></tr></thead><tbody>
<tr><td>Day 1</td><td>2%</td><td>-1%</td><td>5%</td></tr>
<tr><td>Day 2</td><td>-1%</td><td>3%</td><td>missing</td></tr>
</tbody></table></div>

Day 1's mean is (2 - 1 + 5) / 3 = 2%, so the demeaned values are A = 0%, B = -3%, C = +3%. Day 2's mean skips the missing value, as
<code>transform("mean")</code> does: (-1 + 3) / 2 = 1%, so A = -2%, B = +2%, and C stays missing.

Now compare a pooled demean, which subtracts the average of all five values: (2 - 1 + 5 - 1 + 3) / 5 = 1.6%. That gives A on day 1 a value of
+0.4% instead of 0%, because the day 2 values leaked into day 1's baseline. The per-date version compares stocks only against their own day.
""",
    "campus": (
        "A researcher's momentum signal looks good in a backtest, and you are asked to review the code before it goes into the shared library. You "
        "find <code>df['mom'] = df['close'].pct_change(20)</code> on a table sorted by date and then stock. With no groupby, each row compares a "
        "stock with whichever stock sat 20 rows earlier, so the signal is noise. Grouping by stock and sorting first changes the result completely."
    ),
    "boundary": (
        "Vectorized pandas fits data that fits in memory on one machine. Past tens of gigabytes, the same groupings move to an engine such as "
        "Polars, DuckDB, or Spark, and the rules about grouping and time stay the same while the syntax changes."
    ),
    "trap": """
The tempting belief is that if vectorized code runs without errors and the numbers look reasonable, it is correct. It feels safe because
pandas raises errors for so many other mistakes, such as mismatched shapes.

The momentum review above is the counterexample. A bare <code>pct_change(20)</code> on a mixed table returns plausible percentages on every row,
so nothing looks wrong in a quick look at the head of the frame. Only a check against a per-stock calculation shows the values belong to
pairs of different stocks.

The repair is to keep a slow version: loop over each stock, slice its rows, compute the feature with plain Python, and compare with the vector
result on a random sample of stocks. Any mismatch points at a missing group or a wrong sort.
""",
    "moves": [
        ("write-the-slow-version",
         "For every new feature, write the slow version as a loop over one stock or one date at a time, and compare it with the vectorized "
         "version on random data that includes missing days and NaN values. In the momentum case, that comparison fails on the first stock border."),
    ],
    "recall": [
        "Why must you sort by stock and date before a grouped <code>shift</code>?",
        "When do you use <code>transform</code> instead of <code>agg</code> after a groupby?",
        "What does <code>direction=\"nearest\"</code> in <code>merge_asof</code> risk, and why?",
    ],
    "show": (
        "Write one time-series feature and one cross-sectional feature on a table of your own design with at least three stocks, a missing day, and a "
        "NaN. Write the loop version of each, and show a test that compares the two on 100 random tables."
    ),
    "practice": {
        "worked": """
Rolling means for one stock with closes on Jan 5, 6, 7, and 9 of 10, 11, 12, and 13. <code>rolling(3).mean()</code> on Jan 9 averages the last
three rows: (11 + 12 + 13) / 3 = 12. <code>rolling("3D").mean()</code> on Jan 9 keeps rows after Jan 6 and up to Jan 9, which are Jan 7 and Jan 9:
(12 + 13) / 2 = 12.5. The missing Jan 8 is why they differ.
""",
        "faded": {
            "prompt": """
Trades at 10:00:10 and 10:00:50; quotes at 10:00:05 (bid 100) and 10:00:40 (bid 101). With <code>merge_asof</code> backward and a 30-second
tolerance, the first trade gets the 10:00:05 quote. Which quote does the second trade get, and which would <code>direction="nearest"</code> give the
first trade?
""",
            "solution": """
The second trade at 10:00:50 gets the 10:00:40 quote, 10 seconds earlier and inside the tolerance. With nearest, the first trade at 10:00:10 still
gets 10:00:05, 5 seconds away against 30 for 10:00:40. Nearest picks a later quote only when it is closer, so test with a trade just before a quote.
""",
        },
        "independent": {
            "prompt": """
Write the pandas line that adds a column with each stock's return minus the median return of its sector on the same day. The table has columns
date, stock, sector, and ret. Say what happens to a sector with one stock on a day.
""",
            "model": """
<code>df["ret_sec"] = df["ret"] - df.groupby(["date", "sector"])["ret"].transform("median")</code>. A sector with one stock on a day has that stock as
its own median, so its value is 0, which carries no information. A good answer groups by both date and sector and notices the single-stock case.
""",
        },
        "transfer": {
            "prompt": """
A retailer has daily sales per store in one long table and wants, for each store, sales growth over seven days and its rank among stores in
the same region that day. Describe the groupings, and the one check you would run first.
""",
            "model": """
Sort by store and date, then use <code>groupby("store")</code> for the seven-day growth, using a time window if some days are missing. Rank with
<code>groupby(["date", "region"])</code>. The first check is a loop over a few stores compared with the vector result. The domain changed from stocks
to stores; the two groupings and the oracle did not.
""",
        },
    },
    "quizzes": [
        {
            "q": "A long table holds 3,000 stocks. You run <code>df['close'].pct_change()</code> without a groupby. Which rows are wrong?",
            "options": [
                "Each stock's first row, because it compares with the last close of the stock above it.",
                "Every row, because pct_change needs a groupby before it can compute any return at all.",
                "No rows, because pandas detects the change of stock and inserts NaN at each border.",
            ],
            "correct": 0,
            "explain": "Within one stock, consecutive rows are consecutive days, so most returns are right; only the border rows mix two stocks. Pandas has no idea where one stock ends unless you group, so it never inserts NaN for you.",
        },
        {
            "q": "You assign <code>df.groupby('date')['ret'].agg('mean')</code> back to the long table as a new column. What do you get?",
            "options": [
                "Mostly NaN, because the result is indexed by date and does not align with the rows.",
                "The daily mean on every row, because pandas broadcasts each group's value back.",
                "An error, because a grouped result cannot be assigned to a column of the frame.",
            ],
            "correct": 0,
            "explain": "agg returns one row per date, indexed by date, so assigning it aligns on index labels and most labels do not match. transform is the method that broadcasts back to every row. Pandas allows the assignment, which is why the bug is silent.",
        },
        {
            "q": "On a stock missing Jan 8, why do <code>rolling(3)</code> and <code>rolling('3D')</code> give different means on Jan 9?",
            "options": [
                "Three rows reach back to Jan 6, while three days keep only Jan 7 and Jan 9.",
                "Three days counts weekends too, so it reaches back further than three rows.",
                "Three rows skips NaN values, while three days includes them in the average.",
            ],
            "correct": 0,
            "explain": "A row window counts observations, so it reaches past the gap; a time window counts calendar time and so holds fewer rows here. Both handle NaN the same way. A time window covers less history around a gap, not more.",
        },
        {
            "q": "On day 1, A returned 2%, B -1%, and C 5%. What is A's return demeaned within the day?",
            "options": [
                "0%, because the day's mean is (2 - 1 + 5) / 3 = 2% and A equals it.",
                "+0.4%, because the mean across both days is 1.6% and A is 2% on day 1.",
                "+2%, because demeaning subtracts the median, and the median here is 0%.",
            ],
            "correct": 0,
            "explain": "Within-day demeaning subtracts that day's mean, which is 2%, so A gets 0%. Using a mean pooled across days lets day 2 change day 1's baseline. The median of 2, -1, and 5 is 2, not 0, and demeaning uses the mean unless you ask otherwise.",
        },
        {
            "q": "Why is <code>df.groupby('stock')['ret'].shift(-1)</code> dangerous in a feature pipeline?",
            "options": [
                "It moves the next day's return onto today's row, so a feature built on it uses the future.",
                "It moves the previous day's return onto today's row, so the signal lags by a whole day.",
                "It drops the last row of each stock, so the table becomes shorter than the price table.",
            ],
            "correct": 0,
            "explain": "A negative shift pulls later values up, so today's row sees tomorrow's return. That is fine as an evaluation label and fatal as an input. A positive shift lags by a day, and shift keeps every row, filling the edge with NaN.",
        },
        {
            "q": "Which <code>merge_asof</code> setting can attach a quote that arrived after the trade?",
            "options": [
                "<code>direction=\"nearest\"</code>, which picks whichever quote is closest in either direction.",
                "<code>tolerance=pd.Timedelta(\"30s\")</code>, which widens the window to accept quotes after it.",
                "<code>by=\"stock\"</code>, which can match a later quote from another stock with the same time.",
            ],
            "correct": 0,
            "explain": "With nearest, a quote one second after the trade beats one ten seconds before it. Tolerance only limits how old a match may be, and by restricts matches to the same stock, so neither can pull in a later quote.",
        },
    ],
    "build": {
        "goal": "A feature module with three vectorized features and a test that compares each with a loop on random tables.",
        "steps": [
            "Write a generator that builds a random table of 5 to 20 stocks over 30 to 60 days, with missing days and some NaN closes.",
            "Implement a 5-day return per stock, a demeaned return per date, and a percentile rank per date, all vectorized.",
            "Implement each one again as a loop over stocks or dates using plain Python lists.",
            "Assert that both versions agree on 200 random tables, treating NaN as equal to NaN.",
        ],
        "check": "all 200 comparisons pass, and deleting the groupby from the 5-day return makes the test fail.",
        "stretch": "add a merge_asof join to a random quote table and a loop version that scans backward, and compare those too.",
        "mine": (
            "Pick a feature from your own work or from a paper you have read. Write it in pandas with the right grouping, write the loop version, "
            "and add one comment above the vector line saying which grouping it uses and why."
        ),
        "rubric": [
            ("Groupings are right", "Time features group by stock; cross-sectional features group by date."),
            ("The oracle catches bugs", "Removing a groupby or a sort makes the comparison fail."),
            ("Random data has rough edges", "Generated tables include missing days, NaN values, and uneven stock counts."),
            ("Your own feature is commented", "The comment names the grouping and the reason in one line."),
        ],
        "threshold": "all four rows pass. A test that still passes with the groupby removed is not a test.",
        "weak": "vector code checked only by printing df.head(), which shows the first stock and never reaches a border.",
        "repair": "if the comparison fails, print the first mismatching row with its stock and date, and look at the row above it in the sorted table.",
    },
    "glossary": [
        ("groupby", "Splitting a table into groups by a column, such as stock or date, so an operation runs inside each group."),
        ("transform", "A groupby method that returns one value per original row, aligned to the original table."),
        ("Rolling window", "A calculation over the last few rows or the last few days, moving one step at a time."),
        ("As-of join", "A join that attaches the most recent earlier row from another table, such as the last quote before a trade."),
        ("Cross-sectional", "Comparing many stocks at the same moment, such as ranking all stocks on one day."),
        ("Forward return", "The return over the next period. It is a label for testing a signal, never an input to one."),
    ],
}

MODULE["deeper"] = [
    ("Long tables and wide matrices", r"""
Research data comes in two shapes. A long table has one row per stock per date, with columns such as <code>date</code>,
<code>stock</code>, and <code>close</code>. A wide matrix has one row per date and one column per stock. The long shape is good for
joins and for stocks that enter and leave the universe. The wide shape is good for math, because a time operation runs down a column
and a cross-sectional operation runs along a row.

```python
wide = df.pivot(index="date", columns="stock", values="ret")
demeaned = wide.sub(wide.mean(axis=1), axis=0)   # subtract each day's mean
long_again = demeaned.stack().rename("ret_dm").reset_index()
```

On a wide matrix, <code>axis=0</code> means "down the dates" and <code>axis=1</code> means "across the stocks". Most mix-ups in wide
code come from the wrong axis, so name the axis in a comment or use <code>sub(..., axis=0)</code> explicitly. The size is easy to
estimate: 3,000 stocks over 2,520 days is 7.56 million cells, and at 8 bytes per float64 that is about 60 MB per field. Fifty fields
fit in 3 GB of memory, which is why research code often keeps a whole universe in RAM.
"""),
    ("Broadcasting in NumPy", r"""
NumPy combines arrays of different shapes by stretching the smaller one along the missing axes. A <code>(2520, 3000)</code> matrix minus
a <code>(3000,)</code> vector subtracts the vector from every row. To subtract a per-row value you need a <code>(2520, 1)</code> column,
and <code>keepdims=True</code> keeps that shape for you:

```python
import numpy as np
x = np.array([[1.0, 2.0, 3.0],
              [4.0, 5.0, 6.0]])
row_mean = x.mean(axis=1, keepdims=True)   # shape (2, 1)
print(x - row_mean)                        # [[-1, 0, 1], [-1, 0, 1]]
```

Without <code>keepdims</code>, <code>x.mean(axis=1)</code> has shape <code>(2,)</code>. With a square matrix that subtraction runs
without an error and gives the wrong answer, because NumPy lines the vector up with the columns. With 2,520 dates and 3,000 stocks the
shapes differ and you get an error, which is the lucky case. Check <code>.shape</code> in tests, especially for small square examples
where a wrong axis passes silently.

NaN spreads through NumPy math. <code>np.mean</code> of a row with one NaN is NaN, while <code>np.nanmean</code> skips it. pandas skips
NaN by default in <code>mean</code> and <code>sum</code>. Know which one your code calls, because the same feature can come out
different in the two libraries.
"""),
    ("Missing data on purpose", r"""
Every gap in research data needs a stated rule. Forward filling, <code>ffill</code>, carries the last known value forward, which is
honest because that value was known at the time. Back filling, <code>bfill</code>, copies a future value backwards, so it leaks the
future into history and has almost no place in feature code.

Two details keep a forward fill honest. Do it inside a group, <code>df.groupby("stock")["close"].ffill()</code>, or the last price of
one stock leaks into the first row of the next. Set a limit, <code>ffill(limit=5)</code>, so a stock that stopped trading does not
keep a frozen price forever. A stale price looks like a stock with zero volatility, and a risk model will happily put a large weight
on it.

Rolling windows also need a rule. <code>rolling(3).mean()</code> returns NaN for any window that contains a NaN. So one missing day
blanks three outputs, and a series with regular gaps can come out all NaN. <code>min_periods=2</code> computes the mean from the values
present when at least two exist. Choose the number from how much data your estimate needs, and record it next to the feature.
"""),
    ("Exponential averages and outliers", r"""
A rolling mean weights the last n days equally and drops older days at once, so the feature jumps when a big day leaves the window.
An exponentially weighted mean gives each older day a smaller weight. <code>ewm(halflife=10)</code> halves a day's weight every ten
days, which makes the feature smoother and quicker to react to recent data.

pandas has two forms. <code>adjust=False</code> runs the recursion <code>m = a × x + (1 - a) × m_prev</code>, the form you would write
in a live system with one stored number per stock. The default <code>adjust=True</code> divides by the sum of the weights so far,
which gives different values in the first few rows. A research feature and its production version must use the same form, or the
first weeks of every new stock will differ.

Outliers can dominate cross-sectional features. A data error that shows one stock up 500% will swamp a demeaned return for that day.
Clip each day's values at fixed quantiles or at a number of standard deviations, and do it within the date group:
<code>df.groupby("date")["ret"].transform(lambda s: s.clip(*s.quantile([0.01, 0.99])))</code>. Then count how many values each day
clipped. A sudden rise usually means bad data upstream, not a volatile market.
"""),
    ("When vectorized code is slow", r"""
<code>groupby(...).apply(f)</code> calls a Python function once per group. With 3,000 stocks that is 3,000 calls, each building a
small DataFrame, and it can take seconds where a built-in aggregation takes milliseconds. Prefer named methods such as
<code>transform("mean")</code>, <code>rank</code>, <code>cumsum</code>, and <code>rolling</code>, which run in compiled code across all
groups at once. Reach for <code>apply</code> only when no built-in does the job, and then consider Numba or a wide NumPy matrix.

Data types matter too. A <code>stock</code> column of Python strings is stored as objects. As a <code>category</code> it is stored as
small integer codes, and group-bys on it run several times faster. Pass <code>observed=True</code> when grouping by categories, or
pandas will produce empty groups for every unused category. <code>float32</code> halves memory, but it carries only about seven
significant digits, which is too few for cumulative sums over many years.

Last, check the result size. A merge on a key that is not unique on one side multiplies rows. If a join that should keep 7.56 million
rows returns 9 million, a duplicate key slipped in, and every feature built after it is wrong. Use <code>validate="many_to_one"</code>
in <code>merge</code> to make pandas raise an error instead.
"""),
]

MODULE["interview"] = [
    ("Compute a 20-day rolling volatility of daily returns per stock in pandas. What can go wrong?", r"""
Sort by stock and date, compute returns with <code>groupby("stock")["close"].pct_change()</code>, then
<code>groupby("stock")["ret"].rolling(20, min_periods=15).std()</code> and drop the extra index level to align it. Things that go
wrong: forgetting the group so one stock's window spans another's rows, unsorted dates, a window by rows when there are missing days,
and returns computed across a split without adjusted prices. Mention annualizing with √252 if asked.
"""),
    ("Why is groupby().apply slow, and what would you do instead?", r"""
It calls a Python function once per group and builds a sub-DataFrame each time, so the cost is per-group Python overhead. Replace it
with built-in aggregations or <code>transform</code>, which run in compiled code. If the logic is custom, pivot to a wide NumPy matrix
and vectorize along an axis, or compile a loop with Numba. Measure before and after on the real number of groups.
"""),
    ("A merge you wrote grew the table from 1 million to 1.3 million rows. How do you find out why?", r"""
The right-hand key is not unique. Check with <code>right.duplicated(subset=keys).sum()</code> and print a few duplicated keys. Decide
whether the duplicates are real, for example two vendor rows for one stock and date, or a bug upstream. Then dedupe with a stated rule
or fix the source, and add <code>validate="many_to_one"</code> so the merge raises next time.
"""),
    ("How do you prevent lookahead when building features with pandas?", r"""
Sort by time within each entity and use only backward operations: <code>shift(1)</code> or more, <code>rolling</code>, and
<code>merge_asof</code> with <code>direction="backward"</code>. Never <code>bfill</code>, never <code>shift(-1)</code> on an input,
and never normalize with statistics computed over the whole history. Then test: shift the last day of input data and check that no
earlier feature value changes.
"""),
]

MODULE["deeper"].append(("Lazy frames: describing the query before running it", r"""
pandas runs each line as you write it, so every intermediate DataFrame is built in memory. Polars, and DuckDB through SQL, also offer a
lazy mode: you describe the whole computation, an optimizer rewrites it, and only then does anything run.

```python
import polars as pl

daily = (
    pl.scan_parquet("prices/*.parquet")
      .sort(["symbol", "date"])
      .with_columns(ret=pl.col("close").pct_change().over("symbol"))
      .filter(pl.col("date") >= pl.date(2024, 1, 1))
      .select("date", "symbol", "ret")
)
print(daily.explain())        # the plan, before any data is read
result = daily.collect()      # now it runs, on all cores
```

<code>scan_parquet</code> reads nothing yet. The plan shows the optimizer reading only the three columns the query uses, so a fourth
column such as volume never leaves the disk. It also shows a decision you should be able to explain: the date filter stays after the
return calculation. Moving it first would make the first return of 2024 null, because the 29 December close would be gone. The optimizer
only moves a filter where it cannot change the answer, and a window over rows inside each group is a place where it can.
<code>.over("symbol")</code> works like <code>groupby().transform</code> in pandas.

Reach for a lazy engine when the data is larger than you want in memory, when a pipeline reads many files but few columns, or when a
groupby is slow on one core. Stay with pandas when the data is small, when other libraries expect pandas objects, or when the team's
code and tests already depend on pandas behavior. Polars has no index, so code that relies on index alignment must say its join keys
outright.
"""))

MODULE["interview"].append(("When would you use Polars or DuckDB instead of pandas for a research job?", r"""
When the job reads more data than fits comfortably in memory, touches few columns of wide files, or spends its time in groupbys on one
core. Their lazy plans push column selection and safe filters into the file reader and run on all cores. I would keep pandas for small
data, for code that other libraries consume as pandas objects, and where the existing tests pin pandas behavior. Before switching, I
would run both versions on the same input and compare the outputs, because null handling and type rules differ between the libraries.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('06-python-internals',
     'Assignment never copies; two names can point at the same object.',
     'pandas warns with SettingWithCopyWarning when you assign into a filtered frame. Explain the warning with names and objects, and say what copy-on-write changes.',
     'A filtered frame may be a view on the original data or a copy, and assigning into it may or may not change the original, so pandas warns. With copy-on-write, the default in pandas 3, every derived frame behaves as a copy: writing to it never changes the parent, and data is only copied when you write. Make the intent explicit with <code>.copy()</code> or by assigning through <code>.loc</code> on the original.'),
    ('02-returns-pnl-positions',
     'Simple returns compound over time, so they do not add: -50% then +50% leaves 75%.',
     'Compute a 20-day return per stock on a long pandas table without adding simple returns. Give two ways.',
     "Sort by stock and date, then group by stock and either compound the daily returns, <code>(1 + r).rolling(20).apply(np.prod, raw=True) - 1</code>, or, faster, take <code>close / close.shift(20) - 1</code> within each group. Log returns add over time, so a rolling sum of log returns, then <code>np.expm1</code>, also works. In every version the window must stay inside one stock's rows."),
]
