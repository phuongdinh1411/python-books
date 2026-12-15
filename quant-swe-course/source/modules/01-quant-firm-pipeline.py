MODULE = {
    "id": "01-quant-firm-pipeline",
    "lede": "Follow one closing price from a vendor's file to a change in a portfolio, and see which steps a software engineer owns.",
    "diagram": {
        "alt": "Four boxes left to right: vendor data, point-in-time store, alpha and simulation, portfolio and orders.",
        "figcaption": "Each stage reads the output of the stage before it, so a wrong or late price travels all the way to an order unless some stage stops it.",
        "spec": {
            "archetype": "pipeline",
            "title": "One closing price, from file to order",
            "boxes": [
                {"label": "Vendor file", "sub": "close 187.44 at 16:05"},
                {"label": "Store", "sub": "stamped arrived 16:12"},
                {"label": "Alpha + sim", "sub": "rank 3,000 stocks"},
                {"label": "Orders", "sub": "trade next session"},
            ],
            "caption": "Ingest, store, compute the signal, simulate it, then trade. Engineers own every hand-off.",
        },
    },
    "example": (
        "Suppose a vendor sends the closing price of one stock, call it ACME, at 4:05 p.m. New York time on Tuesday: $187.44. "
        "Your ingestion job saves it at 4:12 p.m. with that arrival time. Overnight, a researcher's formula ranks 3,000 stocks by "
        "how much they fell over five days. The simulator turns those ranks into weights, and on Wednesday the trading system buys "
        "a little more of the stocks that ranked best. ACME's price touched every one of those steps."
    ),
    "metaphor": (
        "The pipeline works like a newspaper. Reporters file stories, which are the vendors sending data. Editors check each story "
        "and stamp the time it came in, which is ingestion. Writers build the front page from the checked stories, which is the alpha. "
        "A proofreader reads the page before it prints, which is the simulation. The presses print it, which is trading. A typo fixed "
        "at the editor's desk costs a minute, while the same typo found after printing means pulping the whole run."
    ),
    "test": (
        "Change one condition: the vendor sends Tuesday's close three hours late, at 7:05 p.m. Predict which stages still work and which "
        "now run on Monday's price without knowing it. Then ask yourself what the store would need to record so that a simulation "
        "replaying Tuesday next year sees the same late arrival you saw live."
    ),
    "grid": [
        ("Why does a firm need engineers if researchers write the signals?",
         ["A formula on a laptop never meets late or wrong data.",
          "Thousands of signals need shared data, compute, and checks."]),
        ("Data flows through stages, and each stage trusts the one before.",
         ["Engineers make each hand-off correct, fast, and repeatable.",
          "Researchers then spend their time on ideas instead of plumbing."]),
        ("Five stages: ingest, store, compute the signal, simulate, trade.",
         ["Ingest and store turn vendor files into clean history.",
          "Signal, simulation, and trading turn that history into positions."]),
        ("A stage may only read inputs that existed at its decision time.",
         ["Every input must satisfy <code>available_at &lt;= decision_time</code> for its row.",
          "One input that breaks the rule turns the backtest into fiction."]),
        ("One stock, two closes, one rule: buy after a fall.",
         ["Day 1 closes at 100 and day 2 closes at 97.",
          "The rule says buy, and the buy happens on day 3."]),
        ("The model assumes data arrives on time, once, and never changes.",
         ["Late, duplicated, or corrected data breaks each stage differently.",
          "Live trading adds costs and delays that a simple backtest ignores."]),
    ],
    "teach_back": (
        "A quant firm is a factory that turns data into positions. Vendors send prices and company facts, engineers store them with "
        "the time they arrived, researchers write formulas that rank stocks, a simulator replays those formulas over years of history, "
        "and the best ones feed a portfolio that sends orders. A formula that buys stocks after a five-day fall needs five days of clean, "
        "on-time closing prices for every stock it ranks. The picture breaks when data shows up late or gets corrected, because then the "
        "history the simulator replays is not the history anyone saw at the time."
    ),
    "core": [
        ("An alpha is a formula over data fields", """
On WorldQuant's public BRAIN platform, a researcher writes an alpha as one expression, such as <code>rank(-ts_delta(close, 5))</code>.
Read it from the inside out. <code>ts_delta(close, 5)</code> takes each stock's closing price today minus its close five trading days ago.
The minus sign flips it, so a stock that fell scores high. <code>rank</code> then orders all stocks on that day from 0 for the lowest score to 1 for the highest.

The expression has no loop. The platform runs it for every stock on every day of history, so the researcher thinks about the idea
while the platform handles data, alignment, and missing values. Which means the platform's correctness decides whether every
simulation built on it is honest. If it fills a missing price with tomorrow's value, every alpha that uses <code>close</code> cheats,
and no error message tells anyone.
"""),
        ("A simulation turns a formula into a track record", """
A simulation replays the alpha over years of history and pretends to trade it. Settings shape the result as much as the formula does.
The universe says which stocks are eligible, for example the 3,000 most liquid US stocks. Delay 1 says that positions for a day use data
up to the previous day's close, so a Wednesday position uses Tuesday's prices. Neutralization removes a common component, such as the
market's average move, so the alpha bets on differences between stocks instead of on the whole market rising.

The simulator reports daily profit, the Sharpe ratio, turnover, and drawdown. The Sharpe ratio is the average daily return divided by its
standard deviation, scaled to a year. Suppose your alpha earns 0.04% a day on average with a daily standard deviation of 0.5%. Then
0.04 / 0.5 = 0.08 per day, and multiplying by the square root of 252 trading days (about 15.87) gives an annual Sharpe of about 1.27.
Turnover is the share of the book traded each day. At 40% turnover on a $10 million book you trade $4 million a day, so trading costs
grow with it.
"""),
        ("Software engineers own the hand-offs", """
Four kinds of engineering work sit around the formula. Data engineers ingest vendor files and keep a clean history. Platform engineers
build the simulator and the operators researchers call. Infrastructure engineers run the compute clusters. Trading-technology engineers
turn target positions into orders and check risk before anything reaches an exchange.

Suppose 1,000 researchers each run 100 simulations a day over 3,000 stocks and 10 years, which is about
2,520 trading days. One simulation evaluates 3,000 × 2,520 = 7.56 million stock-days. One hundred thousand simulations evaluate
756 billion stock-days every day. So a senior engineer at a firm like this is judged on four things: time correctness, reproducible
results, throughput at that scale, and catching bad data before it reaches a simulation.
"""),
    ],
    "small_case": """
Take three stocks and an alpha that buys yesterday's losers: <code>rank(-ts_delta(close, 1))</code>. On day 1 the closes are A = 50,
B = 20, C = 10. On day 2 they are A = 49, B = 21, C = 10.5. So the one-day changes are A = 49 - 50 = -1, B = 21 - 20 = +1, and C = 10.5 - 10 = +0.5.

The minus sign flips them to A = +1, B = -1, C = -0.5. Ranking three values gives 0, 0.5, and 1, so A gets 1, C gets 0.5, and B gets 0.
Subtracting the average rank, 0.5, leaves A = +0.5, C = 0, B = -0.5. Those already sum to 1 in absolute value, so they are the weights:
you hold half the book long in A and half short in B.

With delay 1, these weights trade on day 3, after the day 2 closes are known. Suppose day 3 returns are A = +2%, B = +1%, C = -1%. The
profit is 0.5 × 2% + (-0.5) × 1% + 0 × (-1%) = 1% - 0.5% = 0.5% of the book. On a $10 million book that is $50,000. C's loss does not
touch you, because its weight was zero.
""",
    "campus": (
        "In your first weeks on a research platform team, a ticket like this lands on you: simulations for 40 researchers changed overnight "
        "and nobody changed any code. You trace one simulation back through the stages and find that a vendor re-sent two months of prices "
        "with a corrected split factor. The simulator was fine; the history under it moved. Because you know the whole path, you find that "
        "in an hour, and you can tell the 40 researchers exactly which dates changed."
    ),
    "boundary": (
        "The five-stage picture fits a firm that trades once or a few times a day. A high-frequency market maker squeezes the stages into "
        "one process that reacts to each market event in microseconds, and it simulates later from a recording. There, store-then-trade "
        "becomes react-then-record, which Track 3 covers."
    ),
    "trap": """
The tempting belief is that a simulation's Sharpe ratio belongs to the formula. Researchers say "my alpha has a Sharpe of 2", and that
phrasing hides the data version and the settings that produced the number.

Suppose you run <code>rank(-ts_delta(close, 5))</code> with delay 0, which lets each day's position use that same
day's close. You get a Sharpe of 2.4. With delay 1, the same formula on the same data gives 1.1. Nothing about the idea changed; the first
run let positions trade at a price nobody had yet when they had to decide.

The repair is to report a simulation as a formula plus a data snapshot plus its settings, every time: "rank(-ts_delta(close, 5)), prices as
of 2024-06-01, delay 1, US top 3,000, market-neutral, 5 bps cost." When two results disagree, you then compare those parts one at a time.
""",
    "moves": [
        ("ask-what-was-knowable",
         "When you review any stage, ask what was knowable at that stage's decision time. In the small case the day 3 trade uses day 2 closes, "
         "which existed by 4 p.m. on day 2. If the simulator let day 3's trade use day 3's close, you would be earning money from prices "
         "nobody had yet."),
    ],
    "recall": [
        "Name the five stages in order and one thing that can go wrong at each.",
        "Why does a delay-1 simulation set day 3 positions from day 2 closes?",
        "Besides the formula, which three settings change a simulation's Sharpe ratio?",
    ],
    "show": (
        "Pick a signal idea you have heard of, such as buying stocks that fell last week. Write it as a one-line formula, list the data "
        "fields it needs, write down when each field becomes available, and name the first day a simulation may trade on it. Then find one "
        "way the data could make the result wrong and say which stage should catch it."
    ),
    "practice": {
        "worked": """
Four stocks have these five-day price changes: W = -3, X = +2, Y = -1, Z = +4. The alpha is <code>rank(-ts_delta(close, 5))</code>.

Flip the signs: W = 3, X = -2, Y = 1, Z = -4. Ranking four values gives 0, 1/3, 2/3, and 1, so W = 1, Y = 2/3, X = 1/3, Z = 0.
Subtract the mean rank of 0.5: W = +0.5, Y = +0.167, X = -0.167, Z = -0.5. The absolute values sum to 1.333, so divide each by 1.333:
W = +0.375, Y = +0.125, X = -0.125, Z = -0.375.

Next day's returns are W = +1%, X = 0%, Y = +2%, Z = -1%. Profit is 0.375 × 1 + 0.125 × 2 + (-0.125) × 0 + (-0.375) × (-1)
= 0.375 + 0.25 + 0 + 0.375 = 1.0% of the book. The short in Z made money because Z fell.
""",
        "faded": {
            "prompt": """
Three stocks have five-day changes P = +5, Q = -5, R = 0, and next-day returns P = -1%, Q = +3%, R = 0%. Use the same alpha.
The flipped scores are P = -5, Q = +5, R = 0, so the ranks are Q = 1, R = 0.5, P = 0. Finish the weights and the profit yourself
before you open the solution.
""",
            "solution": """
Subtract the mean rank of 0.5: Q = +0.5, R = 0, P = -0.5. The absolute values already sum to 1, so those are the weights.
Profit = 0.5 × 3% + 0 × 0% + (-0.5) × (-1%) = 1.5% + 0.5% = 2.0% of the book. You were long the stock that rose and short the stock that fell.
""",
        },
        "independent": {
            "prompt": """
A researcher shows you two runs of the same alpha: Sharpe 2.4 with delay 0 and Sharpe 1.1 with delay 1. Write three or four sentences
saying which number you would show a portfolio manager, why, and one more check you would run before trusting either.
""",
            "model": """
Show the delay-1 result, because only delay 1 matches what the firm can trade: positions set from prices known before the decision.
The drop from 2.4 to 1.1 says much of the delay-0 profit came from same-day prices, which is lookahead. Before trusting 1.1, rerun it
with trading costs charged on turnover, because a high-turnover alpha can lose most of its Sharpe to costs. A good answer names the
lookahead and one further check; an answer that picks 2.4 because it is higher misses the point of delay.
""",
        },
        "transfer": {
            "prompt": """
A crypto exchange trades 24 hours a day, every day, and has no closing auction. Describe how you would define "close" and "delay 1"
for an alpha that ranks 200 coins once a day.
""",
            "model": """
Pick a fixed snapshot time, for example 00:00 UTC, and call the last trade price before it the daily close. Delay 1 then means positions
set after the 00:00 snapshot use only data up to that snapshot, and trade during the following day. Weekends count as trading days, so a
year has 365 of them, and the Sharpe ratio scales by the square root of 365 instead of 252. A good answer keeps the rule
"inputs must exist before the decision" and changes only the clock it is measured on.
""",
        },
    },
    "quizzes": [
        {
            "q": "A delay-1 simulation sets Wednesday's positions. Which closing prices may those positions use?",
            "options": [
                "Closes through Tuesday, because Wednesday's close does not exist until Wednesday's trading ends.",
                "Closes through Wednesday, because the simulation runs overnight after every price is known.",
                "Closes through Monday, because delay 1 means skipping one whole trading day of prices.",
            ],
            "correct": 0,
            "explain": "Delay 1 means the decision for a day uses data up to the previous day's close, so Wednesday uses Tuesday. The tempting second option confuses when the simulation runs with when the decision it models was made: running overnight does not let a historical Wednesday trade see Wednesday's close.",
        },
        {
            "q": "In the three-stock small case, why did stock C end up with zero weight?",
            "options": [
                "Its rank equalled the average rank, so subtracting the mean left nothing to hold.",
                "Its price change was positive, so the flipped signal ruled it out of the book.",
                "Its price was the lowest, so the scaling step shrank its position down to nothing.",
            ],
            "correct": 0,
            "explain": "C ranked 0.5 and the average rank was 0.5, so demeaning gave 0. A positive price change alone does not exclude a stock: B also rose, ranked lowest, and ended up short. Price level plays no part in a rank.",
        },
        {
            "q": "An alpha earns 0.05% a day on average with a daily standard deviation of 1.0%. What is its annual Sharpe ratio?",
            "options": [
                "About 0.79, since 0.05 / 1.0 = 0.05 and 0.05 × 15.87 = 0.79.",
                "About 0.05, since 0.05 / 1.0 = 0.05 and that ratio is already annual.",
                "About 12.6, since 0.05 / 1.0 = 0.05 and 0.05 × 252 = 12.6.",
            ],
            "correct": 0,
            "explain": "A daily ratio scales to a year by the square root of 252, about 15.87, because the mean grows with the number of days while the standard deviation grows with its square root. Multiplying by 252 scales both by the same amount, which overstates the Sharpe ratio sixteenfold.",
        },
        {
            "q": "Simulations for 40 researchers changed overnight and nobody changed code. Which cause fits best?",
            "options": [
                "A vendor corrected historical data, so the history under every simulation moved.",
                "The simulator drew a new random seed, so every result shifted a little overnight.",
                "The alphas were overfit, so their results drifted as the market moved overnight.",
            ],
            "correct": 0,
            "explain": "A simulation replays fixed history, so with fixed code it changes only when its inputs change, and a vendor correction is the usual input change. Daily simulations are deterministic, so a seed is unlikely; and overfitting makes live results disappoint, it does not rewrite a backtest of the past.",
        },
        {
            "q": "Why does a platform team watch turnover when researchers mostly look at the Sharpe ratio?",
            "options": [
                "Turnover sets trading cost, so a high-turnover alpha can lose its Sharpe once costs apply.",
                "Turnover counts the stocks an alpha holds, so it sets the universe the simulator must load.",
                "Turnover counts formula recomputations, so it sets how much the compute cluster will cost.",
            ],
            "correct": 0,
            "explain": "Turnover is the share of the book traded each day, and every trade pays spread and fees. An alpha that trades 80% of its book daily needs far more edge per trade than one that trades 10%. The number of stocks held and the compute schedule are separate settings.",
        },
        {
            "q": "A vendor file loads twice and both copies land in the store. What does an alpha built on daily volume see?",
            "options": [
                "Summed fields such as daily volume double, so ranks built on volume can shift.",
                "Nothing changes, because a rank keeps only the order and duplicates keep the order.",
                "The simulation stops, because the platform rejects any day with two rows per stock.",
            ],
            "correct": 0,
            "explain": "If the duplicate covers only some stocks, their volume doubles while others stay the same, so the order changes and so do the ranks. A rank ignores scale only when every value is scaled equally. Unless someone built a uniqueness check, nothing stops the load.",
        },
    ],
    "build": {
        "goal": "A short Python script that runs all five stages on fake data and proves its positions never see the future.",
        "steps": [
            "Generate daily closes for 10 stocks over 60 days with a seeded random walk, so every run is the same.",
            "Compute <code>-ts_delta(close, 5)</code>, rank it across stocks each day, demean it, and scale it so absolute weights sum to 1.",
            "Apply delay 1 by shifting weights one day, then compute daily profit as the sum of weight times next-day return, and the Sharpe ratio.",
            "Write a test that changes every price on day 30 and asserts that the weights for day 30 do not change.",
        ],
        "check": "your test passes with delay 1 and fails when you set delay to 0, which proves the test can see lookahead.",
        "stretch": "charge 5 basis points per side on each day's traded value (turnover times book) and report how far the Sharpe ratio falls.",
        "mine": (
            "Replace the fake prices with two years of real daily closes for 20 stocks you follow, from any free export you can get. "
            "Run the alpha with delay 0 and delay 1, and write one paragraph explaining the gap to a teammate who has not taken this course."
        ),
        "rubric": [
            ("Positions use only past prices", "The day-30 test passes with delay 1 and fails with delay 0."),
            ("Weights are well formed", "Each day's weights sum to 0 and their absolute values sum to 1."),
            ("The Sharpe ratio is computed correctly", "You divide mean by standard deviation and multiply by the square root of 252."),
            ("The write-up names the cause", "Your paragraph says the delay-0 gain came from same-day prices."),
        ],
        "threshold": "all four rows pass. The first row is not optional, because it is the one that protects real money.",
        "weak": "a script that prints a Sharpe ratio of 3 on random prices with no test, which is almost certainly lookahead.",
        "repair": "if the day-30 test fails with delay 1, redo the small case on this page by hand and compare each day's weights with your code before moving on.",
    },
    "glossary": [
        ("Alpha", "A formula that scores stocks each day, so a portfolio can buy the high scores and sell the low ones."),
        ("Universe", "The set of stocks a simulation may hold on a given day, such as the 3,000 most traded US stocks."),
        ("Delay", "How many days pass between the data a position uses and the day it trades. Delay 1 uses yesterday's close."),
        ("Sharpe ratio", "Average daily return divided by its standard deviation, times the square root of 252 to make it yearly."),
        ("Turnover", "The share of the portfolio's value traded each day. Higher turnover means higher trading costs."),
        ("Neutralization", "Subtracting a shared part of the signal, such as the market average, so the alpha bets only on differences between stocks."),
    ],
}

