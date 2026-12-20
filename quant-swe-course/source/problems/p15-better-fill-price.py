PROBLEM = {
    "id": "p15-better-fill-price",
    "learner_need": "Read a fill report without assuming your limit price is the price you pay.",
    "starting_intuition": "A buy order with a $101 limit should fill at $101.",
    "prerequisite": "You can sort a short list of prices and add up quantities.",
    "hidden_concepts": ["order book", "trade at the waiting order's price", "first come, first served at one price"],
    "expert_terms": ["price improvement", "resting order", "price-time priority"],
    "artifact": "A Python function that fills one buy order against a list of sell orders and returns each fill.",
    "extends_from": "p02-list-front-slow",
    "changed_assumption": "Many orders now compete at the same price, so arrival order matters as much as the data structure that holds them.",
    "modules": ["20-orders-and-the-book", "21-matching-engine"],
    "lede": "You set a top price and paid less. Work out where the saving came from and what it tells you about how exchanges match orders.",
    "learner_need_prose": (
        "You will read fill reports every week on a trading or research platform team, and the price on them decides profit, cost "
        "estimates, and whether a simulation matches reality. If you assume every buy fills at its limit price, your cost model "
        "overstates what the firm pays, and you cannot explain the reports traders bring to you."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that a limit price is the price. You asked for $101, so you expect to pay $101 on every share, "
        "and a lower number looks like a bug or a gift."
    ),
    "prerequisite_prose": (
        "All you need is to sort a few prices from low to high and add up share counts. No finance vocabulary is required yet."
    ),
    "scenario": """
At 9:32:10 you send a buy order for 300 shares with a limit of $101.00, which means you will pay at most $101.00 a share.
Just before that, these sell orders were waiting on the exchange, each from someone else:

<div class="table-wrap"><table><thead><tr><th>Sell price</th><th>Shares</th><th>Placed at</th></tr></thead><tbody>
<tr><td>$100.50</td><td>200</td><td>9:31:02</td></tr>
<tr><td>$100.75</td><td>150</td><td>9:31:40</td></tr>
<tr><td>$101.00</td><td>400</td><td>9:30:15</td></tr>
</tbody></table></div>

Your fill report comes back: 200 shares at $100.50 and 100 shares at $100.75. You never paid $101.00 at all.
""",
    "prediction": {
        "prompt": "Before reading on, explain in a sentence or two why you paid less than $101 on all 300 shares. Then predict what you would have paid in total for 500 shares.",
        "feedback": """
The exchange fills you from the cheapest waiting sell orders first, and each fill happens at the seller's price, not at your limit.
Your limit only sets how far up the list you are willing to go.

For 500 shares you would take 200 at $100.50, all 150 at $100.75, and the remaining 150 at $101.00. That costs
200 × 100.50 + 150 × 100.75 + 150 × 101.00 = 20,100 + 15,112.50 + 15,150 = $50,362.50, or $100.725 a share on average.
If your guess said "less than $101 a share but more than before", you already have the main idea.
""",
    },
    "worked_title": "Match the order step by step",
    "worked": """
Start with your 300 shares and the cheapest waiting sell order, 200 at $100.50. Is $100.50 at or below your limit of $101.00? Yes,
so you trade. You take the smaller of what you want and what is there: min(300, 200) = 200 shares at $100.50. You still need 100.

The next cheapest is 150 at $100.75, also at or below $101.00. You take min(100, 150) = 100 shares at $100.75, and that seller keeps
50 shares waiting. You now have all 300, so matching stops. The $101.00 sellers never trade with you.

Your total cost is 200 × 100.50 + 100 × 100.75 = 20,100 + 10,075 = $30,175. At your limit you would have paid 300 × 101.00 = $30,300,
so you saved 30,300 - 30,175 = $125, an average of $100.583 a share. Notice that the order you sent never changed the prices on the
list; it only decided how many rows of the list you reached.
""",
    "expert_name": """
The sell orders that were already sitting on the exchange are called resting orders. Every trade happens at the resting order's price,
because the resting seller named that price first and you accepted it. The $125 you saved has a name too: price improvement, the gap
between your limit and the prices you got.

When two resting orders share a price, the one placed earlier fills first. Together with "best price first", this rule is called
price-time priority, and nearly every stock exchange uses it. So if a second seller had also offered 50 shares at $100.50, placed at
9:31:30, they would wait behind the 9:31:02 seller until those 200 shares were gone.
""",
    "teach_back": (
        "When you send a buy with a limit, the exchange walks up the list of resting sell orders from the cheapest, and you pay each "
        "seller's own price until your shares are filled or the next price is above your limit. So a $101 limit can fill at $100.50. "
        "The limit protects you from paying too much; it does not set what you pay. This stops being true for a market order, which "
        "has no limit and keeps walking up the list however high the prices go."
    ),
    "diagram": {
        "alt": "A table of three resting sell levels and how many shares the 300-share buy takes from each.",
        "figcaption": "The buy takes the cheapest level first, then the next, and stops once it has 300 shares. The $101.00 level never trades.",
        "spec": {
            "archetype": "matrix",
            "title": "A 300-share buy walks up the sell side",
            "rows": ["$100.50", "$100.75", "$101.00"],
            "cols": ["Resting", "You take", "Left"],
            "cells": [["200", "200", "0"], ["150", "100", "50"], ["400", "0", "400"]],
            "rowTitle": "Sell price",
            "colTitle": "Shares at each price",
            "caption": "Each fill prints at the resting price; the limit only sets where the walk must stop.",
        },
    },
    "example": (
        "Suppose your firm's cost model charges every simulated buy at its limit price. A strategy that sends 400 buy orders a day, each "
        "for 300 shares and each saving about $0.40 a share like the case above, is charged about 400 × 300 × 0.40 = $48,000 a day more "
        "than it pays. Over 252 days that is about $12 million of cost that never happened."
    ),
    "metaphor": (
        "Think of a farmers' market where every stall has a price card. You walk in willing to pay up to $5 a kilo for apples. You buy "
        "from the cheapest stall first at its $4 card price, and you only move to the $4.50 stall when the first one runs out. Your $5 "
        "budget decides where you stop, while each stall's card decides what you pay there."
    ),
    "test": (
        "Change one condition: another trader sends a buy for 150 shares at 9:32:09, one second before yours. Predict which of your 300 "
        "shares now fill at a worse price, and by how much your total changes."
    ),
    "campus": (
        "A trader forwards you a fill report and asks why the simulation said this strategy would pay $101.00 a share when it paid $100.58. "
        "You pull the book snapshot from just before the order, list the resting sell levels as in the table above, and replay the walk "
        "by hand. You find that the simulator fills every order at its limit, so you open a ticket to fill simulated orders against "
        "recorded book levels instead."
    ),
    "boundary": (
        "The walk-up-the-list picture assumes the book stands still while your order matches. In a fast market, other orders can arrive "
        "between the snapshot you read and the moment your order reaches the exchange, so the levels you planned against may be gone."
    ),
    "moves": [
        ("name-the-invariant",
         "To check your reasoning, name the rule that must hold after every match: the highest buy price waiting on the book is below "
         "the lowest sell price. Here, after your fill, the best sell is $100.75 with 50 shares left, and no buy at or above it is left "
         "waiting, so the rule holds."),
    ],
    "trap": """
The common mistake is to fill a whole order at one price, either the limit or the best price you saw. It is tempting because the
fill report often shows an average, which looks like a single price. Test it on the 500-share case: one price of $100.50 would cost
$50,250, while the real walk costs $50,362.50, so a single-price model understates cost by $112.50. The repair is to always fill level
by level and report each fill separately, then average only at the end.
""",
    "discrimination": {
        "prompt": "Three facts are on the table: your limit price, each resting order's price, and the time you sent your order. Which one decides the price of each fill, and what does each of the other two decide?",
        "feedback": """
The resting order's price decides the fill price. Your limit decides where the walk must stop: no fill above $101.00. The time you sent
your order decides your place among other incoming orders and which resting orders are still there when you arrive. Mixing these up is
how cost models go wrong.
""",
    },
    "transfer": {
        "prompt": "Flip the side. You send a sell order for 250 shares with a limit of $99.00. Resting buy orders are 100 at $99.40, 100 at $99.20, and 300 at $98.90. What do you receive, and what happens to any shares left over?",
        "feedback": """
You sell from the highest buy price down: 100 at $99.40 and 100 at $99.20, for 9,940 + 9,920 = $19,860. The next buy is $98.90, below
your $99.00 limit, so the walk stops with 50 shares unsold. Those 50 shares now wait on the book as a sell order at $99.00. The same
rule runs in reverse: best price for you first, and the limit sets the floor.
""",
    },
    "practice": {
        "worked": """
Resting sells: 100 at $50.10, 300 at $50.20. You buy 250 with a limit of $50.25. You take 100 at $50.10 and then 150 at $50.20.
Cost = 100 × 50.10 + 150 × 50.20 = 5,010 + 7,530 = $12,540, or $50.16 a share. At the limit you would have paid 250 × 50.25 = $12,562.50,
so the saving is $22.50.
""",
        "faded": {
            "prompt": "Resting sells: 500 at $20.00, 500 at $20.05. You buy 800 with a limit of $20.02. The first step takes 500 at $20.00. What happens next, and what is your cost?",
            "solution": "The next level is $20.05, above your $20.02 limit, so matching stops. You bought 500 shares for 500 × 20.00 = $10,000, and the other 300 shares wait on the book as a buy at $20.02.",
        },
        "independent": {
            "prompt": "Resting sells: 50 at $10.00 placed at 10:00:05, 50 at $10.00 placed at 10:00:01, and 200 at $10.01. You buy 80 at a limit of $10.01. Say which seller fills first and how many shares each seller trades with you.",
            "model": "Both $10.00 sellers share the best price, so time decides: the 10:00:01 seller fills first with 50 shares, then the 10:00:05 seller with 30. You never reach $10.01. A model answer names the time rule and gives 50 and 30.",
        },
        "transfer": {
            "prompt": "Your simulator fills every buy at the best sell price, ignoring how many shares wait there. For which kind of strategy does this error get large, and why?",
            "model": "It grows for strategies whose orders are large compared with the shares at the best price, such as trading a small stock in size. Those orders walk several levels, so the true average price is well above the best price. A rubric: name order size against available shares, and say the cost is understated.",
        },
    },
    "quizzes": [
        {
            "q": "You buy 300 shares with a $101.00 limit and the cheapest resting sell is 200 shares at $100.50. What price do those 200 shares trade at?",
            "options": [
                "$100.50, because each trade happens at the price the resting seller named.",
                "$101.00, because the exchange fills a limit order at the limit you set.",
                "$100.75, because the exchange splits the gap between both prices evenly.",
            ],
            "correct": 0,
            "explain": "The resting seller offered $100.50 first and you accepted it, so the trade prints at $100.50. Your limit is the most you will pay, not the price you pay. Splitting the difference happens in some auctions, not in continuous matching.",
        },
        {
            "q": "Two resting sells sit at $100.50: 200 shares placed at 9:31:02 and 50 placed at 9:31:30. You buy 220 shares. Who sells to you?",
            "options": [
                "The 9:31:02 seller sells 200 and the 9:31:30 seller sells 20, because earlier orders at one price fill first.",
                "Both sellers sell 110 each, because the exchange splits a fill evenly between orders at the same price.",
                "The 9:31:30 seller sells 50 and the 9:31:02 seller sells 170, because the smaller order is cleared first.",
            ],
            "correct": 0,
            "explain": "Price-time priority fills the earliest order at a price first. An even split is a pro-rata rule some futures markets use, and size-based ordering is not used by stock exchanges for priority.",
        },
        {
            "q": "Your buy has a $20.02 limit, and the only resting sells are at $20.05. What happens?",
            "options": [
                "Nothing trades, and your order waits on the book as a buy at $20.02.",
                "It trades at $20.05, because a limit order must fill when it arrives.",
                "It trades at $20.02, because the seller must lower the price to match.",
            ],
            "correct": 0,
            "explain": "A buy only trades with sells at or below its limit. $20.05 is above $20.02, so nothing crosses and your order rests on the book until someone sells at $20.02 or less. Neither side is forced to change its price.",
        },
        {
            "q": "A fill report shows an average price of $100.583 for 300 shares. Why should a cost model keep each fill instead of only the average?",
            "options": [
                "The fills show how many levels the order walked, which predicts cost for a larger order.",
                "The average hides rounding, so keeping fills makes the total cost exact to the cent.",
                "Regulators require each fill kept, so averaging removes data the model is not allowed to drop.",
            ],
            "correct": 0,
            "explain": "Level-by-level fills show how deep the order reached, and a larger order would reach further at higher prices, which an average cannot tell you. Keeping fills does help audits, but the modelling reason is depth; and the average of these fills is exact anyway.",
        },
        {
            "q": "You sell 250 with a $99.00 limit against resting buys of 100 at $99.40, 100 at $99.20, and 300 at $98.90. How many shares sell?",
            "options": [
                "200, because the $98.90 buyers bid below your $99.00 limit.",
                "250, because a sell order always clears against the deepest bid.",
                "100, because only the best price trades and the rest is cancelled.",
            ],
            "correct": 0,
            "explain": "Selling walks down from the highest bid and stops at your limit, so you sell 100 + 100 = 200 and the last 50 rest as an offer at $99.00. A sell with a limit never trades below it, and matching continues past the first level when prices still cross.",
        },
    ],
    "build": {
        "goal": "A Python function fill_buy(limit, qty, asks) that returns each fill and any unfilled quantity.",
        "steps": [
            "Represent resting sells as a list of (price, shares, placed_at) and sort it by price, then by time.",
            "Walk the sorted list, taking min(remaining, shares) while the price is at or below the limit.",
            "Return the list of (price, shares) fills and the unfilled quantity, then compute the average price from the fills.",
            "Check it against the 300-share and 500-share cases on this page, and against the time-priority case from practice.",
        ],
        "check": "your function reproduces $30,175 for 300 shares, $50,362.50 for 500 shares, and the 50 and 30 split from the independent task, all as asserts.",
        "stretch": "add fill_sell for the other side and write one test that sends a buy and a sell against the same book.",
        "mine": (
            "Write a short note to a teammate who owns a cost model, using one real or realistic fill report from your own work or this "
            "page. Explain in five sentences why each fill must be priced at the resting order's price, and show the dollar error a "
            "limit-price model would make on that report."
        ),
        "rubric": [
            ("Fills print at resting prices", "Every fill in your output uses the resting order's price."),
            ("The walk stops at the limit", "No fill is above the limit, and leftovers are returned."),
            ("Ties go to the earlier order", "The independent case gives 50 to the 10:00:01 seller first."),
            ("The note shows the error in dollars", "It states the gap between the limit-price model and the real fills."),
        ],
        "threshold": "all four rows pass, because a cost model that misses any of them is wrong on real orders.",
        "weak": "a function that returns one price, the limit, times the quantity, which passes no case except an order that exactly empties a level at the limit.",
        "repair": "if your 500-share total is wrong, redo the matching walk above by hand, write each row's min() step next to your code, and rerun the asserts.",
    },
}

