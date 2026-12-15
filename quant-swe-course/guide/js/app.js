// Course app: routing, outline, lesson loading, quizzes, prompts, drills,
// labs, glossary, and local progress. Static only; progress lives in
// localStorage. Generated data comes from manifest.js, labs.js, glossary.js.
import { course } from './manifest.js';
import { labDefinitions } from './labs.js';
import { glossary } from './glossary.js';

const STORE_KEY = 'qse-course-complete-v1';
const els = {
  content: document.querySelector('[data-content]'),
  outline: document.querySelector('[data-outline-nav]'),
  progress: document.querySelector('[data-progress]'),
  progressText: document.querySelector('[data-progress-text]'),
  progressPill: document.querySelector('[data-progress-pill]'),
  continueLink: document.querySelector('[data-continue-link]'),
  sidebar: document.querySelector('.course-sidebar'),
  sidebarToggle: document.querySelector('[data-sidebar-toggle]'),
  scrim: document.querySelector('[data-sidebar-scrim]'),
};

let completed = new Set(loadCompleted());

function loadCompleted() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY) || '[]'); } catch { return []; }
}
function saveCompleted() {
  localStorage.setItem(STORE_KEY, JSON.stringify([...completed]));
}

const allModules = () => course.tracks.flatMap((t) => t.modules.map((m) => ({ ...m, track: t })));
const allProblems = () => course.problemTracks.flatMap((t) => t.problems.map((p) => ({ ...p, track: t })));
const readyItems = () => [...allModules(), ...allProblems()].filter((i) => i.status === 'ready');
const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

// ---------- Outline and progress ----------
function outlineList(items, kind, activeId) {
  return `<ol>${items.map((item) => {
    const done = completed.has(item.id);
    const cls = [done ? 'is-complete' : '', item.status !== 'ready' ? 'is-planned' : ''].join(' ').trim();
    const current = item.id === activeId ? ' aria-current="page"' : '';
    return `<li><a href="./?${kind}=${item.id}" data-${kind}-link="${item.id}" class="${cls}"${current}>
      <span class="outline-num">${item.id.slice(0, 3).replace('-', '')}</span><span>${escapeHtml(item.title)}</span></a></li>`;
  }).join('')}</ol>`;
}

function renderOutline(activeId = '') {
  els.outline.innerHTML = `
    <h2>Problems</h2>
    ${course.problemTracks.map((t) => `<h2 class="outline-track">${escapeHtml(t.title)}</h2>${outlineList(t.problems, 'problem', activeId)}`).join('')}
    <h2>Concepts</h2>
    ${course.tracks.map((t) => `<h2 class="outline-track">${escapeHtml(t.title)}</h2>${outlineList(t.modules, 'module', activeId)}`).join('')}
    <h2>Reference</h2>
    <ol>
      <li><a href="./?view=patterns">Thinking patterns</a></li>
      <li><a href="./?view=labs">Labs</a></li>
      <li><a href="./?view=glossary">Glossary</a></li>
    </ol>`;
}

function renderProgress() {
  const ready = readyItems();
  const done = ready.filter((i) => completed.has(i.id)).length;
  els.progress.max = Math.max(ready.length, 1);
  els.progress.value = done;
  els.progress.setAttribute('aria-valuetext', `${done} of ${ready.length} lessons complete`);
  els.progressText.textContent = done ? `${done} of ${ready.length} lessons complete` : 'Nothing complete yet';
  els.progressPill.textContent = `${done}/${ready.length} done`;
  const next = ready.find((i) => !completed.has(i.id));
  if (next) {
    const kind = allProblems().some((p) => p.id === next.id) ? 'problem' : 'module';
    els.continueLink.href = `./?${kind}=${next.id}`;
    els.continueLink.textContent = `Continue: ${next.title}`;
  } else {
    els.continueLink.href = './';
    els.continueLink.textContent = 'All ready lessons done';
  }
}

