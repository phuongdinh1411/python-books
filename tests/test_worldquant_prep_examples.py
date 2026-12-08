"""Execute the labeled teaching examples directly from the roadmap guides.

Run: python -m unittest discover -s tests -p 'test_worldquant_prep_examples.py' -v
No third-party services are needed. The SQL drills run in the standard
library's sqlite3; the pandas/NumPy drills use the project's pinned
dependencies and are skipped if those are not installed. Deployment sketches
and unexecuted large-scale lab procedures are intentionally excluded.
"""

from collections import Counter, defaultdict
import importlib.util
from pathlib import Path
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / "worldquant-prep"
GUIDES = sorted(PREP.glob("week-*.md"))
DRILLS = [
    PREP / "python-craft-drills.md",
    PREP / "code-review-drills.md",
    PREP / "general-system-design.md",
    PREP / "low-level-design-drills.md",
    PREP / "senior-loop-drills.md",
]
PANDAS_DRILLS = PREP / "pandas-numpy-drills.md"
SQL_DRILLS = PREP / "sql-drills.md"
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.MULTILINE | re.DOTALL)
SQL_BLOCK = re.compile(r"^```sql\n(.*?)^```", re.MULTILINE | re.DOTALL)


def python_blocks(path, label):
    blocks = PYTHON_BLOCK.findall(path.read_text(encoding="utf-8"))
    return [(index, code) for index, code in enumerate(blocks, 1) if code.startswith(label)]


EXAMPLES = [
    (path, index, code)
    for path in GUIDES + DRILLS
    for index, code in python_blocks(path, "# runnable\n")
]
PANDAS_SETUP = [code for _, code in python_blocks(PANDAS_DRILLS, "# setup\n")]
PANDAS_SOLUTIONS = [code for _, code in python_blocks(PANDAS_DRILLS, "# solution\n")]
PANDAS_AVAILABLE = all(importlib.util.find_spec(name) for name in ("numpy", "pandas"))


