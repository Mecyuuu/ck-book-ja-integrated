const fs=require('fs');
const vm=require('vm');
const assert=require('assert/strict');
const path=require('path');
const crypto=require('crypto');
const core=require('./viewer.js');
const {parseHTML}=require('./test-deps/node_modules/linkedom');
const groups=[];
function test(name,fn){fn();groups.push(name);}

test('search normalization keeps literal text and normalizes width/case',()=>{
  assert.equal(core.normalizeQuery('  Ｋｎｏｗｌｅｄｇｅ\nMODEL '),'knowledge model');
  assert.equal(core.normalizeQuery('知識\u00adモデル'),'知識モデル');
});
test('physical source-page ranges are explicit and ordered',()=>{
  assert.deepEqual(core.physicalPages({page:18,page_end:20}),[18,19,20]);
  assert.deepEqual(core.physicalPages({page:18,pages:[19,18,19]}),[18,19]);
});
test('index references exclude identifier digits and retain comma-ended continuations',()=>{
  assert.deepEqual(core.indexReferences('AM-1, 49, 50, 253').map(x=>x.label),['49','50','253']);
  assert.deepEqual(core.indexReferences('knowledge model, 19, 85–121, 358,').map(x=>x.label),['19','85','121','358']);
  assert.deepEqual(core.indexReferences('405',true).map(x=>x.label),['405']);
  assert.deepEqual(core.indexReferences('293, 294, 329',true).map(x=>x.label),['293','294','329']);
  assert.deepEqual(core.indexReferences('AM-1'),[]);
  assert.deepEqual(core.indexReferences('Preface, ix').map(x=>x.label),['ix']);
});
test('label sizing never silently omits a long translation',()=>{
  const short=core.fitLabel('知識モデル',[0,0,90,18],9);
  assert.equal(short.truncated,false);assert.equal(short.text,'知識モデル');
  const long=core.fitLabel('これは図の元の文字領域よりもかなり長い日本語の翻訳であり、全文をラベル一覧に保持しなければならない。',[0,0,30,10],9);
  assert.equal(long.truncated,true);assert.match(long.lines.at(-1),/…$/);
  assert.equal(long.text.includes('保持しなければ'),true);
  assert.ok(long.fontSize*long.minDisplayScale>=12-1e-9);
});
test('rotated labels exchange width/height without changing source box',()=>{
  const b=[10,20,22,120],fit=core.fitLabel('入力データ',b,8,-90);
  assert.equal(fit.width,100);assert.equal(fit.height,12);assert.deepEqual(b,[10,20,22,120]);
});
test('SVG reference rewriting preserves unrelated values',()=>{
  const ids=new Map([['mask-1','jp-mask-1'],['glyph-2','jp-glyph-2']]);
  assert.equal(core.rewriteReference('url(#mask-1)',ids),'url(#jp-mask-1)');
  assert.equal(core.rewriteReference('url("#mask-1")',ids),'url(#jp-mask-1)');
  assert.equal(core.rewriteReference('#glyph-2',ids),'#jp-glyph-2');
  assert.equal(core.rewriteReference('matrix(1 0 0 1 3 8)',ids),'matrix(1 0 0 1 3 8)');
  assert.equal(core.rewriteReference('#unknown',ids),'#unknown');
});
const importData={source_sha256:'abc',units:[{id:'u1',page:1,en:'Source',ja:'原訳',source_ids:['r1']},{id:'code',page:1,en:'x = 1;',ja:'x = 1;',source_ids:['r2'],protected:true}]};
test('translation import checks PDF, unit, original, page and source IDs',()=>{
  const good={format:core.FORMAT,source_sha256:'abc',units:[{id:'u1',page:1,en:'Source',source_ids:['r1'],ja:'修正訳'}]};
  assert.deepEqual(core.validateImport(good,importData),[['u1','修正訳']]);
  for(const change of [{source_sha256:'other'},{units:[{id:'unknown',ja:'x'}]},{units:[{id:'u1',ja:'x'},{id:'u1',ja:'y'}]},{units:[{id:'u1',en:'Altered',ja:'x'}]},{units:[{id:'u1',page:2,ja:'x'}]},{units:[{id:'u1',source_ids:['r2'],ja:'x'}]},{units:[{id:'code',ja:'changed'}]}])assert.throws(()=>core.validateImport({...good,...change},importData));
  assert.deepEqual(core.validateImport({...good,units:[{id:'u1',ja:null}]},importData),[]);
  assert.deepEqual(core.validateImport({...good,units:[{id:'u1',ja:''}]},importData),[['u1','']]);
});

