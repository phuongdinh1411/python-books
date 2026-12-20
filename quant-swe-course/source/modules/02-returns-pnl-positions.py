MODULE = {
    "id": "02-returns-pnl-positions",
    "lede": "Turn a list of fills into a position, a profit number, and a return, without the sign errors and double counts that break real reports.",
    "diagram": {
        "alt": "A bar split into realized profit of 600, unrealized profit of 150, and fees of 3, totalling 747.",
        "figcaption": "The trading day's total P&L of $747 splits into $600 locked in by the sale, $150 on the shares still held, minus $3 of fees.",
        "spec": {
            "archetype": "stack",
            "title": "Where the day's $747 came from",
            "segments": [
                {"label": "Realized 600", "frac": 0.78},
                {"label": "Unrealized 150", "frac": 0.19},
                {"label": "Fees -3", "frac": 0.03},
            ],
            "totalLabel": "Total P&L = 600 + 150 - 3 = 747",
            "caption": "Buy 100 at 50, buy 100 at 52, sell 150 at 55, mark the last 50 at 54.",
        },
    },
    "example": (
        "Suppose you buy 100 shares at $50 and another 100 at $52, then sell 150 at $55. The price closes at $54. You still hold 50 shares, "
        "you have locked in some profit on the 150 you sold, and the 50 you kept have gained value you have not yet collected. A daily P&L "
        "report has to show both parts, and it has to get the sign of every quantity right."
    ),
    "metaphor": (
        "A position works like a bank account kept in shares instead of dollars. Every buy is a deposit and every sell is a withdrawal, so "
        "the balance is the running sum of signed amounts. The average cost is what each share in the account cost you on average, and the "
        "account's value moves every day with the share price, whether or not you touch it."
    ),
    "test": (
        "Change one condition: the last fill is a sale of 250 shares at $55 instead of 150. Predict the final position, the realized profit, "
        "and the average cost of whatever you hold afterwards, before you work it through."
    ),
    "grid": [
        ("How much did I make today, and on what?",
         ["Profit comes from closed trades and from shares still held.",
          "A report that shows one number hides which part is real cash."]),
        ("Keep a signed position and an average cost per share.",
         ["Buys add to the position and sells subtract from it.",
          "Selling locks in profit against the average cost of what you held."]),
        ("Fills, a signed position, an average cost, a mark price, and fees.",
         ["A fill has a side, a quantity, a price, and a unique id.",
          "The mark price values whatever position remains at day's end."]),
        ("Total P&L equals cash flow plus position times mark, minus fees.",
         ["Compute <code>-sum(qty * price) + position * mark - fees</code> and compare it with your report.",
          "If the two numbers disagree, the accounting code has a bug."]),
        ("Buy 100 at 50, sell 100 at 53, pay $2 in fees.",
         ["Realized profit is (53 - 50) × 100 = $300.",
          "Total P&L is 300 - 2 = $298, with nothing left to mark."]),
        ("Average cost breaks down when the position flips through zero.",
         ["Selling more than you hold closes the long and opens a short.",
          "The new short needs a fresh average cost at the sale price."]),
    ],
    "teach_back": (
        "You keep one signed number per stock, the position, where buys add and sells subtract. You also keep the average price you paid for "
        "the shares you hold. When you sell, the profit on those shares is the sale price minus the average cost, times the shares sold, and "
        "that part is realized. The shares you still hold are marked at today's price, which gives the unrealized part. Add them, take off fees, "
        "and you have the day's P&L. For example, 50 shares held at an average of $51 and marked at $54 carry $150 of unrealized profit. The "
        "method needs care when a sale is bigger than the position, because then you have flipped from long to short."
    ),
    "core": [
        ("Signed positions and average cost", """
Store quantities with a sign: buys are positive and sells are negative. Your position is then the sum of all signed fill quantities, so
+100, +100, and -150 give a position of +50. A separate side field plus an always-positive quantity invites a bug where someone forgets to
flip the sign, and a short position of 500 turns into a long one in the report.

Average cost is the money you paid divided by the shares you hold. After buying 100 at $50 and 100 at $52, you paid 5,000 + 5,200 = $10,200
for 200 shares, so the average is 10,200 / 200 = $51. Selling does not change the average cost of the shares you keep; it only reduces how
many you hold. Buying more at a new price moves the average toward that price.
"""),
        ("Realized and unrealized profit", """
Realized profit is locked in by a sale. Selling 150 shares at $55 when your average cost is $51 realizes (55 - 51) × 150 = $600, and that
amount no longer depends on where the price goes next. Unrealized profit belongs to the shares you still hold: 50 shares marked at $54
carry (54 - 51) × 50 = $150, and that part changes every time the price moves.

Fees and commissions come off the total. With $1 per fill on three fills, the day's P&L is 600 + 150 - 3 = $747. So you can check your code
another way: cash flow is -5,000 - 5,200 + 8,250 = -$1,950, the remaining position is worth 50 × 54 = $2,700, and -1,950 + 2,700 - 3 = $747.
The two methods must agree on every fill sequence, which makes the cash-flow formula a cheap test oracle for any accounting code.
"""),
        ("Simple returns and log returns", """
A simple return is the end price divided by the start price, minus one: going from $50 to $55 is 55 / 50 - 1 = 10%. Simple returns of
different stocks average correctly across a portfolio, so a book that is half in a stock up 10% and half in one down 2% returns
0.5 × 10% + 0.5 × (-2%) = 4%.

Simple returns do not add over time. A gain of 10% followed by a loss of 10% leaves you with 1.10 × 0.90 = 0.99, a 1% loss, not zero.
The log return, the natural log of end over start, fixes that: ln(1.10) + ln(0.90) = 0.0953 - 0.1054 = -0.0101, which equals ln(0.99).
So research code uses log returns to sum over days and simple returns to combine across stocks, and it converts between them with
<code>exp</code> and <code>log</code>.
"""),
    ],
    "small_case": """
Work the example fill by fill. Start flat, with a position of 0.

Buy 100 at $50: position +100, cost $5,000, average $50. Buy 100 at $52: position +200, cost 5,000 + 5,200 = $10,200, average $51.
Sell 150 at $55: realized (55 - 51) × 150 = $600; position 200 - 150 = +50; the average stays $51.

At the close the price is $54, so unrealized is (54 - 51) × 50 = $150. Fees are $1 per fill, $3 in total. The day's P&L is
600 + 150 - 3 = $747.

Now add one more fill to see a flip: sell 100 at $56. The first 50 shares close the long and realize (56 - 51) × 50 = $250. The other 50
open a short, so the position is -50 with a new average cost of $56. If the price then rises to $57, that short loses (56 - 57) × 50 = -$50.
""",
    "campus": (
        "A portfolio manager says the daily P&L report shows $1.2 million for a strategy that the risk system says made $600,000. You compare "
        "fill counts and find the report reads from a table that loaded the morning's execution file twice after a network retry. Every fill "
        "appears two times, so positions and realized profit doubled. A unique key on venue plus execution id would have rejected the second copy."
    ),
    "boundary": (
        "Average cost is one accounting method. Tax and some regulatory reports use first-in, first-out lots, which give a different realized "
        "figure for the same fills while the total P&L stays the same, so always say which method a report uses."
    ),
    "trap": """
The tempting mistake is to add simple returns over time, so a 10% gain and a 10% loss look like a wash. It feels right because returns
are percentages, and adding percentages works for small numbers.

Try it on a bigger swing. A stock goes from $100 to $50, a -50% return, then from $50 to $75, a +50% return. The sum is zero, but you
are down 25%, because 0.50 × 1.50 = 0.75. A report that adds simple returns over a year can show a flat strategy that lost a quarter of
its money.

The repair is to compound: multiply (1 + r) across periods and subtract one at the end, or sum log returns and take <code>exp</code>.
Write a test that feeds a -50% day and a +50% day and asserts the answer is -25%.
""",
    "moves": [
        ("decide-what-is-unique",
         "Before computing any position, decide what makes a fill unique. The real-world thing is one execution at one venue, so the key is "
         "venue plus execution id, and any second row with the same key is a resend to drop. That one decision prevents the doubled report "
         "in the scene above."),
    ],
    "recall": [
        "Compute the average cost after buying 300 at $20 and 100 at $24.",
        "Why does selling shares not change the average cost of the shares you keep?",
        "Why do log returns add over time when simple returns do not?",
    ],
    "show": (
        "Write five fills of your own that include a flip from long to short. Compute the position, average cost, realized and unrealized profit "
        "after each fill, then check the final total with the cash-flow formula. If the two totals disagree, find the fill where they split."
    ),
    "practice": {
        "worked": """
Fills: buy 300 at $20, buy 100 at $24, sell 200 at $25; close at $23; no fees. Average after buys = (6,000 + 2,400) / 400 = $21.
Realized = (25 - 21) × 200 = $800. Position = +200. Unrealized = (23 - 21) × 200 = $400. Total = $1,200.
Cash-flow check: -6,000 - 2,400 + 5,000 + 200 × 23 = -3,400 + 4,600 = $1,200.
""",
        "faded": {
            "prompt": """
Fills: sell short 100 at $40, sell short 100 at $38, buy 150 at $35; close at $36. Short positions are negative, so after the two sales the
position is -200 at an average of $39. Finish the realized and unrealized profit, then check with cash flow.
""",
            "solution": """
Buying 150 closes part of the short: realized = (39 - 35) × 150 = $600, because you sold at an average of 39 and bought back at 35.
Position = -50. Unrealized = (39 - 36) × 50 = $150. Total = $750. Cash flow: +4,000 + 3,800 - 5,250 = $2,550, and the position is worth
-50 × 36 = -$1,800, so 2,550 - 1,800 = $750.
""",
        },
        "independent": {
            "prompt": """
A strategy returns +4%, -3%, +2%, and -1% on four days. Compute the true four-day return and the sum of the daily returns. Say why they differ.
""",
            "model": """
Compound: 1.04 × 0.97 × 1.02 × 0.99 = 1.0187, so the true return is about +1.87%. The sum is 4 - 3 + 2 - 1 = +2.00%. They differ because each
day's return applies to a balance changed by earlier days. A good answer shows the product and names compounding as the reason.
""",
        },
        "transfer": {
            "prompt": """
A crypto desk holds Bitcoin and pays a funding fee every eight hours on its open position. Describe how you would include that fee in a daily
P&L report built with the method on this page.
""",
            "model": """
Treat each funding payment as a cash flow with its own timestamp, like a fee, and subtract it from the total; it does not change the position
or the average cost. The cash-flow check still holds if you include funding in the cash column. A good answer keeps realized, unrealized, and
fees separate and puts funding next to fees.
""",
        },
    },
    "quizzes": [
        {
            "q": "You buy 100 at $50 and 100 at $52, then sell 150 at $55. What is the average cost of the 50 shares you still hold?",
            "options": [
                "$51, because selling reduces the share count without changing the average cost.",
                "$52, because the shares sold first are the cheapest ones bought at $50.",
                "$55, because the sale resets the average to the most recent fill price.",
            ],
            "correct": 0,
            "explain": "Under average cost, every share you hold cost the same average amount, $10,200 / 200 = $51, and a sale removes shares at that average. Treating the $50 shares as sold first is the first-in, first-out method, a different convention. A sale never resets the average of what remains.",
        },
        {
            "q": "A report adds daily simple returns of -50% and +50% and shows zero. What did the strategy do over the two days?",
            "options": [
                "It lost 25%, because 0.50 × 1.50 = 0.75 of the starting value is left.",
                "It broke even, because the gain on day two cancels the loss on day one.",
                "It gained 25%, because the second day's gain applies to a larger base.",
            ],
            "correct": 0,
            "explain": "Returns compound: the +50% applies to the halved balance, so 100 becomes 50 and then 75. Adding percentages works only when they are small. The gain applies to a smaller base, not a larger one, which is why the third option fails.",
        },
        {
            "q": "Your accounting code reports $900 of P&L. The cash-flow formula gives $747 on the same fills. What should you conclude?",
            "options": [
                "The accounting code has a bug, since both methods must agree on any sequence of fills.",
                "The cash-flow formula is wrong, since it ignores the average cost of the open position.",
                "Both are correct, since they measure realized and unrealized profit in different ways.",
            ],
            "correct": 0,
            "explain": "Cash flow plus position times mark minus fees is total P&L by definition, independent of the cost method, so it is the oracle. It does not need average cost, because it values the open shares at the mark directly. The two methods measure the same total.",
        },
        {
            "q": "You hold +50 at an average of $51 and sell 100 at $56. What is your position and its average cost afterwards?",
            "options": [
                "Short 50 at $56, because the extra 50 shares open a new short at the sale price.",
                "Short 50 at $51, because the average cost carries over from the old long position.",
                "Flat at zero, because a sale larger than the position is rejected by the system.",
            ],
            "correct": 0,
            "explain": "The first 50 shares close the long, and the next 50 open a short. That short was sold at $56, so its average is $56. Carrying $51 over would mix the cost of shares you no longer hold into a new position. Brokers allow the flip unless a rule forbids short selling.",
        },
        {
            "q": "Half the book is in a stock up 10% and half in a stock down 2%. Which return does the book earn that day?",
            "options": [
                "+4%, since simple returns average across stocks by their weights.",
                "+8%, since the two stock returns add to give the book's return.",
                "+3.9%, since log returns must be used to combine any two stocks.",
            ],
            "correct": 0,
            "explain": "Across stocks on one day, simple returns combine by weight: 0.5 × 10% + 0.5 × (-2%) = 4%. Adding them ignores the weights. Log returns add over time for one asset; across assets they do not combine by weight, so they give a slightly wrong number here.",
        },
        {
            "q": "A daily P&L report doubled after the vendor resent a fill file. Which fix stops this for good?",
            "options": [
                "Make venue plus execution id unique, so a resent fill cannot be inserted twice.",
                "Delete the table and reload it each night, so stale copies never pile up there.",
                "Compare fill counts with yesterday's, and alert a person when they double up.",
            ],
            "correct": 0,
            "explain": "A uniqueness constraint on the real identity of a fill turns every resend into a no-op, whatever caused it. A nightly reload still double-counts if the source sends two copies, and a count alert catches the problem after the report is already wrong.",
        },
    ],
    "build": {
        "goal": "A Python Blotter class that applies fills, tracks position and average cost, and reports realized, unrealized, and total P&L.",
        "steps": [
            "Store each fill as (exec_id, signed_qty, price, fee) and ignore a fill whose exec_id was already applied.",
            "Update position and average cost on each fill, handling adds, reductions, exact closes, and flips through zero.",
            "Write total_pnl(mark) as realized plus unrealized minus fees, and cash_pnl(mark) from the cash-flow formula.",
            "Generate 1,000 random fill sequences with a seed and assert total_pnl equals cash_pnl to the cent for every one.",
        ],
        "check": "the random test passes, the small case gives $747 and then a short of 50 at $56, and applying a fill twice changes nothing.",
        "stretch": "add a FIFO mode with a deque of lots and assert that its total P&L matches average cost while its realized P&L differs.",
        "mine": (
            "Export your own trades from a brokerage account, or invent ten realistic ones for a stock you follow. Run them through your Blotter "
            "and write a short note comparing its realized profit with what the broker reports, and explain any gap."
        ),
        "rubric": [
            ("Signs are right", "Sells reduce the position, and a short position is negative everywhere."),
            ("Flips are handled", "A sale bigger than the position opens a short at the sale price."),
            ("The oracle agrees", "total_pnl equals cash_pnl on all 1,000 random sequences."),
            ("Resends are ignored", "Applying the same exec_id twice leaves every number unchanged."),
        ],
        "threshold": "all four rows pass. The oracle row is the one that proves the others, so do not skip it.",
        "weak": "code that tracks position and average cost but computes P&L only on closed trades, so a day with no sales shows zero.",
        "repair": "if the oracle disagrees, print both totals after each fill of the failing sequence, find the first fill where they split, and redo that fill by hand.",
    },
    "glossary": [
        ("Position", "The signed number of shares you hold: positive for long, negative for short."),
        ("Average cost", "The money paid for the shares you hold, divided by how many you hold."),
        ("Realized P&L", "Profit or loss locked in by closing shares, measured against their average cost."),
        ("Unrealized P&L", "Profit or loss on shares still held, measured at today's mark price."),
        ("Mark-to-market", "Valuing a position at the current market price, every day, whether or not you trade."),
        ("Log return", "The natural log of end price over start price. Log returns add up over time."),
    ],
}

