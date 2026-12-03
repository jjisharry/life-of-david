const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const src = fs.readFileSync('public/reader.js', 'utf8');
async function run(success) {
  const nodes = [], calls = [], requests = [], handlers = {};
  const status = {}, result = {replaceChildren: (...items) => nodes.splice(0, nodes.length, ...items)};
  const select = { value: '2', addEventListener: (k, v) => handlers[k] = v };
  const panel = {open: false, dataset: {reading: '1'}, addEventListener: (k, v) => handlers[k] = v,
    querySelector: k => ({'.reading-result': result, '.reading-status': status, select}[k])};
  const window = {fums: (...args) => calls.push(args)};
  const document = {querySelectorAll: () => [panel], createElement: () => ({}), head: {append: s => s.onload()}};
  const fetch = async url => { requests.push(url); return {ok: success, json: async () => ({content: 'Test verse', copyright: 'Test notice', fumsToken: 'view-token'})}; };
  vm.runInNewContext(src, {window, document, fetch, AbortController, setTimeout, clearTimeout});
  await handlers.toggle();
  assert.deepEqual(requests, []);
  panel.open = true;
  await handlers.toggle();
  assert.deepEqual(requests, ['/api/nlt/1/2']);
  if (success) {
    assert.equal(nodes[0].textContent, 'Test verse');
    assert.equal(nodes[1].textContent, 'Test notice');
    assert.deepEqual(calls, [['trackView', 'view-token']]);
    assert.equal(status.textContent, '');
  } else {
    assert.deepEqual(nodes, []);
    assert.deepEqual(calls, []);
    assert.match(status.textContent, /Bible Gateway/);
  }
}
(async () => { await run(true); await run(false); console.log('PASS: on-demand loading, text and attribution display, usage event, and fallback.'); })().catch(e => { console.error(e); process.exitCode = 1; });
