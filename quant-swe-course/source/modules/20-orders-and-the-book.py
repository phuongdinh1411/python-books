MODULE = {
    "id": "20-orders-and-the-book",
    "lede": "Read a limit order book the way a trader does, and predict what a new order will do before it reaches the exchange.",
    "diagram": {
        "alt": "Bids on the left from 99.98 down to 99.96, asks on the right from 100.00 up to 100.02, with the two-cent spread marked between them.",
        "figcaption": "Buyers wait on the left and sellers on the right. The gap between the best bid and the best ask is the spread, and every trade happens at one edge of it.",
        "spec": {
            "archetype": "matrix",
            "title": "A five-level book for one stock",
            "rows": ["Level 1", "Level 2", "Level 3"],
            "cols": ["Bid size", "Bid", "Ask", "Ask size"],
            "cells": [["500", "99.98", "100.00", "300"], ["1,200", "99.97", "100.01", "800"], ["2,000", "99.96", "100.02", "1,500"]],
            "rowTitle": "Distance from the touch",
            "colTitle": "Buyers wait left, sellers wait right",
            "caption": "Best bid 99.98, best ask 100.00: a spread of 2 cents and a mid of 99.99.",
        },
    },
    "example": (
        "Suppose you watch one stock at 10:15 a.m. The highest price any buyer is waiting to pay is $99.98 for 500 shares, and the "
        "lowest price any seller is waiting to accept is $100.00 for 300 shares. If you need 200 shares right now, you pay $100.00. "
        "If you can wait, you can post a buy at $99.99 and hope a seller comes down to you."
    ),
    "metaphor": (
        "An order book is like the departures board at an airport, sorted twice. One column lists buyers from the highest price down, "
        "the other lists sellers from the lowest price up, and the two best entries face each other in the middle. A new order either "
        "joins a queue on the board or, if its price reaches the other column, takes the entry it touches off the board."
    ),
    "test": (
        "Change one condition: a seller cancels the 300 shares at $100.00. Predict the new best ask, the new spread, and the new mid "
        "price. Then predict what a buy order for 200 shares with a limit of $100.00 does now, compared with a minute ago."
    ),
    "grid": [
        ("Why can two people pay different prices for the same stock at the same moment?",
         ["Buyers and sellers each name their own price and size.",
          "Your price depends on whose waiting order you trade with."]),
        ("The book lists waiting buy and sell orders, best prices facing each other.",
         ["Buyers sort from highest price down, sellers from lowest price up.",
          "A trade happens only when a buy price meets a sell price."]),
        ("Orders, price levels, a best bid, a best ask, and a tick size.",
         ["An order carries side, price, size, and the time it arrived.",
          "The tick size is the smallest step a price may move."]),
        ("After matching, the best bid stays strictly below the best ask.",
         ["Write it as <code>best_bid &lt; best_ask</code> after every event.",
          "If they met, those two orders would already have traded."]),
        ("Best bid 99.98, best ask 100.00, so the spread is two cents.",
         ["The mid price is (99.98 + 100.00) / 2 = 99.99.",
          "A market buy for 100 shares pays 100.00 a share."]),
        ("The book is a snapshot, and it changes between snapshots.",
         ["Orders arrive and cancel thousands of times per second in busy stocks.",
          "Some venues show only part of an order, so hidden size exists."]),
    ],
    "teach_back": (
        "An exchange keeps two queues for each stock. Buyers wait on one side, highest price first, and sellers wait on the other, lowest "
        "price first. The best buy and best sell face each other with a small gap between them, called the spread, which is two cents in "
        "our example. When you send an order that reaches across that gap, you trade at once at the price waiting there. If your order "
        "does not reach across, it joins its queue and waits. This picture gets fuzzy when a venue hides part of an order, because then "
        "the book you see is smaller than the book that exists."
    ),
    "core": [
        ("Bid, ask, spread, and mid", """
The best bid is the highest price a buyer is waiting to pay, and the best ask is the lowest price a seller is waiting to accept.
Traders call that pair the touch, or the top of book. In our example the best bid is $99.98 and the best ask is $100.00.

The spread is ask minus bid: 100.00 - 99.98 = $0.02. The mid price is the average of the two: (99.98 + 100.00) / 2 = $99.99.
Research code often values positions at the mid, because it sits between what you could sell for and what you could buy for.
So if you hold 1,000 shares, you mark them at 1,000 × 99.99 = $99,990, even though selling them right now would get you only $99.98 each.
"""),
        ("Limit orders wait, market orders take", """
A limit order says "buy at most this price" or "sell at least this price". If the limit does not reach the other side, the order rests
in its queue. For example, a buy limit at $99.99 sits above the current best bid, so it becomes the new best bid and narrows the spread to
one cent. You pay nothing to cross the spread, but you may never trade if the price moves away.

A market order says "trade now at whatever price is waiting". It always crosses the spread, so a market buy for 100 shares pays $100.00.
A buy limit at $100.00 or higher behaves the same way for those 100 shares, because its price reaches the best ask. Traders call that a
marketable limit, and it is the safer way to trade at once, because the limit caps how far up the book you can go if the best ask vanishes.
"""),
        ("Depth, levels, and what the data feeds show", """
Each price with waiting orders is a level. Level 1 data, also called L1, shows only the best bid and ask with their sizes. Level 2, or L2,
adds total size at each of the next few prices, like the three rows in the diagram. Level 3, or L3, shows every individual order with its id,
which is what the exchange itself holds.

You choose the feed by the question you are asking. A daily research signal needs closing prices and maybe the spread, so L1 snapshots are
enough. A cost model for large orders needs L2, because it must know how much size sits at each level before the order runs out of it.
A matching engine, which the next module builds, works on L3, because it must know which order arrived first at each price.
"""),
    ],
    "small_case": """
Use the book from the diagram. Bids: 500 at 99.98, 1,200 at 99.97, 2,000 at 99.96. Asks: 300 at 100.00, 800 at 100.01, 1,500 at 100.02.

First, a buy limit for 200 at $99.99 arrives. It does not reach 100.00, so it rests and becomes the new best bid. The spread falls from 2 cents
to 100.00 - 99.99 = 1 cent, and the mid moves to (99.99 + 100.00) / 2 = 99.995.

Next, a market sell for 600 arrives. It hits the best bid first: 200 at 99.99, which empties that level. It still needs 400, so it takes
400 of the 500 at 99.98. Proceeds are 200 × 99.99 + 400 × 99.98 = 19,998 + 39,992 = $59,990. The best bid is now 99.98 with 100 shares left,
and the spread is back to 2 cents.

Last, check the rule from the grid: after both events the best bid (99.98) is below the best ask (100.00), so the book is not crossed.
""",
    "campus": (
        "A researcher asks you why their simulated costs look far too low for a small-cap strategy. You pull L1 snapshots for one of the "
        "stocks and see a quoted spread of 8 cents on a $12 price, which is about 0.67% from bid to ask. The simulator was charging every "
        "trade at the mid. You show the researcher that each round trip costs the full spread, and the strategy's profit drops by "
        "more than half."
    ),
    "boundary": (
        "The spread from the book is only the cost of small orders. An order larger than the size at the touch walks into deeper levels, "
        "so its cost per share grows with its size, and a snapshot also cannot show orders other traders will send in the next millisecond."
    ),
    "trap": """
Many people new to markets treat "the price" as one number, usually the last trade. That is tempting because charts and news tickers
show a single line.

The book above shows the failure. The last trade in our book might have been at 100.00, but if you want to sell 600 shares right now you get
$59,990, an average of 99.983, because sellers trade at the bid. Valuing a short position at the last trade and a long position at the last
trade hides that gap on both sides.

The repair is to ask which side of the book a given action trades against. Buying now uses the ask, selling now uses the bid, and marking a
position for a report uses the mid or a stated rule. Write that rule next to every price you store.
""",
    "moves": [
        ("name-the-invariant",
         "Before you write any code that updates a book, name the rule it must keep: after every event, the best bid is strictly below "
         "the best ask, and no price level is empty. In the small case you can check it by hand after each of the three events. In code, a "
         "check function that asserts this after every update catches most book bugs the first time they happen."),
    ],
    "recall": [
        "Define the spread and the mid, and compute both for a bid of 49.95 and an ask of 50.00.",
        "Why is a marketable limit safer than a market order when you want to trade at once?",
        "Which feed, L1, L2, or L3, does a cost model for large orders need, and why?",
    ],
    "show": (
        "Draw a book with three bid levels and three ask levels of your own choosing. Send it four orders in sequence: a resting buy inside "
        "the spread, a market sell, a resting sell above the ask, and a cancel. After each one, write the best bid, best ask, spread, and "
        "mid, and check that the book is not crossed."
    ),
    "practice": {
        "worked": """
Book: bids 300 at 25.10, 700 at 25.09; asks 400 at 25.12, 600 at 25.13. The spread is 25.12 - 25.10 = 2 cents and the mid is 25.11.

A buy limit for 500 at 25.12 arrives. It takes all 400 at 25.12, then the next ask is 25.13, above its limit, so it stops. The other 100
rest as a bid at 25.12. Now the best bid is 25.12 and the best ask is 25.13, so the spread is 1 cent and the mid is 25.125.
""",
        "faded": {
            "prompt": """
Book: bids 1,000 at 8.00, 500 at 7.99; asks 200 at 8.02, 900 at 8.03. A market sell for 1,200 arrives. It takes all 1,000 at 8.00 first.
Finish the next step, then give the proceeds and the new best bid.
""",
            "solution": """
It still needs 200, so it takes 200 of the 500 at 7.99. Proceeds = 1,000 × 8.00 + 200 × 7.99 = 8,000 + 1,598 = $9,598.
The new best bid is 7.99 with 300 shares left, so the spread widens to 8.02 - 7.99 = 3 cents.
""",
        },
        "independent": {
            "prompt": """
A stock trades at about $4.00 with a one-cent tick and a typical spread of one cent. Another trades at about $400 with a typical spread of
four cents. Which one is cheaper to cross, measured as a share of the price? Show the numbers in two lines.
""",
            "model": """
$0.01 / $4.00 = 0.25%, or 25 basis points. $0.04 / $400 = 0.01%, or 1 basis point. The $400 stock is cheaper to cross by a factor of 25,
even though its spread in cents is four times wider. A good answer converts both spreads to a fraction of price before comparing.
""",
        },
        "transfer": {
            "prompt": """
A bank quotes euros to its customers: it buys euros at 1.0848 dollars and sells them at 1.0852. Name the bid, the ask, the spread, and the
mid, and say who plays the role of the resting orders in this market.
""",
            "model": """
The bid is 1.0848 (the bank buys from you there), the ask is 1.0852, the spread is 0.0004 dollars, or 4 pips, and the mid is 1.0850.
The bank's quote plays the role of the resting orders: it is the standing offer you trade against. A good answer keeps the rule that you
buy at the ask and sell at the bid, from your side of the trade.
""",
        },
    },
    "labs": ["spread-cost"],
    "quizzes": [
        {
            "q": "The best bid is 99.98 and the best ask is 100.00. A trader sends a buy limit for 100 shares at 99.99. What changes?",
            "options": [
                "It rests as the new best bid, so the spread narrows to one cent.",
                "It trades at 99.99, because the exchange meets the buyer in the middle.",
                "It is rejected, because a buy price must equal an existing level.",
            ],
            "correct": 0,
            "explain": "A buy at 99.99 does not reach the best ask of 100.00, so nothing crosses and the order rests, becoming the highest bid. Exchanges do not split the gap for you, and a new order may sit at any price on the tick grid, including prices where no order waits yet.",
        },
        {
            "q": "You hold 1,000 shares. The bid is 49.95 and the ask is 50.05. Why does a risk report value them at 50.00 instead of 49.95?",
            "options": [
                "The mid sits between selling and buying, so it marks the position without assuming a direction.",
                "The bid is the last traded price, so the report replaces it with a newer estimate of value.",
                "The ask is the price you would get if you sold now, so the report averages it with the bid.",
            ],
            "correct": 0,
            "explain": "Marking at the mid is a convention that sits halfway between what you would pay and what you would receive. You would receive the bid if you sold, not the ask, which is why the third option has the sides reversed; and the bid is a waiting order, not the last trade.",
        },
        {
            "q": "Why do traders prefer a buy limit at a high price over a plain market buy when they want to trade immediately?",
            "options": [
                "The limit caps the price if the best ask vanishes, while a market order keeps buying higher.",
                "The limit order gets a lower fee, because exchanges charge market orders a penalty rate.",
                "The limit order skips the queue, because exchanges fill limit orders before market orders.",
            ],
            "correct": 0,
            "explain": "Both orders take the waiting ask at once. If that ask disappears just before arrival, the market order walks up the book with no ceiling, while the marketable limit stops at its price. Fees depend on whether you add or remove liquidity, not on the order type's name.",
        },
        {
            "q": "A cost model for a strategy that trades 50,000 shares at a time in a thin stock uses only L1 data. What goes wrong?",
            "options": [
                "It sees only the touch, so it misses the deeper levels the large order must walk through.",
                "It sees every individual order, so it double-counts size that belongs to the same trader.",
                "It sees only the last trade, so it cannot tell which side of the book the order trades on.",
            ],
            "correct": 0,
            "explain": "L1 shows the best bid and ask and their sizes. A 50,000-share order in a thin stock will run past the size at the touch into worse prices, which only L2 or L3 depth reveals. L1 does show both sides, and it does not list individual orders.",
        },
        {
            "q": "A $4.00 stock has a one-cent spread and a $400 stock has a four-cent spread. Which is cheaper to cross, as a share of price?",
            "options": [
                "The $400 stock, because 0.04 / 400 is 1 basis point against 25 for the $4 stock.",
                "The $4 stock, because one cent is a quarter of four cents, so its spread is smaller.",
                "Both cost the same, because each spread is one tick of the stock's minimum price step.",
            ],
            "correct": 0,
            "explain": "Cost as a share of price is spread divided by price: 0.01 / 4 = 0.25% and 0.04 / 400 = 0.01%. Comparing cents without dividing by price is the tempting mistake. The number of ticks says nothing about cost per dollar traded.",
        },
        {
            "q": "After an update, your book shows a best bid of 100.01 and a best ask of 100.00. What does that tell you?",
            "options": [
                "The update code has a bug, because crossing orders should have traded with each other.",
                "The market is moving fast, because buyers now value the stock above where sellers do.",
                "The spread has turned negative, so the next trade will happen at the mid of 100.005.",
            ],
            "correct": 0,
            "explain": "On a single matching book, a bid at or above the ask would have traded on arrival, so a crossed book after matching means a missed match or a missed removal. Fast markets move both sides, but they do not leave a crossed book on one venue. The quote you see from several venues combined can cross briefly; one venue's book cannot.",
        },
    ],
    "build": {
        "goal": "A small Python class that holds a book's price levels, applies resting orders, market orders, and cancels, and reports the touch.",
        "steps": [
            "Store bids and asks as dicts from price in integer ticks to total size, so 99.98 becomes 9998.",
            "Write add_limit, market, and cancel functions, and a top() function that returns best bid, best ask, spread, and mid.",
            "Replay the three events from the small case and print the touch after each one.",
            "Add a check() function that asserts best bid is below best ask and no level has zero size, and call it after every event.",
        ],
        "check": "replaying the small case prints spreads of 1, 2, and 2 cents and proceeds of $59,990, and check() passes after every event, all as asserts.",
        "stretch": "add a fourth event that should cross the book, such as a buy limit at 100.01 that your add_limit forgets to match, and confirm check() catches it.",
        "mine": (
            "Find one stock you know and look up a delayed quote with bid and ask sizes from any free source. Write its spread in cents and in "
            "basis points, and estimate what a 10,000-share buy would cost above the mid if the next two levels each hold twice the touch size."
        ),
        "rubric": [
            ("Prices are integers", "Every price is stored in ticks, and the spread is computed without floats."),
            ("Events change the right side", "Buys remove asks, sells remove bids, and resting orders join their own side."),
            ("The invariant is checked", "check() runs after every event and fails on a crossed or empty level."),
            ("Your estimate shows its work", "The 10,000-share estimate lists each level's size, price, and the sum."),
        ],
        "threshold": "all four rows pass, and your small-case numbers match this page exactly.",
        "weak": "a class that stores only a best bid and best ask, which cannot say what happens when the touch empties.",
        "repair": "if a market order leaves the wrong best price, redo the small case on paper level by level and compare each step with your dict contents.",
    },
    "glossary": [
        ("Order book", "The list of waiting buy and sell orders for one instrument, sorted by price."),
        ("Best bid", "The highest price a buyer is waiting to pay right now."),
        ("Best ask", "The lowest price a seller is waiting to accept right now. Also called the offer."),
        ("Spread", "Best ask minus best bid: the cost of buying and immediately selling one share."),
        ("Mid price", "The average of the best bid and best ask, often used to value a position."),
        ("Limit order", "An order that trades only at its stated price or better, and waits in the book if it cannot trade."),
        ("Market order", "An order that trades at once at whatever prices are waiting, with no price limit."),
        ("Tick size", "The smallest step a price may move, such as one cent for most US stocks above $1."),
    ],
}

