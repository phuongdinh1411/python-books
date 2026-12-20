MODULE = {
    "id": "03-numbers-you-can-trust",
    "lede": "Store prices and money so that sums, comparisons, and rounding give the same exact answer every time.",
    "diagram": {
        "alt": "Pipeline: parse the text 187.44, store 18744 ticks with scale 2, sum as integers, format back with the scale.",
        "figcaption": "Convert to integers at the edge of the system, do all arithmetic on integers, and turn them back into decimal text only for display.",
        "spec": {
            "archetype": "pipeline",
            "title": "Money as integers, from text to report",
            "boxes": [
                {"label": "Text in", "sub": "\"187.44\" from file"},
                {"label": "Ticks", "sub": "18744, scale 2"},
                {"label": "Integer sums", "sub": "exact, no drift"},
                {"label": "Text out", "sub": "format 187.44"},
            ],
            "caption": "Floats enter nowhere in the money path, so 0.1 + 0.2 never shows up in a report.",
        },
    },
    "example": (
        "Suppose your position report adds three fills of 0.1 shares of a fractional fund, then compares the total with 0.3 to decide whether "
        "the position is closed. In Python, 0.1 + 0.1 + 0.1 == 0.3 is False, so the report says a tiny position of about "
        "0.00000000000000006 shares is still open, and an alert fires at 2 a.m. for a position that does not exist."
    ),
    "metaphor": (
        "A float is like measuring a room with a tape that only has marks at powers of two. Most lengths fall between marks, so you round to "
        "the nearest one and write down a number a hair off. Counting in integer cents is like counting coins: you can always say exactly how "
        "many you have, and adding coins never leaves a fraction of a coin behind."
    ),
    "test": (
        "Change one condition: the prices come from a crypto venue that quotes to eight decimal places, and quantities can be fractions too. "
        "Predict whether a scale of 2 still works, what scale you would choose, and what happens to the largest value an int64 can hold."
    ),
    "grid": [
        ("Why does adding three dimes in code not give thirty cents?",
         ["Binary floats cannot store most decimal fractions exactly.",
          "Each add rounds a little, and the errors pile up."]),
        ("Count money in whole units of the smallest step, then say the scale.",
         ["Store 187.44 dollars as 18,744 cents with a scale of 2.",
          "Integer arithmetic on those counts is exact until it overflows."]),
        ("Integer ticks, a scale, a rounding rule, and a numeric range.",
         ["The scale says how many decimal places one unit stands for.",
          "The range says how large a value the integer type can hold."]),
        ("Value equals ticks divided by ten to the power of the scale.",
         ["So <code>value = ticks / 10**scale</code>, and 18744 / 100 = 187.44.",
          "Check that the largest ticks times quantity fits in the type."]),
        ("Ten fills of 0.1 dollars each, summed two ways.",
         ["Adding 0.1 ten times in a loop gives 0.9999999999999999.",
          "As cents the sum is exactly 100 cents, one dollar."]),
        ("Integers fail when values overflow or need more decimals.",
         ["NumPy int64 wraps around silently past about 9.2 × 10^18.",
          "Prices that need more digits than the scale lose precision."]),
    ],
    "teach_back": (
        "Computers store ordinary decimals as binary fractions, and most decimal numbers, like 0.1, have no exact binary form. So sums drift "
        "by tiny amounts and equality checks fail. For money, you avoid floats: you count in the smallest unit, such as cents or ticks, using "
        "integers, and you keep a scale that says how many decimal places the unit stands for. Ten fills of ten cents then add up to exactly 100 "
        "cents. Floats are still fine for statistics like volatility, where a tiny error does not matter. The integer method stops working when "
        "a number gets bigger than the integer type can hold, which NumPy will not warn you about."
    ),
    "core": [
        ("Why floats drift", """
A Python float is a 64-bit binary number with about 15 to 16 significant decimal digits. It stores 0.5 exactly, because one half is a power of
two. It cannot store 0.1, so it keeps the nearest binary fraction, which is a little above 0.1. Add three of them and the errors stack:
<code>0.1 + 0.2</code> gives <code>0.30000000000000004</code>.

Conversions hurt too. <code>1.15 * 100</code> gives <code>114.99999999999999</code>, so <code>int(1.15 * 100)</code> returns 114 and your
price is a cent short. And <code>round(2.675, 2)</code> returns 2.67, because the float nearest 2.675 sits just below it. So never compare money
floats with <code>==</code>, and never build a price in cents by multiplying a float and truncating.
"""),
        ("Fixed point: integers plus a scale", """
Fixed-point storage means you pick a scale and store every value as an integer count of that unit. US stock prices with a one-cent tick use
scale 2, so $187.44 is 18,744. Many trading systems pick a finer unit, such as 10^-4 or 10^-6 dollars, so one type covers stocks, futures,
and currencies.

Parse straight from text to integers: split "187.44" into "187" and "44", or use <code>Decimal("187.44")</code> and multiply by 100, so no float
ever appears. Sums, differences, and comparisons on integers are exact. Products need care: 18,744 cents × 300 shares = 5,623,200 cents, which is
$56,232.00, still exact. For averages and divisions, decide the rounding rule out loud, because integer division throws away the remainder.
"""),
        ("Rounding rules and numeric range", """
Two rounding rules come up most. Half-up sends 2.5 to 3 and is what most people learned at school. Half-even, also called banker's rounding,
sends 2.5 to 2 and 3.5 to 4, so over many values the rounding errors cancel instead of all pushing upward. Python's <code>round</code>
uses half-even, and <code>Decimal</code> lets you choose with <code>ROUND_HALF_UP</code> or <code>ROUND_HALF_EVEN</code>.

Range matters as soon as you multiply. A NumPy int64 holds values up to about 9.22 × 10^18. Suppose you store prices at scale 9, so $3,000 is
3 × 10^12, and multiply by a volume of 5,000,000 shares. The product is 1.5 × 10^19, too big, and NumPy wraps it to a negative number with no
error. Python's own <code>int</code> never overflows, but it is slow in loops, so check your largest product before you choose a scale.
"""),
    ],
    "small_case": """
Add ten fills of $0.10 two ways.

As floats: a loop that runs <code>total += 0.1</code> ten times ends at 0.9999999999999999. So <code>total == 1.0</code> is False, and a
"position closed" check that compares with zero after subtracting $1.00 sees -1.1 × 10^-16 instead. (Python 3.12 and later make the built-in
<code>sum</code> use a compensated algorithm, so <code>sum([0.1] * 10)</code> does return 1.0; the loop, and most other languages, do not.)

As cents: each fill is 10, and 10 × 10 = 100 exactly. Divide by 10^2 only to print, and you get 1.00.

Now a conversion. A file says a price is "1.15". The float path gives <code>int(float("1.15") * 100)</code> = 114 cents. The text path gives
<code>int(Decimal("1.15") * 100)</code> = 115 cents. One cent on one price is small, but a nightly job that prices 3,000 stocks this way will
get some of them wrong every night, and no test with round numbers like 1.50 will ever catch it.
""",
    "campus": (
        "Your end-of-day reconciliation compares the firm's position in each stock with the clearing broker's and flags any difference. Every "
        "night it flags about thirty stocks with breaks of a fraction of a cent. You trace it to a step that converts prices from text to float, "
        "sums notional values, and compares with the broker's integer cents. Parsing the text straight into integer cents makes the breaks vanish."
    ),
    "boundary": (
        "Integer cents fit prices, cash, and positions. They do not fit research statistics such as volatility, correlation, or a z-score, "
        "where floats are the right tool and an error in the fifteenth digit cannot change a decision."
    ),
    "trap": """
The tempting fix for float trouble is to round at the end: compute in floats and call <code>round(x, 2)</code> before printing. It is tempting
because the printed numbers then look right.

The case of 2.675 shows why it fails. <code>round(2.675, 2)</code> gives 2.67, because the float stored for 2.675 is slightly smaller than 2.675.
And rounding a sum at the end does not undo a wrong <code>int()</code> conversion earlier, such as the 114 cents from "1.15".

The repair is to keep money out of floats from the first line that reads it. Parse text into integers or <code>Decimal</code>, compute in that type,
and convert to text only for display, with the rounding rule written in the code.
""",
    "moves": [
        ("write-the-slow-version",
         "To check any money arithmetic, write the slow version with Python's <code>fractions.Fraction</code>, which is exact for every rational "
         "number, and compare it with your fast integer code on thousands of random prices and quantities. In the small case, Fraction gives exactly "
         "1 for ten fills of 1/10, so any code that disagrees has a bug."),
    ],
    "recall": [
        "Why can a float store 0.5 exactly but not 0.1?",
        "What does <code>int(1.15 * 100)</code> return, and why?",
        "When does storing prices as int64 ticks fail without any error?",
    ],
    "show": (
        "Pick a scale for a system that trades US stocks, euro-dollar currency pairs quoted to five decimals, and Bitcoin quoted to two decimals. "
        "Write the integer that represents one example price from each, the largest product of price and quantity you expect, and whether it fits "
        "in an int64."
    ),
    "practice": {
        "worked": """
Fills: 300 shares at "45.17", 200 at "45.21". In cents: 4,517 × 300 = 1,355,100 and 4,521 × 200 = 904,200. Total cost = 2,259,300 cents, or
$22,593.00. Average price = 2,259,300 / 500 = 4,518.6 cents. You must round to report it in cents: half-even gives 4,519 cents, $45.19.
""",
        "faded": {
            "prompt": """
A currency pair is quoted as "1.08527". You store it at scale 5 as 108,527. Your notional is 2,000,000 euros. Compute the dollar value in units
of 10^-5 dollars, then say whether it fits in an int64.
""",
            "solution": """
108,527 × 2,000,000 = 217,054,000,000, which is 2.17 × 10^11 units of 10^-5 dollars, or $2,170,540.00. An int64 holds about 9.22 × 10^18, so it
fits with millions of times to spare.
""",
        },
        "independent": {
            "prompt": """
You need the average of 0.1, 0.2, and 0.3 dollars, reported to the cent. Show the float result, the integer-cents result, and which one a test should
assert against.
""",
            "model": """
Floats: (0.1 + 0.2 + 0.3) / 3 = 0.20000000000000004 in Python, close but not equal to 0.2. Cents: (10 + 20 + 30) / 3 = 20 exactly. The test should
assert the cents result, 20, because it is exact. A good answer also notes that a general average of cents can have a remainder and needs a rounding rule.
""",
        },
        "transfer": {
            "prompt": """
A sports betting company stores odds such as 2.375 and stakes in cents. Payouts are stake times odds. Describe how you would store odds and compute
payouts so that the company and its customers always agree on the cent.
""",
            "model": """
Store odds as integers at scale 3, so 2.375 is 2,375. A payout in cents is stake_cents × odds_units / 1,000, which can leave a remainder, so state the
rounding rule, for example round half-even, and apply it in one function used everywhere. The money domain changed, but the method is the same: integers
plus a scale, and one written rounding rule.
""",
        },
    },
    "quizzes": [
        {
            "q": "Why does <code>0.1 + 0.2 == 0.3</code> return False in Python?",
            "options": [
                "Each value is stored as the nearest binary fraction, and those small errors do not cancel.",
                "Python compares floats by their memory address, so two separate results are never equal.",
                "The addition overflows the 64-bit float, so Python truncates the last digits of the result.",
            ],
            "correct": 0,
            "explain": "0.1 and 0.2 have no exact binary form, so their stored values are slightly off, and the sum lands on a different float from the one stored for 0.3. Floats compare by value, not by address, and nothing here is close to overflowing.",
        },
        {
            "q": "A price arrives as the text \"1.15\". Which conversion to integer cents is safe?",
            "options": [
                "<code>int(Decimal(\"1.15\") * 100)</code>, because Decimal keeps the text's exact digits.",
                "<code>int(float(\"1.15\") * 100)</code>, because int rounds to the nearest whole number.",
                "<code>round(float(\"1.15\"), 2) * 100</code>, because rounding first removes the error.",
            ],
            "correct": 0,
            "explain": "Decimal built from text holds exactly 1.15, so times 100 is exactly 115. The float route gives 114.99999999999999, and int truncates toward zero to 114. Rounding the float to two places still leaves a float, and multiplying it by 100 can bring the error back.",
        },
        {
            "q": "Python's <code>round(2.5)</code> returns 2. What rule is it using, and why would a bank want that rule?",
            "options": [
                "Half-even, which sends ties to the even digit so rounding errors cancel over many values.",
                "Truncation, which drops the fraction so every rounding favours the side that pays out.",
                "Half-down, which sends every tie down so totals never exceed what customers deposited.",
            ],
            "correct": 0,
            "explain": "Half-even sends 2.5 to 2 and 3.5 to 4. Across many ties, half go up and half go down, so the totals do not drift. Truncation would send 2.9 to 2, which Python does not do, and half-down would always round ties down, which biases totals.",
        },
        {
            "q": "You multiply a NumPy int64 array of prices at scale 9 by volumes of 5 million. Some results come out negative. What happened?",
            "options": [
                "The products exceeded about 9.2 × 10^18 and wrapped around without raising an error.",
                "Some volumes were negative because short sales are stored with a sign in the input.",
                "NumPy converted the arrays to float32, which flips the sign of very large values.",
            ],
            "correct": 0,
            "explain": "$3,000 at scale 9 is 3 × 10^12, and times 5 million is 1.5 × 10^19, past the int64 limit, so NumPy wraps silently. A sign in the volumes would make specific rows negative, not the largest ones. NumPy does not switch an int64 multiplication to float32.",
        },
        {
            "q": "Where are floats the right choice in a quant system?",
            "options": [
                "Research statistics such as volatility or correlation, where tiny errors cannot change a decision.",
                "Cash balances that are reported to a broker, where values are large and need many digits.",
                "Order prices sent to an exchange, where a fast type matters more than exact digits.",
            ],
            "correct": 0,
            "explain": "A volatility of 0.2134 versus 0.21340000000000001 changes nothing, so floats are fine there and much faster. Cash must match the broker to the cent, and an exchange rejects a price that is not on the tick grid, so both need exact integers.",
        },
    ],
    "build": {
        "goal": "A small Python money module with parse, add, multiply, average, and format functions on integer ticks, tested against Fraction.",
        "steps": [
            "Write parse(text, scale) that turns \"187.44\" into 18744 without any float, and rejects text with more decimals than the scale.",
            "Write mul(ticks, qty), avg(ticks_list, rounding), and fmt(ticks, scale), with the rounding rule as an argument.",
            "Generate 10,000 random prices and quantities and assert that your results equal the same calculation in fractions.Fraction.",
            "Add a check that raises an error when a product would exceed the int64 range, and test it with a scale-9 price.",
        ],
        "check": "the 10,000-case comparison with Fraction passes, parse(\"1.15\", 2) returns 115, and the overflow check raises on 3 × 10^12 times 5 million.",
        "stretch": "make avg support both half-up and half-even and write a test where they disagree, such as the average of 1 and 2 cents.",
        "mine": (
            "Find one place in code you have written or used where money passes through a float, such as a CSV import or a report. "
            "Write the line, the input that would break it, and the replacement line using integers or Decimal."
        ),
        "rubric": [
            ("No float in the money path", "parse, mul, avg, and fmt never call float()."),
            ("The oracle agrees", "All 10,000 random cases match Fraction exactly."),
            ("Rounding is explicit", "avg takes the rounding rule as an argument and has a test where the rules disagree."),
            ("Overflow is caught", "The scale-9 product raises a clear error instead of wrapping."),
        ],
        "threshold": "all four rows pass, and your note names a real input that breaks the float line.",
        "weak": "a module that stores prices as floats and calls round(x, 2) before printing, which passes round-number tests and fails on 1.15.",
        "repair": "if Fraction disagrees, print the first failing case, compute it by hand in cents, and look for a float or a truncating division in your code.",
    },
    "glossary": [
        ("Floating point", "The binary number format computers use for decimals. Most decimal fractions are stored only approximately."),
        ("Fixed point", "Storing a number as an integer count of a small unit plus a stated scale, such as cents."),
        ("Scale", "How many decimal places one integer unit stands for. Scale 2 means hundredths."),
        ("Banker's rounding", "Rounding ties to the even neighbour, so 2.5 becomes 2 and 3.5 becomes 4. Also called half-even."),
        ("Integer overflow", "A result too large for its integer type. NumPy int64 wraps such results without an error."),
        ("Decimal", "Python's exact base-10 number type, built from text so it keeps every digit you wrote."),
    ],
}

