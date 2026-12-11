"""Keep the numbers quoted in the prep READMEs equal to what is on disk, and keep
company-specific material out of the company-neutral core.

Run: python -m unittest discover -s tests -p 'test_prep_inventory.py' -v
(or `make test-prep` for every prep suite). Standard library only.

Each CLAIMS row is (file, regex with one number group, actual count). When a
count changes, update the prose and this test fails until both agree, instead
of the README silently drifting.
"""

from pathlib import Path
import json
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
PREP = ROOT / "quant-prep"
CORE = PREP / "core"
OVERLAYS = PREP / "overlays"
ALGO = PREP / "algomonster-quant-course"
TM = ROOT / "tradermath"


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def lessons() -> list[Path]:
    return sorted(ALGO.glob("m*/l*.py"))


def problems() -> list[Path]:
    return sorted(ALGO.glob("m*/p*.py"))


def reconstructed() -> int:
    return sum("Status: RECONSTRUCTED" in text(p) for p in lessons())


def catalogue() -> list[dict]:
    return json.loads(text(TM / "data" / "tradermath-catalogue.json"))


def python_entries() -> list[dict]:
    return [e for e in catalogue() if "Python" in e["languages"]]


def free_statements() -> int:
    return len(re.findall(r"^\*\*\[", text(TM / "practice" / "README.md"), re.MULTILINE))


def course_lessons() -> int:
    return len(re.findall(r"^\| \d+ \|", text(TM / "guides" / "tradermath-course.md"), re.MULTILINE))


def quantt_links() -> int:
    urls = set(re.findall(r"\]\((https://www\.quantt\.co\.uk/resources/[^)\s]+)\)",
                          text(CORE / "quantt-index.md")))
    return len(urls)


CLAIMS = [
    # AlgoMonster course
    (ROOT / "README.md", r"(\d+) lessons and \d+ tested problem sets", lambda: len(lessons())),
    (ROOT / "README.md", r"\d+ lessons and (\d+) tested problem sets", lambda: len(problems())),
    (CORE / "guide.md", r"the (\d+) paywalled lessons", reconstructed),
    (CORE / "guide.md", r"the (\d+) free lessons", lambda: len(lessons()) - reconstructed()),
    (CORE / "guide.md", r"all (\d+) problem sets", lambda: len(problems())),
    (ALGO / "README.md", r"\| Lessons, paywalled \| (\d+) \|", reconstructed),
    (ALGO / "README.md", r"\| Lessons, free on the site \| (\d+) \|", lambda: len(lessons()) - reconstructed()),
    (ALGO / "README.md", r"\| Problem sets \| (\d+) \|", lambda: len(problems())),
    # Quantt link index
    (CORE / "quantt-index.md", r"index of the (\d+) articles", quantt_links),
    (CORE / "guide.md", r"links to all (\d+) Quantt", quantt_links),
    # tradermath
    (TM / "README.md", r"# (\d+) free coding problems", free_statements),
    (TM / "README.md", r"The (\d+) free practice problems", free_statements),
    (TM / "README.md", r"all (\d+) lessons", course_lessons),
    (TM / "guides" / "course-overview.md", r"\((\d+) lessons, 7 sections\)", course_lessons),
    (TM / "practice" / "README.md", r"## The (\d+) free statements", free_statements),
    (TM / "practice" / "README.md", r"\((\d+) problems\)", lambda: len(catalogue())),
    (TM / "practice" / "README.md", r"\*\*(\d+) advertise Python support", lambda: len(python_entries())),
    (TM / "practice" / "README.md", r"; (\d+) of those are free\*\*",
     lambda: sum(not e["premium"] for e in python_entries())),
    (TM / "practice" / "README.md", r"The other (\d+) are premium",
     lambda: sum(e["premium"] for e in python_entries())),
    (TM / "practice" / "README.md", r"C\+\+-only entries \((\d+)\)",
     lambda: len(catalogue()) - len(python_entries())),
    (PREP / "README.md", r"(\d+) practice problems", free_statements),
]


class QuotedCounts(unittest.TestCase):
    def test_counts_match_files(self):
        for path, pattern, actual in CLAIMS:
            with self.subTest(file=str(path.relative_to(ROOT)), pattern=pattern):
                matches = re.findall(pattern, text(path))
                self.assertTrue(matches, "phrase not found; update CLAIMS if the prose changed")
                for quoted in matches:
                    self.assertEqual(int(quoted), actual())

    def test_free_statements_match_solutions(self):
        # Every free statement needs a reference solution entry with its problem URL.
        solutions = text(TM / "practice" / "tradermath_free.py")
        readme = text(TM / "practice" / "README.md")
        urls = re.findall(r"^\*\*\[[^\]]+\]\((https://www\.tradermath\.org/coding/problems/[^)]+)\)",
                          readme, re.MULTILINE)
        self.assertEqual(len(urls), free_statements())
        missing = [u for u in urls if u not in solutions]
        self.assertEqual(missing, [])

    def test_lessons_and_problems_have_tests_wired(self):
        self.assertIn('glob("m*/p*.py")', text(ALGO / "test_problems.py"))
        self.assertTrue(lessons() and problems())


class CompanyNeutralCore(unittest.TestCase):
    # Third-party article titles in the link index may name firms; that is not core prose.
    EXEMPT = {"quantt-index.md"}
    LINK_TO_OVERLAY = re.compile(r"\[[^\]\n]*\]\([^)\s]*overlays/[^)\s]*\)")

    def test_overlay_companies_stay_out_of_core(self):
        companies = sorted(p.name for p in OVERLAYS.iterdir() if p.is_dir())
        self.assertTrue(companies)
        for path in sorted(CORE.rglob("*")):
            if not path.is_file() or path.suffix not in {".md", ".py"} or path.name in self.EXEMPT:
                continue
            lines = self.LINK_TO_OVERLAY.sub("", text(path)).lower().splitlines()
            for company in companies:
                with self.subTest(file=str(path.relative_to(ROOT)), company=company):
                    hits = [n for n, line in enumerate(lines, 1) if company in line]
                    self.assertEqual(hits, [], f"move these lines to overlays/{company}/")

    def test_each_overlay_has_a_readme_listed_in_the_index(self):
        index = text(OVERLAYS / "README.md")
        for overlay in (p for p in OVERLAYS.iterdir() if p.is_dir()):
            with self.subTest(overlay=overlay.name):
                self.assertTrue((overlay / "README.md").is_file())
                self.assertIn(f"({overlay.name}/README.md)", index)


class NoCopiedThirdPartyText(unittest.TestCase):
    def test_quantt_folder_is_link_only(self):
        self.assertFalse((PREP / "quantt-resources").exists())
        for path in PREP.rglob("*.md"):
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn("Copied from Quantt", text(path))


if __name__ == "__main__":
    unittest.main()
