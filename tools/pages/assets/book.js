// Book sites: progress, mobile outline, search, copy buttons, and the "on this page" highlight.
(() => {
  const body = document.body;
  const base = body.dataset.base || "";
  const book = body.dataset.book;
  const page = body.dataset.page;
  const total = Number(body.dataset.count || 0);
  const storeKey = `pybooks:${book}:done`;

  // ---- progress ---------------------------------------------------------
  const readDone = () => {
    try { return new Set(JSON.parse(localStorage.getItem(storeKey) || "[]")); } catch { return new Set(); }
  };
  const writeDone = (set) => {
    try { localStorage.setItem(storeKey, JSON.stringify([...set])); } catch { /* private mode */ }
  };
  const toggle = document.getElementById("done-toggle");
  const progress = document.getElementById("progress");

  function renderProgress() {
    const done = readDone();
    document.querySelectorAll("#outline a[data-page]").forEach((a) => {
      const isDone = done.has(a.dataset.page);
      a.classList.toggle("is-done", isDone);
      a.title = isDone ? "Done" : "";
    });
    const pressed = done.has(page);
    toggle.setAttribute("aria-pressed", String(pressed));
    toggle.textContent = pressed ? "Done ✓ (click to undo)" : "Mark this page as done";
    const n = [...done].filter((p) => document.querySelector(`#outline a[data-page="${CSS.escape(p)}"]`)).length;
    progress.textContent = n ? `${n} of ${total} pages done` : "";
  }
  toggle.addEventListener("click", () => {
    const done = readDone();
    done.has(page) ? done.delete(page) : done.add(page);
    writeDone(done);
    renderProgress();
  });
  window.addEventListener("storage", (e) => { if (e.key === storeKey) renderProgress(); });
  renderProgress();

  // ---- mobile outline drawer ------------------------------------------
  const navToggle = document.querySelector(".nav-toggle");
  const scrim = document.getElementById("scrim");
  const setNav = (open) => {
    body.classList.toggle("nav-open", open);
    navToggle.setAttribute("aria-expanded", String(open));
    scrim.hidden = !open;
    if (open) document.getElementById("search-input").focus({ preventScroll: true });
  };
  navToggle.addEventListener("click", () => setNav(!body.classList.contains("nav-open")));
  scrim.addEventListener("click", () => setNav(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && body.classList.contains("nav-open")) { setNav(false); navToggle.focus(); }
  });
  // Scroll the outline (not the page) so the current item is visible.
  const sidebar = document.getElementById("sidebar");
  const current = document.querySelector('#outline a[aria-current="page"]');
  if (current) sidebar.scrollTop = Math.max(0, current.offsetTop - sidebar.clientHeight / 2);

  // ---- copy buttons -----------------------------------------------------
  document.querySelectorAll(".prose pre").forEach((pre) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "copy-btn";
    btn.textContent = "Copy";
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.querySelector("code")?.innerText ?? pre.innerText);
        btn.textContent = "Copied";
      } catch { btn.textContent = "Press Ctrl+C"; }
      setTimeout(() => { btn.textContent = "Copy"; }, 1500);
    });
    pre.appendChild(btn);
  });

  // ---- "on this page" highlight ----------------------------------------
  const tocLinks = [...document.querySelectorAll(".toc a")];
  if (tocLinks.length && "IntersectionObserver" in window) {
    const byId = new Map(tocLinks.map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
    const heads = [...byId.keys()].map((id) => document.getElementById(id)).filter(Boolean);
    const visible = new Set();
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((en) => (en.isIntersecting ? visible.add(en.target) : visible.delete(en.target)));
      const first = heads.find((h) => visible.has(h)) ||
        heads.filter((h) => h.getBoundingClientRect().top < 120).pop();
      tocLinks.forEach((a) => a.classList.remove("is-active"));
      if (first) byId.get(first.id)?.classList.add("is-active");
    }, { rootMargin: "-56px 0px -60% 0px" });
    heads.forEach((h) => obs.observe(h));
  }

  // ---- search -----------------------------------------------------------
  const input = document.getElementById("search-input");
  const results = document.getElementById("search-results");
  const outline = document.getElementById("outline");
  let index = null;
  let loading = null;
  const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const load = () => loading ??= fetch(`${base}search.json`).then((r) => r.json()).then((d) => (index = d.map((e) => ({
    ...e, lh: e.h.toLowerCase(), lx: e.x.toLowerCase(), lt: e.t.toLowerCase(),
  }))));

  function snippet(text, term) {
    const i = text.toLowerCase().indexOf(term);
    const start = Math.max(0, i - 50);
    let s = (start ? "…" : "") + text.slice(start, start + 160) + (start + 160 < text.length ? "…" : "");
    s = esc(s);
    return term ? s.replace(new RegExp(term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), (m) => `<mark>${m}</mark>`) : s;
  }

  function search(q) {
    const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!terms.length) { results.hidden = true; outline.hidden = false; return; }
    const scored = [];
    for (const e of index) {
      let score = 0;
      let ok = true;
      for (const t of terms) {
        const inHead = e.lh.includes(t);
        const inText = e.lx.includes(t);
        const inTitle = e.lt.includes(t);
        if (!inHead && !inText && !inTitle) { ok = false; break; }
        score += (inHead ? 5 : 0) + (inTitle ? 2 : 0) + (inText ? 1 : 0);
      }
      if (ok) scored.push([score, e]);
    }
    scored.sort((a, b) => b[0] - a[0]);
    const top = scored.slice(0, 30);
    outline.hidden = true;
    results.hidden = false;
    if (!top.length) { results.innerHTML = `<p>No results for “${esc(q)}”.</p>`; return; }
    results.innerHTML = `<p>${scored.length} result${scored.length === 1 ? "" : "s"}</p><ol>` + top.map(([, e]) => {
      const href = base + (e.p === "./" ? "" : e.p) + (e.a ? `#${e.a}` : "");
      return `<li><a href="${esc(href)}"><span class="r-page">${esc(e.t)}</span>` +
        `<span class="r-head">${esc(e.h)}</span><span class="r-snip">${snippet(e.x, terms[0])}</span></a></li>`;
    }).join("") + "</ol>";
  }

  let timer;
  input.addEventListener("focus", load, { once: true });
  input.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => load().then(() => search(input.value.trim())), 120);
  });
  input.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && input.value) { input.value = ""; search(""); e.stopPropagation(); }
    if (e.key === "Enter") results.querySelector("a")?.click();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && !/input|textarea/i.test(document.activeElement.tagName)) {
      e.preventDefault();
      if (getComputedStyle(navToggle).display !== "none") setNav(true);
      input.focus();
    }
  });
})();
