#!/usr/bin/env python3
"""Render Markdown books listed in site/sites.json into static sites.

Each entry with "build": "markdown" is rendered from its "source" folder into
<out>/<slug>/. Relative links between Markdown files are rewritten to the
generated pages and checked: a link to a missing file or a missing heading
anchor fails the build.

    python tools/pages/build_books.py --out _build
"""
from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

from markdown_it import MarkdownIt
from mdit_py_plugins.tasklists import tasklists_plugin
from pygments import highlight as pyg_highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REPO_URL = "https://github.com/phuongdinh1411/python-books"
FORMATTER = HtmlFormatter(nowrap=True)
LANG_ALIASES = {"proto": "protobuf", "dockerfile": "docker", "conf": "ini", "env": "bash", "sh": "bash", "shell": "bash"}


# ---------------------------------------------------------------- markdown

def highlight_code(code: str, lang: str, _attrs) -> str:
    lang = (lang or "").strip().split()[0].lower() if lang else ""
    lang = LANG_ALIASES.get(lang, lang)
    label = f' data-lang="{html.escape(lang)}"' if lang else ""
    try:
        lexer = get_lexer_by_name(lang) if lang else None
    except ClassNotFound:
        lexer = None
    body = pyg_highlight(code, lexer, FORMATTER) if lexer else html.escape(code)
    return f'<pre class="highlight"{label}><code>{body}</code></pre>\n'


def make_md() -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": True, "highlight": highlight_code})
    md.enable("table").enable("strikethrough")
    md.use(tasklists_plugin)
    return md


def plain_text(inline) -> str:
    out = []
    for child in inline.children or []:
        if child.type in ("text", "code_inline"):
            out.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            out.append(" ")
    return "".join(out).strip()


def github_slug(text: str, seen: dict[str, int]) -> str:
    slug = re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")
    n = seen.get(slug, 0)
    seen[slug] = n + 1
    return slug if n == 0 else f"{slug}-{n}"


# ---------------------------------------------------------------- model

@dataclass
class Page:
    src: Path                  # absolute path of the .md file
    rel_src: str               # path inside the book folder, e.g. "01-sql/README.md"
    out: str                   # output path inside the site, e.g. "01-sql/index.html"
    url: str                   # link form, e.g. "01-sql/" or "chapter-01.html"
    title: str = ""
    tokens: list = field(default_factory=list)
    anchors: set[str] = field(default_factory=set)
    headings: list[tuple[int, str, str]] = field(default_factory=list)  # (level, text, id)
    description: str = ""


@dataclass
class Book:
    slug: str
    title: str
    source: str                # repo-relative folder
    order: list[str]
    sections: list[dict] = field(default_factory=list)  # [{"title": ..., "prefix": ...}]
    pages: list[Page] = field(default_factory=list)
    images: set[str] = field(default_factory=set)  # image files to copy, relative to the book folder

    def page_for(self, repo_path: str) -> Page | None:
        for p in self.pages:
            if p.src == (ROOT / repo_path).resolve():
                return p
        return None


def out_paths(rel: str) -> tuple[str, str]:
    p = Path(rel)
    if p.name.lower() == "readme.md":
        d = p.parent.as_posix()
        return (f"{d}/index.html" if d != "." else "index.html", f"{d}/" if d != "." else "./")
    html_path = p.with_suffix(".html").as_posix()
    return html_path, html_path


def collect_pages(book: Book) -> None:
    folder = ROOT / book.source
    files = sorted(folder.rglob("*.md"))
    files = [f for f in files if not any(part.startswith(".") for part in f.relative_to(folder).parts)]
    rels = [f.relative_to(folder).as_posix() for f in files]

    def key(rel: str) -> tuple:
        if rel in book.order:
            return (0, book.order.index(rel))
        return (1, rel != "README.md", rel)

    for rel in sorted(rels, key=key):
        out, url = out_paths(rel)
        book.pages.append(Page(src=(folder / rel).resolve(), rel_src=rel, out=out, url=url))