MODULE["deeper"] = [
    ("More order types you will meet", r"""
Real venues accept many more instructions than "limit" and "market", and each one changes what the engine and your own systems must do.
Time in force says how long an order lives. A day order expires at the close, good-till-cancelled stays until you cancel it,
immediate-or-cancel trades what it can at once and cancels the rest, and fill-or-kill trades all of it at once or none.

A post-only order is a limit order that must rest. If it would trade on arrival, the venue rejects it or reprices it one tick away,
because the sender wants to pay the lower fee for adding liquidity. An iceberg order shows only part of its size, say 500 of 10,000
shares, and refills the visible part as it trades. The refill usually goes to the back of the queue. A pegged order follows a
reference price, such as the best bid or the mid, and moves when it moves. A stop order sits outside the book until the price reaches
a trigger, then becomes a market or limit order, which is how a stop-loss works.

Venues also add rules. Self-trade prevention stops a firm's buy from matching its own sell, which would create a fake trade. Price
bands reject orders far from a reference price, which catches fat-finger errors such as a buy at $1,000.00 typed instead of $100.00.
"""),
    ("Opening and closing auctions", r"""
Many markets open and close with an auction rather than continuous matching. Orders collect for a period without trading. At the
auction time the venue picks one price that maximizes the shares matched, and every matched order trades at that price.

Work a small case. Buys: 300 at $10.02, 200 at $10.01, 400 at $10.00. Sells: 250 at $9.99, 300 at $10.00, 400 at $10.02. For each
candidate price, add up buys willing to pay at least that much and sells willing to accept at most that much:

<div class="table-wrap"><table><thead><tr><th>Price</th><th>Buy interest</th><th>Sell interest</th><th>Matched</th></tr></thead><tbody>
<tr><td>9.99</td><td>900</td><td>250</td><td>250</td></tr>
<tr><td>10.00</td><td>900</td><td>550</td><td>550</td></tr>
<tr><td>10.01</td><td>500</td><td>550</td><td>500</td></tr>
<tr><td>10.02</td><td>300</td><td>950</td><td>300</td></tr>
</tbody></table></div>

The auction prints at $10.00 with 550 shares. Buy interest of 900 exceeds the 550 sold, so 350 shares of buys at $10.00 or better go
unfilled, and the venue publishes that imbalance before the auction so others can respond. Venues add tie-break rules when two prices
match the same volume, such as choosing the one closest to the last trade.

The closing auction matters to research platforms because its price is the official close. Index funds trade there, a large share of
the day's volume can print in it, and daily backtests usually assume you trade at that price.
"""),
    ("What the touch does not tell you", r"""
The mid is a convenient reference, and most trades do not happen there. A buyer who crosses pays the ask, a seller receives the bid, and a limit order at the
touch may wait a long time or never fill. A more informative short-term reference weights by size. The microprice weights each side's
price by the other side's size: with 500 bid at $99.98 and 300 offered at $100.00, it is (99.98 × 300 + 100.00 × 500) / 800 =
$99.9925, above the mid, because the thinner ask is more likely to be taken out first.

Queue position matters as much as price. A buy at $99.98 behind 5,000 shares will fill only after those 5,000 trade or cancel. And
when it does fill, it is often because a seller with information pushed the price down through your level, so the fill is followed by a
lower price. That effect is called adverse selection, and it is why a simulator that assumes every resting order at the touch fills is
far too optimistic.

Fees shape behavior too. Many venues charge the side that takes liquidity and pay a rebate to the side that adds it, each a fraction of
a cent per share. For a strategy that trades many times a day for a cent of edge, those fractions decide whether it makes money.
"""),
    ("Many venues, one price", r"""
A US stock can trade on more than a dozen exchanges and many off-exchange venues at once. Each has its own book. The national best bid
and offer, the NBBO, is the highest bid and lowest offer across the exchanges, and rules in the US protect it: a venue generally must
not execute a trade at a price worse than a displayed quote on another exchange, so it routes the order there instead.

There are two ways to see the market. The consolidated feeds, often called the SIP, combine every exchange's top of book and trades into
one stream. Direct feeds from each exchange carry full depth and arrive sooner, because they skip the consolidation step. A firm whose
systems read the SIP sees prices slightly later than one reading direct feeds, and during fast moves the two pictures can differ.

For your code, this means "the price" of a stock at a moment depends on which feed and which venues you mean. Record the source with
every quote. A cost model that compares your fills with the SIP's NBBO and one that compares them with a direct-feed book can disagree
by a tick in fast markets.
"""),
    ("Building a book from an incremental feed", r"""
A level-based feed sends updates such as "bid at 99.98 is now 700 shares" or "ask at 100.01 removed", each with a sequence number. A
subscriber starts from a snapshot of the whole book, tagged with the last sequence it includes, then applies only updates with higher
numbers. A gap means the book can no longer be trusted until it is rebuilt.

```python
class LevelBook:
    def __init__(self, snapshot_bids: dict, snapshot_asks: dict, seq: int):
        self.bids, self.asks, self.seq = dict(snapshot_bids), dict(snapshot_asks), seq
        self.stale = False

    def apply(self, seq: int, side: str, px: int, qty: int) -> None:
        if seq <= self.seq:
            return                       # already in the snapshot or a duplicate
        if seq != self.seq + 1:
            self.stale = True            # gap: stop trusting the book, request a snapshot
            return
        book = self.bids if side == "B" else self.asks
        if qty == 0:
            book.pop(px, None)
        else:
            book[px] = qty
        self.seq = seq

    def touch(self):
        return max(self.bids, default=None), min(self.asks, default=None)
```

A book built this way can briefly show the best bid at or above the best ask, a crossed or locked book. Sometimes the market is locked
for a moment across venues, but inside one venue's book it usually means you missed or misapplied an update. Count these events, and
treat a persistent cross as a reason to resync.
"""),
    ("Measuring what an execution cost", r"""
Once a strategy decides to trade, an execution algorithm splits the order over time. TWAP spreads it evenly over a period. VWAP follows
the market's usual volume pattern, trading more at the open and close. Implementation shortfall algorithms trade faster when waiting
looks expensive and slower when impact looks expensive.

To judge any of them, compare the average fill price with the price when the decision was made, called the arrival price. Suppose you
decided to buy 10,000 shares when the mid was $50.00 and your average fill was $50.06. The shortfall is $0.06 × 10,000 = $600, or
0.06 / 50.00 = 12 basis points. Add fees, and count any shares you failed to buy at the price they would have cost later.

These numbers flow back into research. The cost model in the simulator, Module 01's half spread plus impact, should be fitted to the
firm's real execution data, and checked against it every month. A simulator that assumes 5 bps of cost when real executions pay 12 will
promote alphas that lose money in production.
"""),
]

