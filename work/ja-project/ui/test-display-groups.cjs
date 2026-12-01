/* Independent regression checks for the approved continuous-reading overlay. */
const fs=require('fs');
const path=require('path');
const vm=require('vm');
const crypto=require('crypto');
const assert=require('assert/strict');
const {spawnSync}=require('child_process');
const {parseHTML}=require('./test-deps/node_modules/linkedom');
const core=require('./viewer.js');

const root=path.resolve(__dirname,'../../..');
const project=path.dirname(__dirname);
const htmlFile=path.resolve(process.argv[2] || path.join(root,'output/ck-book-ja/ck-book.html'));
const outputFile=path.resolve(process.argv[3] || path.join(project,'reports/display-group-code-tests.json'));
const hash=value=>crypto.createHash('sha256').update(value).digest('hex');
const html=fs.readFileSync(htmlFile,'utf8');
const data=JSON.parse(html.match(/<script type="application\/json" id="translation-data">([\s\S]*?)<\/script>/)[1]);
const source=fs.readFileSync(path.join(__dirname,'viewer.js'),'utf8');
const groups=data.display_groups;
const byid=new Map(data.units.map(u=>[u.id,u]));
const results=[];
const test=(name,fn)=>{fn();results.push(name);};
const groupIds=groups.flatMap(g=>g.ids);
const bibliography=groups.filter(g=>g.kind==='bibliography');
const bibliographyIds=[...new Set(bibliography.flatMap(g=>g.group_unit_ids))];
const groupById=new Map(groups.map(g=>[g.id,g]));
const edits=new Map();
const getText=id=>edits.has(id) ? edits.get(id) : byid.get(id).ja;

test('the actual build contains all 134 reviewed segments and 401 unique unit owners',()=>{
  assert.equal(data.preview,false);
  assert.equal(groups.length,134);
  assert.equal(groupIds.length,401);
  assert.equal(new Set(groupIds).size,401);
  assert.equal(new Set(bibliography.map(g=>g.group_id)).size,8);
  assert.equal(bibliography.length,11);
  assert.equal(bibliographyIds.length,18);
  assert.ok(data.display_group_review.provenance.reviews.every(r=>r.agent));
});

// Ask the independently implemented Python renderer to load the real approval
// chain and render this exact build's normalized units. No approval is mocked.
const pythonProbe=String.raw`
import json,sys,copy
from pathlib import Path
p=Path(sys.argv[1]);sys.path.insert(0,str(p))
from display_groups_overlay import load_display_groups_overlay,display_segment_text
from display_reviews import load_display_groups
data=json.load(sys.stdin);units=data['units'];before=copy.deepcopy(units)
frozen=json.loads((p/'corpus/units.json').read_text())
structure=json.loads((p.parent/'flow/structure.json').read_text())
overlay=load_display_groups_overlay(units,structure,load_display_groups(frozen))
assert before==units
byid={u['id']:u for u in units}
print(json.dumps({'compiled_groups_equal':overlay['groups']==data['display_groups'],
 'segments':[{'id':g['id'],'ja':display_segment_text(g,byid,'ja'),'en':display_segment_text(g,byid,'en')} for g in overlay['groups']]},ensure_ascii=False))
`;
const python=spawnSync('python',['-c',pythonProbe,project],{input:JSON.stringify(data),encoding:'utf8',maxBuffer:32*1024*1024});
assert.equal(python.status,0,python.stderr);
const pythonResult=JSON.parse(python.stdout);
test('Python approval-gated compilation and all 268 initial EN/JA strings equal the JS renderer',()=>{
  assert.equal(pythonResult.compiled_groups_equal,true);
  for(const expected of pythonResult.segments) {
    const g=groupById.get(expected.id);
    assert.equal(core.displaySegmentText(g,byid,'ja'),expected.ja,g.id+' JA');
    assert.equal(core.displaySegmentText(g,byid,'en'),expected.en,g.id+' EN');
  }
});

