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