def parse_pages(book: Book, md: MarkdownIt) -> None:
    for page in book.pages:
        tokens = md.parse(page.src.read_text(encoding="utf-8"))
        seen: dict[str, int] = {}
        for i, tok in enumerate(tokens):
            if tok.type == "heading_open":
                text = plain_text(tokens[i + 1])
                hid = github_slug(text, seen)
                tok.attrSet("id", hid)
                page.anchors.add(hid)
                level = int(tok.tag[1])
                page.headings.append((level, text, hid))
                if level == 1 and not page.title:
                    page.title = text
            elif tok.type == "paragraph_open" and not page.description:
                page.description = plain_text(tokens[i + 1])[:200]
        page.title = page.title or Path(page.rel_src).stem
        page.tokens = tokens


# ---------------------------------------------------------------- links

class LinkError(Exception):
    pass


def resolve_link(href: str, page: Page, book: Book, books: dict[str, Book], live: list[dict]) -> str:
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//"):
        return href                                     # absolute URL, mailto:, ...
    path, _, frag = href.partition("#")
    here_dir = posixpath.dirname(page.out)
    if not path:                                        # same-page anchor
        if frag and frag not in page.anchors:
            raise LinkError(f"{book.source}/{page.rel_src}: missing anchor #{frag}")
        return href

    target = (page.src.parent / path).resolve()
    try:
        repo_rel = target.relative_to(ROOT).as_posix()
    except ValueError:
        raise LinkError(f"{book.source}/{page.rel_src}: link leaves the repository: {href}")
    if not target.exists():
        raise LinkError(f"{book.source}/{page.rel_src}: broken link {href}")
    suffix = f"#{frag}" if frag else ""
    site_dir = posixpath.join(book.slug, here_dir) if here_dir else book.slug

    # 1. A page in any Markdown book (this one or another)
    for other in books.values():
        tp = other.page_for(repo_rel) if target.is_file() else other.page_for(repo_rel + "/README.md")
        if tp:
            if frag and frag not in tp.anchors:
                raise LinkError(f"{book.source}/{page.rel_src}: missing anchor #{frag} in {repo_rel}")
            dest = posixpath.join(other.slug, tp.url if tp.url != "./" else "")
            rel = posixpath.relpath(dest, site_dir)
            if tp.url.endswith("/") or tp.url == "./":
                rel = rel.rstrip("/") + "/" if rel != "." else "./"
            return rel + suffix

    # 2. The repository root README: the Pages home
    if repo_rel == "README.md":
        return posixpath.relpath(".", site_dir) + "/"

    # 3. A README of a folder that hosts a static site (e.g. quant-swe-course/guide)
    if target.name.lower() == "readme.md":
        folder = posixpath.dirname(repo_rel)
        for s in live:
            if s.get("build") != "markdown" and (s["source"] == folder or s["source"].startswith(folder + "/")):
                return posixpath.relpath(s["slug"], site_dir) + "/" + suffix

    # 4. Anything else in the repository: link to GitHub
    kind = "tree" if target.is_dir() else "blob"
    return f"{REPO_URL}/{kind}/main/{repo_rel}{suffix}"


def collect_image(src: str, page: Page, book: Book) -> None:
    """Record a relative image so render_book copies it; it must live inside the book folder."""
    if re.match(r"^[a-z][a-z0-9+.-]*:", src, re.I) or src.startswith("//"):
        return
    target = (page.src.parent / src.partition("#")[0]).resolve()
    folder = (ROOT / book.source).resolve()
    if not target.is_file():
        raise LinkError(f"{book.source}/{page.rel_src}: missing image {src}")
    try:
        book.images.add(target.relative_to(folder).as_posix())
    except ValueError:
        raise LinkError(f"{book.source}/{page.rel_src}: image outside the book folder: {src}")


