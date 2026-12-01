const fs = require('fs');
const vm = require('vm');
const assert = require('node:assert/strict');
const source = fs.readFileSync('work/viewer.js', 'utf8');
function fn(name, next) {
  const start = source.indexOf(`  function ${name}(`);
  const end = source.indexOf(`\n  function ${next}(`, start);
  assert(start >= 0 && end > start, name);
  return source.slice(start, end);
}
function el(id, text) {
  return { dataset: {sourceId:id, target:id}, textContent:text, flags:new Map(), attrs:new Map(),
    classList:{toggle(name,value){this.owner.flags.set(name,value)}},
    setAttribute(name,value){this.attrs.set(name,String(value))} };
}
const a={id:'a',page:1,kind:'native',source_text:'Original A'}, b={id:'b',page:1,kind:'native',source_text:'Original B'}, sym={id:'s',page:1,kind:'symbol',source_text:'•'};
const records = new Map([a,b,sym].map(r=>[r.id,r]));
const flow = [el('a',a.source_text), el('b',b.source_text), el('s',sym.source_text)];
const editors = flow.map(e=>el(e.dataset.sourceId,e.textContent));
for (const element of [...flow,...editors]) element.classList.owner=element;
let scrolls=0, measurements=0;
const sourceView=el('sv',''),flowContent=el('fc','');
const section={querySelectorAll(){return flow},querySelector(s){return s==='.source-view'?sourceView:flowContent},scrollIntoView(){scrolls++}};
const buttons=[el('r',''),el('s','')];buttons[0].dataset.action='reading-view';buttons[1].dataset.action='source-view';
const changes=new Map(), calls=[];
const c={records, sections:[section], sectionsByPage:new Map([[1,section]]), selectedPage:1, currentView:'reading',changes,
 document:{body:{dataset:{}},querySelectorAll(s){return s.startsWith('.flow-text')?flow:editors}},
 toolbar:{querySelectorAll(){return buttons}},measureToolbar(){measurements++},
 getText(id){return changes.has(id)?changes.get(id):records.get(id).source_text},flushEditors(){},
 applyText(id,value,{syncEditor=true}={}){calls.push([id,value]);changes.set(id,value);c.syncFlowText(records.get(id),value);if(syncEditor)editors.find(e=>e.dataset.target===id).textContent=value;return true}
};
vm.createContext(c);
vm.runInContext(fn('setView','syncFlowText'),c);
vm.runInContext(fn('syncFlowText','snapshotElement'),c);
vm.runInContext(fn('flushAllEditors','observePanel').split('\n  const panelObserver')[0],c);
assert.equal(c.syncFlowText(a,'日本語 A'),true);
assert.equal(flow[0].textContent,'日本語 A');assert.equal(flow[1].textContent,b.source_text);assert.equal(flow[0].flags.get('is-translated'),true);
c.syncFlowText(a,a.source_text);assert.equal(flow[0].flags.get('is-translated'),false);
flow[0].textContent='表示中の訳文';editors[0].textContent='編集欄の別の訳文';editors[1].textContent='編集欄 B の訳文';
c.flushAllEditors();
assert.equal(changes.get('a'),'表示中の訳文','visible reading translation survives editor synchronization');
assert.equal(editors[0].textContent,'表示中の訳文','visible translation reaches canonical editor');
assert.equal(changes.get('b'),'編集欄 B の訳文');assert.equal(flow[1].textContent,'編集欄 B の訳文');
assert(!changes.has('s'),'readonly symbol is never imported from reading text');
const before=calls.length;c.flushAllEditors();assert.equal(calls.length,before,'unchanged saved state causes no repeated edits');
c.setView('source',{scroll:true});assert.equal(c.document.body.dataset.view,'source');assert.equal(sourceView.attrs.get('aria-hidden'),'false');assert.equal(flowContent.attrs.get('aria-hidden'),'true');assert.equal(buttons[1].attrs.get('aria-pressed'),'true');assert.equal(scrolls,1);
c.setView('reading');assert.equal(sourceView.attrs.get('aria-hidden'),'true');assert.equal(flowContent.attrs.get('aria-hidden'),'false');assert.equal(buttons[0].attrs.get('aria-pressed'),'true');assert.equal(measurements,2);
assert(source.includes('view: currentView'),'saved HTML persists view');
assert(source.includes('currentView = state.view'),'saved view is restored');
assert(source.includes('clone.querySelectorAll(".flow-text[data-source-id]")'),'saved HTML normalizes translated reading spans');
let symbolWrites=0;
const symbolClone={dataset:{sourceId:'s'}, svg:'<svg class="flow-symbol-svg"><use href="#source-symbol"/></svg>',
  get textContent(){return sym.source_text},set textContent(value){symbolWrites++;this.svg=''}};
const nativeClone=el('a','stale clone');nativeClone.classList.owner=nativeClone;
const clonedFlow=[nativeClone,symbolClone];
const clone={
  querySelectorAll(selector){if(selector.startsWith('.flow-text'))return clonedFlow;return []},
  querySelector(selector){return selector==='#book-data'?{after(){}}:null},
  get outerHTML(){return '<html><body>'+symbolClone.svg+'<span>'+nativeClone.textContent+'</span></body></html>'}
};
c.document.documentElement={cloneNode(){return clone}};
c.document.createElement=()=>({});
Object.assign(c,{Blob,busy:false,STATE_FORMAT:'ck-book-editor-state-v1',book:{source_sha256:'abc'},originals:new Map(),currentZoom:1,
  nextFrame:()=>Promise.resolve(),showStatus(message,error){if(error)throw new Error(message)},
  download(blob,name){c.downloaded={blob,name}}});
flow[2].childNodes=[{tag:'svg',id:'preserved-original-outline'}];
assert.equal(c.syncFlowText(sym,'changed symbol'),false,'symbol synchronization skips the glyph subtree');
assert.equal(flow[2].textContent,sym.source_text);
assert.equal(flow[2].childNodes[0].id,'preserved-original-outline');
const exportStart=source.indexOf('  async function exportHtml('),exportEnd=source.indexOf('\n  function resetPage(',exportStart);
assert(exportStart>=0 && exportEnd>exportStart);
vm.runInContext(source.slice(exportStart,exportEnd),c);
(async()=>{
  await c.exportHtml();
  assert.equal(symbolWrites,0,'HTML export never replaces an inline-symbol subtree with textContent');
  assert.equal(nativeClone.textContent,c.getText('a'),'HTML export still synchronizes ordinary reading text');
  const html=await c.downloaded.blob.text();
  assert(html.includes('<svg class="flow-symbol-svg"><use href="#source-symbol"/></svg>'),'saved HTML preserves the original inline glyph use');
  console.log(JSON.stringify({status:'PASS',test_groups:['source-to-reading synchronization and reset','visible browser translation retained through save scan','editor-only changes retained','read-only symbols','no repeated writes after synchronization','view and accessibility state switching','saved-view and reading-span persistence','inline-symbol SVG preserved during sync and HTML export'],method:'Node synthetic DOM tests; no live browser rendering'}));
})().catch(error=>{console.error(error);process.exitCode=1});
