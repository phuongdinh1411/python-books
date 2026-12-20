// Static quality gates for the course. Run: node tests/static-check.js [--strict]
// Default mode checks every lesson that is written and the shape of the whole
// course map. --strict also fails while any lesson is still in preparation.
import { readFileSync, existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { course } from '../js/manifest.js';
import { labDefinitions } from '../js/labs.js';
import { glossary } from '../js/glossary.js';
import { problemLadder, thinkingPatterns } from '../tools/check-data.mjs';

const guide = join(dirname(fileURLToPath(import.meta.url)), '..');
const root = join(guide, '..');
const strict = process.argv.includes('--strict');
const failures = [];
const warnings = [];
const fail = (msg) => failures.push(msg);
const warn = (msg) => warnings.push(msg);
const read = (p) => readFileSync(p, 'utf8');

// ---------- helpers ----------
const stripTags = (s) => s.replace(/<[^>]+>/g, ' ');
const stripCode = (s) => s.replace(/<code>[\s\S]*?<\/code>/g, ' ').replace(/<pre>[\s\S]*?<\/pre>/g, ' ');
const decode = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&#39;/g, "'").replace(/&quot;/g, '"');
const text = (s) => decode(stripTags(stripCode(s))).replace(/\s+/g, ' ').trim();
const words = (s) => (s.match(/[A-Za-z0-9][A-Za-z0-9'.%$,-]*/g) || []).filter((w) => /[A-Za-z0-9]/.test(w));
const proseWords = (s) => words(text(s)).length;
function attr(html, name) {
  const re = new RegExp(`<[a-z]+[^>]*\\b${name}\\b[^>]*>([\\s\\S]*?)<\\/(p|div)>`, 'g');
  return [...html.matchAll(re)].map((m) => m[1]);
}
function sectionOf(html, cls) {
  const m = html.match(new RegExp(`<section class="[^"]*\\b${cls}\\b[^"]*"[\\s\\S]*?<\\/section>`));
  return m ? m[0] : '';
}
function syllables(word) {
  const w = word.toLowerCase().replace(/[^a-z]/g, '');
  if (!w) return 1;
  if (w.length <= 3) return 1;
  const groups = w.replace(/(?:[^laeiouy]es|ed|[^laeiouy]e)$/, '').replace(/^y/, '').match(/[aeiouy]{1,2}/g);
  return Math.max(1, groups ? groups.length : 1);
}
function fkGrade(prose) {
  const sentences = prose.split(/[.!?]+(?:\s|$)/).filter((s) => words(s).length > 0);
  const ws = words(prose);
  if (!ws.length || !sentences.length) return 0;
  const syl = ws.reduce((n, w) => n + syllables(w), 0);
  return 0.39 * (ws.length / sentences.length) + 11.8 * (syl / ws.length) - 15.59;
}
function profileBlock() {
  const p = join(root, 'PROFILE.md');
  if (!existsSync(p)) { fail('PROFILE.md is missing'); return {}; }
  const src = read(p);
  const num = (key) => { const m = src.match(new RegExp(`^\\s*${key}:\\s*(\\d+)`, 'm')); return m ? Number(m[1]) : null; };
  const list = (key) => { const m = src.match(new RegExp(`^\\s*${key}:\\s*\\[([^\\]]*)\\]`, 'm')); return m ? m[1].split(',').map((x) => Number(x.trim())) : null; };
  return {
    src,
    moduleCount: num('module_count'), trackSplit: list('track_split'),
    problemCount: num('problem_count'), problemSplit: list('problem_track_split'),
    patternCount: num('pattern_count'), drillCount: num('drill_count'),
  };
}

// ---------- course shape ----------
const profile = profileBlock();
const modules = course.tracks.flatMap((t) => t.modules);
const problems = course.problemTracks.flatMap((t) => t.problems);
if (profile.moduleCount !== modules.length) fail(`module count ${modules.length} != PROFILE module_count ${profile.moduleCount}`);
if (JSON.stringify(profile.trackSplit) !== JSON.stringify(course.tracks.map((t) => t.modules.length))) fail('track split does not match PROFILE track_split');
if (profile.problemCount !== problems.length) fail(`problem count ${problems.length} != PROFILE problem_count ${profile.problemCount}`);
if (JSON.stringify(profile.problemSplit) !== JSON.stringify(course.problemTracks.map((t) => t.problems.length))) fail('problem track split does not match PROFILE');
if (!/course_mode:\s*hybrid/.test(profile.src || '')) fail('PROFILE course_mode must be hybrid');
for (const key of ['real_goal', 'current_level', 'math_comfort', 'domain_contexts', 'time_budget', 'depth', 'safety_boundaries']) {
  if (!new RegExp(`${key}:`).test(profile.src || '')) fail(`PROFILE problem_first.diagnostic lacks ${key}`);
}
for (const doc of ['README.md', 'learning_guide.md']) {
  if (!existsSync(join(root, doc))) fail(`${doc} is missing`);
}

const ready = [...modules.map((m) => ({ ...m, kind: 'module' })), ...problems.map((p) => ({ ...p, kind: 'problem' }))].filter((i) => i.status === 'ready');
const planned = modules.length + problems.length - ready.length;
if (strict && planned) fail(`${planned} lessons are still in preparation`);

// ---------- design system ----------
const css = read(join(guide, 'css', 'styles.css'));
const tokens = ['--color-bg', '--color-surface', '--color-surface-muted', '--color-text', '--color-muted', '--color-border', '--color-brand',
  '--color-brand-strong', '--color-brand-soft', '--color-accent', '--color-accent-text', '--color-focus', '--color-success', '--color-warning',
  '--color-danger', '--space-1', '--space-2', '--space-3', '--space-4', '--space-5', '--space-6', '--space-7', '--radius-1', '--radius-2',
  '--shadow-1', '--shadow-2', '--measure', '--target-min'];
for (const t of tokens) if (!css.includes(`${t}:`)) fail(`CSS token ${t} missing`);
if (!css.includes(':focus-visible')) fail('CSS lacks :focus-visible');
const index = read(join(guide, 'index.html'));
if (!index.includes('class="skip-link"')) fail('index.html lacks a skip link');
if (!/<progress[^>]+aria-label=/.test(index)) fail('progress lacks an accessible label');
if (!/data-sidebar-toggle/.test(index)) fail('no mobile outline drawer toggle');
const app = read(join(guide, 'js', 'app.js'));
for (const needle of ['aria-invalid', 'aria-pressed', '.focus(', 'data-jump-links', 'data-path-choice', 'data-problem-ladder', 'data-pattern-drill']) {
  if (!app.includes(needle)) fail(`app.js lacks ${needle}`);
}
const overview = read(join(guide, 'assets', 'course-visual-models.svg'));
if (!overview.includes(course.title) && !course.tracks.some((t) => overview.includes(t.title.split(': ')[1]))) fail('course overview SVG does not name this course');

// ---------- labs and glossary ----------
if (labDefinitions.length < 3) fail('fewer than 3 labs');
const labText = new Map();
for (const lab of labDefinitions) {
  for (const f of ['scenario', 'experiment', 'metaphor', 'insight', 'tryNext', 'reflectionPrompts', 'realWorld', 'inputs', 'outputs']) {
    if (!lab[f] || (Array.isArray(lab[f]) && !lab[f].length)) fail(`lab ${lab.id} lacks ${f}`);
  }
  for (const f of ['metaphor', 'insight']) {
    if (labText.has(lab[f])) fail(`lab ${lab.id} repeats a ${f} from ${labText.get(lab[f])}`);
    labText.set(lab[f], lab.id);
  }
  if (!modules.some((m) => m.id === lab.module)) fail(`lab ${lab.id} maps to unknown module ${lab.module}`);
}
const minGlossary = strict ? 40 : 6;
if (glossary.length < minGlossary) fail(`glossary has ${glossary.length} terms, need ${minGlossary}`);

// ---------- writing voice ----------
const BANNED = [
  /here'?s the thing/i, /it turns out/i, /the truth is/i, /let that sink in/i, /this matters because/i, /make no mistake/i,
  /\bdeep dive\b/i, /game[- ]changer/i, /circle back/i, /\bunpack\b/i, /lean into/i, /\bthat said\b/i, /\bnot just\b/i,
  /\bnot only\b/i, /\bdelve\b/i, /\btapestry\b/i, /\bshowcas/i, /\bunderscore/i, /\bpivotal\b/i, /\bcrucial\b/i,
  /\bfast learning loop\b/i, /\blearning loop\b/i, /Concept Learning Loop/, /Dual-Expert Review Upgrade/, /Worked Example/,
  /Retrieval Prompts/, /Practice Ladder/, /Portfolio Deliverable/, /Visual anchor/, /College metaphor/, /Simple example/,
  /What to test/, /Useful metaphor/, /Wrong belief:/, /Why it tempts:/, /Diagnostic case:/, /\bRepair:/, /lorem ipsum/i, /\bTODO\b/,
];
const ADVISORY = [/\breally\b/i, /\bsimply\b/i, /\bactually\b/i, /\bfundamentally\b/i, /\binherently\b/i, /\bimportantly\b/i];
function voice(id, html) {
  const visible = decode(stripTags(stripCode(html)));
  if (/[—–]/.test(visible)) fail(`${id}: em or en dash in prose`);
  if (/ -- /.test(visible)) fail(`${id}: double-hyphen dash in prose`);
  for (const re of BANNED) if (re.test(visible)) fail(`${id}: banned phrase ${re}`);
  for (const re of ADVISORY) if (re.test(visible)) warn(`${id}: filler word ${re}`);
  if (/\bnot [^.;:]{1,40}, but\b/i.test(visible)) warn(`${id}: possible "not X, but Y" contrast`);
}

// ---------- lessons ----------
const seen = { example: new Map(), metaphor: new Map(), test: new Map(), campus: new Map(), boundary: new Map(), stem: new Map(), labels: new Map(), hash: new Map() };
const dedupe = (kind, id, value, title) => {
  const key = text(value).replace(title, '').toLowerCase();
  if (!key) return;
  if (seen[kind].has(key)) fail(`${id}: ${kind} duplicates ${seen[kind].get(key)}`);
  seen[kind].set(key, id);
};
const moveTags = new Map();
const CONNECTIVES = /\b(because|so|which means|for example|suppose|in other words|then)\b/gi;

for (const item of ready) {
  const id = item.id;
  const path = join(guide, 'content', item.file);
  if (!existsSync(path)) { fail(`${id}: content file missing`); continue; }
  const html = read(path);
  if (!html.includes('id="main-heading"')) fail(`${id}: missing main heading`);
  const h2s = [...html.matchAll(/<h2>([\s\S]*?)<\/h2>/g)].map((m) => text(m[1]));
  if (h2s.length > 10) fail(`${id}: ${h2s.length} h2 sections, limit 10`);
  if (new Set(h2s).size !== h2s.length) fail(`${id}: duplicate h2 titles`);
  const required = item.kind === 'module'
    ? ['Picture the idea', 'Figure it out from scratch', 'Core ideas', 'Try a small case', 'Where this shows up', 'Common trap',
       'How to reason about this', 'Practice in levels', 'Check your understanding', 'Build it yourself']
    : ['The problem', 'Your first pass', 'The name for it', 'Picture the idea', 'Where this shows up', 'How to reason about this',
       'Practice in levels', 'Check your understanding', 'Build it yourself'];
  for (const r of required) if (!h2s.includes(r)) fail(`${id}: missing section "${r}"`);
  for (const a of ['data-example', 'data-metaphor', 'data-test', 'data-campus', 'data-boundary', 'data-build-project', 'data-lesson-diagram']) {
    if (!html.includes(a)) fail(`${id}: missing ${a}`);
  }
  if (attr(html, 'data-metaphor').length !== 1) fail(`${id}: needs exactly one data-metaphor`);
  for (const a of ['data-example', 'data-campus', ...(item.kind === 'problem' ? ['data-learner-need'] : [])]) {
    for (const v of attr(html, a)) if (proseWords(v) < 40) fail(`${id}: ${a} has ${proseWords(v)} words, needs 40`);
  }
  for (const k of ['example', 'metaphor', 'test', 'campus', 'boundary']) for (const v of attr(html, `data-${k}`)) dedupe(k, id, v, item.title);

  // diagram
  const img = html.match(/src="assets\/diagrams\/([^"]+)"/);
  if (!img || img[1] !== `${id}.svg`) fail(`${id}: lesson diagram must be assets/diagrams/${id}.svg`);
  else {
    const svgPath = join(guide, 'assets', 'diagrams', img[1]);
    if (!existsSync(svgPath)) fail(`${id}: diagram file missing`);
    else {
      const svg = read(svgPath);
      const h = createHash('sha1').update(svg).digest('hex');
      if (seen.hash.has(h)) fail(`${id}: diagram identical to ${seen.hash.get(h)}`);
      seen.hash.set(h, id);
      const labels = [...svg.matchAll(/<text[^>]*>([^<]*)<\/text>/g)].map((m) => m[1]).sort().join('|');
      if (seen.labels.has(labels)) fail(`${id}: diagram labels identical to ${seen.labels.get(labels)}`);
      seen.labels.set(labels, id);
    }
  }

  // explanation shape (lesson prose without quizzes)
  const prose = text(html.replace(/<section class="module-check-pack"[\s\S]*?<\/section>/, ''));
  const grade = fkGrade(prose);
  if (grade > 11) fail(`${id}: Flesch-Kincaid grade ${grade.toFixed(1)} > 11`);
  const yous = (prose.match(/\b(you|your|yours|yourself)\b/gi) || []).length;
  if (yous < 10) fail(`${id}: only ${yous} you/your references`);
  const conn = (prose.match(CONNECTIVES) || []).length;
  if (conn < 5) fail(`${id}: only ${conn} causal connectives`);
  voice(id, html);

  // moves
  const moves = [...html.matchAll(/data-move="([^"]+)"/g)].map((m) => m[1]);
  if (moves.length > 2) fail(`${id}: ${moves.length} data-move tags, limit 2`);
  moveTags.set(id, new Set(moves));

  // first-principles grid
  if (item.kind === 'module') {
    const cards = [...html.matchAll(/<p class="card-lead">([\s\S]*?)<\/p><ul class="card-points">([\s\S]*?)<\/ul>/g)];
    if (cards.length !== 6) fail(`${id}: needs 6 first-principles cards, found ${cards.length}`);
    for (const [, lead, bullets] of cards) {
      if (proseWords(lead) > 22) fail(`${id}: card lead over 22 words: ${text(lead)}`);
      for (const b of [...bullets.matchAll(/<li>([\s\S]*?)<\/li>/g)].map((m) => m[1])) {
        const n = proseWords(b);
        if (n < 5 || n > 16) fail(`${id}: card bullet has ${n} words: ${text(b)}`);
      }
    }
    if (!html.includes('Explain It to a Friend')) fail(`${id}: missing teach-back`);
  }

  // problem-first gates
  if (item.kind === 'problem') {
    if (!html.includes('data-problem-first')) fail(`${id}: header lacks data-problem-first`);
    for (const k of ['prediction', 'discrimination', 'transfer']) if (!html.includes(`data-prompt="${k}"`)) fail(`${id}: missing ${k} prompt`);
    const feedback = [...html.matchAll(/<div data-problem-feedback( hidden)?>/g)];
    if (!feedback.length || feedback.some((m) => !m[1])) fail(`${id}: problem feedback must start hidden`);
    if (!/[?]$/.test(item.title) && !/^(how|should|when|why|what|which|can|is|do|does|a )/i.test(item.title)) fail(`${id}: title must be a real question`);
    const before = html.split('<section class="expert-name"')[0];
    const block = problemLadder.split(`## ${id}:`)[1]?.split('\n## ')[0] || '';
    if (!block) fail(`${id}: not in the problem ladder (run build.py)`);
    for (const f of ['learner_need', 'starting_intuition', 'prerequisite_check', 'hidden_concepts', 'artifact', 'safety_level', 'extends_from', 'changed_assumption']) {
      if (!block.includes(`${f}:`)) fail(`${id}: ladder row lacks ${f}`);
    }
    const terms = JSON.parse((block.match(/expert_terms_introduced: (\[.*\])/) || [, '[]'])[1]);
    for (const t of terms) if (text(before).toLowerCase().includes(t.toLowerCase())) fail(`${id}: expert term "${t}" appears before the name section`);
    const idx = problems.findIndex((p) => p.id === id);
    if (idx > 0 && /extends_from: ""/.test(block)) fail(`${id}: later problem needs extends_from`);
  }

  // depth: enough core material and interview practice in every lesson
  if (item.kind === 'module') {
    const coreH3 = (sectionOf(html, 'core-ideas').match(/<h3>/g) || []).length;
    if (coreH3 < 7) fail(`${id}: core ideas has ${coreH3} subsections, needs 7`);
  } else {
    const deeper = (html.match(/<div class="going-deeper" data-deeper>([\s\S]*?)<\/div>\s*<\/section>/) || [])[1] || '';
    if ((deeper.match(/<h3>/g) || []).length < 2) fail(`${id}: needs at least 2 deeper subsections after the name section`);
  }
  const interview = [...html.matchAll(/<div class="interview-q" data-interview>([\s\S]*?)<\/details><\/div>/g)].map((m) => m[1]);
  if (interview.length < 3) fail(`${id}: ${interview.length} interview questions, need 3`);
  for (const q of interview) {
    const answer = (q.split('</summary>')[1] || '');
    if (proseWords(answer) < 30) fail(`${id}: interview answer under 30 words: ${text(q).slice(0, 60)}`);
  }

  // retrieval: the learner explains first, recalls later, and mixes lessons
  if (!html.includes('data-prompt="teach-back"')) fail(`${id}: teach-back must ask the learner to explain before showing the model`);
  const recallItems = ((html.match(/<ul data-recall>([\s\S]*?)<\/ul>/) || [])[1] || '').match(/<li>/g) || [];
  if (recallItems.length < 3) fail(`${id}: needs at least 3 recall prompts, found ${recallItems.length}`);
  const moduleIdx = modules.findIndex((m) => m.id === id);
  if (item.kind === 'module' && moduleIdx > 0) {
    const connect = [...html.matchAll(/<div class="interview-q" data-connect="([^"]+)">([\s\S]*?)<\/details><\/div>/g)];
    if (connect.length < 2) fail(`${id}: needs 2 questions that build on earlier lessons, found ${connect.length}`);
    for (const [, src, c] of connect) {
      const srcIdx = modules.findIndex((m) => m.id === src);
      if (srcIdx < 0 || srcIdx >= moduleIdx) fail(`${id}: builds on ${src}, which is not an earlier module`);
      if (!c.includes('class="connect-hint"')) fail(`${id}: question building on ${src} gives no hint of the earlier idea`);
      if (proseWords(c.split('</summary>')[1] || '') < 30) fail(`${id}: answer building on ${src} is under 30 words`);
    }
  }

  // practice ladder and self-assessment
  for (const k of ['worked', 'faded', 'independent', 'transfer']) if (!html.includes(`data-practice="${k}"`)) fail(`${id}: missing ${k} practice`);
  if ((html.match(/data-model-answer/g) || []).length < 2) fail(`${id}: independent and transfer need model answers`);
  const build = sectionOf(html, 'build-project');
  for (const k of ['data-rubric', 'data-threshold', 'data-weak-answer', 'data-repair', 'project-check', 'project-stretch', '<ol>', 'Make it yours']) {
    if (!build.includes(k)) fail(`${id}: build section lacks ${k}`);
  }

  // quizzes
  const quizzes = [...html.matchAll(/<div class="quiz" data-quiz-item>([\s\S]*?)<\/div>/g)].map((m) => m[1]);
  if (quizzes.length < 5 || quizzes.length > 7) fail(`${id}: ${quizzes.length} quizzes, need 5-7`);
  let longestCorrect = 0;
  quizzes.forEach((q, qi) => {
    const correct = [...q.matchAll(/<li data-correct="true">([\s\S]*?)<\/li>/g)];
    const wrong = [...q.matchAll(/<li data-correct="false">([\s\S]*?)<\/li>/g)].map((m) => proseWords(m[1]));
    if (correct.length !== 1) fail(`${id} quiz ${qi + 1}: needs exactly one correct option`);
    const explain = (q.match(/<p class="quiz-explain" hidden>([\s\S]*?)<\/p>/) || [])[1] || '';
    if (proseWords(explain) < 15) fail(`${id} quiz ${qi + 1}: explanation too short`);
    const stem = text((q.match(/<p class="quiz-q">([\s\S]*?)<\/p>/) || [])[1] || '');
    dedupe('stem', `${id} quiz ${qi + 1}`, stem, item.title);
    if (/what shows real understanding|best first check for|which metaphor fits|intuition breaks in|good transfer task for/i.test(stem)) fail(`${id} quiz ${qi + 1}: generic stem`);
    if (correct.length === 1 && wrong.length) {
      const c = proseWords(correct[0][1]);
      if (c > Math.max(...wrong)) longestCorrect += 1;
      if (c > 1.5 * Math.max(...wrong) || c < 0.5 * Math.min(...wrong)) fail(`${id} quiz ${qi + 1}: correct option length gives it away`);
    }
  });
  if (longestCorrect > quizzes.length / 2) fail(`${id}: correct option is the longest in ${longestCorrect} of ${quizzes.length} quizzes`);
}

// ---------- patterns ----------
const patternBlocks = thinkingPatterns.split('\n## ').slice(1).filter((b) => b.includes('- id:'));
if (patternBlocks.length !== profile.patternCount || patternBlocks.length < 6 || patternBlocks.length > 14) fail(`pattern count ${patternBlocks.length} does not match PROFILE`);
const patternIds = patternBlocks.map((b) => b.match(/- id: (\S+)/)[1]);
const cues = new Set();
for (const b of patternBlocks) {
  const pid = b.match(/- id: (\S+)/)[1];
  for (const f of ['name:', 'formal_term:', 'cue:', 'steps:', 'expert_trace:', 'misleads_when:', 'contrast_with:', 'how_to_tell_apart:', 'modules:']) {
    if (!b.includes(f)) fail(`pattern ${pid} lacks ${f}`);
  }
  const steps = (b.split('steps:')[1].split('expert_trace:')[0].match(/^\s+- /gm) || []).length;
  if (steps < 3 || steps > 6) fail(`pattern ${pid} has ${steps} steps`);
  const cue = b.match(/cue: (.*)/)[1];
  if (cues.has(cue)) fail(`pattern ${pid} repeats a cue`);
  cues.add(cue);
  const contrast = b.match(/contrast_with: (\S+)/)[1];
  if (!patternIds.includes(contrast)) fail(`pattern ${pid} contrasts with unknown ${contrast}`);
  const trace = b.match(/expert_trace: (.*)/)[1];
  const names = patternBlocks.filter((o) => o !== b).map((o) => JSON.parse(o.match(/name: (.*)/)[1]));
  if (!names.some((n) => trace.includes(n))) fail(`pattern ${pid} trace does not name a rejected move`);
  if (/break the problem into smaller parts|draw a picture|check your work|think step by step|consider all the options|look for patterns/i.test(b.match(/name: (.*)/)[1] + cue)) fail(`pattern ${pid} is generic`);
  const mods = JSON.parse(b.match(/modules: (\[.*\])/)[1]);
  if (mods.length < 2) fail(`pattern ${pid} maps to fewer than 2 modules`);
  for (const m of mods) {
    const meta = modules.find((x) => x.id === m);
    if (!meta) { fail(`pattern ${pid} maps to unknown module ${m}`); continue; }
    if (meta.status === 'ready' && !moveTags.get(m)?.has(pid)) fail(`module ${m} is mapped to ${pid} but never tags it`);
  }
  const probs = JSON.parse(b.match(/problems: (\[.*\])/)?.[1] || '[]');
  for (const p of probs) {
    const meta = problems.find((x) => x.id === p);
    if (!meta) fail(`pattern ${pid} maps to unknown problem ${p}`);
    else if (meta.status === 'ready' && !moveTags.get(p)?.has(pid)) fail(`problem ${p} is mapped to ${pid} but never tags it`);
  }
}
for (const [lesson, tags] of moveTags) {
  for (const t of tags) {
    if (!patternIds.includes(t)) { fail(`${lesson} tags unknown pattern ${t}`); continue; }
    const b = patternBlocks.find((x) => x.includes(`- id: ${t}\n`));
    if (!b.includes(`"${lesson}"`)) fail(`${lesson} tags ${t} but the playbook does not list it`);
  }
}
const patternsHtml = read(join(guide, 'content', 'patterns.html'));
const drills = [...patternsHtml.matchAll(/<div class="pattern-drill" data-pattern-drill data-track="([^"]+)">([\s\S]*?)<\/div>/g)];
if (drills.length < Math.max(4, profile.drillCount || 0)) fail(`only ${drills.length} pattern drills`);
if (new Set(drills.map((d) => d[1])).size < 2) fail('drills come from a single track');
for (const [, , body] of drills) {
  if ((body.match(/<li data-best=/g) || []).length < 3) fail('a drill offers fewer than 3 candidates');
  if (!body.includes('data-drill-feedback="best"') || !body.includes('data-drill-feedback="tempting"')) fail('a drill lacks two-sided feedback');
}
voice('patterns', patternsHtml);

// ---------- report ----------
console.log(`Checked ${ready.length} written lessons (${planned} in preparation), ${labDefinitions.length} labs, ${glossary.length} glossary terms, ${patternBlocks.length} patterns, ${drills.length} drills.`);
for (const w of warnings) console.log(`warn: ${w}`);
if (failures.length) {
  for (const f of failures) console.error(`FAIL: ${f}`);
  console.error(`${failures.length} failure(s).`);
  process.exit(1);
}
console.log('Static check passed.');
