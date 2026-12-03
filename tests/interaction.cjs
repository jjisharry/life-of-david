const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = fs.readFileSync('public/study.js','utf8');
function node() {
  const events = new Map(), classes = new Set();
  return { hidden:false, checked:false, open:false, dataset:{}, textContent:'', effects:0,
    classList:{toggle(k,v){v?classes.add(k):classes.delete(k)}},
    addEventListener(k,fn){events.set(k,fn)}, fire(k,data){events.get(k)?.(data)},
    setAttribute(k,v){this[k]=v}, focus(){this.focused=true}, scrollIntoView(){this.effects++},
    tagName:'DIV' };
}
function launch(state, {hash='',dark=false,blocked=false,allowReset=true}={}) {
  const names=['theme','count','only','expand','resume','storage-note','empty','meter','reset','guide','plan','filters'];
  const ids=Object.fromEntries(names.map(k=>[k,node()]));
  const sessions=Array.from({length:40},(_,i)=>{
    const s=node(),f=node();s.id='session-'+(i+1);s.tagName='DETAILS';s.dataset.session=i+1;
    f.parentElement=node();s.querySelector=k=>{assert.equal(k,'input');return f};s.flag=f;ids[s.id]=s;return s
  });
  const list = [5,7,7,7,7,4,3];let pos=0;
  const acts=list.map((n,i)=>{const a=node(),start=pos;pos+=n;a.querySelectorAll=()=>sessions.slice(start,start+n);ids['act-'+(i+1)]=a;return a;});
  const window=node();window.location={hash};
  const media=node();media.matches=dark;
  const document=node();document.documentElement=node();document.documentElement.dataset.theme='auto';
  document.getElementById=k=>ids[k];document.querySelectorAll=k=>k==='details.session'?sessions:acts;
  document.querySelector=()=>ids.filters;
  const localStorage={getItem:k=>{if(blocked)throw Error('disabled');return state.get(k)??null},setItem:(k,v)=>{if(blocked)throw Error('disabled');state.set(k,v)}};
  vm.runInNewContext(script,{window,document,localStorage,matchMedia:()=>media,confirm:()=>allowReset});
  return {ids,sessions,window,document};
}
const state=new Map();
let x=launch(state,{hash:'#session-1'});
const doneKey='life-of-david:complete:v1';
assert.equal(x.ids.count.textContent,'0 of 40 complete');
assert.equal(x.sessions[0].open,true);
x.sessions[0].flag.checked=true;x.sessions[0].flag.fire('change');
assert.equal(state.get(doneKey),'[1]');
assert.equal(x.ids.meter.value,1);
assert.equal(x.ids.resume.href,'#session-2');
x.ids.theme.fire('click');
assert.equal(x.document.documentElement.dataset.theme,'dark');
x=launch(state);
assert.equal(x.sessions[0].flag.checked,true);
assert.equal(x.document.documentElement.dataset.theme,'dark');
x.ids.only.checked=true;x.ids.only.fire('change');
assert.equal(x.sessions[0].hidden,true);
x.window.location.hash='#session-1';x.window.fire('hashchange');
assert.equal(x.sessions[0].hidden,false);
assert.equal(x.sessions[0].open,true);
x.ids.expand.fire('click');
assert(x.sessions.every(s=>s.open));
x.ids.expand.fire('click');
assert(x.sessions.every(s=>!s.open));
x.ids.reset.fire('click');
assert.equal(state.get(doneKey),'[]');
x=launch(new Map([[doneKey,'{broken']]),{dark:true});
assert.equal(x.ids.count.textContent,'0 of 40 complete');
assert.equal(x.ids.theme['aria-pressed'],'true');
assert.equal(x.ids.theme.dataset.nextTheme,'light');
assert.equal(x.ids.theme.title,'Switch to light mode');
x=launch(new Map(),{blocked:true});
assert.match(x.ids['storage-note'].textContent,/unavailable/i);
assert.equal(x.ids.meter.value,0);
console.log('PASS: interaction logic for save/reload, next session, theme, filter, deep links, expand/collapse, reset, and blocked storage.');
