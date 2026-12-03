const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const script = fs.readFileSync('public/study.js','utf8');
function node() {
  const events = new Map(), classes = new Set();
  return { hidden:false, checked:false, open:false, dataset:{}, textContent:'', effects:0,
    classList:{toggle(k,v){v?classes.add(k):classes.delete(k)}},
    addEventListener(k,fn){events.set(k,[...(events.get(k)||[]),fn])}, fire(k,data){for(const fn of events.get(k)||[]) fn(data)},
    setAttribute(k,v){this[k]=v}, focus(){this.focused=true}, scrollIntoView(){this.effects++},
    tagName:'DIV' };
}
function launch(state, {hash='',dark=false,blocked=false,allowReset=true,guidePage=false,hasDialog=true}={}) {
  const names=['theme','count','only','expand','resume','storage-note','empty','meter','reset','plan','filters','site-menu','menu-open','menu-fallback'];
  const ids=Object.fromEntries(names.map(k=>[k,node()]));
  const menu = ids['site-menu'], menuButton = ids['menu-open'];
  menuButton.hidden = true; ids['menu-fallback'].hidden = true;
  if (hasDialog) menu.showModal = () => {menu.open = true;};
  menu.close = () => {menu.open = false; menu.fire('close');};
  const sessions=Array.from({length:guidePage ? 0 : 40},(_,i)=>{
    const s=node(),f=node();s.id='session-'+(i+1);s.tagName='DETAILS';s.dataset.session=i+1;
    f.parentElement=node();s.querySelector=k=>{assert.equal(k,'input');return f};s.flag=f;ids[s.id]=s;return s
  });
  const list = [5,7,7,7,7,4,3];let pos=0;
  const acts=list.map((n,i)=>{const a=node(),start=pos;pos+=n;a.querySelectorAll=()=>sessions.slice(start,start+n);ids['act-'+(i+1)]=a;return a;});
  const window=node();window.location={hash,replace(url){this.replaced=url;}};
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
const guide = launch(state,{guidePage:true});
const menu = guide.ids['site-menu'], menuButton = guide.ids['menu-open'];
assert.equal(menuButton.hidden,false);
assert.equal(menu.open,false);
menuButton.fire('click');
assert.equal(menu.open,true);
assert.equal(menuButton['aria-expanded'],'true');
menu.fire('click',{target:{closest:()=>null}});
assert.equal(menu.open,true);
menu.fire('click',{target:menu});
assert.equal(menu.open,false);
assert.equal(menuButton['aria-expanded'],'false');
assert.equal(menuButton.focused,true);
menuButton.fire('click');
menu.fire('click',{target:{closest:()=>({})}});
assert.equal(menu.open,false);
guide.ids.theme.fire('click');
assert.equal(guide.document.documentElement.dataset.theme,'light');
const home = launch(state);
assert.equal(home.document.documentElement.dataset.theme,'light');
guide.ids.theme.fire('click');
home.window.fire('pageshow',{persisted:true});
assert.equal(home.document.documentElement.dataset.theme,'dark');
const fallback=launch(state,{guidePage:true,hasDialog:false});
assert.equal(fallback.ids['menu-open'].hidden,true);
assert.equal(fallback.ids['menu-fallback'].hidden,false);
assert.equal(launch(state,{hash:'#guide'}).window.location.replaced,'guide.html');
console.log('PASS: left menu open/close, guide appearance, old guide links, and fallback navigation.');
console.log('PASS: interaction logic for save/reload, next session, theme, filter, deep links, expand/collapse, reset, and blocked storage.');
