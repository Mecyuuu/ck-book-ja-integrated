const fs = require('fs');
const vm = require('vm');
const assert = require('assert/strict');
const source = fs.readFileSync('work/viewer.js','utf8');

function extract(name) {
  const marker = `function ${name}(`;
  const start = source.indexOf(marker);
  assert(start >= 0, name);
  let index = source.indexOf('{', start), depth = 0, quote = null, escaped = false, lineComment = false, blockComment = false;
  for (;index<source.length;index++) {
    const c=source[index], n=source[index+1];
    if(lineComment){if(c==='\n')lineComment=false;continue;}
    if(blockComment){if(c==='*'&&n==='/'){blockComment=false;index++;}continue;}
    if(quote){if(escaped)escaped=false;else if(c==='\\')escaped=true;else if(c===quote)quote=null;continue;}
    if(c==='/'&&n==='/'){lineComment=true;index++;continue;}
    if(c==='/'&&n==='*'){blockComment=true;index++;continue;}
    if(c==='"'||c==="'"||c==='`'){quote=c;continue;}
    if(c==='{')depth++;
    if(c==='}'&&--depth===0)return source.slice(start,index+1);
  }
  throw new Error('extract '+name);
}

class TextNode {
  constructor(text){this.nodeType=3;this.textContent=text;}
  cloneNode(){return new TextNode(this.textContent);}
}
class Element {
  constructor(name){this.localName=name;this.namespaceURI='http://www.w3.org/2000/svg';this.nodeType=1;this._attrs=new Map();this.childNodes=[];this.style={};this.classList={toggle(){}};}
  get attributes(){return [...this._attrs].map(([name,value])=>({name,value}));}
  get id(){return this.getAttribute('id');} set id(value){this.setAttribute('id',value);}
  setAttribute(name,value){this._attrs.set(name,String(value));}
  setAttributeNS(ns,name,value){this.setAttribute(name,value);}
  getAttribute(name){return this._attrs.get(name)||null;}
  removeAttribute(name){this._attrs.delete(name);}
  get textContent(){return this.childNodes.map(n=>n.textContent).join('');}
  set textContent(value){this.childNodes=[new TextNode(value)];}
  append(...nodes){for(const node of nodes){node.parentElement=this;this.childNodes.push(node);}}
  replaceChildren(...nodes){this.childNodes=[];this.append(...nodes);}
  cloneNode(deep=false){const e=new Element(this.localName);for(const a of this.attributes)e.setAttribute(a.name,a.value);if(deep)e.append(...this.childNodes.map(n=>n.cloneNode(true)));return e;}
  querySelector(selector){return this.childNodes.find(n=>n.localName===selector)||null;}
  querySelectorAll(){return [];}
  getBBox(){return {x:10,y:10,width:123.5,height:12};}
  remove(){const p=this.parentElement;if(p)p.childNodes=p.childNodes.filter(x=>x!==this);}
}
const native = new Element('text'); native.id='p0001-t0001'; native.setAttribute('data-kind','native'); native.setAttribute('transform','matrix(0 -1 1 0 12 0)'); native.setAttribute('font-family','CKF0');
const span = new Element('tspan'); span.setAttribute('x','10 20 30 40 50');span.setAttribute('y','-25');span.setAttribute('font-size','12');span.textContent='ﬁ\u00a0A&B';native.append(span);
const svg=new Element('svg');svg.append(native);
const section={style:{contentVisibility:''},querySelector(){return svg},querySelectorAll(){return []}};
const record={id:native.id,page:1,kind:'native',source_text:'ﬁ\u00a0A&B',bbox:[10,20,130,35],font_size:12};
const ocr={id:'p0001-o0001',page:1,kind:'ocr',source_text:'Menu',bbox:[30,40,130,60],font_size:12,rotation:90,origin:[35,55]};
const symbol={id:'p0001-s0001',page:1,kind:'symbol',source_text:'•',bbox:[5,5,6,6]};
const records=new Map([record,ocr,symbol].map(r=>[r.id,r]));
const changes=new Map(), originals=new Map();
let downloaded=null;
const context={console,Map,Set,Node:{TEXT_NODE:3,ELEMENT_NODE:1},Number,Object,Array,String,Math,Blob,
  SVG_NS:'http://www.w3.org/2000/svg',XML_NS:'http://www.w3.org/XML/1998/namespace',JAPANESE_FALLBACK:'"Noto Sans CJK JP", sans-serif',FORMAT:'ck-book-translation-v1',
  records,changes,originals,book:{source_sha256:'abc'},totalPages:1,sectionsByPage:new Map([[1,section]]),
  document:{getElementById(id){return svg.childNodes.find(n=>n.id===id)||null},createElementNS(ns,name){return new Element(name)},createTextNode(text){return new TextNode(text)}},
  getEditor(){return null},showStatus(){},flushEditors(){},flushAllEditors(){},download(blob,name){downloaded={blob,name}}
};
vm.createContext(context);
for(const name of ['getText','syncFlowText','snapshotElement','safeSnapshot','setAttribute','makeSnapshotNode','restoreElement','firstCoordinate','rememberOriginal','applyNative','findOverlay','applyOcr','parseImport','exportJson'])vm.runInContext(extract(name),context);
// applyText has a default destructured argument; extract its body from the following marker.
const applyStart=source.indexOf('  function applyText('),applyEnd=source.indexOf('\n  function preparePanel(',applyStart);
vm.runInContext(source.slice(applyStart,applyEnd),context);

