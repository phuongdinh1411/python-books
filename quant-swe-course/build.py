#!/usr/bin/env python3
"""Build the course guide from the Python content sources.

    python3 build.py            # regenerate guide/content, guide/js data, docs, diagrams

Sources:
  source/course.py              course map (modules, problems)
  source/modules/<id>.py        one MODULE dict per concept module
  source/problems/<id>.py       one PROBLEM dict per problem lesson
  source/patterns.py            PATTERNS and DRILLS for the playbook
  source/labs.py                LABS (interactive calculators)

Outputs are committed so the guide runs as static files without Python.
"""
from __future__ import annotations

import html
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "source"
GUIDE = ROOT / "guide"
FORMAL_HEADING = "Write the Rule Down"


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, name)


course_map = load(SRC / "course.py", "COURSE")
TRACKS = load(SRC / "course.py", "TRACKS")
PROBLEM_TRACKS = load(SRC / "course.py", "PROBLEM_TRACKS")
PATTERNS = load(SRC / "patterns.py", "PATTERNS")
DRILLS = load(SRC / "patterns.py", "DRILLS")
LABS = load(SRC / "labs.py", "LABS")
PATTERN_IDS = {p["id"] for p in PATTERNS}


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def _code_blocks(text: str) -> tuple[str, list[str]]:
    """Pull code out before paragraph splitting so blank lines inside code survive.

    Accepts ```lang fenced blocks (escaped here) and raw <pre>...</pre> blocks (kept as written).
    """
    import re
    blocks: list[str] = []

    def keep(html_block: str) -> str:
        blocks.append(html_block)
        return f"\n\n@@CODE{len(blocks) - 1}@@\n\n"

    def fence(m: "re.Match[str]") -> str:
        lang = m.group(1) or "python"
        body = html.escape(m.group(2).strip("\n"), quote=False)
        return keep(f'<pre><code class="language-{lang}">{body}</code></pre>')

    text = re.sub(r"```([a-z]*)\n(.*?)```", fence, text, flags=re.S)
    text = re.sub(r"<pre>.*?</pre>", lambda m: keep(m.group(0)), text, flags=re.S)
    return text, blocks


def paras(text: str | list[str]) -> str:
    """Accept a string of blank-line separated paragraphs or a list; keep inline HTML."""
    blocks: list[str] = []
    if isinstance(text, list):
        parts = text
    else:
        text, blocks = _code_blocks(text)
        parts = [p.strip() for p in text.strip().split("\n\n") if p.strip()]
    out = []
    for p in parts:
        if p.startswith("@@CODE") and p.endswith("@@"):
            out.append(blocks[int(p[6:-2])])
            continue
        p = " ".join(p.split()) if not p.lstrip().startswith(("<pre", "<div", "<table", "<ul", "<ol")) else p.strip()
        out.append(p if p.startswith("<") and not p.startswith(("<code", "<strong", "<em", "<a ")) else f"<p>{p}</p>")
    return "\n".join(out)


def quiz_html(qs: list[dict], prefix: str) -> str:
    import random
    blocks = []
    for qi, q in enumerate(qs):
        # Authors write the correct option first; shuffle deterministically so its
        # position never gives the answer away.
        order = list(range(len(q["options"])))
        random.Random(f"{prefix}-{qi}").shuffle(order)
        opts = "".join(
            f'<li data-correct="{str(i == q["correct"]).lower()}"><label><input type="radio" name="{prefix}-q{qi}" value="{n}"><span>{q["options"][i]}</span></label></li>'
            for n, i in enumerate(order)
        )
        blocks.append(
            f'<div class="quiz" data-quiz-item><p class="quiz-q">{q["q"]}</p><ul class="quiz-options">{opts}</ul>'
            f'<p class="quiz-feedback" aria-live="polite"></p><p class="quiz-explain" hidden>{q["explain"]}</p></div>'
        )
    return "\n".join(blocks)


def rubric_html(b: dict) -> str:
    rows = "".join(f"<tr><td>{c}</td><td>{p}</td></tr>" for c, p in b["rubric"])
    return (
        f'<div class="table-wrap"><table class="rubric" data-rubric><thead><tr><th>What to check</th><th>Passing looks like</th></tr></thead><tbody>{rows}</tbody></table></div>'
        f'<p data-threshold><strong>Pass mark:</strong> {b["threshold"]}</p>'
        f'<p data-weak-answer><strong>A weak attempt looks like this:</strong> {b["weak"]}</p>'
        f'<p data-repair><strong>If you miss a row:</strong> {b["repair"]}</p>'
    )