MODULE["deeper"] = [
    ("First-in, first-out lots", r"""
Average cost blends every share into one price. First-in, first-out (FIFO) keeps each buy as its own lot and closes the oldest lot
first. Run the page's example under FIFO. You hold a lot of 100 at $50 and a lot of 100 at $52. Selling 150 at $55 closes all of the
first lot, (55 - 50) × 100 = $500, and 50 shares of the second, (55 - 52) × 50 = $150. Realized profit is $650 instead of $600.
The 50 shares left cost $52, so unrealized profit at a $54 mark is (54 - 52) × 50 = $100 instead of $150.

Total P&L is 650 + 100 - 3 = $747 under both methods. Only the split between realized and unrealized changes. That gives you a second
test oracle: any two cost methods must agree on total P&L for every fill sequence.

```python
from collections import deque

def fifo_sell(lots: deque, qty: int, price: float) -> float:
    # lots holds [shares, cost] pairs, oldest on the left.
    realized = 0.0
    while qty > 0:
        shares, cost = lots[0]
        take = min(shares, qty)
        realized += (price - cost) * take
        qty -= take
        if take == shares:
            lots.popleft()
        else:
            lots[0][0] -= take
    return realized

lots = deque([[100, 50.0], [100, 52.0]])
print(fifo_sell(lots, 150, 55.0), list(lots))  # 650.0 [[50, 52.0]]
```

This sketch handles a long position only. A full version also handles a sale bigger than every lot, which opens a short lot at the
sale price, the same flip you saw with average cost.
"""),
    ("P&L in more than one currency", r"""
A US fund that holds a Tokyo stock earns or loses money from two sources: the stock's yen price and the dollar value of the yen.
Suppose you hold 1,000 shares at ¥2,000, so the position is worth ¥2,000,000. At 150 yen per dollar that is $13,333.33.

The yen weakens to 155 per dollar while the price stays at ¥2,000. The position is now worth 2,000,000 / 155 = $12,903.23, a loss of
$430.10 with no change in the stock. Then the price rises to ¥2,100, and the position is worth 2,100,000 / 155 = $13,548.39. Total
P&L in dollars is 13,548.39 - 13,333.33 = $215.06.

Reports split that number so each desk can see its part. The local part is the ¥100,000 price gain converted at the new rate, which is
$645.16. The currency part is the starting value revalued at the new rate, which is -$430.10. They sum to $215.06. Store prices in the
instrument's own currency and keep FX rates as a separate dated series. A table that stores prices already converted to dollars
cannot answer "how much of this loss came from the yen?" and has to be rebuilt each time a rate is corrected.
"""),
    ("Risk numbers built from returns", r"""
Volatility is the standard deviation of returns. A daily volatility of 1% scales to about 1% × √252 = 15.9% a year, because
independent daily moves add in variance, and variance grows with the number of days. The same square root turns a daily Sharpe into
an annual one.

Drawdown is the drop from the highest value reached so far. The maximum drawdown over a period is the worst such drop. Take an equity
curve of 100, 120, 90, 130, 104. The running peaks are 100, 120, 120, 130, 130, and the drops from peak are 0%, 0%, -25%, 0%, -20%.
So the maximum drawdown is -25%, even though the curve ends higher than it started. You can compute it in one pass:

```python
def max_drawdown(equity: list[float]) -> float:
    peak, worst = equity[0], 0.0
    for value in equity:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1)
    return worst

assert max_drawdown([100, 120, 90, 130, 104]) == -0.25
```

Researchers look at drawdown because two strategies with the same Sharpe can feel very different to run. One that loses 25% before
recovering may be shut down by a risk manager long before the recovery comes.
"""),
    ("Choosing the mark price", r"""
Unrealized P&L depends on the price you mark at, and there is more than one choice. The last trade price is easy to get, but for a
thinly traded stock the last trade may be from 10:02 in the morning. The midpoint of the closing bid and ask reflects where the market
stood at the close even when nothing traded. Many US and European venues run a closing auction, and its price is the official close
that indices and funds use.

Pick one rule, write it down, and apply it to every position. Mixing rules creates P&L that comes from the accounting change and not
from the market. Suppose you mark a stock at its last trade of $20.00 on Monday and at a mid of $20.15 on Tuesday. The report shows a
gain of $0.15 a share on a day the stock did not trade.

Also record the time of the mark. A price that is three days old because a vendor feed stopped is still a number, and the report will
show it without complaint. A check that flags any mark older than the latest session catches the stale feed on day one.
"""),
    ("Reconciling with the broker", r"""
Your own position table is a model of the truth. The broker or prime broker statement is what the outside world thinks you hold.
Each morning, teams compare the two by account and instrument. Any difference is a break, and each break needs a cause before trading
starts.

Most breaks have one of a few causes. A fill arrived at the broker but not in your system, often after a dropped connection. A fill
was booked to the wrong account. A split was applied on one side but not the other, so the broker shows four times your shares. A
trade on the last day of a month settles two days later, so cash and position move on different dates.

```python
def breaks(ours: dict, theirs: dict) -> dict:
    keys = ours.keys() | theirs.keys()
    return {k: (ours.get(k, 0), theirs.get(k, 0))
            for k in keys if ours.get(k, 0) != theirs.get(k, 0)}

ours = {("ACC1", 100231): 500, ("ACC1", 100877): -200}
theirs = {("ACC1", 100231): 500, ("ACC1", 100877): -100, ("ACC2", 100231): 50}
print(breaks(ours, theirs))
# {('ACC1', 100877): (-200, -100), ('ACC2', 100231): (0, 50)}
```

Notice the union of keys. A comparison that loops only over your own positions never sees a holding that exists only at the broker.
"""),
]