def rewrite_links(tokens, page: Page, book: Book, books: dict[str, Book], live: list[dict], errors: list[str]) -> None:
    for tok in tokens:
        for child in tok.children or []:
            if child.type == "image":
                try:
                    collect_image(child.attrGet("src") or "", page, book)
                except LinkError as e:
                    errors.append(str(e))
            elif child.type == "link_open":
                href = child.attrGet("href") or ""
                try:
                    child.attrSet("href", resolve_link(href, page, book, books, live))
                except LinkError as e:
                    errors.append(str(e))
                if str(child.attrGet("href")).startswith("http"):
                    child.attrSet("rel", "noopener")


# ---------------------------------------------------------------- render

def section_index(page: Page, book: Book) -> list[dict]:
    """Split a page into searchable sections at h1-h3."""
    entries, current, buf = [], {"h": page.title, "a": ""}, []

    def flush():
        text = re.sub(r"\s+", " ", " ".join(buf)).strip()
        if text or current["a"]:
            entries.append({"p": page.url, "t": page.title, "h": current["h"], "a": current["a"], "x": text[:1500]})

    toks = page.tokens
    for i, tok in enumerate(toks):
        if tok.type == "heading_open" and int(tok.tag[1]) <= 3:
            flush()
            current, buf = {"h": plain_text(toks[i + 1]), "a": tok.attrGet("id")}, []
        elif tok.type == "inline" and not (i and toks[i - 1].type == "heading_open"):
            buf.append(plain_text(tok))
    flush()
    return entries


def dir_href(href: str) -> str:
    """Link to a folder's index.html as the folder itself: "a/index.html" -> "a/"."""
    if href == "index.html":
        return "./"
    return href[: -len("index.html")] if href.endswith("/index.html") else href


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def nav_label(title: str, page: "Page | None" = None) -> str:
    if page is not None and page.rel_src == "README.md":
        return "Overview"
    return re.sub(r"^(Chapter|Pillar|Module) (\d+): ", r"\2. ", title)


def section_for(page: Page, book: Book) -> dict | None:
    """Sidebar group of a page: the first section whose prefix matches."""
    for s in book.sections:
        if page.rel_src.startswith(s["prefix"]):
            return s
    return None


def nav_html(page: Page, book: Book) -> str:
    """The sidebar outline. Consecutive pages of one section form a group: a heading, or with
    "collapse": true a <details> block that is open only while the current page is inside it."""
    def item(p: Page, label: str, cls: str = "") -> str:
        href = dir_href(posixpath.relpath(p.out, posixpath.dirname(page.out) or "."))
        current = ' aria-current="page"' if p is page else ""
        cls = f' class="{cls}"' if cls else ""
        return f'<li><a{cls} href="{esc(href)}" data-page="{esc(p.url)}"{current}>{esc(label)}</a></li>'

    def label_in(p: Page, s: dict | None) -> str:
        if s and s.get("collapse") and p.rel_src == s["prefix"] + "README.md":
            return "Overview"                       # the group's own README
        return nav_label(p.title, p)

    runs: list[tuple[dict | None, list[Page]]] = []
    for p in book.pages:
        s = section_for(p, book)
        if runs and (runs[-1][0] or {}).get("title") == (s or {}).get("title"):
            runs[-1][1].append(p)
        else:
            runs.append((s, [p]))

    out = []
    for s, pages in runs:
        if s is None:
            out += [item(p, label_in(p, s)) for p in pages]
        elif s.get("collapse") and len(pages) == 1:
            out.append(item(pages[0], s["title"], "outline-section-link"))
        elif s.get("collapse"):
            is_open = " open" if page in pages else ""
            items = "".join(item(p, label_in(p, s)) for p in pages)
            out.append(f'<li class="outline-section"><details{is_open}><summary>{esc(s["title"])}'
                       f'<span class="outline-count">{len(pages)}</span></summary>'
                       f'<ol class="outline-sub">{items}</ol></details></li>')
        else:
            out.append(f'<li class="outline-group" role="presentation">{esc(s["title"])}</li>')
            out += [item(p, label_in(p, s)) for p in pages]
    return "".join(out)


