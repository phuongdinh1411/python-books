MODULE = {
    "id": "21-matching-engine",
    "lede": "Design and build the core of an exchange: a limit order book that matches by price and then time, cancels in constant time, and never ends up crossed.",
    "diagram": {
        "alt": "The engine's structures: an order index by id, a best-price heap per side, and a first-in first-out queue per price level, all pointing at the same order objects.",
        "figcaption": "Three structures, one set of order objects. The heap finds the best price, the queue keeps arrival order at that price, and the index finds any order for a cancel.",
        "spec": {
            "archetype": "topology",
            "title": "What a matching engine keeps in memory",
            "nodes": [
                {"id": "idx", "label": "orders by id", "col": 0, "row": 0},
                {"id": "heap", "label": "best-price heap", "col": 0, "row": 1},
                {"id": "lvl", "label": "level 100.50", "col": 1, "row": 0},
                {"id": "lvl2", "label": "level 100.75", "col": 1, "row": 1},
                {"id": "o1", "label": "order S1", "col": 2, "row": 0},
                {"id": "o2", "label": "order S2", "col": 2, "row": 1},
            ],
            "edges": [
                {"from": "idx", "to": "o1"}, {"from": "idx", "to": "o2"},
                {"from": "heap", "to": "lvl"}, {"from": "heap", "to": "lvl2"},
                {"from": "lvl", "to": "o1"}, {"from": "lvl2", "to": "o2"},
            ],
            "caption": "Every live order is in exactly one level and in the index, as the same object.",
        },
    },
    "example": (
        "Suppose an interviewer asks you to build an order book for one stock that supports add and cancel and returns the trades each add produces. A "
        "list of orders sorted by price works for ten orders. With 50,000 resting orders and 100,000 cancels a second, re-sorting and searching that "
        "list on every event is far too slow, so the interview is about which three structures you combine and what must stay true between them."
    ),
    "metaphor": (
        "A matching engine works like a ticketed queue system at a busy government office. There is a separate line for each service window, which is a "
        "price level, and people in each line are served in the order they arrived. A board shows which window is open next, which is the best-price heap, "
        "and the front desk keeps a list of every ticket number, so someone leaving can be found and removed at once."
    ),
    "test": (
        "Change one condition: amends that reduce an order's quantity must keep its place in the queue, while amends that raise the quantity or change the "
        "price lose it. Predict which of the three structures each kind of amend touches."
    ),
    "grid": [
        ("How does an exchange match millions of orders a day without mistakes?",
         ["It applies strict rules for who trades first and at what price.",
          "It keeps several structures that always agree with each other."]),
        ("Best price first, then earliest order, always at the resting price.",
         ["An incoming order trades while its price crosses the best opposite level.",
          "Whatever is left rests at the back of its own price queue."]),
        ("Orders, price levels, a FIFO per level, a best-price structure, and an id index.",
         ["Each order knows its side, price, and remaining quantity.",
          "The id index finds an order for a cancel in one step."]),
        ("After every event the best bid is below the best ask and no level is empty.",
         ["A <code>check_invariants()</code> function asserts both after each test step.",
          "It also checks each live order sits in exactly one level."]),
        ("Asks of 200 at 100.50 and 150 at 100.75; a buy of 300 at 101.",
         ["The buy fills 200 at 100.50 and 100 at 100.75.",
          "Fifty shares remain resting at 100.75 afterwards."]),
        ("Lazy heaps and Python objects limit speed and memory.",
         ["Stale heap entries pile up if a price is pushed again and again.",
          "Production engines use arrays indexed by tick and object pools."]),
    ],
    "teach_back": (
        "A matching engine keeps, for each side, a queue of orders at every price, a structure that finds the best price quickly, and an index from order "
        "id to order for cancels. When a buy comes in, it trades against the cheapest sell level while the price crosses, taking orders in arrival order, "
        "at the seller's price, and whatever is left rests at the back of its own queue. The structures must agree after every event: no empty levels, every "
        "order in exactly one level, and no bid at or above an ask. A buy of 300 at 101 against 200 at 100.50 and 150 at 100.75 fills 200 then 100. The Python "
        "version is right for interviews and tests; real exchanges use arrays indexed by price tick and avoid creating objects on the hot path."
    ),
    "core": [
        ("Choosing the structures", """
Each operation picks a structure. Finding the best price needs an ordered structure per side: a heap of prices, a sorted dict, or, when prices sit in a
known band, an array indexed by tick. Keeping arrival order at one price needs a first-in first-out queue per level; a Python
<code>OrderedDict</code> keyed by order id gives O(1) append, pop from the front, and removal by id. Cancelling needs a dict from order id to the order
object, which stores its side and price so you can find its level.

With a heap, use lazy deletion: when a level empties, delete it from the levels dict and leave its price in the heap; the best-price lookup pops heap tops
whose level no longer exists. Keep a set of prices already in the heap and push a price only when it is not there, or a level that empties and refills
behind the best price pushes a fresh copy every time, and the heap grows with churn instead of with live levels.
"""),
        ("The matching loop and order types", """
For an incoming buy with a limit L: while it has quantity left and the best ask is at or below L, take the oldest order at the best ask, trade
<code>min(remaining, resting.remaining)</code> at the resting order's price, reduce both, and remove the resting order if it is filled and the level if it is
empty. Then apply the time-in-force. A good-till-cancelled order rests its remainder. An immediate-or-cancel order cancels it. A fill-or-kill order is
checked before matching: if the crossing quantity is less than the whole order, nothing trades.

Amends follow common exchange rules. Reducing quantity at the same price keeps queue position, because it cannot hurt anyone behind. Raising quantity
or changing price loses it, so treat it as a cancel and a new order, which may cross and trade at once. Each fill either completes a resting order or
ends the loop, so the total matching work over a day is proportional to orders plus fills, which is the amortized argument interviewers want to hear.
"""),
        ("Testing an engine", """
Test with a naive book as the oracle: a plain list of resting orders, scanned in full on every event to find the best price and the oldest order there.
It is slow and obviously right. Generate random sequences of adds, cancels, and amends with a fixed seed, feed both engines, and compare the trades and
the resulting depth after every event.

Call <code>check_invariants()</code> after every step too: best bid below best ask, no empty level, every live order in exactly one level and in the
index, and levels' total quantity equal to the sum of their orders. Most book bugs break one of these sentences on the first event where they occur,
which tells you which operation to read.
"""),
    ],
    "small_case": """
Start with asks S1: 200 at 100.50 (09:31:02), S2: 150 at 100.75 (09:31:40), S3: 400 at 101.00. No bids.

Event 1: buy B1, 300 at 101.00, good-till-cancelled. Best ask 100.50 ≤ 101.00, so trade min(300, 200) = 200 at 100.50; S1 is filled and level 100.50 is
removed. Best ask is now 100.75: trade min(100, 150) = 100 at 100.75; S2 has 50 left. B1 is filled, so nothing rests.

Event 2: cancel S2. The index finds it at 100.75, removes it, and the level is now empty, so it is deleted. Best ask is 101.00.

Event 3: buy B2, 500 at 100.90, immediate-or-cancel. Best ask 101.00 is above 100.90, so nothing trades, and IOC cancels the whole order.

Check the invariants: no bids, asks hold only S3 at 101.00, no empty levels, and the index holds only S3.
""",
    "campus": (
        "In a live-coding round at a trading firm, you are asked for an order book with add and cancel in 45 minutes. You spend three minutes stating the "
        "invariant and the three structures, write the matching loop with one helper that removes a filled order, and test the worked example before adding "
        "IOC. When the interviewer adds amends, the change touches one function, because removal already lived in one place."
    ),
    "boundary": (
        "This design matches orders for one instrument in one thread. Real exchanges add auctions at the open and close, self-trade prevention, many order "
        "types, and run one book per instrument on its own core fed by a sequenced log, which the next module covers."
    ),
    "trap": """
The tempting design stores each order in two places independently, a list per price and a dict by id, and updates each in its own code path. It is
tempting because each update looks simple on its own.

Try the small case with that design and one forgotten line. Cancel S2 removes it from the id dict, and a separate code path is supposed to remove it from
level 100.75. If that path is skipped, the level still holds S2, so the next buy at 100.80 trades against an order that the owner cancelled, which at a
real exchange is a fill the client never wanted.

The repair is one source of truth per order: both structures hold the same order object, and a single <code>_remove(order)</code> function deletes it
from the level, the index, and, if the level empties, the level itself. Every removal path, fill, cancel, and amend, goes through it.
""",
    "moves": [
        ("name-the-invariant",
         "Name the invariant before the code: every live order is in exactly one level and in the index, no level is empty, and the book is not crossed. Said "
         "aloud in an interview, it shows you know what can go wrong, and as a check function it catches the forgotten-removal bug on its first event."),
        ("write-the-slow-version",
         "Write the slow version first and compare. A naive book that scans a list of resting orders on every event is too slow for production and perfect as a "
         "test oracle for random sequences of adds, cancels, and amends."),
    ],
    "recall": [
        "Name the three structures of the engine and the operation each one makes cheap.",
        "Why must every removal go through one function?",
        "Which amends keep queue position and which lose it, and why?",
    ],
    "show": (
        "From a blank file, build an order book with submit, cancel, and depth in under 60 minutes, then test it against a naive list-based book on 10,000 "
        "random events. Write down the first bug the comparison found."
    ),
    "practice": {
        "worked": """
Fill-or-kill check. Asks: 100 at 50.00, 150 at 50.02, 300 at 50.05. A buy of 300 at 50.03, FOK. Crossing quantity is everything at or below 50.03:
100 + 150 = 250, which is less than 300, so the order is rejected and nothing trades. A buy of 250 at 50.03, FOK, would cross exactly 250 and fill
100 at 50.00 and 150 at 50.02.
""",
        "faded": {
            "prompt": """
Bids: B1 100 at 99.98 (10:00:01), B2 100 at 99.98 (10:00:03). B1 amends to 60 shares at 99.98, then B2 amends to 150 at 99.98. A sell of 100 at 99.98
arrives. The first amend keeps B1's place. Finish the walk and give the fills.
""",
            "solution": """
B2's increase loses its place, so it moves behind any other order at 99.98; here it stays second, at the back. The sell takes 60 from B1, which
is now filled, then 40 from B2, leaving B2 with 110. Fills: 60 at 99.98 with B1 and 40 at 99.98 with B2.
""",
        },
        "independent": {
            "prompt": """
Prices for one stock stay within ±2,000 ticks of a reference price all day. Describe an array-based design for the bid side and its cost for adding,
cancelling, and finding the best bid.
""",
            "model": """
Use an array of 4,001 levels indexed by <code>price_ticks - base</code>, each holding a FIFO and a total, plus an index of the best bid. Adding and cancelling
at a level are O(1). When the best level empties, scan down to the next non-empty level, which is O(gap in ticks) but short in practice, since prices
cluster near the top. A good answer names the index arithmetic and the scan.
""",
        },
        "transfer": {
            "prompt": """
A hospital schedules surgeries by priority, then by request time, and doctors can cancel or upgrade a request. Map the engine's structures onto this problem.
""",
            "model": """
Priority plays the role of price, so a heap or array of priority levels finds the most urgent level, a FIFO per level keeps request order, and an index by
request id handles cancels. Upgrading priority is like raising an order's price: remove it from its level and add it at the back of the new one.
""",
        },
    },
    "quizzes": [
        {
            "q": "An incoming buy crosses the book. At what price does each fill happen?",
            "options": [
                "At the resting sell order's price, since it named that price first.",
                "At the buy order's limit, since the incoming order sets the trade price.",
                "At the midpoint of the two, since exchanges split the gap between sides.",
            ],
            "correct": 0,
            "explain": "Continuous matching prints at the resting order's price, which is where price improvement comes from. The incoming limit only says how far it will go. Midpoint pricing exists in some dark pools, not in a lit order book.",
        },
        {
            "q": "Why do engines put a set of 'prices already in the heap' next to a lazy-deletion heap?",
            "options": [
                "Without it, a level that empties and refills pushes a new copy each time and the heap keeps growing.",
                "Without it, the heap returns prices out of order, because duplicate prices break the heap property.",
                "Without it, cancels cost O(n), because the heap must be searched to remove the cancelled price.",
            ],
            "correct": 0,
            "explain": "Lazy deletion leaves stale prices in the heap, and re-pushing a price on every refill adds a new stale copy each time, so memory grows with churn. Duplicates do not break heap order. Cancels never touch the heap with lazy deletion.",
        },
        {
            "q": "A buy of 300 at 50.03, fill-or-kill, meets asks of 100 at 50.00, 150 at 50.02, and 300 at 50.05. What happens?",
            "options": [
                "Nothing trades, since only 250 shares are offered at or below 50.03.",
                "It fills 250 and cancels the other 50, since FOK keeps what it can get.",
                "It fills all 300, the last 50 at 50.05, since FOK must fill completely.",
            ],
            "correct": 0,
            "explain": "Fill-or-kill means all or nothing at the stated limit, checked before any trade, and 250 is short of 300. Keeping a partial fill is immediate-or-cancel. A limit order never trades above its price, so 50.05 is out of reach.",
        },
        {
            "q": "An order reduces its quantity from 100 to 60 at the same price. Why does it keep its queue position?",
            "options": [
                "It asks for less, so nobody behind it waits longer than before.",
                "It already traded once, so the exchange treats it as a fill.",
                "It keeps its id, and the engine always keeps priority by id.",
            ],
            "correct": 0,
            "explain": "A smaller order can only shorten the wait for those behind it, so exchanges let it keep its place. Raising quantity would let someone queue small and then grow, which is why that loses priority. Priority belongs to the order's arrival, not to its id.",
        },
        {
            "q": "What is the best way to test a matching engine before an interviewer adds new order types?",
            "options": [
                "Compare it with a naive book on random events and check invariants after every step.",
                "Run the worked example from the prompt many times to confirm the output never changes.",
                "Measure its latency on a million events, since a fast engine is a correct one in practice.",
            ],
            "correct": 0,
            "explain": "A naive oracle plus invariant checks finds bugs in sequences no one thought to write. Rerunning one example tests determinism, not correctness. Speed says nothing about whether the trades are right.",
        },
    ],
    "build": {
        "goal": "An order book engine in Python with submit, cancel, amend, and depth, tested against a naive oracle with invariant checks.",
        "steps": [
            "Write an Order class with __slots__, and an OrderBook with per-side levels, a lazy-deletion heap with a pushed-price set, and an id index.",
            "Implement submit for GTC, IOC, FOK, and market orders, cancel, and amend with the priority rules from this module.",
            "Write a naive book that keeps a list of resting orders and scans it fully on every event.",
            "Run 10,000 random events with a seed through both, compare trades and depth after each, and call check_invariants() every time.",
        ],
        "check": "all 10,000 events agree with the naive book, the invariants hold after every event, and the small case's fills and final book match this page.",
        "stretch": "replace the heap with an array indexed by tick for a ±2,000-tick band and show both versions agree on the same random events.",
        "mine": (
            "Do the build under a 60-minute timer from a blank file, the way an interview would run it. Record where you lost time and which invariant check "
            "caught your first bug, then do it again three days later and compare."
        ),
        "rubric": [
            ("Priority rules are right", "Best price first, then arrival time, fills at the resting price."),
            ("One removal path", "Fills, cancels, and amends all remove orders through one function."),
            ("The oracle agrees", "10,000 random events give identical trades and depth."),
            ("Invariants hold", "check_invariants passes after every event."),
        ],
        "threshold": "all four rows pass, and the timed rebuild finishes inside 60 minutes.",
        "weak": "an engine tested only on the worked example, which usually breaks on the first cancel of a partly filled order.",
        "repair": "if the oracle disagrees, print the event, both books' depth, and the invariant result for the first mismatch, and read the operation that ran last.",
    },
    "glossary": [
        ("Matching engine", "The program at an exchange that pairs buy and sell orders and produces trades."),
        ("Price-time priority", "Matching the best price first and, at one price, the earliest order first."),
        ("Resting order", "An order waiting on the book because it did not trade when it arrived."),
        ("Immediate-or-cancel", "An order type that trades what it can at once and cancels the rest."),
        ("Fill-or-kill", "An order type that trades in full at once or not at all."),
        ("Amend", "Changing a resting order's price or quantity, which may keep or lose its queue position."),
    ],
}