MODULE["deeper"] = [
    ("The stages, one at a time", r"""
A research platform has six stages, and each one has a contract with the next. Ingestion pulls vendor files and checks that they
arrived complete. Normalization maps every vendor's identifiers onto one internal id and applies corporate actions. The feature
layer computes fields such as returns, volume averages, and sector labels. The simulator evaluates alphas over history. Portfolio
construction combines many alphas into one target book under risk limits. Execution turns the change in target positions into orders.

Write down, for each stage, what goes in, what comes out, and what "done" means. For ingestion, "done" might mean the file's row
count matches the vendor's manifest, every required column is present, and the file's checksum was recorded. For the feature layer
it might mean every field for date D was written with an <code>available_at</code> no later than the time the simulator is allowed
to read it. These contracts are where most production bugs live, because each team tests its own stage and assumes the one before
it behaved.

A useful habit is to give every stage's output a version. If the feature layer writes <code>features/v=2024-06-03T02:10Z/</code>
instead of overwriting <code>features/latest/</code>, a simulation can record exactly which inputs it used, and you can rerun it
next year and get the same answer.
"""),
    ("Identifiers and the security master", r"""
Tickers are labels, and labels change. Facebook's shares traded as <code>FB</code> until June 2022 and as <code>META</code> after.
A ticker can also be reused: once a company delists, the exchange may hand its symbol to a different firm years later. If your
history is keyed by ticker, a join can splice two unrelated companies into one price series, and the alpha will "trade" a return
that never existed.

The fix is a security master: a table that gives each instrument a permanent internal id and records every external identifier it
had, with the dates each one was valid. Vendors use CUSIP, ISIN, SEDOL, FIGI, and their own codes, and they do not agree on when a
change took effect. A row in the master looks like this:

```text
internal_id  id_type  id_value  valid_from   valid_to
100231       ticker   FB        2012-05-18   2022-06-08
100231       ticker   META      2022-06-09   9999-12-31
100231       isin     US30303M1027  2012-05-18   9999-12-31
```

Every vendor file is mapped to <code>internal_id</code> using the identifier that was valid on the file's date. Raise an error
on an unmapped identifier. Dropping the row silently removes a stock from the universe on the day it matters.
"""),
    ("Corporate actions and adjusted prices", r"""
On 31 August 2020 Apple split its stock four for one. The close the day before was about $500 and the next day's open was about
$127. Nothing bad happened to Apple, but a raw price series shows a 75% crash. An alpha that buys losers would buy Apple heavily
on that day and record a fake gain.

Platforms handle this with an adjustment factor per stock per day. For a four for one split, every price before the split is
divided by 4 and every share count before it is multiplied by 4, so the series is continuous. Cash dividends get a smaller factor:
a $1 dividend on a $100 stock scales earlier prices by (100 - 1) / 100 = 0.99, so the total return series does not show a drop on
the ex-dividend date.

Store raw prices and factors separately and adjust when you read. If you store only adjusted prices, every new split rewrites all
earlier history, and a simulation run last month no longer matches one run today.

```python
def adjusted(raw: list[float], factor_after: list[float]) -> list[float]:
    # factor_after[i] is the product of all split and dividend factors
    # that take effect after day i. The last day's factor is 1.0.
    return [p * f for p, f in zip(raw, factor_after)]

raw = [500.0, 127.0, 129.0]        # split takes effect on day 1
factor_after = [0.25, 1.0, 1.0]
print(adjusted(raw, factor_after))  # [125.0, 127.0, 129.0]
```
"""),
    ("Survivorship and the universe", r"""
Suppose you build your universe from the stocks in today's index and run a ten-year simulation. Every stock you test survived ten
years, because the ones that went bankrupt or were dropped from the index are missing. Survivors did better on average than the
stocks that left, so the simulation looks better than any real portfolio could have done. This is survivorship bias.

The fix is a point-in-time universe: for each date, the set of stocks that were eligible on that date, using only data known then.
Store it as rows of <code>(date, internal_id)</code> or as membership intervals. Delisted stocks stay in the price history up to
their last trading day, with a final return that includes the delisting. A stock that leaves at $0.40 after a bankruptcy must show
that loss, or every strategy that held it looks safer than it was.

A quick test for your own platform: count the stocks in the universe for each year. If the count is flat at exactly 3,000 but the
list of names in 2015 matches the list in 2025, you are reading today's membership for every date.
"""),
    ("Costs, turnover, and capacity", r"""
A simulation that ignores trading costs overstates profit, and the error grows with turnover. A rough cost per trade is half the
bid-ask spread plus a market impact term. A common rule of thumb models impact as the stock's daily volatility times the square
root of the share of daily volume you trade.

Work one case. A stock has a spread of 4 basis points, so half the spread is 2 bps. Its daily volatility is 2%. You trade 1% of its
daily volume, and the square root of 0.01 is 0.1, so impact is about 2% × 0.1 = 0.2%, or 20 bps. Total cost is about 22 bps for that
trade. At 40% daily turnover, the book pays about 0.4 × 22 = 8.8 bps a day, which wipes out an alpha that earns 4 bps a day before
costs.

The square root also explains capacity. Doubling the book doubles your share of volume, and impact grows by the square root of 2,
about 1.41 times. So an alpha with a high Sharpe at $10 million can lose money at $1 billion. When a researcher asks why their result
changed after costs were turned on, start by printing turnover and the average share of volume per trade.
"""),
]