# These checks extend the implementations extracted from Markdown rather than
# maintain independent copies of the algorithms.
EXTENSIONS = {
    "RunningMedian": '''
import random
rng = random.Random(42)
for _ in range(20):
    tracker = RunningMedian()
    prefix = []
    for value in [rng.randint(-100, 100) for _ in range(100)]:
        prefix.append(value)
        tracker.add(value)
        ordered = sorted(prefix)
        size = len(ordered)
        expected = Fraction(ordered[size // 2]) if size % 2 else Fraction(
            ordered[size // 2 - 1] + ordered[size // 2], 2
        )
        assert tracker.median() == expected
tracker = RunningMedian()
try:
    tracker.median()
except ValueError:
    pass
else:
    raise AssertionError("empty median accepted")
tracker.add(10 ** 100)
tracker.add(10 ** 100 + 1)
assert tracker.median() == Fraction(2 * 10 ** 100 + 1, 2)
''',
    "def reorder": '''
import random
rng = random.Random(42)
trades = [(t, rng.randint(1, 200), rng.randint(1, 10)) for t in range(50)]
rng.shuffle(trades)
ordered, rejected = reorder(trades, 100)
assert not rejected
assert ordered == sorted(trades)
for end in range(1, 50):
    selected = [trade for trade in trades if end - 5 < trade[0] <= end]
    expected = Fraction(sum(p * q for _, p, q in selected), sum(q for _, _, q in selected))
    assert vwap(ordered, end - 5, end) == expected
assert reorder([(10, 1, 1), (10, 2, 1)], 0)[1] == [(10, 2, 1)]
for invalid in (-1, -10):
    try:
        reorder([], invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("negative disorder accepted")
''',
    "def topological_order": '''
import random
rng = random.Random(42)
for _ in range(20):
    nodes = [f"n{i:02}" for i in range(30)]
    graph = {node: [p for p in nodes[:i] if rng.random() < 0.15]
             for i, node in enumerate(nodes)}
    order = topological_order(graph)
    position = {node: i for i, node in enumerate(order)}
    assert set(position) == set(graph)
    assert all(position[parent] < position[node]
               for node, parents in graph.items() for parent in parents)
for invalid in ({"a": ["a"]}, {"a": ["b"], "b": ["a"]},
                {"a": ["missing"]}, {"a": [], "b": ["a", "a"]}):
    try:
        topological_order(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid graph accepted")
try:
    finish_times({"a": []}, {"a": float("nan")})
except ValueError:
    pass
else:
    raise AssertionError("nonfinite duration accepted")
''',
    "def merge_intervals": '''
import random
rng = random.Random(42)
for _ in range(100):
    intervals = [tuple(sorted((rng.randrange(20), rng.randrange(20))))
                 for _ in range(20)]
    before = intervals.copy()
    result = merge_intervals(intervals)
    assert intervals == before
    expected = {x for start, end in intervals for x in range(start, end)}
    actual = {x for start, end in result for x in range(start, end)}
    assert actual == expected
    assert all(result[i][1] < result[i + 1][0] for i in range(len(result) - 1))
try:
    merge_intervals([(2, 1)])
except ValueError:
    pass
else:
    raise AssertionError("reversed interval accepted")
''',
    "TokenBucket": '''
from concurrent.futures import ThreadPoolExecutor
fixed = TokenBucket(10, 1, lambda: 0.0)
with ThreadPoolExecutor(max_workers=8) as pool:
    acquired = list(pool.map(lambda _: fixed.try_acquire()[0], range(100)))
assert sum(acquired) == 10
assert fixed.tokens == 0
for invalid in (0, -1, float("inf"), float("nan"), 11):
    try:
        fixed.try_acquire(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid token amount accepted")

async def cancellation_test() -> None:
    blocked = TokenBucket(1, 1, lambda: 0.0)
    assert blocked.try_acquire()[0]
    task = asyncio.create_task(blocked.acquire())
    await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    else:
        raise AssertionError("cancellation was swallowed")
    assert blocked.tokens == 0

asyncio.run(cancellation_test())
''',
    "TTLCache": '''
from concurrent.futures import ThreadPoolExecutor
clock = [0.0]
small = TTLCache(2, lambda: clock[0])
small.put("a", 1, 10)
small.put("b", 2, 10)
assert small.get("a") == 1
small.put("c", 3, 10)
try:
    small.get("b")
except KeyError:
    pass
else:
    raise AssertionError("LRU key was not evicted")
small.put("a", 4, 20)
clock[0] = 10
assert small.get("a") == 4
for invalid in (0, -1, float("inf"), float("nan")):
    try:
        small.put("bad", 0, invalid)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid TTL accepted")
concurrent = TTLCache(10, lambda: 0.0)
with ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(lambda i: concurrent.put(i, i, 10), range(100)))
assert len(concurrent.rows) == 10
assert all(key == value for key, (value, _) in concurrent.rows.items())
''',
    "class OrderBook": '''
import random

def oracle_add(resting, sequence, order_id, side, price, quantity):
    fills = []
    while quantity:
        crossing = [r for r in resting if r[1] != side and
                    (r[2] <= price if side == "B" else r[2] >= price)]
        if not crossing:
            break
        maker = min(crossing, key=lambda r: (r[2] if side == "B" else -r[2], r[3]))
        traded = min(quantity, maker[4])
        fills.append((order_id, maker[0], maker[2], traded))
        quantity -= traded
        maker[4] -= traded
        if maker[4] == 0:
            resting.remove(maker)
    if quantity:
        resting.append([order_id, side, price, sequence, quantity])
    return fills

rng = random.Random(42)
for _ in range(200):
    book, resting = OrderBook(), []
    pool = [f"o{i}" for i in range(12)]
    for step in range(60):
        live = {r[0] for r in resting}
        assert set(book.orders) == live
        idle = [i for i in pool if i not in live]
        if rng.random() < 0.3 or not idle:
            order_id = rng.choice(pool)
            hits = [r for r in resting if r[0] == order_id]
            for r in hits:
                resting.remove(r)
            assert book.cancel(order_id) == bool(hits)
        else:
            args = (rng.choice(idle), rng.choice("BS"), rng.randint(95, 105), rng.randint(1, 6))
            assert book.add(*args) == oracle_add(resting, step, *args)
        for side in "BS":
            prices = [r[2] for r in resting if r[1] == side]
            expected_best = (max if side == "B" else min)(prices) if prices else None
            assert book.best(side) == expected_best
            depth = {}
            for r in resting:
                if r[1] == side:
                    depth[r[2]] = depth.get(r[2], 0) + r[4]
            assert book.volume[side] == depth
            assert len(book.heaps[side]) <= 11
for invalid in (("z", "X", 100, 1), ("z", "B", 100, 0), ("z", "B", 100.5, 1), ("z", "B", 100, True)):
    try:
        OrderBook().add(*invalid)
    except ValueError:
        pass
    else:
        raise AssertionError(f"invalid order accepted: {invalid}")
duplicate = OrderBook()
duplicate.add("a", "B", 100, 1)
try:
    duplicate.add("a", "S", 120, 1)
except ValueError:
    pass
else:
    raise AssertionError("duplicate live id accepted")
''',
}