MODULE["deeper"] = [
    ("A compact engine to compare against", r"""
The core below is small enough to type from memory in a 45-minute round. It supports good-till-cancelled limit orders and cancels, uses one heap
per side with lazy deletion, an <code>OrderedDict</code> per level for time priority, and an index for O(1) cancel. Prices are integer
ticks.

```python
import heapq
from collections import OrderedDict
from dataclasses import dataclass

@dataclass
class Order:
    oid: str
    side: str        # "B" or "S"
    px: int          # ticks
    qty: int

class Book:
    def __init__(self):
        self.levels = {"B": {}, "S": {}}          # px -> OrderedDict[oid, Order]
        self.heaps = {"B": [], "S": []}           # bids store -px
        self.in_heap = {"B": set(), "S": set()}
        self.index = {}                           # oid -> Order

    def best(self, side):
        heap, levels = self.heaps[side], self.levels[side]
        while heap:
            px = -heap[0] if side == "B" else heap[0]
            if px in levels:
                return px
            heapq.heappop(heap)
            self.in_heap[side].discard(px)
        return None

    def submit(self, o: Order) -> list:
        trades, other = [], "S" if o.side == "B" else "B"
        crosses = (lambda p: p <= o.px) if o.side == "B" else (lambda p: p >= o.px)
        while o.qty > 0:
            px = self.best(other)
            if px is None or not crosses(px):
                break
            level = self.levels[other][px]
            oid, rest = next(iter(level.items()))
            q = min(o.qty, rest.qty)
            trades.append((o.oid, oid, px, q))
            o.qty -= q
            rest.qty -= q
            if rest.qty == 0:
                level.popitem(last=False)
                del self.index[oid]
                if not level:
                    del self.levels[other][px]
        if o.qty > 0:
            self._rest(o)
        return trades

    def _rest(self, o: Order) -> None:
        level = self.levels[o.side].setdefault(o.px, OrderedDict())
        level[o.oid] = o
        self.index[o.oid] = o
        if o.px not in self.in_heap[o.side]:
            heapq.heappush(self.heaps[o.side], -o.px if o.side == "B" else o.px)
            self.in_heap[o.side].add(o.px)

    def cancel(self, oid: str) -> bool:
        o = self.index.pop(oid, None)
        if o is None:
            return False
        level = self.levels[o.side][o.px]
        del level[oid]
        if not level:
            del self.levels[o.side][o.px]
        return True

```

Run the small case through it: after the three asks, <code>B1</code> for 300 at 10100 returns two trades, 200 at 10050 and 100 at
10075. Cancelling <code>S2</code> empties level 10075, and the best ask becomes 10100. Notice what is missing on purpose: no
validation, no time-in-force, no amend, no market data output. Add them one at a time, each with a test, in the build section.
"""),
    ("Arrays indexed by tick", r"""
When prices stay inside a known band, an array beats a heap. Give each side a list of levels indexed by
<code>(px - low) // tick</code>, and keep an integer pointer to the best occupied index. Adding an order at a better price moves the
pointer at once. When the best level empties, walk the pointer outward to the next occupied slot. That walk is usually a step or two,
because books are dense near the touch.

Every operation becomes an array index plus a short scan, with no hashing and no tree, and the memory layout is contiguous, which the
CPU cache likes. The costs are memory for the whole band, often a few thousand levels per instrument, and a fallback for prices
outside it. Exchanges also reject orders far from the reference price, so the band can be set from the venue's own price limits.

In Python the difference is small, because every access is still an object lookup. In C++ or Java it is one of the main reasons
production engines match in well under a microsecond.
"""),
    ("What the engine sends out", r"""
Every command produces outputs, and their order is part of the contract. For an incoming buy that trades twice and rests the rest, a
typical engine emits an acknowledgement, two execution reports to the buyer and one to each seller, two public trade messages, and book
updates for each level that changed. Downstream systems depend on that order. A risk system that sees "order rested" before "order
filled 300" can briefly believe a position is larger than it is.

Treat the outputs as a pure function of the input log. Give each output a sequence number of its own and record which input sequence
caused it. Then a replay can check output for output, and a client that reconnects can ask for everything after the last output it saw.

Execution reports carry both sides' remaining quantity, the trade price, and a unique execution id. That id is the key Module 02 used to
drop duplicate fills, so the engine must never reuse one, even after a restart.
"""),
    ("Checks before the match", r"""
Production engines and the gateways in front of them reject bad orders before they can trade. Validation checks the basics: positive
quantity, a price on the tick grid, a known instrument, a side of buy or sell, and an order id not already in use. Risk checks cap
damage: a maximum quantity and notional per order, a price band around the last trade or the reference price, and limits on a firm's
total open orders and exposure.

Self-trade prevention decides what happens when an incoming order would match a resting order from the same firm or account. Common
modes cancel the incoming order, cancel the resting one, or cancel both. Pick one, document it, and test it, because a self-trade
creates volume that never changed ownership, and regulators treat repeated ones as a problem.

Each rejection is an output with a reason code. The engine never raises an exception on bad input, for the replay reasons in Module 22.
"""),
    ("Other ways to share a fill", r"""
Price-time priority, also called FIFO matching, rewards being first. Some futures markets, especially short-term interest rate
contracts, use pro-rata matching instead: an incoming order at a price is shared among the resting orders there in proportion to their
size. If 300 contracts arrive at a level holding orders of 600 and 400, the first receives 180 and the second 120.

Pro-rata changes behavior. Being early matters less, and posting large size matters more, so participants post more than they want and
cancel quickly when filled. Many venues mix the two, for example giving the first order at a new best price a priority share and then
splitting the rest pro rata.

Rounding needs a rule. Splitting 100 between three equal orders gives 33.33 each, and lots are whole numbers. A common rule floors each
share and hands the leftover lots out by time priority. Whatever the rule, the total allocated must equal the incoming quantity, which
is an invariant to test.
"""),
    ("Edge cases interviewers probe", r"""
Make a list and say each case out loud as you design. Cancelling an unknown id, or one that just filled, returns a reject and changes
nothing. A duplicate order id is rejected before matching. A market order on an empty side cancels with zero filled, and it never
rests, because it has no price. An amend that lowers quantity below what has already filled cancels the rest. An amend that changes
price can cross and trade at once. An order that partly fills and then rests keeps its original time for the remaining size.

Then name the invariants you would assert after every event: the book is never crossed after matching finishes, no level is empty, the
index and the levels hold the same orders, and filled quantity plus remaining quantity equals original quantity for every order.
Interviewers listen for this list as much as for the code, because it shows you would ship an engine that stays correct.
"""),
]