def practice_html(pr: dict, labs_for: list[str]) -> str:
    out = [
        f'<div class="practice-item" data-practice="worked"><h3>Follow a solved case</h3>{paras(pr["worked"])}</div>',
        f'<div class="practice-item" data-practice="faded"><h3>Finish a half-solved case</h3>{paras(pr["faded"]["prompt"])}'
        f'<details><summary>Show the full solution</summary>{paras(pr["faded"]["solution"])}</details></div>',
        f'<div class="practice-item" data-practice="independent"><h3>Solve one on your own</h3>{paras(pr["independent"]["prompt"])}'
        f'<details data-model-answer><summary>Compare with a model answer</summary>{paras(pr["independent"]["model"])}</details></div>',
        f'<div class="practice-item" data-practice="transfer"><h3>Carry it somewhere new</h3>{paras(pr["transfer"]["prompt"])}'
        f'<details data-model-answer><summary>Compare with a model answer</summary>{paras(pr["transfer"]["model"])}</details></div>',
    ]
    for lab_id in labs_for:
        out.append(f'<div data-lab="{lab_id}"></div>')
    return "\n".join(out)


def build_section(b: dict) -> str:
    steps = "".join(f"<li>{s}</li>" for s in b["steps"])
    return (
        f'<section class="build-project" id="s-build" data-build-project><h2>Build it yourself</h2>'
        f'<p class="project-goal">{b["goal"]}</p><ol>{steps}</ol>'
        f'<p class="project-check"><strong>You have it when</strong> {b["check"]}</p>'
        f'<p class="project-stretch"><strong>Push further:</strong> {b["stretch"]}</p>'
        f'<h3>Make it yours</h3>{paras(b["mine"])}{rubric_html(b)}</section>'
    )


def diagram_html(item: dict) -> str:
    d = item["diagram"]
    return (
        f'<figure class="diagram-art"><img src="assets/diagrams/{item["id"]}.svg" alt="{esc(d["alt"])}" width="480" height="300">'
        f'<figcaption>{d["figcaption"]}</figcaption></figure>'
    )


def moves_html(moves: list[tuple[str, str]]) -> str:
    out = []
    for pid, text in moves:
        if pid not in PATTERN_IDS:
            raise SystemExit(f"unknown pattern id {pid}")
        name = next(p["name"] for p in PATTERNS if p["id"] == pid)
        out.append(
            f'<p class="move-ref" data-move="{pid}">{text} <a href="./?view=patterns#pattern-{pid}">Playbook: {esc(name)}</a></p>'
        )
    return "\n".join(out)


def render_module(meta: dict, track: dict, m: dict) -> str:
    grid_titles = ["Start With a Real Question", "Say It in Plain Words", "What It Is Made Of",
                   FORMAL_HEADING, "Try the Simplest Case", "Find Where It Breaks"]
    cards = "".join(
        f'<div><h3>{t}</h3><p class="card-lead">{lead}</p><ul class="card-points">{"".join(f"<li>{b}</li>" for b in bullets)}</ul></div>'
        for t, (lead, bullets) in zip(grid_titles, m["grid"])
    )
    core = "".join(f"<h3>{h}</h3>{paras(body)}" for h, body in m["core"] + m.get("deeper", []))
    return f"""<header class="module-header">
  <p class="module-eyebrow">{esc(track["title"])}</p>
  <h1 id="main-heading">{esc(meta["title"])}</h1>
  <p class="module-lede">{m["lede"]}</p>
</header>
<section class="lesson-diagram" id="s-picture" data-lesson-diagram>
  <h2>Picture the idea</h2>
  {diagram_html(m)}
  <p data-example>{m["example"]}</p>
  <p data-metaphor>{m["metaphor"]}</p>
  <p data-test>{m["test"]}</p>
</section>
<section class="first-principles-path" id="s-scratch">
  <h2>Figure it out from scratch</h2>
  <div class="first-principles-grid">{cards}</div>
  {teach_back_html("module", m["teach_back"])}
</section>
<section class="core-ideas" id="s-core">
  <h2>Core ideas</h2>
  {core}
</section>
<section class="small-case" id="s-small">
  <h2>Try a small case</h2>
  {paras(m["small_case"])}
</section>
<section class="real-world-anchor" id="s-anchor" data-real-world-anchor>
  <h2>Where this shows up</h2>
  <p data-campus>{m["campus"]}</p>
  <p data-boundary>{m["boundary"]}</p>
</section>
<section class="common-trap callout misconception" id="s-trap" data-common-trap>
  <h2>Common trap</h2>
  {paras(m["trap"])}
</section>
<section class="expert-upgrade" id="s-reason">
  <h2>How to reason about this</h2>
  {moves_html(m["moves"])}
  {interview_html(m.get("interview", []))}
  {recall_html(m["recall"])}
  {connect_html(m.get("connect", []))}
  <h3>Show you understand</h3>
  {paras(m["show"])}
</section>
<section class="practice-levels" id="s-practice">
  <h2>Practice in levels</h2>
  {practice_html(m["practice"], m.get("labs", []))}
</section>
<section class="module-check-pack" id="s-check">
  <h2>Check your understanding</h2>
  <p>Pick an answer and read the explanation, including when you get it right.</p>
  {quiz_html(m["quizzes"], meta["id"])}
</section>
{build_section(m["build"])}
"""


