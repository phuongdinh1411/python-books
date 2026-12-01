"""Execute the labeled teaching examples directly from the roadmap guides.

Run: python -m unittest discover -s tests -p 'test_worldquant_prep_examples.py' -v
No third-party services or packages are needed. SQL and deployment sketches
are intentionally excluded, as are unexecuted large-scale lab procedures.
"""

from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
GUIDES = sorted((ROOT / "worldquant-prep").glob("week-*.md"))
PYTHON_BLOCK = re.compile(r"^```python\n(.*?)^```", re.MULTILINE | re.DOTALL)
EXAMPLES = [
    (path, index, code)
    for path in GUIDES
    for index, code in enumerate(PYTHON_BLOCK.findall(path.read_text(encoding="utf-8")), 1)
    if code.startswith("# runnable\n")
]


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
}


class WorldQuantPrepExamples(unittest.TestCase):
    def test_week_count(self):
        self.assertEqual(len(GUIDES), 6)

    def test_labeled_example_count(self):
        self.assertEqual(len(EXAMPLES), 10)

    def test_local_markdown_links(self):
        # Ignore code so expressions such as [x](y) are not treated as links.
        for path in (ROOT / "worldquant-prep").glob("*.md"):
            text = re.sub(r"^```[^\n]*\n.*?^```", "", path.read_text(encoding="utf-8"),
                          flags=re.MULTILINE | re.DOTALL)
            for link in re.findall(r"\[[^\]\n]+\]\(([^)\s]+)\)", text):
                parsed = urlsplit(link)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                target = (path.parent / unquote(parsed.path)).resolve()
                with self.subTest(path=path.name, link=link):
                    self.assertTrue(target.is_file(), f"Missing link target: {target}")

    def test_companion_problem_inventory(self):
        text = (ROOT / "worldquant-prep" / "quant-research-coding.md").read_text(
            encoding="utf-8"
        )
        problems = set(re.findall(
            r"https://github\.com/phuongdinh1411/cses-analyses/blob/main/"
            r"worldquant/([a-z_]+\.md)", text
        ))
        problems.discard("worldquant_study_plan.md")
        self.assertEqual(len(problems), 14)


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
        if marker in code:
            setattr(
                WorldQuantPrepExamples,
                name + "_extended",
                example_test(path, code, extension),
            )


if __name__ == "__main__":
    unittest.main()