MODULE["interview"] = [
    ("Walk me through the path from a vendor price file to a position. Where would you put checks?", r"""
Name the stages in order: ingestion, normalization to internal ids, corporate action adjustment, features, simulation, portfolio
construction, execution. Put a check at each hand-off. At ingestion, compare row counts and checksums with the vendor's manifest
and reject partial files. At normalization, fail on unmapped identifiers. At the feature layer, assert every row's
<code>available_at</code> is no later than its allowed read time. Before execution, run risk limits on the target book. A strong
answer also says who gets paged for each check and whether the failure stops the pipeline or only flags the row.
"""),
    ("A researcher's alpha went from Sharpe 2.0 to 0.5 after a platform release. How do you find out why?", r"""
Rerun the alpha on the old and new platform versions with the same data snapshot and settings, so only code changed. If the
results match, the data changed: diff the two snapshots for the fields the alpha reads. If they differ, bisect the releases between
the two versions. Compare daily P&L series and find the first day they diverge, then print the inputs for that day and a few
stocks. Often the old version had a leak and the new one fixed it, so be ready to tell the researcher that 2.0 was never real.
"""),
    ("Why do you need a security master if every vendor already gives you a ticker?", r"""
Tickers change and get reused, and vendors disagree on identifiers and change dates. Keying history by ticker splices companies
together or drops them on rename days. A security master gives each instrument one permanent id with dated mappings to every
external id, so joins across vendors and across years stay correct. Mention the FB to META rename and the rule that an unmapped id
raises an error.
"""),
    ("How would you make a simulation result reproducible a year later?", r"""
Record four things with every result: the data snapshot id, the code version, the full settings, and the random seed if any. Store
raw data and adjustment factors as immutable versions instead of overwriting them. Derive a cache key by hashing the alpha text,
settings, and snapshot id, so the same request returns the same stored result. Then a rerun a year later reads the same inputs and
gets the same numbers, and any difference points at a specific changed input.
"""),
]