function setTopNav(route) {
  document.querySelectorAll('.top-nav a').forEach((a) => {
    if (a.dataset.route === route) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
}

// ---------- Home (concepts) ----------
function moduleCard(m, kind = 'module') {
  const done = completed.has(m.id);
  const planned = m.status !== 'ready';
  const badge = planned ? '<span class="status-badge planned">In preparation</span>'
    : done ? '<span class="status-badge done">Done</span>' : '<span class="status-badge">Open</span>';
  return `<article class="module-card${done ? ' is-complete' : ''}" data-card="${m.id}">
    ${badge}
    <h3><a href="./?${kind}=${m.id}" data-${kind}-link="${m.id}">${escapeHtml(m.title)}</a></h3>
    <p>You will ${escapeHtml(m.summary)}.</p>
    <ul class="concept-list">${(m.concepts || []).map((c) => `<li>${escapeHtml(c)}</li>`).join('')}</ul>
  </article>`;
}

function renderHome() {
  setTopNav('home');
  renderOutline();
  els.content.innerHTML = `
    <section class="hero" data-hero>
      <h1>${escapeHtml(course.title)}</h1>
      <p class="promise">This course will ${escapeHtml(course.promise)}</p>
      <p class="big-question">${escapeHtml(course.bigQuestion)}</p>
      <div class="path-choice" data-path-choice>
        <a href="./?view=problems"><strong>Start with problems</strong>Twenty-three real questions, from a report showing 0.30000000000000004 to a Spark job stuck on one task. Terms arrive when a problem needs them.</a>
        <a href="#tracks"><strong>Start with concepts</strong>Thirty-two modules in four tracks, from exact numbers and data structures to distributed systems, APIs, observability, and shipping safely. Each problem links to the modules it uses.</a>
      </div>
    </section>
    <section class="section course-map" data-course-map>
      <h2>The journey</h2>
      <img src="assets/course-visual-models.svg" alt="Four tracks: programming foundations, systems fundamentals, advanced systems and the senior role, data platform engineering">
    </section>
    <section class="section" id="tracks">
      <h2>Concept modules</h2>
      <div class="track-tabs" role="tablist" aria-label="Course tracks">
        ${course.tracks.map((t, i) => `<button role="tab" id="tab-${t.id}" aria-controls="panel-${t.id}" aria-selected="${i === 0}" tabindex="${i === 0 ? 0 : -1}" data-track="${t.id}">${escapeHtml(t.title)}</button>`).join('')}
      </div>
      ${course.tracks.map((t, i) => `<div role="tabpanel" id="panel-${t.id}" aria-labelledby="tab-${t.id}" ${i === 0 ? '' : 'hidden'}>
        <p>${escapeHtml(t.blurb)}.</p>
        <div class="card-grid">${t.modules.map((m) => moduleCard(m)).join('')}</div></div>`).join('')}
    </section>
    <section class="section">
      <h2>Habits this course builds</h2>
      <ul class="habits">${course.habits.map((h) => `<li>${escapeHtml(h)}</li>`).join('')}</ul>
    </section>
    <section class="section visual-models" data-visual-models>
      <h2>How the pieces connect</h2>
      <img src="assets/course-pipeline.svg" alt="A data point moves from vendor file through point-in-time storage, signal, simulation, and order gateway">
    </section>`;
  wireTabs();
  renderProgress();
}

function wireTabs() {
  const host = els.content.querySelector('[role="tablist"]');
  if (!host) return;
  const tabs = [...host.querySelectorAll('[role="tab"]')];
  const activate = (tab, focus) => {
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
  };
  tabs.forEach((t) => t.addEventListener('click', () => activate(t, false)));
  host.addEventListener('keydown', (e) => {
    const i = tabs.indexOf(document.activeElement);
    if (i < 0) return;
    let n = null;
    if (e.key === 'ArrowRight') n = (i + 1) % tabs.length;
    if (e.key === 'ArrowLeft') n = (i - 1 + tabs.length) % tabs.length;
    if (e.key === 'Home') n = 0;
    if (e.key === 'End') n = tabs.length - 1;
    if (n === null) return;
    e.preventDefault();
    activate(tabs[n], true);
  });
}

// ---------- Problem ladder ----------
function problemCard(p) {
  const done = completed.has(p.id);
  const planned = p.status !== 'ready';
  return `<article class="module-card problem-card${done ? ' is-complete' : ''}" data-problem-card="${p.id}">
    <span class="status-badge difficulty">${escapeHtml(p.difficulty)}</span>
    ${planned ? '<span class="status-badge planned">In preparation</span>' : done ? '<span class="status-badge done">Done</span>' : ''}
    <h3><a href="./?problem=${p.id}" data-problem-link="${p.id}">${escapeHtml(p.title)}</a></h3>
    <p class="learner-need">${escapeHtml(p.learnerNeed || '')}</p>
    <dl>
      <dt>Before you start</dt><dd>${escapeHtml(p.prerequisite || '')}</dd>
      <dt>You will make</dt><dd>${escapeHtml(p.artifact || '')}</dd>
    </dl>
  </article>`;
}

function renderProblems() {
  setTopNav('problems');
  renderOutline();
  els.content.innerHTML = `
    <section class="hero" data-problem-ladder>
      <h1>Problem ladder</h1>
      <p class="promise">Each problem starts from something that goes wrong or puzzles people on the job. You make a first guess, work the numbers, and meet the expert term after you need it.</p>
    </section>
    ${course.problemTracks.map((t) => `<section class="section"><h2>${escapeHtml(t.title)}</h2>
      <div class="card-grid">${t.problems.map(problemCard).join('')}</div></section>`).join('')}`;
  renderProgress();
}

// ---------- Lessons ----------
async function loadLesson(kind, id, { replace = false, focusReader = true } = {}) {
  const list = kind === 'problem' ? allProblems() : allModules();
  const idx = list.findIndex((i) => i.id === id);
  if (idx < 0) return renderHome();
  const item = list[idx];
  setTopNav(kind === 'problem' ? 'problems' : 'home');
  renderOutline(id);
  if (item.status !== 'ready') {
    els.content.innerHTML = `<article class="reader"><header class="module-header"><p class="module-eyebrow">${escapeHtml(item.track.title)}</p>
      <h1 id="main-heading">${escapeHtml(item.title)}</h1></header>
      <p class="planned-note">This lesson is in preparation. You will ${escapeHtml(item.summary || item.learnerNeed || 'work through it soon')}.</p></article>`;
  } else {
    const res = await fetch(`./content/${item.file}`);
    const html = await res.text();
    const prev = list[idx - 1];
    const next = list[idx + 1];
    els.content.innerHTML = `<article class="reader" data-lesson="${id}" data-kind="${kind}">
      <nav class="jump-links" aria-label="Jump to section" data-jump-links></nav>
      ${html}
      <div class="module-actions">
        <button class="primary" type="button" aria-pressed="${completed.has(id)}" data-complete="${id}">${completed.has(id) ? 'Lesson complete' : 'Mark lesson complete'}</button>
      </div>
      <nav class="pager" aria-label="Lesson pager">
        ${prev ? `<a href="./?${kind}=${prev.id}">Previous: ${escapeHtml(prev.title)}</a>` : '<span></span>'}
        ${next ? `<a href="./?${kind}=${next.id}">Next: ${escapeHtml(next.title)}</a>` : ''}
      </nav></article>`;
    buildJumpLinks();
    wireQuizzes(els.content);
    wirePrompts(els.content);
    wireDrills(els.content);
    mountLabs(els.content);
    wireCompletion(els.content);
  }
  if (!replace) history.pushState({}, '', `?${kind}=${id}`);
  renderProgress();
  if (focusReader) {
    els.content.focus({ preventScroll: true });
    els.content.scrollIntoView({ block: 'start' });
  }
}

function buildJumpLinks() {
  const nav = els.content.querySelector('[data-jump-links]');
  const sections = [...els.content.querySelectorAll('.reader section[id] > h2')];
  nav.innerHTML = sections.map((h) => `<a href="#${h.parentElement.id}">${escapeHtml(h.textContent)}</a>`).join('');
}

function wireCompletion(root) {
  const btn = root.querySelector('[data-complete]');
  if (!btn) return;
  btn.addEventListener('click', () => {
    const id = btn.dataset.complete;
    if (completed.has(id)) completed.delete(id); else completed.add(id);
    saveCompleted();
    const on = completed.has(id);
    btn.setAttribute('aria-pressed', String(on));
    btn.textContent = on ? 'Lesson complete' : 'Mark lesson complete';
    renderOutline(id);
    renderProgress();
  });
}

function wireQuizzes(root) {
  root.querySelectorAll('.quiz').forEach((quiz, qi) => {
    const fb = quiz.querySelector('.quiz-feedback');
    const explain = quiz.querySelector('.quiz-explain');
    quiz.querySelectorAll('input[type="radio"]').forEach((input) => {
      input.name = input.name || `quiz-${qi}`;
      input.addEventListener('change', () => {
        quiz.querySelectorAll('label').forEach((l) => l.classList.remove('is-right', 'is-wrong'));
        const li = input.closest('li');
        const right = li.dataset.correct === 'true';
        input.closest('label').classList.add(right ? 'is-right' : 'is-wrong');
        fb.textContent = right ? 'Correct.' : 'Not quite. Read why below, then try again.';
        fb.className = `quiz-feedback ${right ? 'good' : 'bad'}`;
        explain.hidden = false;
      });
    });
  });
}

function wirePrompts(root) {
  root.querySelectorAll('.prompt').forEach((prompt) => {
    const area = prompt.querySelector('textarea');
    const btn = prompt.querySelector('[data-check-prompt]');
    const hint = prompt.querySelector('.prompt-hint');
    const fb = prompt.querySelector('[data-problem-feedback]');
    btn.addEventListener('click', () => {
      if (area.value.trim().length < 12) {
        area.setAttribute('aria-invalid', 'true');
        hint.textContent = 'Write a sentence or two first. A rough guess is fine.';
        hint.hidden = false;
        area.focus();
        return;
      }
      area.removeAttribute('aria-invalid');
      hint.hidden = true;
      fb.hidden = false;
      btn.textContent = 'Compare again';
    });
  });
}

function wireDrills(root) {
  root.querySelectorAll('[data-pattern-drill]').forEach((drill, di) => {
    const best = drill.querySelector('[data-drill-feedback="best"]');
    const tempting = drill.querySelector('[data-drill-feedback="tempting"]');
    const verdict = drill.querySelector('[data-drill-verdict]');
    drill.querySelectorAll('input[type="radio"]').forEach((input) => {
      input.name = `drill-${di}`;
      input.addEventListener('change', () => {
        const isBest = input.closest('li').dataset.best === 'true';
        verdict.textContent = isBest ? 'Good pick.' : 'That move stalls here. See why below.';
        verdict.className = `quiz-feedback ${isBest ? 'good' : 'bad'}`;
        best.hidden = false;
        tempting.hidden = false;
      });
    });
  });
}

// ---------- Labs ----------
function labHtml(lab) {
  const list = (items) => `<ul>${items.map((x) => `<li>${x}</li>`).join('')}</ul>`;
  return `<div class="lab-card" data-lab-card="${lab.id}">
    <h3>Lab: ${escapeHtml(lab.title)}</h3>
    <p class="lab-section-title">Scenario</p><p>${lab.scenario}</p>
    <p class="lab-section-title">Try this</p>${list(lab.experiment)}
    <form class="lab-form" novalidate>
      <div class="lab-inputs">${lab.inputs.map((inp) => `<label>${escapeHtml(inp.label)}${inp.unit ? ` (${escapeHtml(inp.unit)})` : ''}
        <input type="number" name="${inp.id}" value="${inp.value}" min="${inp.min}" max="${inp.max}" step="${inp.step || 'any'}" inputmode="decimal" aria-describedby="err-${lab.id}"></label>`).join('')}</div>
      <button class="secondary" type="submit">Run</button>
    </form>
    <div class="lab-output" data-lab-output aria-live="polite"></div>
    <p class="lab-error" id="err-${lab.id}" data-lab-error hidden></p>
    <p class="lab-section-title">What the result means</p><p data-lab-insight>${lab.insight}</p>
    <p class="lab-section-title">Try next</p>${list(lab.tryNext)}
    <p class="lab-section-title">Picture it</p><p>${lab.metaphor}</p>
    <p class="lab-section-title">Reflect</p>${list(lab.reflectionPrompts)}
    <p class="lab-section-title">On the job</p><p>${lab.realWorld}</p>
  </div>`;
}

function computeLab(lab, form) {
  const values = {};
  const out = form.parentElement.querySelector('[data-lab-output]');
  const err = form.parentElement.querySelector('[data-lab-error]');
  let bad = null;
  lab.inputs.forEach((inp) => {
    const el = form.elements[inp.id];
    const v = Number(el.value);
    const invalid = el.value.trim() === '' || !Number.isFinite(v) || v < inp.min || v > inp.max;
    el.setAttribute('aria-invalid', String(invalid));
    if (invalid && !bad) bad = `${inp.label} must be a number from ${inp.min} to ${inp.max}.`;
    values[inp.id] = v;
  });
  if (bad) {
    err.textContent = bad;
    err.hidden = false;
    out.textContent = 'Fix the highlighted input to see a result.';
    return;
  }
  err.hidden = true;
  const names = Object.keys(values);
  out.innerHTML = lab.outputs.map((o) => {
    // Formulas are authored in labs.js, never taken from user input.
    const fn = new Function(...names, `return (${o.formula});`);
    const v = fn(...names.map((n) => values[n]));
    const shown = Number.isFinite(v) ? Number(v.toFixed(o.digits ?? 2)).toLocaleString('en-US') : 'undefined';
    return `<p><strong>${escapeHtml(o.label)}:</strong> ${shown}${o.unit ? ` ${escapeHtml(o.unit)}` : ''}</p>`;
  }).join('');
}

function mountLab(host, lab) {
  host.innerHTML = labHtml(lab);
  const form = host.querySelector('form');
  form.addEventListener('submit', (e) => { e.preventDefault(); computeLab(lab, form); });
  computeLab(lab, form);
}

function mountLabs(root) {
  root.querySelectorAll('[data-lab]').forEach((host) => {
    const lab = labDefinitions.find((l) => l.id === host.dataset.lab);
    if (lab) mountLab(host, lab);
  });
}

function renderLabs() {
  setTopNav('labs');
  renderOutline();
  els.content.innerHTML = `<section class="hero"><h1>Labs</h1>
    <p class="promise">Small calculators with a point. Change one input at a time and say what you expect before you press Run.</p></section>
    ${labDefinitions.map((l) => `<section class="section" id="lab-${l.id}"><div data-lab="${l.id}"></div></section>`).join('')}`;
  mountLabs(els.content);
  renderProgress();
}

// ---------- Patterns ----------
async function renderPatterns() {
  setTopNav('patterns');
  renderOutline();
  const res = await fetch('./content/patterns.html');
  els.content.innerHTML = `<article class="reader" data-patterns-view>${await res.text()}</article>`;
  wireDrills(els.content);
  renderProgress();
}

// ---------- Glossary ----------
function renderGlossary() {
  setTopNav('glossary');
  renderOutline();
  const sorted = [...glossary].sort((a, b) => a.term.localeCompare(b.term));
  els.content.innerHTML = `<section class="hero" data-glossary><h1>Glossary</h1>
    <p class="promise">Every term the course uses, in everyday words, with the lesson that teaches it.</p></section>
    <section class="section"><dl class="glossary-list">${sorted.map((g) => `<dt id="term-${g.id}">${escapeHtml(g.term)}</dt>
      <dd>${g.definition} <a href="./?module=${g.module}">Lesson</a></dd>`).join('')}</dl></section>`;
  renderProgress();
}

// ---------- Router ----------
function route({ replace = true, focusReader = false } = {}) {
  const q = new URLSearchParams(location.search);
  closeSidebar();
  if (q.get('module')) return loadLesson('module', q.get('module'), { replace, focusReader });
  if (q.get('problem')) return loadLesson('problem', q.get('problem'), { replace, focusReader });
  const view = q.get('view');
  if (view === 'problems') return renderProblems();
  if (view === 'patterns') return renderPatterns();
  if (view === 'labs') return renderLabs();
  if (view === 'glossary') return renderGlossary();
  return renderHome();
}

document.addEventListener('click', (e) => {
  const a = e.target.closest('a[href^="./?"]');
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  history.pushState({}, '', a.getAttribute('href'));
  route({ replace: true, focusReader: true });
});
window.addEventListener('popstate', () => route());

function closeSidebar() {
  els.sidebar.classList.remove('is-open');
  els.sidebarToggle.setAttribute('aria-expanded', 'false');
  els.scrim.hidden = true;
}
els.sidebarToggle.addEventListener('click', () => {
  const open = !els.sidebar.classList.contains('is-open');
  els.sidebar.classList.toggle('is-open', open);
  els.sidebarToggle.setAttribute('aria-expanded', String(open));
  els.scrim.hidden = !open;
});
els.scrim.addEventListener('click', closeSidebar);

route();
