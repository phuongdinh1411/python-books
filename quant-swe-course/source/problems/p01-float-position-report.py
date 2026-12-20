PROBLEM = {
    "id": "p01-float-position-report",
    "learner_need": "Explain and fix tiny wrong totals in money reports instead of rounding them away.",
    "starting_intuition": "The report has a display bug, so rounding the printed number will fix it.",
    "prerequisite": "You can add decimals by hand and read a few lines of Python.",
    "hidden_concepts": ["binary fractions", "representation error", "integer units with a scale"],
    "expert_terms": ["floating point", "fixed point"],
    "artifact": "A position function that stores quantities as integer units and a test that compares it with exact fractions.",
    "extends_from": "",
    "changed_assumption": "",
    "modules": ["03-numbers-you-can-trust"],
    "lede": "Three buys of 0.1 and one sell of 0.3 should leave nothing. Find out why the report disagrees, and why rounding the output is the wrong fix.",
    "learner_need_prose": (
        "You will own or review code that adds up positions, cash, and fees, and every one of those numbers ends up in front of a trader, a risk manager, "
        "or a regulator. A report that shows a position of 0.00000000000000006 shares, or misses a reconciliation by a fraction of a cent, costs hours of "
        "investigation each time and erodes trust in every other number on the page."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that the arithmetic is fine and only the printing is wrong. Python shows too many digits, so formatting the output to "
        "eight decimal places should make the problem disappear."
    ),
    "prerequisite_prose": (
        "All you need is to add 0.1 three times on paper and to read a short Python snippet. No knowledge of how computers store numbers is required yet."
    ),
    "scenario": """
A crypto desk buys 0.1 BTC three times during the morning and sells 0.3 BTC in the afternoon. The end-of-day job computes the position like this:

<pre><code>position = 0.0
for qty in [0.1, 0.1, 0.1, -0.3]:
    position += qty
print(position)              # 5.551115123125783e-17
print(position == 0.0)       # False: the report flags an open position</code></pre>

The risk system now shows the desk holding 0.00000000000000006 BTC overnight, and the "positions closed" check fails for the third night this week.
""",
    "prediction": {
        "prompt": "Before reading on, write a sentence or two on why the total is not zero. Then predict whether printing it with eight decimal places would fix the failing check.",
        "feedback": """
Python cannot store 0.1 exactly. It keeps the nearest number it can represent, which is a tiny bit above 0.1, and the small errors in each addition do not
cancel when you subtract 0.3. So the total lands a hair above zero.

Printing with eight decimals would show 0.00000000 and look fine, but the check <code>position == 0.0</code> runs on the stored number, not the printed one,
so it would still fail. If your guess said "the stored value is slightly off, so formatting only hides it", you have the main idea.
""",
    },
    "worked_title": "Look at the numbers Python stores",
    "worked": """
Ask Python for more digits: <code>f"{0.1:.20f}"</code> gives 0.10000000000000000555. The stored value is above 0.1 by about 5.6 × 10^-18. After three additions
the total is 0.30000000000000004441, while <code>0.3</code> itself is stored as 0.29999999999999998890. Their difference is about 5.55 × 10^-17, the number
in the report.

Now count in whole units instead. Bitcoin's smallest unit is the satoshi, one hundred-millionth of a coin, so 0.1 BTC is 10,000,000 satoshis. Three buys
make 30,000,000; the sell removes 30,000,000; the position is exactly 0, and the check passes. Convert to BTC only when you print: 0 / 100,000,000 = 0.

The difference is what each method can represent. Integers are exact up to their range, so any sum of whole satoshis is exact. Python's decimals are not,
so sums of them carry tiny errors that grow with every operation.
""",
    "expert_name": """
Python's ordinary decimal numbers are floating point numbers: binary fractions with about 15 to 16 significant digits. A number such as 0.5 or 0.25 is an exact
binary fraction and is stored exactly; 0.1, 0.2, and 0.3 are not, so each is stored as the nearest representable value. That is fine for statistics and
physics, where an error in the sixteenth digit changes nothing, and wrong for money, where equality checks and reconciliations must be exact.

Counting in whole units of the smallest step, with a stated scale, is called fixed point. Satoshis with a scale of 8 are fixed point; so are cents with a scale
of 2, or a price stored as integer ticks. Parse text such as "0.1" straight into integer units, or use <code>decimal.Decimal("0.1")</code>, so no binary fraction
ever enters the money path.
""",
    "teach_back": (
        "The position was not zero because Python stores 0.1 as a binary fraction that is a tiny bit off, and those errors survive adding and subtracting. "
        "Printing fewer digits hides it but the comparison still fails. The fix is to count in the smallest unit as integers, satoshis here, so three buys of "
        "10,000,000 and a sell of 30,000,000 give exactly zero. This approach stops working only when numbers get too large for the integer type, or when you "
        "need more decimal places than your chosen unit allows."
    ),
    "diagram": {
        "alt": "Three stored values of 0.1 shown slightly above 0.1, summing to 0.30000000000000004, which differs from the stored 0.3 by about 5.55e-17.",
        "figcaption": "Each 0.1 is stored a hair high. Three of them overshoot 0.3, which is itself stored a hair low, so the leftover position is about 5.55 × 10^-17.",
        "spec": {
            "archetype": "barsToValue",
            "title": "Why 0.1 + 0.1 + 0.1 - 0.3 is not zero",
            "barsTitle": "stored values of 0.1",
            "bars": [0.75, 0.75, 0.75],
            "value": "5.55e-17 left over",
            "valueSub": "each 0.1 is stored high",
            "notes": ["Satoshis: 3 × 10,000,000 - 30,000,000 = 0", "Integers are exact; binary decimals are not"],
            "caption": "Store 0.1 BTC as 10,000,000 satoshis and the sum is exact.",
        },
    },
    "example": (
        "Suppose a fee engine charges 0.1% on each of 1,000 trades of $100.00 and adds up the fees in binary decimals. Each fee should be exactly $0.10, so the "
        "total should be $100.00. Summed in a loop, the result prints as 99.9999999999986, and a reconciliation against the broker's statement, which is in "
        "whole cents, flags a break of a fraction of a cent every single day."
    ),
    "metaphor": (
        "Storing 0.1 in binary is like writing one third as a decimal: 0.3333 is close but never exact, however many digits you keep. Add three of them and you "
        "get 0.9999, not 1. Counting in whole cents is like counting coins in a jar: three dimes are thirty cents, with nothing left over to round."
    ),
    "test": (
        "Change one condition: the desk trades 0.25 BTC instead of 0.1. Predict whether the binary-decimal version now gives exactly zero, and explain why using "
        "what you know about which fractions binary can store."
    ),
    "campus": (
        "The operations team asks why the nightly position check keeps failing for the crypto desk and never for the equity desk. You compare the two loaders and "
        "find equity quantities arrive as whole shares while crypto quantities arrive as decimal text that the loader turns into binary decimals. Parsing the text "
        "straight into satoshis makes the check pass for both desks."
    ),
    "boundary": (
        "Integer units work for prices, cash, and positions with a known smallest step. Research statistics, such as volatility or correlation, are fine as binary "
        "decimals, because a tiny error there never changes a decision."
    ),
    "moves": [
        ("write-the-slow-version",
         "Check any money arithmetic against an exact slow version. Python's <code>fractions.Fraction</code> represents 1/10 exactly, so summing fills as fractions "
         "gives exactly zero here, and comparing your integer code with it on thousands of random fills proves the fix."),
    ],
    "trap": """
The tempting fix is to compare with a tolerance, <code>abs(position) &lt; 1e-9</code>, or to round before comparing. It makes this check pass, and it is common
advice for scientific code. For money it hides the problem instead of removing it: the stored totals are still wrong, and a different report that sums them
over a year, or compares with a broker's exact cents, will break again. Use integer units in the money path and keep tolerances for statistics.
""",
    "discrimination": {
        "prompt": "Which of these can Python store exactly as an ordinary decimal number: 0.5, 0.1, 0.25, 0.3, 0.125? What do the exact ones have in common?",
        "feedback": """
0.5, 0.25, and 0.125 are stored exactly, because each is a sum of powers of one half: 1/2, 1/4, and 1/8. 0.1 and 0.3 are not, because a tenth has no finite
binary form, just as one third has no finite decimal form. So the problem appears with ordinary prices like 0.1 or 101.37, not with quarters.
""",
    },
    "transfer": {
        "prompt": "A banking app adds a daily interest of 0.01% to a balance of $10,000.00 for a year and shows the result to the cent. Describe how you would store the balance and the interest so the app and the bank's ledger always agree.",
        "feedback": """
Store the balance in integer cents, 1,000,000, and compute each day's interest with Decimal or integer arithmetic at a finer scale, then round to cents with a
written rule, such as half-even, once per day. The ledger must use the same rule. The setting changed from crypto positions to interest, and the method did
not: integers plus a scale, and one stated rounding rule.
""",
    },
    "practice": {
        "worked": """
Fills of "0.30", "0.35", and "-0.65" BTC. In satoshis: 30,000,000 + 35,000,000 - 65,000,000 = 0. In binary decimals: <code>0.30 + 0.35 - 0.65</code> gives about
-1.1 × 10^-16, not zero. Same inputs, one exact answer and one that fails an equality check. Some other triples, such as 0.35 + 0.20 - 0.55, happen to cancel
exactly, which is why a test with a few hand-picked values can pass by luck.
""",
        "faded": {
            "prompt": "Prices arrive as the text \"19.99\". The code does <code>int(float(text) * 100)</code> to get cents. Work out what it returns for \"19.99\", then write the safe version.",
            "solution": "<code>float(\"19.99\") * 100</code> is 1998.9999999999998, and int() truncates it to 1998, a cent short. Use <code>int(Decimal(text) * 100)</code>, which gives 1999, or split the text at the decimal point and combine the two integer parts.",
        },
        "independent": {
            "prompt": "Write a test that would have caught the original bug before it reached the risk system. Describe its inputs and its assertion.",
            "model": "Generate random lists of fills from decimal text with up to 8 places, including lists that should net to zero, compute the position with your code and with fractions.Fraction, and assert they are equal. A good answer uses exact fractions as the oracle and includes zero-netting cases on purpose.",
        },
        "transfer": {
            "prompt": "A sports betting app pays stake × odds, with odds like 2.375. Explain where binary decimals would bite and how you would store each number.",
            "model": "Stake × odds in binary decimals can land a hair below the true payout and truncate to one cent short. Store stakes in integer cents and odds as integers at scale 3, multiply as integers, and divide by 1,000 with an explicit rounding rule. A good answer keeps every money value out of binary decimals and states the rounding.",
        },
    },
    "quizzes": [
        {
            "q": "Why is <code>0.1 + 0.1 + 0.1 - 0.3</code> not zero in Python?",
            "options": [
                "Each value is stored as the nearest binary fraction, and the tiny errors do not cancel.",
                "Python adds numbers from left to right, so the subtraction happens before the additions.",
                "Python rounds every result to 15 digits, which drops a small part of each 0.1 it adds.",
            ],
            "correct": 0,
            "explain": "0.1 and 0.3 have no exact binary form, so each is stored slightly off, and the leftover is about 5.55e-17. Python does add left to right, which is the intended order. Results are not rounded to 15 digits; the stored values are not exact.",
        },
        {
            "q": "Printing the position with eight decimal places shows 0.00000000. Does that fix the failing position check?",
            "options": [
                "No, because the check compares the stored value, which is still slightly above zero.",
                "Yes, because formatting the number also changes the value that Python has stored.",
                "Yes, because Python compares numbers using the digits it would print on the screen.",
            ],
            "correct": 0,
            "explain": "Formatting changes only the text you see. The comparison runs on the stored binary value, so it still fails. Python never compares numbers through their printed form.",
        },
        {
            "q": "How should 0.1 BTC be stored so that three buys and a sell of 0.3 net to exactly zero?",
            "options": [
                "As 10,000,000 satoshis, an integer, with the scale of 8 kept separately.",
                "As the binary decimal 0.1, rounded to eight places after every addition.",
                "As the text \"0.1\", converted to a binary decimal only when summing.",
            ],
            "correct": 0,
            "explain": "Integers add exactly, so whole satoshis give exactly zero. Rounding binary decimals after each step still leaves stored values that are not exact. Keeping text and converting at sum time brings the same binary error back at the worst moment.",
        },
        {
            "q": "Which of these values is stored exactly as an ordinary Python decimal number?",
            "options": [
                "0.25, because it equals one quarter, a power of one half.",
                "0.3, because it has only one digit after the decimal point.",
                "0.1, because it is the most common price step in markets.",
            ],
            "correct": 0,
            "explain": "Binary can represent sums of powers of one half exactly, and one quarter is one of them. The number of decimal digits does not matter: 0.3 and 0.1 have no finite binary form.",
        },
        {
            "q": "Where is a tolerance check such as <code>abs(x) &lt; 1e-9</code> appropriate?",
            "options": [
                "In research statistics such as a volatility estimate, where tiny errors change nothing.",
                "In end-of-day position checks, where the broker's totals are already rounded anyway.",
                "In cash reconciliation, where a tolerance absorbs any differences in rounding rules.",
            ],
            "correct": 0,
            "explain": "Statistics tolerate small errors, so comparing them with a tolerance is fine. Positions and cash must match exactly, and a tolerance there hides real breaks, such as a fee charged twice that happens to be small.",
        },
    ],
    "build": {
        "goal": "A position function that parses decimal text into integer units and a test that compares it with exact fractions.",
        "steps": [
            "Write to_units(text, scale) that turns \"0.1\" with scale 8 into 10,000,000 without using float().",
            "Write position(fills) that sums integer units and returns an integer.",
            "Generate 5,000 random fill lists from decimal text, some built to net to zero, and compare with fractions.Fraction.",
            "Assert that every zero-netting list gives exactly 0 and that every other list matches the Fraction total.",
        ],
        "check": "all 5,000 comparisons pass, and the morning-and-afternoon case from this page returns exactly 0.",
        "stretch": "add a format_units(units, scale) function that prints 10,000,000 as \"0.10000000\" and round-trips with to_units.",
        "mine": (
            "Find one place in code you use where a money value passes through float(), such as a CSV import or a report total. Write the input that breaks it "
            "and the replacement line."
        ),
        "rubric": [
            ("No binary decimals in the money path", "to_units and position never call float()."),
            ("Exact oracle", "Every result equals the fractions.Fraction total."),
            ("Zero means zero", "Zero-netting lists return exactly 0, compared with ==."),
            ("Your note names a breaking input", "It shows a value such as \"19.99\" that the old line gets wrong."),
        ],
        "threshold": "all four rows pass.",
        "weak": "rounding the binary total to eight places before the check, which passes this case and hides the next one.",
        "repair": "if a comparison fails, print the failing fills and both totals, and look for a float() call or a division that truncates.",
    },
}