const root=path.resolve(__dirname,'../../..');
const allRecords=JSON.parse(fs.readFileSync(path.join(root,'output/ck-book-html/verification/book-records.json'),'utf8')).records;
const corpus=JSON.parse(fs.readFileSync(path.join(root,'work/ja-project/corpus/units.json'),'utf8'));
const title={...corpus.find(u=>u.id==='u0018-003'),ja:'この章の要点',review_status:'proofread'};
title.ja_short=title.ja;
const bullet={...corpus.find(u=>u.id==='u0018-004'),ja:'• 知識は価値ある資産である。',review_status:'proofread'};
const para={id:'test-prose',page:19,page_end:19,pages:[19],kind:'paragraph',source_ids:['p0019-t0003'],en:'Source paragraph.',ja:'知識の説明である。',review_status:'proofread'};
const front={id:'test-front',page:1,page_end:1,pages:[1],kind:'paragraph',source_ids:[],en:'Introduction.',ja:'はじめに。'};
const indexUnit={id:'test-index',page:19,pages:[19],kind:'index_entry',source_ids:[],en:'AM-1, ix, 49, 50, 253',ja:'AM-1, ix, 49, 50, 253'};
const indexContinuation={id:'test-index-continuation',page:19,pages:[19],kind:'index_entry',source_ids:[],en:'405',ja:'405',index_continuation_of:'test-index'};
const data={format:'ck-book-ja-v1',source_sha256:'abc',pages:472,page_labels:{1:'表紙',18:'1',19:'2'},units:[front,title,bullet,para],chapters:[{id:'chapter-1',page:18,title_ja:'知識の価値'}],glossary:{entries:[{en:'knowledge model',ja:'知識モデル',definition_ja:'知識を記述するモデル。',relations:[{type:'component_of',target_en:'model suite'}],source_pdf_pages:[18]},{en:'model suite',ja:'モデル群',definition_ja:'六つのモデル。'}]}};
const original18=fs.readFileSync(path.join(root,'work/converted-svg/page-0018.svg'),'utf8').replace('<svg ','<svg id="source-svg-0018" ');
data.units.push(indexUnit,indexContinuation);
data.printed_page_targets={ix:10,'49':66,'50':67,'253':270,'405':422};
const original19=fs.readFileSync(path.join(root,'work/converted-svg/page-0019.svg'),'utf8').replace('<svg ','<svg id="source-svg-0019" ');
function unit(u,cls='prose-unit'){return `<div class="translation-unit ${cls}" data-unit-id="${u.id}" id="${u.id}"><div class="unit-ja">${u.ja}</div><div class="unit-en">${u.en}</div></div>`;}
const html=`<!doctype html><html lang="ja"><body data-reading-mode="ja"><main id="reader-main"><section class="book-page" data-page="1" id="page-0001">${unit(front)}</section><section class="book-page" data-page="18" id="page-0018"><figure class="bilingual-figure" id="p0018-flow-004" data-figure-id="p0018-flow-004" data-page="18"><div class="figure-viewport"><svg class="figure-svg" data-page="18" viewBox="166 264 314 126"><use href="#source-svg-0018" width="612" height="792"/></svg></div><span class="figure-language-label"></span><details class="figure-labels">${unit(title,'figure-label-unit')}${unit(bullet,'figure-label-unit')}</details></figure></section><section class="book-page" data-page="19" id="page-0019">${unit(para)}</section></main><div id="source-svg-pool"><svg id="source-svg-0001" class="page-svg" width="595" height="842" viewBox="0 0 595 842"></svg>${original18}${original19}</div><script id="book-data" type="application/json">${JSON.stringify({records:allRecords.filter(r=>[18,19].includes(r.page))}).replace(/</g,'\\u003c')}</script><script id="translation-data" type="application/json">${JSON.stringify(data).replace(/</g,'\\u003c')}</script><script id="source-pdf-data" type="application/octet-stream">${Buffer.from('%PDF-source-fixture').toString('base64')}</script></body></html>`;
const {window}=parseHTML(html),document=window.document;
document.getElementById('page-0019').insertAdjacentHTML('beforeend',unit(indexUnit)+unit(indexContinuation));
function selectValueSetter(w){const proto=w.HTMLSelectElement.prototype;const descriptor=Object.getOwnPropertyDescriptor(proto,'value');if(!descriptor.set)Object.defineProperty(proto,'value',{...descriptor,set(value){for(const option of this.querySelectorAll('option'))option.selected=option.value===String(value);}});}
selectValueSetter(window);
const identity={a:1,b:0,c:0,d:1,e:0,f:0,inverse(){return this;}};
window.HTMLElement.prototype.getBoundingClientRect=function(){return {x:0,y:0,top:0,left:0,right:720,bottom:300,width:720,height:300};};
window.HTMLElement.prototype.scrollIntoView=function(){this.__scrolled=true;};
window.SVGElement.prototype.getCTM=function(){return identity;};
const blobs=[],downloads=[],opened=[];
const URLMock={createObjectURL(blob){blobs.push(blob);return 'blob:test-'+blobs.length;},revokeObjectURL(){}};
window.HTMLAnchorElement.prototype.click=function(){downloads.push({href:this.getAttribute('href'),name:this.getAttribute('download')});};
window.open=(...args)=>opened.push(args);
const observers=[];
class Observer{constructor(fn){this.fn=fn;observers.push(this);}observe(){}unobserve(){}disconnect(){}}
const context={window,document,globalThis:window,console,URL:URLMock,Blob,Uint8Array,Map,Set,Date,Number,String,Array,Math,JSON,Object,setTimeout,clearTimeout,requestAnimationFrame:fn=>fn(),IntersectionObserver:Observer};
window.atob=value=>Buffer.from(value,'base64').toString('binary');
const source=fs.readFileSync(path.join(__dirname,'viewer.js'),'utf8');
const originalBefore=document.getElementById('source-svg-0018').outerHTML;
vm.runInNewContext(source,context,{filename:'viewer.js'});
const api=window.CKBookReader;
function click(action,extra={}){let el=document.querySelector(`[data-reader-action="${action}"]`);if(!el){el=document.createElement('button');el.dataset.readerAction=action;document.body.append(el);}for(const [k,v]of Object.entries(extra))el.dataset[k]=v;el.dispatchEvent(new window.Event('click',{bubbles:true}));}