MODULE["interview"] = [
    ("Implement an order book that supports add, cancel, and best bid and ask. What are your complexities?", r"""
A dict of price to FIFO level per side, a heap per side for the best price with lazy deletion, and a dict from order id to order for
cancel. Add is O(log P) for a new price level, else O(1). Cancel is O(1), with the empty level removed from the dict and skipped later
in the heap. Best price is amortized O(1), since each stale heap entry is popped once. Matching costs O(1) per fill. Mention the
tick-array alternative for dense books and the invariants you would check.
"""),
    ("Why keep a set of prices already in the heap?", r"""
Without it, a level that empties and refills pushes its price into the heap again each time, so under heavy churn the heap grows with
the number of events instead of the number of live levels. Lazy deletion keeps working, but memory and pop costs grow during the day.
The set makes each price appear at most once, and the best-price lookup removes it from the set when it pops a dead entry.
"""),
    ("How would you run a matching engine for 10,000 instruments?", r"""
Shard by instrument: each engine thread or process owns a group of instruments with its own input log and runs single-threaded with no
locks, since instruments do not interact in matching. Balance groups by message rate, not by count, because a few instruments carry
most of the traffic. A gateway routes each order to its instrument's engine. Snapshots and replay work per shard, so one shard can fail
over without touching the others.
"""),
    ("An amend arrives that raises an order's size. What happens to its queue position, and why?", r"""
On most venues it loses priority and goes to the back of its level, the same as a cancel and a new order. Keeping priority would let a
participant reserve a place in the queue with a small order and grow it later, ahead of others who committed size earlier. Reducing size
keeps priority, because it only helps those behind.
"""),
]

