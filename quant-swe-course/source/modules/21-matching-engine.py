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