// The whole body before the immutable SVG pool is sufficient to inspect the
// builder markup. Discard CSS/fonts here; this is a DOM/behavior test, not a
// substitute for the separately performed actual-font visual checks.
const bodyPrefix=html.slice(html.indexOf('<body'),html.indexOf('<div id="source-svg-pool"'));
const actualDocument=parseHTML('<!doctype html><html>'+bodyPrefix+'</body></html>').document;
const actualGroups=new Map([...actualDocument.querySelectorAll('[data-reading-group]')].map(g=>[g.dataset.readingGroup,g]));
test('builder group markup preserves page ownership, both texts, every detail unit and task field text',()=>{
  assert.equal(actualGroups.size,134);
  for(const g of groups) {
    const el=actualGroups.get(g.id);
    assert.ok(el,g.id);
    assert.equal(Number(el.closest('.book-page').dataset.page),g.page,g.id+' physical page');
    assert.equal(el.querySelector('.flow-ja').textContent,core.displaySegmentText(g,byid,'ja'),g.id+' initial JA');
    assert.equal(el.querySelector('.flow-en').textContent,core.displaySegmentText(g,byid,'en'),g.id+' initial EN');
    assert.deepEqual([...el.querySelectorAll('.translation-unit')].map(e=>e.dataset.unitId),g.ids,g.id+' details/order');
    for(const id of g.ids) {
      const detail=el.querySelector(`[data-unit-id="${id}"]`);
      assert.equal(detail.querySelector('.unit-ja').textContent,byid.get(id).ja,id+' canonical JA');
      assert.equal(detail.querySelector('.unit-en').textContent,byid.get(id).en,id+' canonical EN');
    }
  }
});

test('only the final physical segment appends exact bibliography suffixes, including the website note',()=>{
  for(const g of bibliography) {
    assert.equal(g.suffix_final_segment,g.segment_index===g.segment_count-1);
    const rows=g.bibliography_suffixes;
    assert.deepEqual(rows.map(r=>r.id),g.group_unit_ids);
    for(const row of rows)assert.equal(byid.get(row.id).ja,row.ja_prefix+row.exact_suffix,row.id+' exact suffix');
    const suffixes=[...new Set(rows.map(r=>r.exact_suffix).filter(Boolean))];
    const value=core.displaySegmentText(g,byid,'ja');
    if(g.suffix_final_segment)assert.ok(value.endsWith(suffixes.join('')),g.id+' final suffix order');
    else for(const suffix of suffixes)assert.equal(value.includes(suffix),false,g.id+' premature suffix');
  }
  const websiteGroup=bibliography.find(g=>g.ids.includes('u0462-013'));
  assert.ok(core.displaySegmentText(websiteGroup,byid,'ja').includes('［CommonKADSのウェブサイトから入手可能。］'));
  const addition=JSON.parse(fs.readFileSync(path.join(project,'workflow/restore-display-group-additions-proposal.json'),'utf8'));
  const addedGroup=groupById.get('flow-u0462-015');
  assert.deepEqual(addedGroup.ids,['u0462-015','u0462-016']);
  assert.equal(addedGroup.page,462);
  assert.equal(core.displaySegmentText(addedGroup,byid,'en'),addition.expected_display.en);
  assert.equal(core.displaySegmentText(addedGroup,byid,'ja'),addition.expected_display.ja);
  assert.equal(actualDocument.querySelector('[data-unit-id="u0462-016"]').closest('[data-reading-group]').id,addedGroup.id);
  assert.equal(actualGroups.get(addedGroup.id).querySelector('.flow-ja').textContent,addition.expected_display.ja);
});

// Exercises semantic invariants for every bibliography unit, including empty,
// HTML-looking and trailing-hyphen edits. Current-text callbacks must preserve
// the full edit and must never append the old suffix for that unmatched unit.
test('all 18 bibliography units preserve four forms of noncanonical edit and update all related segments',()=>{
  for(const id of bibliographyIds)for(const edited of ['利用者編集-','<img src=x> 編集 & 本文',byid.get(id).ja+'【追加】','']) {
    const related=bibliography.filter(g=>g.group_unit_ids.includes(id));
    const original=related[0].bibliography_suffixes.find(r=>r.id===id);
    const current=new Map([[id,edited]]);
    const text=uid=>current.has(uid)?current.get(uid):byid.get(uid).ja;
    for(const g of related) {
      const value=core.displaySegmentText(g,byid,'ja',text);
      if(g.ids.includes(id) && edited)assert.ok(value.includes(edited),id+' edit omitted/changed');
      const stillDetached=g.bibliography_suffixes.filter(r=>r.id!==id).map(r=>r.exact_suffix);
      if(original.exact_suffix && !edited.includes(original.exact_suffix) && !stillDetached.includes(original.exact_suffix))assert.equal(value.includes(original.exact_suffix),false,id+' stale suffix');
      if(g.ids.includes(id) && edited.endsWith('-')) {
        const index=g.ids.indexOf(id);
        if(index<g.ids.length-1)assert.ok(value.includes(edited+' '),id+' edited hyphen removed');
      }
    }
  }
});