MODULE["deeper"] = [
    ("What a float looks like inside", r"""
A 64-bit float has three parts: one sign bit, 11 bits of exponent, and 52 bits of fraction. The value is roughly
<code>fraction × 2^exponent</code>. So the gap between one float and the next grows with the size of the number. Near 1.0 the gap is
about 2.2 × 10^-16. Near 10^15 it is 0.125. Past 2^53, about 9 × 10^15, the gap is bigger than 1, and some whole numbers can no longer
be stored.

```python
import math
print(math.ulp(1.0))          # 2.220446049250313e-16
print(math.ulp(1e15))         # 0.125
print(float(2**53 + 1) == 2**53)   # True: the +1 is lost
```

Two lessons follow. First, a float's error is relative to its size, so "within 1e-9" means something different for a price of $5 and a
notional of $5 billion. Second, any integer that can exceed 2^53, such as a nanosecond timestamp or a 64-bit order id, must never pass
through a float. Nanoseconds since 1970 are already about 1.7 × 10^18 today, so converting one to a float rounds it to the nearest
256 nanoseconds.
"""),
    ("Comparing floats when you have to", r"""
Sometimes floats are the right tool, for example in a research feature or a volatility estimate. Then compare with a tolerance.
<code>math.isclose(a, b, rel_tol=1e-9)</code> passes when the gap is small relative to the larger value. A relative tolerance alone
fails near zero, because any nonzero number is far from zero in relative terms: <code>math.isclose(1e-17, 0.0)</code> is False. When
you compare against zero, also pass an absolute tolerance, such as <code>abs_tol=1e-12</code>.

For prices, a better test is whether the value sits on the tick grid. Convert to ticks with rounding, then check that the round trip
gives the same value:

```python
def to_ticks(price: float, tick: float) -> int:
    n = round(price / tick)
    if not math.isclose(n * tick, price, rel_tol=0, abs_tol=tick / 1000):
        raise ValueError(f"{price} is not on a {tick} grid")
    return n

to_ticks(187.44, 0.01)   # 18744
to_ticks(4501.25, 0.25)  # 18005, an S&P 500 future in quarter points
```

Use <code>round</code> here and never <code>int</code>. <code>int</code> truncates toward zero, so 114.99999999999999 becomes 114.
"""),
    ("Decimal in practice", r"""
<code>decimal.Decimal</code> stores base-ten digits, so <code>Decimal("0.1") * 3 == Decimal("0.3")</code> is True. Build a Decimal
from a string or an int, never from a float. <code>Decimal(0.1)</code> faithfully copies the float's error and prints
0.1000000000000000055511151231257827021181583404541015625.

Each thread has a context that sets the precision, 28 significant digits by default, and the rounding mode. Use
<code>quantize</code> to round to a fixed number of places at the edge of your system:

```python
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN
fee = Decimal("2.675")
print(fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))    # 2.68
print(fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))  # 2.68 (8 is even)
print(Decimal("2.665").quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))  # 2.66
```

Decimal has costs. It is several times slower than int arithmetic, and pandas stores a column of Decimals as plain Python objects, so
vectorized operations fall back to slow loops. Trading systems therefore keep integers in the hot path and use Decimal at the edges:
parsing vendor text, computing fees under a contract's rounding rule, and printing statements.
"""),
    ("Tick sizes and price grids", r"""
Every market sets a minimum price step called the tick size. US stocks quoted at $1.00 or more trade in steps of $0.01, and those
below $1.00 may quote in steps of $0.0001. The rules do change: in 2024 the SEC adopted a half-cent step for some heavily traded,
tightly quoted stocks. Futures have their own grids. The E-mini S&P 500 future moves in steps of 0.25 index points, and each step is
worth $12.50 per contract.

So "the price" is a pair: a whole number of ticks and a tick size for that instrument on that date. Store the tick table in the
security master with valid-from dates, because an instrument's tick size can change when its price crosses a threshold or a rule
changes. An order engine that rejects prices off the grid catches upstream bugs early. A buy at $187.445 means some code divided or
averaged and forgot to round.

Choose one internal scale that covers every grid you trade. A scale of 10^-4 dollars covers both the cent and the sub-dollar grid, so
$187.44 is 1,874,400 and $0.5123 is 5,123.
"""),
    ("Summing many numbers", r"""
Adding floats in a loop loses the low digits of small values whenever the running total is large. In the extreme case the small value
vanishes: with <code>total = 1e16</code>, adding 1.0 leaves the total unchanged, so a loop over <code>[1e16, 1.0, -1e16]</code> returns
0.0. <code>math.fsum</code> tracks the lost parts and returns 1.0. Since Python 3.12 the built-in <code>sum</code> also uses a
compensated method and returns 1.0, but a hand-written <code>+=</code> loop still does not.

NumPy's <code>np.sum</code> uses pairwise summation, which adds values in a tree and keeps the error much smaller than a plain loop.
It is still not exact, so two runs that add the same values in a different order, for example after a parallel group-by, can differ
in the last digits. When a test compares a parallel result with a serial one, use a tolerance, or sum integer ticks and compare
exactly.

Order also matters for speed and for correctness when you mix signs. Summing a day's fills in time order and then in id order should
give the same integer total. If it does not, you have a duplicate or a missing fill.
"""),
    ("Missing values and integer columns in pandas", r"""
A float NaN means "not a number", and it breaks ordinary rules: <code>float("nan") == float("nan")</code> is False, and sorting a list
with a NaN in it gives an order that depends on where the NaN started. Use <code>math.isnan</code> or <code>pd.isna</code> to test for
it.

The classic pandas trap is an integer column with one blank cell. The default <code>int64</code> type has no missing value, so pandas
reads the whole column as <code>float64</code>. Order ids above 2^53 are then rounded, and two different orders can end up with the same
id. The fix is to name the type when you read:

```python
import pandas as pd
df = pd.read_csv("fills.csv", dtype={"order_id": "Int64", "qty": "Int64", "price": "string"})
```

<code>Int64</code> with a capital I is pandas' nullable integer type, which stores a separate missing mask. Reading the price as text
lets your own parser turn it into ticks without a float in between.
"""),
]