MODULE["interview"] = [
    ("What is the difference between a market order and a marketable limit order, and which would you send?", r"""
A market order trades immediately against whatever is resting, walking up the book as far as it must. A marketable limit order also
crosses the spread at once, but stops at its limit price, so it cannot fill at a far-away price if the book thins out or a quote
vanishes. For automated trading the marketable limit, often immediate-or-cancel, is the safer choice, because it caps the worst price.
"""),
    ("How does a closing auction pick its price?", r"""
It collects orders without trading, then for each candidate price computes buy interest at or above it and sell interest at or below it,
and picks the price that maximizes matched volume. Ties are broken by rules such as minimum imbalance or closeness to a reference price.
Every matched order trades at that one price, and unmatched interest is the imbalance the venue publishes beforehand.
"""),
    ("Your simulator assumes any resting buy at the best bid fills when a trade prints there. What is wrong with that?", r"""
It ignores queue position: orders ahead of you at that price fill first, so many prints at your price never reach you. It also ignores
adverse selection: the fills you do get tend to come just before the price moves against you. Model a queue position from the book
depth at the time of your order, fill only after the size ahead of you has traded, and compare simulated fill rates with real ones.
"""),
    ("You maintain a book from an incremental feed and it shows the best bid above the best ask. What do you do?", r"""
Treat it as a probable data problem. Check for a sequence gap or a misapplied update, mark the book stale so strategies do not act on
it, and resync from a snapshot. Log the event with sequence numbers. If the cross is in a consolidated view across venues, it may be
real for a moment, so the rule depends on the source, and you count how often it happens.
"""),
]

