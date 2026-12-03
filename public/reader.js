(() => {
  'use strict';
  let tracker;
  function loadTracker() {
    if (tracker) return tracker;
    tracker = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = 'https://pkg.api.bible/fumsV3.min.js';
      script.referrerPolicy = 'no-referrer';
      const timeout = setTimeout(() => {
        script.remove();
        reject(new Error('Scripture reporting timed out'));
      }, 6000);
      script.onload = () => {
        clearTimeout(timeout);
        if (typeof window.fums === 'function') resolve(window.fums.bind(window));
        else reject(new Error('Scripture reporting unavailable'));
      };
      script.onerror = () => {
        clearTimeout(timeout);
        script.remove();
        reject(new Error('Scripture reporting unavailable'));
      };
      document.head.append(script);
    }).catch(error => { tracker = null; throw error; });
    return tracker;
  }
  document.querySelectorAll('.inline-reading').forEach(panel => {
    const result = panel.querySelector('.reading-result');
    const status = panel.querySelector('.reading-status');
    const select = panel.querySelector('select');
    let request = 0;
    let active;
    async function display() {
      const seq = ++request;
      if (active) active.abort();
      if (!panel.open) return;
      const controller = new AbortController();
      active = controller;
      const chapter = select ? select.value : '0';
      result.replaceChildren();
      status.textContent = 'Loading NLT…';
      const timeout = setTimeout(() => controller.abort(), 14000);
      try {
        const [response, track] = await Promise.all([
          fetch('/api/nlt/' + panel.dataset.reading + '/' + chapter, {
            signal: controller.signal, cache: 'no-store'
          }),
          loadTracker()
        ]);
        if (!response.ok) throw new Error('Reading unavailable');
        const data = await response.json();
        if (seq !== request || !panel.open) return;
        const text = document.createElement('p');
        text.className = 'scripture-text';
        text.textContent = data.content;
        const copyright = document.createElement('p');
        copyright.className = 'note scripture-copyright';
        copyright.textContent = data.copyright;
        track('trackView', data.fumsToken);
        result.replaceChildren(text, copyright);
        status.textContent = '';
      } catch (error) {
        if (seq === request && panel.open) status.textContent =
          'Inline reading is unavailable. Use the Bible Gateway link below.';
      } finally {
        clearTimeout(timeout);
      }
    }
    panel.addEventListener('toggle', display);
    if (select) select.addEventListener('change', display);
  });
})();