PROBLEM["deeper"] = [
    ("Other places floats sneak into money", r"""
Fixing your own arithmetic is half the job, because floats also arrive from libraries. <code>json.loads</code> turns every number with
a decimal point into a float, so a price of 0.1 from a vendor API is already inexact when your code sees it. Ask the parser for decimals
instead:

```python
import json
from decimal import Decimal
msg = json.loads('{"px": 187.44, "qty": 300}', parse_float=Decimal)
print(type(msg["px"]), msg["px"])   # <class 'decimal.Decimal'> 187.44
```

<code>pandas.read_csv</code> reads the same column as float64 unless you name a type. Database drivers differ: psycopg returns
PostgreSQL <code>numeric</code> as <code>Decimal</code>, while a <code>double precision</code> column comes back as a float whatever you
do afterwards.

Browsers are the last trap. JavaScript stores every number as a 64-bit float, so an order id or a nanosecond timestamp above 2^53 sent as a
JSON number is rounded by the front end, and a trader sees an id that does not exist. Send ids, timestamps, and exact prices to web
clients as strings.
"""),
    ("Moving a live system from floats to integers", r"""
You rarely get to start over. A safe migration runs the old and new representations side by side. Add an integer column, such as
<code>px_ticks</code>, and write both on every insert. Backfill old rows by converting with a stated rule, for example
<code>round(px / tick)</code> with half-even rounding, and record the largest difference between <code>px_ticks × tick</code> and the old
float. A difference near 10^-12 is float noise. A difference near half a tick means some old prices were not on the grid, and those
rows need a person to look at them before you trust the new column.

Then move readers one at a time, compare their outputs under both columns for a few days, and drop the float column last. Keep the
conversion function in one shared module with tests, so every service converts the same way.
"""),
]