MODULE["deeper"].append(("An order's life as a state machine", r"""
From the sender's side, an order moves through states, and the venue's messages move it along. In FIX terms, a NewOrderSingle goes out
and the order is pending new. An ExecutionReport acknowledges it (new) or rejects it. Fills make it partially filled and then filled. A
cancel request makes it pending cancel, and the venue answers with canceled or with an OrderCancelReject.

Most bugs come from messages that cross on the wire. You send a cancel for an order with 300 shares left, and on the wire it crosses a fill for those 300. The
venue fills the order, then rejects your cancel because nothing is left to cancel. Your system must accept the fill while the order is
pending cancel, and must treat the reject that follows as normal. Code that assumes "I sent a cancel, so the order is gone" reports a
position 300 shares smaller than the real one.

```python
class Order:
    WORKING = {"new", "partially_filled"}

    def __init__(self, qty: int):
        self.qty, self.filled, self.status = qty, 0, "pending_new"

    def _expect(self, allowed: set[str]) -> None:
        if self.status not in allowed:
            raise ValueError(f"unexpected event in state {self.status}")

    def on_ack(self) -> None:
        self._expect({"pending_new"})
        self.status = "new"

    def on_fill(self, n: int) -> None:
        self._expect(self.WORKING | {"pending_cancel"})
        self.filled += n
        if self.filled > self.qty:
            raise ValueError("overfill")
        if self.filled == self.qty:
            self.status = "filled"
        elif self.status != "pending_cancel":
            self.status = "partially_filled"

    def request_cancel(self) -> None:
        self._expect(self.WORKING)
        self.status = "pending_cancel"

    def on_canceled(self) -> None:
        self._expect({"pending_cancel"})
        self.status = "canceled"

    def on_cancel_reject(self) -> None:
        self._expect({"pending_cancel", "filled"})
        if self.status == "pending_cancel":         # still working after all
            self.status = "partially_filled" if self.filled else "new"
```

Run the race: ack, a fill of 200, a cancel request, a fill of 300, then the cancel reject. The order ends filled with 500 shares, which
matches the venue. Writing the allowed transitions down turns a surprise into an error you can log. Check your venue's rules too,
since some send a fill with no separate ack, and an amend adds a pending replace state of its own.
"""))