MODULE["interview"] = [
    ("Code a position tracker that handles a sale larger than the position.", r"""
Keep <code>position</code> and <code>avg_cost</code>. On a fill with signed quantity <code>q</code>: if the position is flat or
<code>q</code> has the same sign, update the average as a weighted mean. Otherwise the fill reduces the position. Close
<code>min(|q|, |position|)</code> shares and realize <code>(price - avg_cost) × closed × sign(position)</code>. If shares are left
over, the position flips, and the new average cost is the fill price. If the position lands at exactly zero, reset the average. State
the tests you would write: add, partial close, exact close, flip both ways, and the cash-flow oracle on random sequences.
"""),
    ("Why do researchers use log returns, and when are they the wrong choice?", r"""
Log returns add over time, so the return over a month is the sum of the daily log returns, and sums are easy to vectorize and to
aggregate. They are also close to simple returns for small moves. They are the wrong choice when you combine stocks on one day,
because a portfolio's simple return is the weighted average of its stocks' simple returns and the same is not true for log returns.
They also mislead for large moves: a stock that halves has a simple return of -50% and a log return of about -69%.
"""),
    ("Compute the maximum drawdown of an equity curve in one pass.", r"""
Track the running peak and the worst ratio of current value to peak. Each step updates the peak with <code>max</code> and the worst
drawdown with <code>min(worst, value / peak - 1)</code>. That is O(n) time and O(1) space. Mention the edge cases: an empty list, a
curve that never falls (drawdown 0), and a curve that starts at zero or goes negative, where the ratio is undefined and you report
the drop in dollars instead.
"""),
    ("The morning reconciliation shows we hold 400 more shares than the broker says. What do you check?", r"""
Look for a recent corporate action first, because a split or a stock dividend creates exactly this kind of round difference. Then
compare fills for that instrument and account from the last two sessions on both sides, matching on execution id. Check whether a
fill was booked to another account, which would show as an opposite break elsewhere. Check settlement dates around month end. Do not
adjust either side until you know the cause, and record the cause so you can add a check that catches it next time.
"""),
]