def prose(text):
    return re.sub(r"^```[^\n]*\n.*?^```", "", text, flags=re.MULTILINE | re.DOTALL)


def first_table(text):
    lines = []
    for line in prose(text).splitlines():
        if line.startswith("|"):
            lines.append(line)
        elif lines:
            break
    cells = [[cell.strip() for cell in line.strip("|").split("|")] for line in lines]

    def value(cell):
        if cell == "NULL":
            return None
        return int(cell) if re.fullmatch(r"-?\d+", cell) else cell

    return cells[0], [tuple(value(cell) for cell in row) for row in cells[2:]]


def sql_drills():
    text = SQL_DRILLS.read_text(encoding="utf-8")
    fixture = next(b for b in SQL_BLOCK.findall(text) if b.startswith("-- fixture"))
    drills = {}
    for section in re.split(r"^## (?=\d+\. )", text, flags=re.MULTILINE)[1:]:
        query = next(b for b in SQL_BLOCK.findall(section) if b.startswith("-- drill: "))
        name = query.split("\n", 1)[0].removeprefix("-- drill: ").strip()
        drills[name] = (query, first_table(section))
    return fixture, drills


# Independent brute-force answers for the SQL drills, run on random tables.
def random_market_data(rng):
    instruments = ["A", "B", "C"]
    trades = [(i, rng.choice(instruments), rng.randint(0, 200), rng.randint(95, 105),
               rng.randint(1, 6)) for i in range(1, rng.randint(2, 40))]
    quotes = [(name, ts, rng.randint(90, 100), rng.randint(101, 110))
              for name in instruments for ts in rng.sample(range(201), rng.randint(0, 8))]
    revisions = []
    for n in range(rng.randint(1, 6)):
        name = rng.choice(instruments)
        for seq in range(1, rng.randint(2, 5)):
            revisions.append((f"o{n}", name, rng.randint(0, 9), rng.randint(0, 200), seq))
    closes = [(name, day, rng.randint(90, 110))
              for name in instruments for day in rng.sample(range(1, 30), rng.randint(0, 12))]
    return {"trades": trades, "quotes": quotes, "revisions": revisions, "daily_closes": closes}


def trades_by_instrument(data):
    groups = defaultdict(list)
    for trade in sorted(data["trades"], key=lambda t: (t[2], t[0])):
        groups[trade[1]].append(trade)
    return sorted(groups.items())


def oracle_latest_revision(data, cutoff):
    best = {}
    for obs_id, name, value, available_at, seq in data["revisions"]:
        if available_at <= cutoff and (obs_id not in best or seq > best[obs_id][0]):
            best[obs_id] = (seq, (obs_id, name, value, seq))
    return [row for _, (_, row) in sorted(best.items())]


def oracle_top_trades(data, cutoff):
    rows = []
    for name, trades in trades_by_instrument(data):
        for trade in trades:
            rank = 1 + sum(other[4] > trade[4] for other in trades)
            if rank <= 2:
                rows.append((name, trade[0], trade[4], rank))
    return sorted(rows, key=lambda row: (row[0], row[3], row[1]))


def oracle_running_volume(data, cutoff):
    return [(name, t[0], t[2], t[4], sum(r[4] for r in trades[:i + 1]),
             sum(r[4] for r in trades[max(0, i - 2):i + 1]))
            for name, trades in trades_by_instrument(data) for i, t in enumerate(trades)]