def interview_html(qs: list[tuple[str, str]]) -> str:
    if not qs:
        return ""
    items = "".join(
        f'<div class="interview-q" data-interview><p class="interview-stem">{q}</p>'
        f'<details><summary>Compare with a strong answer</summary>{paras(a)}</details></div>'
        for q, a in qs
    )
    return (
        '<h3>Questions an interviewer will ask</h3>'
        '<p>Answer each one out loud in under two minutes, then open the strong answer and compare.</p>'
        f"{items}"
    )


def deeper_html(sections: list[tuple[str, str]]) -> str:
    if not sections:
        return ""
    body = "".join(f"<h3>{h}</h3>{paras(b)}" for h, b in sections)
    return f'<div class="going-deeper" data-deeper>{body}</div>'


def prompt_html(kind: str, p: dict, button: str = "Compare with an expert answer") -> str:
    return (
        f'<div class="prompt" data-prompt="{kind}"><label>{p["prompt"]}<textarea rows="4"></textarea></label>'
        f'<p class="prompt-hint" hidden></p><button class="secondary" type="button" data-check-prompt>{button}</button>'
        f'<div data-problem-feedback hidden>{paras(p["feedback"])}</div></div>'
    )


TEACH_BACK_PROMPT = {
    "module": ("Close the lesson and explain this idea to a friend who has not read it, in four or five sentences of your own. "
               "Use one number from the cards above, and say where the idea stops working."),
    "problem": ("Explain to a friend what went wrong in this problem and how you would fix it, in four or five sentences of your own. "
                "Use one number from the scenario, and name the case your fix does not cover."),
}


def teach_back_html(kind: str, text: str) -> str:
    """The learner explains first; the model explanation opens only after they write."""
    prompt = {"prompt": TEACH_BACK_PROMPT[kind], "feedback": text}
    return (f'<div class="teach-back"><h3>Explain It to a Friend</h3>'
            f'{prompt_html("teach-back", prompt, "Compare with a model explanation")}</div>')


def recall_html(items: list[str]) -> str:
    if not items:
        return ""
    lis = "".join(f"<li>{r}</li>" for r in items)
    return ("<h3>Recall without looking</h3>"
            "<p>Come back to these three days after the lesson. Answer each one on paper before you look anything up, then check "
            "your answer against the lesson and log every miss in your mistake log.</p>"
            f"<ul data-recall>{lis}</ul>")


def connect_html(items: list[tuple[str, str, str, str]]) -> str:
    """Questions that build on an earlier lesson. The learner is not asked to remember it:
    the earlier lesson's title and general idea are given as a hint, and the learner
    builds the answer from that hint plus this lesson."""
    if not items:
        return ""
    qs = []
    for src, hint, q, a in items:
        if src not in module_index:
            raise SystemExit(f"connect item points at unknown module {src}")
        qs.append(
            f'<div class="interview-q" data-connect="{src}">'
            f'<p class="connect-hint"><strong>Builds on <a href="./?module={src}">{esc(module_index[src]["title"])}</a>:</strong> {hint}</p>'
            f'<p class="interview-stem">{q}</p>'
            f'<details><summary>Compare with a model answer</summary>{paras(a)}</details></div>'
        )
    return ("<h3>Build on earlier lessons</h3>"
            "<p>Each question combines this lesson with an earlier one. You do not need to remember the earlier lesson: the hint "
            "gives its main idea, and the link opens it if you want more. Work the answer out from the hint and what you just "
            "learned, write it down, then compare.</p>"
            + "".join(qs))