MODULE["deeper"].append(("Returns when money moves in and out", r"""
A strategy's capital changes: a team adds funds after a good quarter, or risk cuts the allocation. A return over a period with a cash
flow inside it has two honest answers, and they measure different things.

Take a month. The book starts at $100. It loses 10% in the first half, to $90. Then $90 of new capital arrives, so the book holds
$180, and it gains 5% in the second half, ending at $189.

The time-weighted return links the returns of the sub-periods between cash flows: 0.90 × 1.05 - 1 = -5.5%. It ignores how much money
was in the book, so it measures the strategy's decisions. Compare strategies and managers with this one.

The money-weighted return asks what return on the money invested explains the ending value. You put in $190 and have $189, so you lost
$1. The Modified Dietz shortcut divides the gain by the average capital, here $100 + $90 × 0.5 = $145, which gives -1 / 145 = -0.69%. The
exact internal rate of return gives almost the same figure. It is much smaller than -5.5% because most of the money arrived after the
loss. Use it to describe what the capital as a whole earned.

```python
def time_weighted(sub_period_returns: list[float]) -> float:
    growth = 1.0
    for r in sub_period_returns:
        growth *= 1 + r
    return growth - 1

def modified_dietz(start: float, end: float, flows: list[tuple[float, float]]) -> float:
    # flows: (amount, fraction of the period still left when it arrived)
    gain = end - start - sum(amount for amount, _ in flows)
    capital = start + sum(amount * left for amount, left in flows)
    return gain / capital

assert round(time_weighted([-0.10, 0.05]), 4) == -0.055
assert round(modified_dietz(100, 189, [(90, 0.5)]), 4) == -0.0069
```

For the time-weighted version you need the book's value at every cash flow, so the P&L system must mark the book at the moment
capital moves as well as at the close.
"""))

