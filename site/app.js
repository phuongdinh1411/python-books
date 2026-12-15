// Renders the course cards from sites.json. The static card in index.html is the no-JS fallback.
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

fetch('sites.json')
  .then((r) => r.json())
  .then((data) => {
    document.getElementById('title').textContent = data.title;
    document.getElementById('intro').textContent = data.intro;
    document.title = data.title;
    document.getElementById('cards').innerHTML = data.sites.map((s) => {
      const live = s.status === 'live';
      const body = `
        <span class="badge ${live ? 'badge-live' : 'badge-soon'}">${live ? 'Open' : 'Coming soon'}</span>
        <h3>${esc(s.title)}</h3>
        <p>${esc(s.description)}</p>
        ${s.meta ? `<p class="meta">${esc(s.meta)}</p>` : ''}`;
      return live
        ? `<li class="card"><a href="./${esc(s.slug)}/">${body}</a></li>`
        : `<li class="card card-soon" aria-disabled="true"><div>${body}</div></li>`;
    }).join('');
  })
  .catch(() => { /* keep the static fallback */ });