def render_problem(meta: dict, track: dict, p: dict) -> str:
    links = ", ".join(f'<a href="./?module={mid}">{esc(module_index[mid]["title"])}</a>' for mid in p["modules"])
    move_choice = ""
    if p.get("move_choice"):
        move_choice = f'<p data-move-choice>{p["move_choice"]}</p>'
    return f"""<header class="module-header" data-problem-first>
  <p class="module-eyebrow">{esc(track["title"])}: {esc(meta["difficulty"])}</p>
  <h1 id="main-heading">{esc(meta["title"])}</h1>
  <p class="module-lede">{p["lede"]}</p>
</header>
<section class="problem-framing" id="s-problem" data-problem-framing>
  <h2>The problem</h2>
  <p data-learner-need>{p["learner_need_prose"]}</p>
  <p data-starting-intuition>{p["starting_intuition_prose"]}</p>
  <p data-prerequisite-check>{p["prerequisite_prose"]}</p>
  {paras(p["scenario"])}
</section>
<section class="active-prompts" id="s-first-pass" data-active-prompts>
  <h2>Your first pass</h2>
  {prompt_html("prediction", p["prediction"])}
</section>
<section class="worked-example" id="s-worked" data-worked-example>
  <h2>{p["worked_title"]}</h2>
  {paras(p["worked"])}
</section>
<section class="expert-name" id="s-name">
  <h2>The name for it</h2>
  {paras(p["expert_name"])}
  {teach_back_html("problem", p["teach_back"])}
  {deeper_html(p.get("deeper", []))}
</section>
<section class="lesson-diagram" id="s-picture" data-lesson-diagram>
  <h2>Picture the idea</h2>
  {diagram_html(p)}
  <p data-example>{p["example"]}</p>
  <p data-metaphor>{p["metaphor"]}</p>
  <p data-test>{p["test"]}</p>
</section>
<section class="real-world-anchor" id="s-anchor" data-real-world-anchor>
  <h2>Where this shows up</h2>
  <p data-campus>{p["campus"]}</p>
  <p data-boundary>{p["boundary"]}</p>
</section>
<section class="expert-upgrade" id="s-reason">
  <h2>How to reason about this</h2>
  {moves_html(p["moves"])}
  {paras(p["trap"])}
  {interview_html(p.get("interview", []))}
  {recall_html(p.get("recall", []))}
</section>
<section class="practice-levels" id="s-practice">
  <h2>Practice in levels</h2>
  {prompt_html("discrimination", p["discrimination"])}
  {prompt_html("transfer", p["transfer"])}
  {practice_html(p["practice"], p.get("labs", []))}
</section>
<section class="module-check-pack" id="s-check">
  <h2>Check your understanding</h2>
  <p>The concept modules behind this problem: {links}.</p>
  {quiz_html(p["quizzes"], meta["id"])}
</section>
{build_section(p["build"]).replace('</section>', move_choice + '</section>', 1) if move_choice else build_section(p["build"])}
"""