MODULE["interview"].append(("A strategy's capital doubled halfway through a losing month. Which return do you report, and why?", r"""
It depends on the question. To judge the strategy, report the time-weighted return: compound the return before the inflow with the
return after it, so the size of the inflow does not matter. To describe what the capital earned, report the money-weighted return,
for example Modified Dietz, which weights each dollar by how long it was invested. In this case the money-weighted loss is smaller,
because most of the capital arrived after the loss. Say which one you report and why, because they can differ by several points.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('01-quant-firm-pipeline',
     'A vendor file that loads twice makes every summed field count twice.',
     'One buy fill of 100 shares at $52 is stored twice. Work out what happens to the position, its average cost, and the check against the broker.',
     'The position grows by an extra 100 shares and the average cost moves toward $52, because the duplicate counts as a real purchase. Every mark-to-market P&L after that is wrong by 100 times the price move, and the cash-flow check disagrees with the broker by $5,200. The repair is the same as in module 1: a unique key on venue plus execution id, so the second copy never lands.'),
    ('01-quant-firm-pipeline',
     'A Sharpe ratio is the mean daily return over its standard deviation, scaled to a year.',
     'A research report adds daily returns across ten days, and a risk report adds daily P&L in dollars across the same days. Which one is wrong, and why does a Sharpe ratio not have that problem?',
     "Adding dollar P&L across days is correct, because dollars add. Adding simple returns over time is wrong for large moves, because returns compound: -50% then +50% leaves 75%. Module 1's Sharpe ratio uses the mean and standard deviation of daily returns, then scales by the square root of 252, so it never adds returns across time to get a total."),
]