MODULE["interview"] = [
    ("Why is 0.1 + 0.2 not equal to 0.3 in Python, and what would you do about it in a P&L system?", r"""
Floats are binary fractions, and 0.1, 0.2, and 0.3 have no exact binary form, so each is stored as the nearest representable value.
The two rounding errors in 0.1 and 0.2 add up to a value one step above the float nearest 0.3. In a P&L system, store prices and money
as integers in a fixed unit, such as ticks or 10^-4 dollars, parse vendor text straight to that unit, and round only at stated points
with a stated rule. Use floats only for research statistics, compared with a tolerance.
"""),
    ("A pandas job wrote order ids that no longer match the source system. What happened?", r"""
Most likely the id column had a blank, so pandas read it as float64, and ids above 2^53 were rounded to the nearest representable
float. Check by reading the raw file as strings and comparing. Fix it by passing <code>dtype={"order_id": "Int64"}</code> or reading
ids as strings, and add a test that round-trips the largest id in the file.
"""),
    ("Explain banker's rounding and when you would not use it.", r"""
Half-even rounds a value exactly halfway to the nearest even digit, so 2.5 goes to 2 and 3.5 goes to 4. Over many values the ups and
downs cancel, so totals are not biased upward. You would not use it where a contract, an exchange, or a tax rule says half-up, for
example a broker fee schedule. Then you use <code>Decimal</code> with <code>ROUND_HALF_UP</code> and cite the rule in the code.
"""),
    ("How large a scale can you use for prices stored in int64 before a price times quantity overflows?", r"""
Work it from the largest values. int64 tops out at about 9.2 × 10^18. If the biggest price is $100,000 and the biggest quantity is
10^8 shares, the product at scale 10^-k dollars is 10^5 × 10^k × 10^8 = 10^(13 + k). That stays under 9.2 × 10^18 for k up to 5. So
scale 10^-4 is safe with room to spare, while 10^-6 is not. Say that NumPy wraps on overflow without an error, so you also add a
check on the largest product.
"""),
]