def render_book(book: Book, md: MarkdownIt, out_root: Path, home_title: str) -> list[dict]:
    template = (HERE / "template.html").read_text(encoding="utf-8")
    site = out_root / book.slug
    search = []
    for idx, page in enumerate(book.pages):
        depth = page.out.count("/")
        base = "../" * depth or "./"
        home = "../" * (depth + 1)
        body = md.renderer.render(page.tokens, md.options, {})
        body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")

        nav = [nav_html(page, book)]

        h2s = [(t, a) for lvl, t, a in page.headings if lvl == 2]
        toc = ""
        if len(h2s) > 1:
            items = "".join(f'<li><a href="#{esc(a)}">{esc(t)}</a></li>' for t, a in h2s)
            toc = f'<p class="toc-title">On this page</p><ol>{items}</ol>'

        def pager_link(p: Page | None, rel: str) -> str:
            if not p:
                return "<span></span>"
            href = posixpath.relpath(p.out, posixpath.dirname(page.out) or ".")
            href = dir_href(href)
            word = "Previous" if rel == "prev" else "Next"
            return f'<a class="pager-{rel}" rel="{rel}" href="{esc(href)}"><span>{word}</span>{esc(nav_label(p.title, p))}</a>'

        prev_p = book.pages[idx - 1] if idx > 0 else None
        next_p = book.pages[idx + 1] if idx + 1 < len(book.pages) else None
        source_url = f"{REPO_URL}/blob/main/{book.source}/{page.rel_src}"
        doc = (template
               .replace("{{title}}", esc(page.title))
               .replace("{{book}}", esc(book.title))
               .replace("{{home_title}}", esc(home_title))
               .replace("{{description}}", esc(page.description))
               .replace("{{base}}", base)
               .replace("{{home}}", home)
               .replace("{{slug}}", esc(book.slug))
               .replace("{{page}}", esc(page.url))
               .replace("{{nav}}", "".join(nav))
               .replace("{{toc}}", toc)
               .replace("{{prev}}", pager_link(prev_p, "prev"))
               .replace("{{next}}", pager_link(next_p, "next"))
               .replace("{{source}}", esc(source_url))
               .replace("{{count}}", str(len(book.pages)))
               .replace("{{body}}", body))
        target = site / page.out
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc, encoding="utf-8")
        search.extend(section_index(page, book))

    for rel in sorted(book.images):                 # pages keep their folder, so relative src still works
        (site / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / book.source / rel, site / rel)

    assets = site / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    css = (HERE / "assets" / "book.css").read_text(encoding="utf-8")
    light = HtmlFormatter(style="default").get_style_defs(".highlight")
    dark = HtmlFormatter(style="github-dark").get_style_defs(".highlight")
    css += "\n/* Pygments */\n" + light + "\n@media (prefers-color-scheme: dark) {\n" + dark + "\n}\n"
    (assets / "book.css").write_text(css, encoding="utf-8")
    shutil.copy(HERE / "assets" / "book.js", assets / "book.js")
    (site / "search.json").write_text(json.dumps(search, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return search


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default="_build", help="output folder (default: _build)")
    ap.add_argument("--only", action="append", help="build only this slug (repeatable)")
    args = ap.parse_args(argv)

    config = json.loads((ROOT / "site" / "sites.json").read_text(encoding="utf-8"))
    live = [s for s in config["sites"] if s.get("status") == "live"]
    books = {s["slug"]: Book(s["slug"], s["title"], s["source"], s.get("order", []), s.get("sections", []))
             for s in live if s.get("build") == "markdown"}
    md = make_md()
    for book in books.values():
        collect_pages(book)
        parse_pages(book, md)

    errors: list[str] = []
    for book in books.values():
        for page in book.pages:
            rewrite_links(page.tokens, page, book, books, live, errors)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"{len(errors)} link error(s)", file=sys.stderr)
        return 1

    out_root = (ROOT / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    for slug, book in books.items():
        if args.only and slug not in args.only:
            continue
        shutil.rmtree(out_root / slug, ignore_errors=True)
        sections = render_book(book, md, out_root, config.get("title", "Python books"))
        print(f"{slug}: {len(book.pages)} pages, {len(sections)} search sections -> {out_root / slug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