def render_patterns() -> str:
    cards = []
    for p in PATTERNS:
        steps = "".join(f"<li>{s}</li>" for s in p["steps"])
        contrast = next(x["name"] for x in PATTERNS if x["id"] == p["contrast_with"])
        mods = ", ".join(f'<a href="./?module={m}">{esc(module_index[m]["title"])}</a>' for m in p["modules"] if m in module_index)
        cards.append(f"""<article class="pattern-card" id="pattern-{p["id"]}" data-pattern="{p["id"]}">
  <h3>{esc(p["name"])}</h3>
  <p class="formal-term">Experts call this {esc(p["formal_term"])}.</p>
  <p class="cue"><strong>Reach for it when</strong> {p["cue"]}</p>
  <ol class="pattern-steps">{steps}</ol>
  <p class="expert-trace"><strong>How an expert used it:</strong> {p["expert_trace"]}</p>
  <p class="misleads"><strong>Where it misleads:</strong> {p["misleads_when"]}</p>
  <p class="contrast"><strong>Often confused with {esc(contrast)}.</strong> {p["how_to_tell_apart"]}</p>
  <p class="pattern-modules">Used in: {mods}</p>
</article>""")
    drills = []
    for di, d in enumerate(DRILLS):
        opts = "".join(
            f'<li data-best="{str(c == d["best"]).lower()}"><label><input type="radio" value="{c}"><span>{esc(next(x["name"] for x in PATTERNS if x["id"] == c))}</span></label></li>'
            for c in d["candidates"]
        )
        drills.append(f"""<div class="pattern-drill" data-pattern-drill data-track="{d["track"]}">
  <fieldset><legend>Drill {di + 1}: {d["problem"]}</legend>
  <ul class="quiz-options">{opts}</ul></fieldset>
  <p class="quiz-feedback" data-drill-verdict aria-live="polite"></p>
  <p data-drill-feedback="best" hidden><strong>Why the best move fits:</strong> {d["best_feedback"]}</p>
  <p data-drill-feedback="tempting" hidden><strong>Where {esc(next(x["name"] for x in PATTERNS if x["id"] == d["tempting"]))} stalls:</strong> {d["tempting_feedback"]}</p>
</div>""")
    return f"""<header class="module-header">
  <p class="module-eyebrow">Reference</p>
  <h1 id="main-heading">How quant engineers think</h1>
  <p class="module-lede">Ten reasoning moves that come up again and again on research platforms and trading systems. Each card says when to reach for the move, how it runs, and where it fails. The drills at the end ask you to pick a move for a fresh problem.</p>
</header>
<section id="s-patterns"><h2>The playbook</h2>
{"".join(cards)}
</section>
<section id="s-drills"><h2>Pick the move</h2>
<p>Read each mini-problem and choose the move you would reach for first. The feedback explains the best fit and where the tempting choice stalls.</p>
{"".join(drills)}
</section>
"""


# ---------------------------------------------------------------- main
module_index: dict[str, dict] = {}
for track in TRACKS:
    for mid, title, summary, concepts in track["modules"]:
        module_index[mid] = {"id": mid, "title": title, "summary": summary, "concepts": concepts, "track": track}
problem_index: dict[str, dict] = {}
for track in PROBLEM_TRACKS:
    for pid, title, difficulty in track["problems"]:
        problem_index[pid] = {"id": pid, "title": title, "difficulty": difficulty, "track": track}


def main() -> None:
    content = GUIDE / "content"
    content.mkdir(parents=True, exist_ok=True)
    specs: dict[str, dict] = {}
    glossary: list[dict] = []
    manifest_tracks = []
    for track in TRACKS:
        mods = []
        for mid, title, summary, concepts in track["modules"]:
            src = SRC / "modules" / f"{mid}.py"
            entry = {"id": mid, "title": title, "summary": summary, "concepts": concepts,
                     "file": f"{mid}.html", "status": "planned"}
            if src.exists():
                m = load(src, "MODULE")
                (content / f"{mid}.html").write_text(render_module(module_index[mid], track, m))
                specs[mid] = m["diagram"]["spec"]
                for term, definition in m.get("glossary", []):
                    glossary.append({"id": term.lower().replace(" ", "-").replace("'", ""), "term": term,
                                     "definition": definition, "module": mid})
                entry["status"] = "ready"
            mods.append(entry)
        manifest_tracks.append({"id": track["id"], "title": track["title"], "blurb": track["blurb"], "modules": mods})

    problem_tracks = []
    ladder_rows = []
    for track in PROBLEM_TRACKS:
        probs = []
        for pid, title, difficulty in track["problems"]:
            src = SRC / "problems" / f"{pid}.py"
            entry = {"id": pid, "title": title, "difficulty": difficulty, "file": f"{pid}.html", "status": "planned"}
            if src.exists():
                p = load(src, "PROBLEM")
                (content / f"{pid}.html").write_text(render_problem(problem_index[pid], track, p))
                specs[pid] = p["diagram"]["spec"]
                entry.update(status="ready", learnerNeed=p["learner_need"], prerequisite=p["prerequisite"],
                             artifact=p["artifact"])
                ladder_rows.append((pid, title, track["title"], difficulty, p))
            probs.append(entry)
        problem_tracks.append({"id": track["id"], "title": track["title"], "problems": probs})

    (content / "patterns.html").write_text(render_patterns())

    js = GUIDE / "js"
    course_obj = {**course_map, "tracks": manifest_tracks, "problemTracks": problem_tracks}
    (js / "manifest.js").write_text("// Generated by build.py. Edit source/course.py instead.\nexport const course = "
                                    + json.dumps(course_obj, indent=2, ensure_ascii=False) + ";\n")
    (js / "labs.js").write_text("// Generated by build.py. Edit source/labs.py instead.\nexport const labDefinitions = "
                                + json.dumps(LABS, indent=2, ensure_ascii=False) + ";\n")
    (js / "glossary.js").write_text("// Generated by build.py. Edit the module glossary lists instead.\nexport const glossary = "
                                    + json.dumps(glossary, indent=2, ensure_ascii=False) + ";\n")
    (GUIDE / "tools" / "diagram-specs.mjs").write_text(
        "// Generated by build.py from each lesson's diagram spec.\nexport const SPECS = "
        + json.dumps(specs, indent=2, ensure_ascii=False) + ";\n")

    write_check_data(ladder_rows)
    subprocess.run(["node", "tools/diagrams.mjs"], cwd=GUIDE, check=True)
    ready_m = sum(1 for t in manifest_tracks for m in t["modules"] if m["status"] == "ready")
    ready_p = sum(1 for t in problem_tracks for p in t["problems"] if p["status"] == "ready")
    print(f"Built {ready_m}/{len(module_index)} modules, {ready_p}/{len(problem_index)} problems, "
          f"{len(PATTERNS)} patterns, {len(DRILLS)} drills, {len(LABS)} labs, {len(glossary)} glossary terms.")