const subset=data.units.filter(u=>groupIds.includes(u.id));
const fixtureData={...data,units:subset,chapters:[],glossary:{entries:[]}};
const pages=[...new Set([1,...groups.map(g=>g.page)])].sort((a,b)=>a-b);
const fixture='<!doctype html><html lang="ja"><body><main id="reader-main">'+pages.map(p=>
  `<section class="book-page" data-page="${p}" id="page-${String(p).padStart(4,'0')}">`+
  groups.filter(g=>g.page===p).map(g=>actualGroups.get(g.id).outerHTML).join('')+'</section>').join('')+
  '</main><div id="source-svg-pool">'+pages.map(p=>`<svg id="source-svg-${String(p).padStart(4,'0')}" width="612" height="792" viewBox="0 0 612 792"></svg>`).join('')+
  '</div><script id="book-data" type="application/json">{"records":[]}</script><script id="translation-data" type="application/json">'+JSON.stringify(fixtureData).replace(/</g,'\\u003c')+
  '</script><script id="source-pdf-data" type="application/octet-stream">'+Buffer.from('%PDF-display-group-test').toString('base64')+'</script></body></html>';

function boot(markup) {
  const {window}=parseHTML(markup),document=window.document,blobs=[];
  const select=window.HTMLSelectElement.prototype,descriptor=Object.getOwnPropertyDescriptor(select,'value');
  if(!descriptor.set)Object.defineProperty(select,'value',{...descriptor,set(value){for(const option of this.querySelectorAll('option'))option.selected=option.value===String(value);}});
  window.HTMLElement.prototype.getBoundingClientRect=function(){return {x:0,y:0,top:0,left:0,right:720,bottom:300,width:720,height:300};};
  window.HTMLElement.prototype.scrollIntoView=function(){this.__scrolled=true;};
  window.HTMLAnchorElement.prototype.click=function(){};
  window.atob=value=>Buffer.from(value,'base64').toString('binary');window.open=function(){};
  class Observer{constructor(fn){this.fn=fn;}observe(){}unobserve(){}disconnect(){}}
  const context={window,document,globalThis:window,console,Blob,Uint8Array,Map,Set,Date,Number,String,Array,Math,JSON,Object,setTimeout,clearTimeout,requestAnimationFrame:fn=>fn(),IntersectionObserver:Observer,URL:{createObjectURL(blob){blobs.push(blob);return 'blob:test-'+blobs.length;},revokeObjectURL(){}}};
  vm.runInNewContext(source,context,{filename:'viewer-display-groups.js'});
  const click=action=>document.querySelector(`[data-reader-action="${action}"]`).dispatchEvent(new window.Event('click',{bubbles:true}));
  const edit=(id,value)=>{const target=document.querySelector(`[data-unit-id="${id}"] .unit-ja`);assert.ok(target,id);target.setAttribute('contenteditable','true');target.textContent=value;target.dispatchEvent(new window.Event('input',{bubbles:true}));};
  assert.equal(window.CKBookReader.audit().displayed_units,401);
  assert.equal(window.CKBookReader.audit().missing_unit_ids.length,0);
  return {window,document,blobs,click,edit};
}
const live=boot(fixture);
function verifyLive(dom,expectedText=getText) {
  for(const g of groups) {
    const element=dom.document.querySelector(`[data-reading-group="${g.id}"]`);
    assert.equal(element.querySelector('.flow-ja').textContent,core.displaySegmentText(g,byid,'ja',expectedText),g.id+' refreshed text');
    assert.equal(element.querySelector('.flow-en').textContent,core.displaySegmentText(g,byid,'en'),g.id+' untouched English');
    assert.equal(element.querySelector('.flow-ja img'),null,g.id+' HTML injection');
  }
}
const crosspageGroups=[...new Set(bibliography.filter(g=>g.segment_count>1).map(g=>g.group_id))];
test('editing the first page of each of the three crosspage citations refreshes its final-page suffix',()=>{
  live.click('edit-toggle');
  assert.equal(crosspageGroups.length,3);
  for(const groupId of crosspageGroups) {
    const first=bibliography.find(g=>g.group_id===groupId && g.segment_index===0),id=first.ids[0];
    const value='【別ページから編集】'+byid.get(id).ja;
    edits.set(id,value);live.edit(id,value);
    verifyLive(live);
  }
});
test('task-characterization and inference fields retain all prose after DOM formatting and edits',()=>{
  const selected=groups.filter(g=>['task-characterization','inference-catalog'].includes(g.kind));
  assert.ok(selected.filter(g=>g.kind==='task-characterization').length>=20);
  for(const g of selected) {
    const id=g.ids[0],value=byid.get(id).ja+'【末尾を保持】入力　<img src=x> & 原文';
    edits.set(id,value);live.edit(id,value);
    const target=live.document.querySelector(`[data-reading-group="${g.id}"] .flow-ja`);
    assert.equal(target.textContent,core.displaySegmentText(g,byid,'ja',getText),g.id+' field formatting deleted text');
    assert.equal(target.querySelector('img'),null);
  }
  verifyLive(live);
});