PROBLEM["deeper"] = [
    ("Other sources of a better price", r"""
Price improvement also happens away from the visible book. Some orders rest hidden or pegged to the midpoint of the spread, so a buy that
crosses can trade at the midpoint of the spread instead of at the ask. Dark pools are trading venues that do not display orders and often
match at the midpoint of the national best bid and offer. In the US, many retail broker orders are filled by wholesalers who give a
small improvement over the best displayed price.

For a firm's own trading, the improvement shows up in execution reports as fills better than the limit or better than the quote at the
time. Track it per venue and per order type, because it is part of the cost model in Module 20. A venue that often improves on the quote
is cheaper to trade on than its displayed prices suggest.
"""),
    ("A simulator bug that looks like this lesson", r"""
A common simulator mistake fills marketable limit orders at their limit price rather than at the resting orders' prices. A buy limit at
$101 against an ask of $100.50 is booked at $101. Every aggressive trade in the backtest then pays more than it would have, and a
strategy that crosses the spread often looks worse than it is. The opposite mistake, filling at the limit for sells too, makes it look
better than it is.

Test the simulator's fill logic with the cases from this lesson. A buy limit above the ask fills at the ask. A buy that walks two levels
gets each level's price. A sell limit below the bid fills at the bid. These three tests take minutes and protect every strategy
evaluated on the platform.
"""),
]