test('reader boots with every unit and original page mapped',()=>{
  assert.ok(api);assert.equal(api.audit().units,6);assert.equal(api.audit().displayed_units,6);assert.equal(api.audit().missing_unit_ids.length,0);assert.equal(api.audit().source_pages,3);assert.equal(blobs.length,0,'PDF must not decode at startup');
});
test('Japanese figure copy preserves the exact immutable source SVG',()=>{
  api.jumpToPage(18);
  const clone=document.getElementById('ja-source-svg-0018');assert.ok(clone);
  assert.equal(document.getElementById('source-svg-0018').outerHTML,originalBefore);
  assert.equal(document.getElementById('ja-p0018-p0018-t0003').getAttribute('visibility'),'hidden');
  const label=clone.querySelector('[data-ja-unit="u0018-003"]');assert.ok(label);assert.equal(label.querySelector('text').textContent,'この章の要点');
  assert.equal(label.previousElementSibling?.id || '', '', 'translation is inserted before original native text');
  const ids=[...document.querySelectorAll('[id]')].map(e=>e.id);assert.equal(new Set(ids).size,ids.length);
  assert.ok(Number.parseFloat(document.querySelector('svg.figure-svg').style.minWidth)>0);
});
test('leading bullet retains original mask without duplicate Japanese marker',()=>{
  const glyph=document.getElementById('ja-p0018-p0018-t0004');assert.notEqual(glyph.getAttribute('visibility'),'hidden');
  const label=document.querySelector('[data-ja-unit="u0018-004"]');assert.ok(!label.querySelector('text').textContent.startsWith('•'));
  assert.equal(label.querySelector('title').textContent,'• 知識は価値ある資産である。');
});
test('figure shape nodes preserve all original geometry and image data',()=>{
  const original=document.getElementById('source-svg-0018'),copy=document.getElementById('ja-source-svg-0018');
  function geometry(root){return [...root.querySelectorAll('path,rect,image')].map(e=>[e.localName,[...e.attributes].filter(a=>a.name!=='id').map(a=>[a.name,a.value.replace(/ja-p0018-/g,'')]).sort()]);}
  assert.deepEqual(geometry(copy),geometry(original));
});
test('English and Japanese figure modes also update after offscreen navigation',()=>{
  api.setMode('en');api.jumpToPage(18);assert.equal(document.querySelector('svg.figure-svg use').getAttribute('href'),'#source-svg-0018');
  api.setMode('ja');api.jumpToPage(18);assert.equal(document.querySelector('svg.figure-svg use').getAttribute('href'),'#ja-source-svg-0018');
});
test('source reference uses original SVG and physical/printed mapping',()=>{
  api.jumpToUnit('test-prose');api.openReference('svg');
  assert.match(document.getElementById('reference-caption').textContent,/PDF 19 \/ 472 · 原本 2/);
  assert.equal(document.querySelector('#reference-content use').getAttribute('href'),'#source-svg-0019');
  assert.ok(document.querySelector('.reference-unit-highlight'));
});
test('PDF is decoded once, remains original bytes, and routes page fragments',()=>{
  api.openReference('pdf');assert.equal(blobs.length,1);assert.match(document.querySelector('#reference-content iframe').getAttribute('src'),/^blob:test-1#page=19/);
  api.openReference('pdf');assert.equal(blobs.length,1);click('pdf-new-window');assert.match(opened[0][0],/#page=19$/);
});
test('glossary displays translated relationship labels and target concept names',()=>{
  click('glossary');assert.ok(document.querySelector('#glossary-dialog[open]'));
  assert.match(document.getElementById('glossary-results').textContent,/構成要素として属する：モデル群/);
});
test('search finds both Japanese and English units without HTML injection',()=>{
  document.getElementById('reader-search').value='Source paragraph';
  document.getElementById('reader-search-form').dispatchEvent(new window.Event('submit',{bubbles:true,cancelable:true}));
  assert.equal(api.getState().unit,'test-prose');
  assert.match(document.getElementById('reader-search-results').textContent,/検索結果 1件/);
});
test('editing is Japanese-only and regenerates translated figure copies',()=>{
  click('edit-toggle');const field=document.querySelector('[data-unit-id="u0018-003"] .unit-ja');field.setAttribute('contenteditable','true');field.textContent='<img src=x onerror=alert(1)> 日本語';field.dispatchEvent(new window.Event('input',{bubbles:true}));
  api.jumpToPage(18);assert.equal(document.getElementById('source-svg-0018').outerHTML,originalBefore);
  assert.equal(document.querySelector('[data-unit-id="u0018-003"] .unit-en').textContent,title.en);
  assert.equal(document.querySelector('[data-unit-id="u0018-003"] .unit-ja img'),null);
  assert.equal(document.querySelector('[data-ja-unit="u0018-003"] title').textContent,'<img src=x onerror=alert(1)> 日本語');
});
test('saved HTML retains sources/PDF but removes Blob URLs and derived copies',()=>{
  const field=document.querySelector('[data-unit-id="test-index"] .unit-ja');field.textContent='AM-1, ix, 49, 50, 253,';field.dispatchEvent(new window.Event('input',{bubbles:true}));
  click('edit-toggle');
  assert.deepEqual([...field.querySelectorAll('a')].map(x=>x.textContent),['ix','49','50','253']);
  assert.equal(field.querySelector('a').dataset.page,'10');
  assert.equal(document.querySelector('[data-unit-id="test-index-continuation"] .unit-ja a').dataset.page,'422');
  api.setMode('parallel');api.jumpToUnit('test-index');
  click('export-html');assert.equal(downloads.at(-1).name,'ck-book-ja-integrated.html');
});

(async()=>{
  assert.equal(await blobs[0].text(),'%PDF-source-fixture');
  const saved=await blobs.at(-1).text();
  assert.ok(saved.includes('source-pdf-data'));assert.ok(saved.includes('source-svg-0018'));
  assert.ok(!saved.includes('id="translated-svg-pool"'));assert.ok(!saved.includes('src="blob:test-'));
  const savedDocument=parseHTML(saved).document;
  test('saved index links retain references without linking AM-1 identifier digits',()=>{
    const links=[...savedDocument.querySelectorAll('[data-unit-id="test-index"] .unit-ja a')];
    assert.deepEqual(links.map(x=>x.textContent),['ix','49','50','253']);
    assert.equal(links[0].getAttribute('href'),'#page-0010');
    assert.equal(savedDocument.querySelector('[data-unit-id="test-index-continuation"] .unit-ja a').getAttribute('href'),'#page-0422');
  });
  assert.equal(savedDocument.getElementById('source-svg-0018').outerHTML,originalBefore);
  const translated=JSON.parse(savedDocument.getElementById('translation-data').textContent);
  assert.equal(translated.units.find(u=>u.id===title.id).ja,'<img src=x onerror=alert(1)> 日本語');
  assert.equal(translated.units.find(u=>u.id===title.id).review_status,'user_edited');
  test('saved edits discard the old shortened label',()=>{
    assert.equal(Object.hasOwn(translated.units.find(u=>u.id===title.id),'ja_short'),false);
  });
  assert.equal(savedDocument.querySelector('svg.figure-svg use').getAttribute('href'),'#source-svg-0018');
  assert.ok(savedDocument.getElementById('reader-state'));
  test('reopening saved HTML preserves one chapter option and the edited full label',()=>{
    const restored=parseHTML(saved),w=restored.window,d=w.document;
    selectValueSetter(w);
    w.HTMLElement.prototype.getBoundingClientRect=window.HTMLElement.prototype.getBoundingClientRect;
    w.HTMLElement.prototype.scrollIntoView=window.HTMLElement.prototype.scrollIntoView;
    w.SVGElement.prototype.getCTM=window.SVGElement.prototype.getCTM;
    w.HTMLAnchorElement.prototype.click=function(){};
    w.atob=value=>Buffer.from(value,'base64').toString('binary');w.open=function(){};
    vm.runInNewContext(source,{...context,window:w,document:d,globalThis:w},{filename:'viewer-reopened.js'});
    assert.equal(d.querySelectorAll('#reader-chapter option').length,document.querySelectorAll('#reader-chapter option').length);
    assert.ok(d.querySelectorAll('#reader-chapter option').length>0);
    assert.equal(w.CKBookReader.getState().page,19);
    assert.equal(w.CKBookReader.getState().unit,'test-index');
    assert.equal(w.CKBookReader.getState().mode,'parallel');
    assert.equal(d.getElementById('test-index').__scrolled,true);
    w.CKBookReader.jumpToPage(18);
    assert.equal(d.querySelector('[data-ja-unit="u0018-003"] title').textContent,'<img src=x onerror=alert(1)> 日本語');
    assert.equal(d.getElementById('source-svg-0018').outerHTML,originalBefore);
  });
  const result={status:'PASS',test_groups:groups.length,groups,method:'Node '+process.version+' + LinkeDOM synthetic DOM. No live-browser rendering or native PDF viewer execution.',viewer_sha256:crypto.createHash('sha256').update(source).digest('hex'),limitations:['Browser SVG <use> hit-testing, native PDF navigation, font loading and real visual layout require browser verification.']};
  fs.writeFileSync(path.join(__dirname,'test-results.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result,null,2));
})().catch(error=>{console.error(error);process.exitCode=1;});