MODULE["interview"].append(("A cancel and a fill cross on the wire. What states does your order go through, and what must the system get right?", r"""
The order is working, you send a cancel and move it to pending cancel, then a fill arrives for the remaining quantity and the order becomes
filled. The venue then sends a cancel reject, which must be accepted as normal for a filled order. The position must include the fill even
though a cancel was requested, so fills are applied in every state where the venue may still trade the order. Model the states and allowed
transitions explicitly, log any event that arrives in an unexpected state, and reconcile with the venue's drop copy at the end of the day.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('03-numbers-you-can-trust',
     'Exchanges accept prices only on a tick grid, such as whole cents.',
     'A strategy computes a float limit price of 100.0000000001. What happens at the exchange, and where and how should the price be fixed?',
     'An exchange rejects a limit price that is not a whole number of ticks, so a strategy that computes a float price such as 100.0000000001 has its orders rejected or rounded somewhere unexpected. Convert to integer ticks at the edge, with a stated rounding rule that is safe for the side: round a buy down and a sell up. Validate the grid in the order gateway before the order leaves.'),
    ('16-time-and-correctness',
     'A record can carry several timestamps: when it happened, when you received it, and more.',
     "A book built from a market data feed stores both the exchange's event time and your receive time. What is each one for in a backtest?",
     'The event time, stamped by the exchange, orders what happened and lines up with trades and other venues. The receive time, stamped by your handler, says when you knew it, which is what a backtest of your own strategy may use. The gap between them is your feed latency, and it grows at busy moments, so a simulator that uses exchange time alone acts on data before it arrived.'),
]