PROBLEM["interview"] = [
    ("A buy limit at $101.00 for 300 shares meets asks of 200 at $100.50, 150 at $100.75, and 400 at $101.00. What are the fills?", r"""
200 at $100.50 and 100 at $100.75, because each trade happens at the resting order's price, best price first. The average price is
(200 × 100.50 + 100 × 100.75) / 300 = $100.583. The price improvement compared with the limit is (101.00 - 100.583) × 300 = $125.
"""),
    ("Two sell orders rest at $100.50, one placed at 9:31:02 and one at 9:31:30. A buy for 100 arrives. Which fills?", r"""
The 9:31:02 order, because under price-time priority the earlier order at the same price fills first. The later one moves up only when
the earlier one is filled or cancelled. On a pro-rata venue the answer would differ, and the buy would be split by size.
"""),
    ("How would you test that a backtest simulator fills orders at the right price?", r"""
Write cases with a known book: a marketable buy above the ask, a buy that walks several levels, a sell below the bid, a limit that does
not cross and rests, and a tie at one price with two resting orders. Assert each fill's price and quantity. Then compare a sample of
simulated fills with real execution reports for the same orders and times.
"""),
]

PROBLEM["interview"].append(('Why does the incoming order get the price improvement, not the order that was resting?', r"""
The resting order set its price first and offered to trade at it, so it trades at exactly the price it asked for. The incoming order said
it was willing to pay up to its limit, and the engine fills it at the better prices already in the book. That rule rewards posting
liquidity with priority and gives takers the best price available. In a simulator, fill an aggressive order at each resting level's
price, and fill a passive order only at its own limit.
"""))

PROBLEM["recall"] = [
    'At what price does an incoming buy trade against a resting sell, and why can that be better than your limit?',
    'Two sells rest at the same price. Which one fills first, and what rule decides it?',
    'Why should a cost model keep every fill of a large order instead of only the average price?',
]