MODULE["deeper"].append(("Stop orders: orders that wait for a trigger", r"""
A stop order does not rest in the visible book. A sell stop at 99.50 waits until a trade prints at or below 99.50, then enters as a
market or limit order. A buy stop waits for a trade at or above its trigger. The engine keeps stops apart from the book and checks them
after every trade.

```python
import heapq

class StopBook:
    def __init__(self) -> None:
        self.buys: list[tuple[int, int, "Order"]] = []    # lowest trigger on top
        self.sells: list[tuple[int, int, "Order"]] = []   # highest trigger on top

    def add(self, order: "Order", seq: int) -> None:
        if order.side == "buy":
            heapq.heappush(self.buys, (order.trigger, seq, order))
        else:
            heapq.heappush(self.sells, (-order.trigger, seq, order))

    def triggered(self, last_price: int) -> list["Order"]:
        fired = []
        while self.buys and self.buys[0][0] <= last_price:
            fired.append(heapq.heappop(self.buys)[2])
        while self.sells and -self.sells[0][0] >= last_price:
            fired.append(heapq.heappop(self.sells)[2])
        return fired
```

The sequence number in each tuple breaks ties between equal triggers by arrival, and it stops <code>heapq</code> from ever comparing two
<code>Order</code> objects. Cancels use the lazy deletion from the order book section.

Triggering can cascade. A triggered sell stop becomes a market sell, which trades and can print a lower price,
which triggers the next stop. The engine processes this cascade in a loop, one triggered order at a time in a fixed order, until no new
stop fires. The order must be fixed by trigger price and arrival so a replay gives the same fills. A cascade can move the price a long
way in one burst. That is why venues pair stops with protections such as price bands, limits on how far one order may trade, and short
trading pauses, and why many brokers turn a stop into a stop limit. Test the cascade directly: put five sell stops one tick apart under
a thin book, print one trade at the top trigger, and assert the final fills and the order in which the stops fired.
"""))