MODULE["deeper"].append(("Exact ratios for splits and adjustment factors", r"""
Corporate actions arrive as ratios: a 3-for-2 split, a 1-for-10 reverse split, a rights issue. Researchers want history on today's
basis, so the platform multiplies old prices by a cumulative adjustment factor, the product of every ratio since that date. Store those
ratios as floats and the round trips stop being exact:

```python
>>> 100.0 * (2 / 3) * (3 / 2)
99.99999999999999
```

That is a 3-for-2 split followed by a 2-for-3 reverse split, which should leave the price unchanged. The error is tiny, but it breaks
equality checks, makes "unadjust then readjust" change prices, and shows up as a diff in the reconciliation that someone has to explain.

Store each ratio as two integers, a numerator and a denominator, and compute factors with <code>fractions.Fraction</code>, which keeps
them exact:

```python
from fractions import Fraction

factor = Fraction(2, 3) * Fraction(3, 2)
assert factor == 1

price_ticks = 10_013                         # $100.13 in cents
adjusted = Fraction(price_ticks) * Fraction(1, 3)
print(adjusted)                              # 10013/3, exact
```

Keep the factor exact through the whole chain and round only once, when you produce the number a person or a model reads. Then decide
and document that rounding rule, such as half-even to the price's tick. Fractions are slow in loops, so for a vectorized adjustment
over millions of rows, store the cumulative factor per stock and date as an exact pair. Then convert each factor to float once, at the
last step, so the error is one rounding instead of twenty.
"""))