PROBLEM["interview"] = [
    ("A vendor's JSON API sends prices as numbers. How do you read them without losing precision?", r"""
Parse with <code>parse_float=Decimal</code>, or ask the vendor for strings, then convert to integer ticks at the boundary with a stated
rounding rule and reject any price off the tick grid. Never let the float form exist, since the error happens at parse time. Add a test
with a price such as 0.1 or 187.44 that round-trips exactly.
"""),
    ("Why might a trading UI show the wrong order id even though the database is right?", r"""
The id is larger than 2^53 and was sent as a JSON number. JavaScript parses it into a 64-bit float, which cannot represent every integer
that large, so the last digits change. Send 64-bit ids as strings, and add a test with the largest id in production.
"""),
    ("How would you check, in CI, that nobody reintroduces floats into money code?", r"""
Use types: <code>NewType</code> for ticks and cents, checked by mypy in CI on the money packages. Add a lint rule or a simple grep
check that flags <code>float(</code> and float literals in those packages. Keep a property test that compares the accounting code with
<code>fractions.Fraction</code> on random fills. Together they catch both a new float and a wrong total.
"""),
]

PROBLEM["interview"].append(('Where in the system should integer ticks turn back into decimal prices, and why there?', r"""
At the edges where a person or an outside system reads the value: the report renderer, the UI, and the outbound file or API, each with a
stated rounding rule. Everything inside, including storage, P&L, and comparisons, stays in integers, so totals are exact and two systems
agree. Converting earlier spreads float values into code that then compares or sums them, which is how the drift comes back. Keep the scale
next to the value, for example in the instrument's reference data, so the edge knows how many decimals to print.
"""))

PROBLEM["recall"] = [
    'Why does 0.1 + 0.1 + 0.1 - 0.3 leave a tiny non-zero number, and why does printing fewer decimals not fix the position check?',
    'How do you store 0.1 BTC so that three buys and one sell of 0.3 net to exactly zero? Name the unit and the scale.',
    'Where is a tolerance such as abs(x) &lt; 1e-9 acceptable, and where must the comparison be exact?',
]