MODULE["interview"].append(("How do stop orders fit into a matching engine, and what is a stop cascade?", r"""
Stops wait outside the book, in two heaps keyed by trigger price, buy stops lowest first and sell stops highest first, with a sequence number
for ties. After each trade, the engine pops every stop whose trigger the last price reached and submits it as a market or limit order.
Those orders can trade at new prices and trigger more stops, which is a cascade. Process triggered orders in a deterministic order until
none remain, so replay matches, and bound the damage with price bands or stop limits. Test it with a stack of stops under a thin book.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('04-python-cost-model',
     'A heap can skip cancelled entries when they reach the top, which is lazy deletion.',
     'Why does a matching engine keep a heap of prices plus a dict of levels, rather than one heap of orders?',
     'Orders at one price must fill in time order, which a FIFO queue per level gives, and cancels must find an order by id in constant time, which a dict gives. The heap only answers "what is the best price", so it holds each live price once. Cancelled or emptied levels stay in the heap and are discarded when they reach the top, which keeps every operation O(log P) in the number of prices.'),
    ('08-testing-money-code',
     'An oracle is a slow, obvious version you trust, run against the fast one on random inputs.',
     'Describe the oracle for a matching engine, and the invariants you check after every random event.',
     'A plain list of resting orders that you scan in full for every incoming order, picking the best price and then the earliest time. Run both engines on the same random adds, cancels, and amends, and compare fills and books. After each step, check that the best bid is below the best ask, every resting order appears in exactly one level, level totals equal the sum of their orders, and no quantity is negative.'),
]