const exactOriginal=JSON.stringify(context.snapshotElement(native));
assert.equal(context.applyText(record.id,'日本語の翻訳'),true);
assert.equal(native.textContent,'日本語の翻訳');
assert.equal(native.querySelector('tspan').getAttribute('x'),'10');
assert.equal(native.getAttribute('textLength'),'123.5');
assert.equal(native.getAttribute('transform'),'matrix(0 -1 1 0 12 0)');
assert.equal(changes.size,1);
assert.equal(context.applyText(record.id,record.source_text),true);
assert.equal(JSON.stringify(context.snapshotElement(native)),exactOriginal,'source glyph coordinates, attributes, ligature and NBSP must restore exactly');
assert.equal(changes.size,0);

context.applyText(record.id,'<img src=x onerror=alert(1)> & 日本語');
assert.equal(native.querySelector('tspan').childNodes.length,1);
assert.equal(native.querySelector('tspan').childNodes[0].nodeType,3,'untrusted translation is only a text node');
const saved=JSON.parse(JSON.stringify(Object.fromEntries(originals)));
assert.equal(context.safeSnapshot(saved[record.id].element),true);
originals.clear(); originals.set(record.id,saved[record.id]); changes.clear();
context.applyText(record.id,'再読込した訳文');
context.applyText(record.id,record.source_text);
assert.equal(JSON.stringify(context.snapshotElement(native)),exactOriginal,'serialized saved source snapshot must roundtrip');

assert.equal(context.applyText(ocr.id,'画面の文字'),true);
assert.equal(svg.childNodes.length,2);
const overlay=svg.childNodes[1];
assert.equal(overlay.getAttribute('data-translation-for'),ocr.id);
assert.equal(overlay.querySelector('rect').getAttribute('width'),'100');
assert.equal(overlay.querySelector('text').getAttribute('transform'),'rotate(90 35 55)');
assert.equal(overlay.querySelector('text').getAttribute('textLength'),'20');
context.applyText(ocr.id,ocr.source_text);
assert.equal(svg.childNodes.length,1,'OCR reset removes overlay without touching original image/source');
assert.equal(context.applyText(symbol.id,'変更'),false);

assert.equal(context.parseImport({records:[{id:record.id,source_text:record.source_text,translation:null}]}).accepted.length,0,'null means unchanged');
assert.equal(context.parseImport({records:[{id:record.id,source_text:record.source_text,translation:''}]}).accepted[0][1],'','empty string means explicit deletion');
assert.throws(()=>context.parseImport({source_sha256:'wrong',translations:{}}),/識別/);
assert.throws(()=>context.parseImport({records:[{id:'unrecognized',translation:'x'}]}),/存在/);
assert.throws(()=>context.parseImport({records:[{id:record.id,translation:'a'},{id:record.id,translation:'b'}]}),/重複/);
assert.throws(()=>context.parseImport({records:[{id:record.id,source_text:'modified original',translation:'x'}]}),/原文/);
assert.equal(context.parseImport({records:[{id:symbol.id,translation:'other'}]}).readonly,1);
assert.equal(context.safeSnapshot({tag:'script',attrs:[],children:[]}),false);
assert.equal(context.safeSnapshot({tag:'text',attrs:[['onload','alert(1)']],children:[]}),false);
context.applyText(record.id,'');
assert.equal(native.textContent,'');
context.exportJson();
(async()=>{
 const data=JSON.parse(await downloaded.blob.text());
 assert.equal(data.records.length,3,'all source records included in JSON');
 assert.equal(data.records.find(x=>x.id===record.id).translation,'');
 assert.equal(data.records.find(x=>x.id===ocr.id).translation,null);
 assert.equal(data.records.find(x=>x.id===symbol.id).source_text,'•');
 assert.equal(data.records.find(x=>x.id===record.id).source_text,record.source_text);
 assert(source.includes('if (clonedData) clonedData.after(stateElement);'),'saved state must precede the end-of-body viewer script');
 assert(!/\b(fetch|XMLHttpRequest|localStorage|sessionStorage)\s*[.(]/.test(source),'no network or browser-storage API');
 console.log(JSON.stringify({status:'PASS',test_groups:['native edit and exact restoration','safe text-only insertion','saved-source snapshot roundtrip','OCR overlay and rotation','read-only symbols','JSON null/empty/identity handling','complete JSON export','static source safety checks'],method:'Node synthetic DOM tests, not a browser rendering or live-browser interaction test'}));
})().catch(error=>{console.error(error);process.exitCode=1});