(async()=>{
  live.click('edit-toggle');
  const savedUnit=bibliography.find(g=>g.segment_count>1 && g.segment_index===0).ids[0];
  live.window.CKBookReader.setMode('parallel');live.window.CKBookReader.jumpToUnit(savedUnit);
  live.click('export-html');const saved=await live.blobs.at(-1).text();const reopened=boot(saved);
  test('saved HTML and reopening preserve edits, canonical suffix metadata, group texts and page/unit position',()=>{
    const savedData=JSON.parse(reopened.document.getElementById('translation-data').textContent);
    assert.deepEqual(savedData.display_groups,groups);
    for(const [id,value] of edits) {
      assert.equal(savedData.units.find(u=>u.id===id).ja,value,id+' saved edit');
      assert.equal(reopened.document.querySelector(`[data-unit-id="${id}"] .unit-ja`).textContent,value);
    }
    verifyLive(reopened);
    assert.equal(reopened.window.CKBookReader.getState().unit,savedUnit);
    assert.equal(reopened.window.CKBookReader.getState().page,byid.get(savedUnit).page);
    assert.equal(reopened.window.CKBookReader.getState().mode,'parallel');
    assert.equal(reopened.document.getElementById(savedUnit).__scrolled,true);
  });
  test('subsequent crosspage editing after reload keeps earlier full edits and restores exact suffix matching on reset',()=>{
    reopened.click('edit-toggle');
    for(const groupId of crosspageGroups) {
      const segments=bibliography.filter(g=>g.group_id===groupId),first=segments.find(g=>g.segment_index===0),last=segments.at(-1);
      const id=last.ids.at(-1),value='<b>保存後の追記</b> '+byid.get(id).ja;
      edits.set(id,value);reopened.edit(id,value);verifyLive(reopened);
      const reset=first.ids[0];edits.delete(reset);reopened.edit(reset,byid.get(reset).ja);verifyLive(reopened);
    }
  });
  const result={status:'PASS',agent:'/root/restore_final_proof',test_groups:results.length,groups:results,html_file:htmlFile,html_sha256:hash(html),viewer_sha256:hash(source),python_helper_sha256:hash(fs.readFileSync(path.join(project,'display_groups_overlay.py'))),builder_sha256:hash(fs.readFileSync(path.join(project,'build_integrated.py'))),test_sha256:hash(fs.readFileSync(__filename)),coverage:{segments:134,unique_units:401,initial_language_strings:268,bibliography_groups:8,bibliography_segments:11,bibliography_units:18,noncanonical_edit_cases:72,crosspage_citations:3},method:'Actual builder group markup and normalized data; approval-gated Python load; independent Python/JS plain-text parity; Node + LinkeDOM edit/save/reopen behavior.',limitations:['DOM layout is emulated. Actual font rendering and browser/PDF behavior require separate visual verification.']};
  fs.mkdirSync(path.dirname(outputFile),{recursive:true});fs.writeFileSync(outputFile,JSON.stringify(result,null,2)+'\n');
  console.log(JSON.stringify(result,null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