MODULE["deeper"].append(("From scores to weights: ranking and neutralization", r"""
An alpha's raw output is a score per stock per day, and the scores have no units. One alpha might output values between 0 and 1, another
between -500 and 300. Before the simulator can hold positions, it turns scores into weights, and the usual steps are rank, neutralize,
and scale.

```python
import pandas as pd

def to_weights(alpha: pd.Series, group: pd.Series) -> pd.Series:
    ranked = alpha.rank(pct=True)                        # 0 to 1, ties share a rank
    neutral = ranked - ranked.groupby(group).transform("mean")
    return neutral / neutral.abs().sum()                 # gross exposure of 1
```

Take four stocks on one day: AAA and BBB in tech with scores 0.9 and 0.1, CCC and DDD in banks with 0.5 and 0.4. The ranks are 1.0,
0.25, 0.75, and 0.5. Both groups have a mean rank of 0.625, so the neutral values are +0.375 and -0.375 in tech, +0.125 and -0.125 in
banks. Their absolute values already sum to 1, so those are the weights. Each group's weights sum to zero, which means a day when all
tech stocks rise 3% adds nothing to P&L. The book only makes money if AAA beats BBB or CCC beats DDD.

Ranking throws away the size of a score and keeps its order, so one wild value cannot put half the book in one stock. Neutralization
removes the part of the return that the whole group shares. Scaling to a fixed gross makes alphas comparable and makes the simulated
book a known size. As the engineer, check the edge cases: a group with one stock gets a weight of zero, a stock with a missing score
must drop out before ranking, and a day with no valid scores must produce no positions instead of a division by zero.
"""))

MODULE["interview"].append(("What does neutralizing an alpha by industry do to its weights, and why would a researcher want it?", r"""
It subtracts each industry's average score, or average rank, from every stock in that industry, so the weights inside each industry
sum to zero. The book is then long the stocks the alpha likes most within each industry and short the ones it likes least. A move
that lifts a whole industry adds nothing to P&L, so what remains is the alpha's skill at picking stocks within an industry. Mention
the edge cases: an industry with one stock gets zero weight, and the grouping must use the industry as of that day.
"""))
