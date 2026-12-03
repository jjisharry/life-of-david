(() => {
  'use strict';
  const root = document.documentElement;
  const sessions = [...document.querySelectorAll('details.session')];
  const $ = id => document.getElementById(id);
  const theme = $('theme'), count = $('count'), only = $('only'), expand = $('expand'), resume = $('resume');
  const keys = { done: 'life-of-david:complete:v1', theme: 'life-of-david:theme:v1' };
  const media = matchMedia('(prefers-color-scheme: dark)');
  let saved = true;
  function unavailable() {
    saved = false;
    const note = $('storage-note');
    if (note) note.textContent = 'Storage unavailable. Progress is kept only while this page stays open.';
  }
  function load(key) {
    try { return localStorage.getItem(key); }
    catch { unavailable(); return null; }
  }
  function save(key, value) {
    if (!saved) return;
    try { localStorage.setItem(key, value); }
    catch { unavailable(); }
  }
  function deserialize(raw) {
    try {
      const a = JSON.parse(raw);
      return new Set(Array.isArray(a) ? a.filter(n => Number.isInteger(n) && n >= 1 && n <= sessions.length) : []);
    } catch { return new Set(); }
  }
  function actualTheme() { return root.dataset.theme === 'auto' ? (media.matches ? 'dark' : 'light') : root.dataset.theme; }
  function setTheme(v) {
    root.dataset.theme = ['light','dark'].includes(v) ? v : 'auto';
    const dark = actualTheme() === 'dark';
    theme.dataset.nextTheme = dark ? 'light' : 'dark';
    theme.title = dark ? 'Switch to light mode' : 'Switch to dark mode';
    theme.setAttribute('aria-label', 'Dark mode');
    theme.setAttribute('aria-pressed', String(dark));
  }
  setTheme(load(keys.theme));
  theme.hidden = false;
  theme.addEventListener('click', () => {
    setTheme(actualTheme() === 'dark' ? 'light' : 'dark');
    save(keys.theme, root.dataset.theme);
  });
  if (media.addEventListener) media.addEventListener('change', () => setTheme(root.dataset.theme));
  window.addEventListener('storage', event => {
    if (event.key === keys.theme || event.key === null) setTheme(load(keys.theme));
  });
  window.addEventListener('pageshow', event => {
    if (event.persisted) setTheme(load(keys.theme));
  });
  const menu = $('site-menu'), menuButton = $('menu-open');
  if (menu && menuButton && typeof menu.showModal === 'function') {
    menuButton.hidden = false;
    menuButton.addEventListener('click', () => {
      menu.showModal();
      menuButton.setAttribute('aria-expanded', 'true');
    });
    menu.addEventListener('close', () => {
      menuButton.setAttribute('aria-expanded', 'false');
      menuButton.focus({preventScroll:true});
    });
    menu.addEventListener('click', event => {
      if (event.target === menu || event.target.closest('a[href]')) menu.close();
    });
  } else if ($('menu-fallback')) {
    $('menu-fallback').hidden = false;
  }
  if (!sessions.length) return;
  if (window.location.hash === '#guide') {
    window.location.replace('guide.html');
    return;
  }
  let done = deserialize(load(keys.done));
  const flags = new Map(sessions.map(s => [Number(s.dataset.session), s.querySelector('input')]));
  function syncBooleans() {
    for (const s of sessions) {
      const n = Number(s.dataset.session);
      flags.get(n).checked = done.has(n);
      s.classList.toggle('is-done',done.has(n));
      s.hidden = only.checked && done.has(n);
    }
    for (const act of document.querySelectorAll('section.act')) {
      act.hidden = ![...act.querySelectorAll('.session')].some(s => !s.hidden);
    }
    $('empty').hidden = !(only.checked && done.size === sessions.length);
    expand.disabled = only.checked && done.size === sessions.length;
  }
  function expandText() {
    const visible = sessions.filter(s => !s.hidden);
    expand.textContent = visible.length && visible.every(s => s.open) ? 'Collapse all sessions' : 'Expand all visible sessions';
  }
  function refresh() {
    syncBooleans();
    const label = done.size + ' of ' + sessions.length + ' complete';
    if (count.textContent !== label) count.textContent = label;
    $('meter').value = done.size;
    const next = sessions.find(s => !done.has(Number(s.dataset.session)));
    resume.textContent = next ? (done.size ? 'Resume at session ' : 'Start session ') + next.dataset.session + ' ↗' : 'Revisit the reading plan ↗';
    resume.href = next ? '#'+next.id : '#plan';
    $('reset').hidden = !done.size;
    expandText();
  }
  function reveal() {
    const hash = window.location.hash;
    if (!/^#(?:session-\d+|act-\d+|plan)$/.test(hash)) return;
    const target = $(hash.slice(1));
    if (!target) return;
    if (target.hidden || hash === '#plan' && done.size === sessions.length) { only.checked = false; refresh(); }
    if (target.tagName === 'DETAILS') target.open = true;
    target.scrollIntoView({block:'start'});
  }
  for (const s of sessions) {
    const n = Number(s.dataset.session);
    const flag = flags.get(n);
    flag.parentElement.hidden = false;
    flag.addEventListener('change', () => {
      if (flag.checked) done.add(n); else done.delete(n);
      save(keys.done, JSON.stringify([...done]));
      refresh();
      if (s.hidden) only.focus();
    });
    s.addEventListener('toggle', expandText);
  }
  document.querySelector('.filters').hidden = false;
  only.addEventListener('change', refresh);
  expand.addEventListener('click', () => {
    const visible = sessions.filter(s => !s.hidden);
    const open = !visible.every(s => s.open);
    visible.forEach(s => { s.open = open; });
    expandText();
  });
  $('reset').addEventListener('click', () => {
    if (!confirm('Clear all completed sessions in this browser?')) return;
    done.clear();
    save(keys.done, '[]');
    refresh();
    resume.focus();
  });
  window.addEventListener('hashchange', reveal);
  document.addEventListener('click', event => {
    const anchor = event.target.closest('a[href^="#"]');
    if (anchor && anchor.hash && anchor.hash === window.location.hash) reveal();
  });
  window.addEventListener('storage', event => {
    if (event.key === keys.done || event.key === null) {
      done = deserialize(load(keys.done));
      refresh();
    }
  });
  refresh();
  if (window.location.hash) reveal();
})();