def oracle_minute_bars(data, cutoff):
    bars = defaultdict(list)
    for trade in sorted(data["trades"], key=lambda t: (t[2], t[0])):
        bars[(trade[1], trade[2] // 60 * 60)].append(trade[3:])
    return [(name, start, rows[0][0], max(p for p, _ in rows), min(p for p, _ in rows),
             rows[-1][0], sum(q for _, q in rows)) for (name, start), rows in sorted(bars.items())]


def oracle_trading_islands(data, cutoff):
    days = defaultdict(list)
    for name, day, _ in data["daily_closes"]:
        days[name].append(day)
    rows = []
    for name, values in sorted(days.items()):
        islands = []
        for day in sorted(values):
            if islands and day == islands[-1][-1] + 1:
                islands[-1].append(day)
            else:
                islands.append([day])
        rows += [(name, island[0], island[-1], len(island)) for island in islands]
    return rows


def oracle_asof_quotes(data, cutoff):
    rows = []
    for trade_id, name, ts, _, _ in sorted(data["trades"]):
        eligible = [q for q in data["quotes"] if q[0] == name and q[1] <= ts]
        quote = max(eligible, key=lambda q: q[1]) if eligible else None
        rows.append((trade_id, name, ts) + ((quote[2], quote[3], ts - quote[1])
                                            if quote else (None, None, None)))
    return rows


def oracle_daily_change(data, cutoff):
    closes = sorted(data["daily_closes"])
    rows = []
    for i, (name, day, close) in enumerate(closes):
        previous = closes[i - 1] if i and closes[i - 1][0] == name else None
        change = close - previous[2] if previous and previous[1] == day - 1 else None
        rows.append((name, day, close, change))
    return rows


def oracle_trade_bursts(data, cutoff):
    rows = []
    for name, trades in trades_by_instrument(data):
        bursts = []
        for i, trade in enumerate(trades):
            if i == 0 or trade[2] - trades[i - 1][2] > 30:
                bursts.append([])
            bursts[-1].append(trade[2])
        rows += [(name, n, b[0], b[-1], len(b)) for n, b in enumerate(bursts, 1)]
    return rows


SQL_ORACLES = {
    "latest_revision": oracle_latest_revision,
    "top_trades": oracle_top_trades,
    "running_volume": oracle_running_volume,
    "minute_bars": oracle_minute_bars,
    "trading_islands": oracle_trading_islands,
    "asof_quotes": oracle_asof_quotes,
    "daily_change": oracle_daily_change,
    "trade_bursts": oracle_trade_bursts,
}


def heading_ids(text):
    ids = set()
    counts = {}
    for heading in re.findall(r"^#{1,6} (.+)$", prose(text), re.MULTILINE):
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading).lower()
        slug = re.sub(r"[^\w -]", "", heading).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        ids.add(slug if count == 0 else f"{slug}-{count}")
    return ids


class WorldQuantPrepExamples(unittest.TestCase):
    def test_week_count(self):
        self.assertEqual(len(GUIDES), 6)

    def test_labeled_example_count(self):
        counts = Counter(path.name for path, _, _ in EXAMPLES)
        self.assertEqual(sum(counts[path.name] for path in GUIDES), 11)
        self.assertEqual(counts["python-craft-drills.md"], 6)
        self.assertEqual(counts["code-review-drills.md"], 4)
        self.assertEqual(counts["general-system-design.md"], 1)
        self.assertEqual(counts["low-level-design-drills.md"], 3)
        self.assertEqual(counts["senior-loop-drills.md"], 3)
        self.assertEqual((len(PANDAS_SETUP), len(PANDAS_SOLUTIONS)), (1, 8))

    def test_review_snippets_compile(self):
        snippets = python_blocks(PREP / "code-review-drills.md", "# review: ")
        self.assertEqual(len(snippets), 4)
        for index, code in snippets:
            with self.subTest(snippet=index):
                compile(code, f"review snippet {index}", "exec")

    def test_sql_drills_match_expected_tables(self):
        fixture, drills = sql_drills()
        self.assertEqual(len(drills), 8)
        db = sqlite3.connect(":memory:")
        db.executescript(fixture)
        for name, (query, (header, rows)) in drills.items():
            with self.subTest(drill=name):
                cursor = db.execute(query, {"cutoff": 100})
                self.assertEqual([column[0] for column in cursor.description], header)
                self.assertEqual(cursor.fetchall(), rows)
        db.close()

    def test_sql_drills_against_python_oracles(self):
        fixture, drills = sql_drills()
        self.assertEqual(set(drills), set(SQL_ORACLES))
        rng = random.Random(42)
        for _ in range(100):
            data = random_market_data(rng)
            cutoff = rng.randint(0, 200)
            db = sqlite3.connect(":memory:")
            db.executescript(fixture)
            for table, rows in data.items():
                db.execute(f"DELETE FROM {table}")
                if rows:
                    marks = ", ".join("?" * len(rows[0]))
                    db.executemany(f"INSERT INTO {table} VALUES ({marks})", rows)
            for name, (query, _) in drills.items():
                actual = db.execute(query, {"cutoff": cutoff}).fetchall()
                self.assertEqual(actual, SQL_ORACLES[name](data, cutoff), name)
            db.close()

    def test_local_markdown_links(self):
        # Ignore code so expressions such as [x](y) are not treated as links.
        paths = [ROOT / "README.md", *(ROOT / "worldquant-prep").glob("*.md")]
        for path in paths:
            text = prose(path.read_text(encoding="utf-8"))
            for link in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", text):
                parsed = urlsplit(link)
                if parsed.scheme or parsed.netloc:
                    continue
                target = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
                with self.subTest(path=path.name, link=link):
                    self.assertTrue(target.is_relative_to(ROOT), f"Outside repository: {target}")
                    self.assertTrue(target.is_file(), f"Missing link target: {target}")
                    if parsed.fragment and target.is_file():
                        self.assertIn(
                            unquote(parsed.fragment),
                            heading_ids(target.read_text(encoding="utf-8")),
                            f"Missing heading in {target}",
                        )

    def test_local_problem_inventory(self):
        text = (ROOT / "worldquant-prep" / "quant-research-coding.md").read_text(
            encoding="utf-8"
        )
        problems = set(re.findall(r"coding-exercises\.md#([^)\s]+)", text))
        self.assertEqual(len(problems), 14)

    def test_exercise_specifications(self):
        text = (ROOT / "worldquant-prep" / "coding-exercises.md").read_text(encoding="utf-8")
        sections = re.split(r"^## \d+\. ", text, flags=re.MULTILINE)[1:]
        self.assertEqual(len(sections), 14)
        for section in sections:
            with self.subTest(exercise=section.splitlines()[0]):
                for marker in ("**Contract:", "**Example:", "**Solution:",
                               "**Oracle/tests:", "**Complexity:"):
                    self.assertIn(marker, section)

    def test_standalone_study_material(self):
        paths = [ROOT / "README.md", *(ROOT / "worldquant-prep").glob("*.md")]
        for path in paths:
            if path.name == "SOURCES.md":  # Historical provenance is not a study dependency.
                continue
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("cses-analyses", text)
                self.assertNotIn("CSES", text)


def example_test(path, code, extension=""):
    def test(self):
        script_text = code + "\n" + extension
        compile(script_text, str(path), "exec")
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "example.py"
            script.write_text(script_text, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-I", str(script)],
                cwd=directory,
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
        self.assertEqual(
            result.returncode,
            0,
            f"{path.name}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )

    return test


for path, index, code in EXAMPLES:
    name = f"test_{path.stem.replace('-', '_')}_example_{index}"
    setattr(WorldQuantPrepExamples, name, example_test(path, code))
    for marker, extension in EXTENSIONS.items():
        if path in GUIDES and marker in code:
            setattr(
                WorldQuantPrepExamples,
                name + "_extended",
                example_test(path, code, extension),
            )

for index, solution in enumerate(PANDAS_SOLUTIONS, 1):
    test = example_test(PANDAS_DRILLS, "\n".join(PANDAS_SETUP + [solution]))
    setattr(
        WorldQuantPrepExamples,
        f"test_pandas_numpy_drills_solution_{index}",
        unittest.skipUnless(PANDAS_AVAILABLE, "pandas/NumPy are not installed")(test),
    )


if __name__ == "__main__":
    unittest.main()
