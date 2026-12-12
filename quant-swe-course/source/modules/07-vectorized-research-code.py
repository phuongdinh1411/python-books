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