def write_check_data(rows) -> None:
    """Write the problem ladder and the pattern playbook for tests/static-check.js."""
    (GUIDE / "tools" / "check-data.mjs").write_text(
        "// Generated by build.py from source/problems/ and source/patterns.py. Read by tests/static-check.js.\n"
        f"export const problemLadder = {json.dumps(ladder_text(rows), ensure_ascii=False)};\n"
        f"export const thinkingPatterns = {json.dumps(patterns_text(), ensure_ascii=False)};\n")


def ladder_text(rows) -> str:
    lines = ["# Problem ladder", ""]
    for pid, title, track, difficulty, p in rows:
        lines += [f"## {pid}: {title}", "", "```yaml",
                  f"- id: {pid}", f"  title: {json.dumps(title)}", f"  track: {json.dumps(track)}",
                  f"  difficulty: {difficulty}", f"  learner_need: {json.dumps(p['learner_need'])}",
                  f"  starting_intuition: {json.dumps(p['starting_intuition'])}",
                  f"  prerequisite_check: {json.dumps(p['prerequisite'])}",
                  f"  hidden_concepts: {json.dumps(p['hidden_concepts'])}",
                  f"  expert_terms_introduced: {json.dumps(p['expert_terms'])}",
                  f"  artifact: {json.dumps(p['artifact'])}", "  safety_level: normal",
                  "  unsafe_boundary: \"\"", "  safe_redirect: \"\"",
                  f"  extends_from: {json.dumps(p['extends_from'])}",
                  f"  changed_assumption: {json.dumps(p['changed_assumption'])}",
                  f"  modules: {json.dumps(p['modules'])}", "```", ""]
    planned = [(pid, meta) for pid, meta in problem_index.items() if pid not in {r[0] for r in rows}]
    if planned:
        lines += ["## Planned", ""] + [f"- {pid}: {meta['title']} ({meta['difficulty']})" for pid, meta in planned] + [""]
    return "\n".join(lines)


def patterns_text() -> str:
    lines = ["# Thinking patterns", ""]
    for p in PATTERNS:
        lines += [f"## {p['name']}", "", "```yaml", f"- id: {p['id']}", f"  name: {json.dumps(p['name'])}",
                  f"  formal_term: {json.dumps(p['formal_term'])}", f"  cue: {json.dumps(strip_tags(p['cue']))}",
                  "  steps:"] + [f"    - {json.dumps(strip_tags(s))}" for s in p["steps"]] + [
                  f"  expert_trace: {json.dumps(strip_tags(p['expert_trace']))}",
                  f"  misleads_when: {json.dumps(strip_tags(p['misleads_when']))}",
                  f"  contrast_with: {p['contrast_with']}",
                  f"  how_to_tell_apart: {json.dumps(strip_tags(p['how_to_tell_apart']))}",
                  f"  modules: {json.dumps(p['modules'])}", f"  problems: {json.dumps(p.get('problems', []))}",
                  "```", ""]
    lines += ["## Selection drills", ""]
    for i, d in enumerate(DRILLS, 1):
        lines += [f"{i}. ({d['track']}) {strip_tags(d['problem'])} Best: `{d['best']}`. Tempting: `{d['tempting']}`."]
    return "\n".join(lines) + "\n"


def strip_tags(s: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", s)


if __name__ == "__main__":
    sys.exit(main())