MODULE["interview"].append(("How would you store split ratios so that a chain of twenty corporate actions stays exact?", r"""
Store each ratio as an integer numerator and denominator, never as a float, and compute cumulative factors with exact rational
arithmetic, such as Python's Fraction or integer multiplication followed by reducing with gcd. Keep the exact factor in the table and
convert to float only when applying it to a column of prices. A float such as 2/3 is rounded on entry, so a chain of factors can drift,
and 100.0 × (2/3) × (3/2) already gives 99.99999999999999. Exact factors also make the adjustment reversible, which reconciliation needs.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('02-returns-pnl-positions',
     'Average cost is the total paid divided by the shares you still hold.',
     'You buy 100 at $50.00 and 200 at $50.01, so the average cost is $50.00666... Decide how to store it, and where to round.',
     'Keep the cost basis as an exact total in integer cents, 1,500,200 cents for 300 shares, and derive the average only when you need it. If you must store an average, store it at a stated finer scale, such as 10^-6 dollars, and round once with a named rule. Rounding the average to cents at every fill drifts, and the realized P&L then stops matching the cash-flow check.'),
    ('01-quant-firm-pipeline',
     'A Sharpe ratio is a statistic researchers compare; P&L is money the firm reconciles with its broker.',
     'Why is it fine to compute a Sharpe ratio in floats, while the P&L it is built from should not be?',
     'The Sharpe ratio is a research statistic: an error in the fifteenth digit cannot change a decision, so float speed wins. P&L is reconciled to the cent with a broker and summed across millions of fills, where float drift and conversion errors such as 1.15 becoming 114 cents show up as breaks. Compute P&L in integer units, then convert to float at the edge where statistics begin.'),
]
