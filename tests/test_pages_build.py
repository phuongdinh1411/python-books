"""The Markdown book sites build, every internal link resolves, and pages render."""
import html.parser
import json
import posixpath
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

import sys
sys.path.insert(0, str(ROOT / "tools" / "pages"))
import build_books  # noqa: E402
import gen_algomonster_docs  # noqa: E402


class LinkCollector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag in ("a", "link") and a.get("href"):
            self.hrefs.append(a["href"])
        if tag == "script" and a.get("src"):
            self.hrefs.append(a["src"])


class TestPagesBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name).resolve()
        code = build_books.main(["--out", str(cls.out)])
        assert code == 0, "build_books reported link errors"
        cfg = json.loads((ROOT / "site" / "sites.json").read_text())
        books = [s for s in cfg["sites"] if s.get("build") == "markdown" and s["status"] == "live"]
        cls.slugs = [s["slug"] for s in books]
        cls.sources = {s["slug"]: s["source"] for s in books}
        cls.static = {s["slug"] for s in cfg["sites"] if s.get("build") != "markdown" and s["status"] == "live"}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_book_has_an_index_assets_and_search(self):
        for slug in self.slugs:
            site = self.out / slug
            for name in ("index.html", "assets/book.css", "assets/book.js", "search.json"):
                self.assertTrue((site / name).is_file(), f"{slug}/{name}")
            self.assertTrue(json.loads((site / "search.json").read_text()), f"{slug} search index is empty")

    def test_one_page_per_markdown_file(self):
        for slug in self.slugs:
            src = ROOT / self.sources[slug]
            n_md = len([p for p in src.rglob("*.md")
                        if not any(part.startswith(".") for part in p.relative_to(src).parts)])
            n_html = len(list((self.out / slug).rglob("*.html")))
            self.assertEqual(n_md, n_html, slug)

    def test_internal_links_and_anchors_resolve(self):
        pages = {}
        for slug in self.slugs:
            for f in (self.out / slug).rglob("*.html"):
                p = LinkCollector()
                p.feed(f.read_text())
                pages[f.resolve()] = p
        for f, parsed in pages.items():
            for href in parsed.hrefs:
                if href.startswith(("http:", "https:", "mailto:")):
                    continue
                path, _, frag = href.partition("#")
                target = (f.parent / path).resolve() if path else f
                if target.is_dir() or path.endswith("/") or path in ("", "./"):
                    top = target.relative_to(self.out.resolve()).parts[:1] if target != self.out.resolve() else ()
                    if top and top[0] in self.static or target == self.out.resolve():
                        continue          # another site (quant-swe) or the Pages home, assembled separately
                    target = target / "index.html" if target.is_dir() or path.endswith("/") or path == "./" else target
                self.assertTrue(target.is_file(), f"{f.relative_to(self.out)} -> {href}")
                if frag and target.suffix == ".html":
                    ids = pages[target.resolve()].ids if target.resolve() in pages else set()
                    self.assertIn(frag, ids, f"{f.relative_to(self.out)} -> {href}")

    def test_answers_render_as_details_with_markdown_inside(self):
        page = (self.out / "data-engineering" / "01-sql-fundamentals" / "index.html").read_text()
        self.assertIn("<details><summary>Answer</summary>", page)
        self.assertNotIn("<p>&lt;details&gt;", page)
        self.assertRegex(page, r"<details><summary>Answer</summary>\s*<p>")

    def test_code_is_highlighted_and_tables_wrapped(self):
        page = (self.out / "effective-python" / "chapter-07-concurrency-and-parallelism-summary.html").read_text()
        self.assertIn('<pre class="highlight" data-lang="python">', page)
        de = (self.out / "data-engineering" / "index.html").read_text()
        self.assertIn('<div class="table-wrap"><table>', de)


class TestAlgoMonsterModulePages(unittest.TestCase):
    def test_module_pages_match_the_docstrings(self):
        stale = [p.relative_to(ROOT).as_posix() for p, text in gen_algomonster_docs.outputs().items()
                 if not p.exists() or p.read_text(encoding="utf-8") != text]
        self.assertEqual(stale, [], "run: python3 tools/pages/gen_algomonster_docs.py")

    def test_every_lesson_and_problem_is_on_a_module_page(self):
        modules = gen_algomonster_docs.read_course_map()
        self.assertEqual(len(modules), 10)
        listed = {it.path for m in modules for it in m.items}
        course = gen_algomonster_docs.COURSE
        on_disk = {p.relative_to(course).as_posix() for p in course.glob("m*/[lp][0-9]*.py")}
        self.assertEqual(sorted(listed - on_disk), [], "course map names a missing file")
        self.assertEqual(len(listed), 114)


if __name__ == "__main__":
    unittest.main()
