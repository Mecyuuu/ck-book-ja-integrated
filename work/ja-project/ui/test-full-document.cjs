/* Complete local DOM emulation; deliberately not a live browser assertion. */
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert/strict'),crypto=require('crypto');
const {parseHTML}=require('./test-deps/node_modules/linkedom');
const root=path.resolve(__dirname,'../../..');
const input=process.argv[2] || path.join(root,'tmp/ja-preview/ck-book.html');
const report=path.join(root,'work/ja-project/reports/full-document-dom.json');
const sampleDir=path.join(root,'work/ja-project/reports/translated-svg-samples');fs.mkdirSync(sampleDir,{recursive:true});
const html=fs.readFileSync(input,'utf8');
const scriptStart=html.lastIndexOf('<script>')+8;
const source=html.slice(scriptStart,html.indexOf('</script>',scriptStart));
assert.equal(source,fs.readFileSync(path.join(__dirname,'viewer.js'),'utf8'),'HTML must contain the current reader implementation');
const {window}=parseHTML(html),document=window.document;
// LinkeDOM omits the standard HTMLSelectElement.value setter; supply only
// that missing DOM behavior so reader initialization follows the browser path.
const selectValue=Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype,'value');
if(!selectValue.set)Object.defineProperty(window.HTMLSelectElement.prototype,'value',{...selectValue,set(value){for(const option of this.querySelectorAll('option'))option.selected=option.value===String(value);}});
// LinkeDOM performs tree scans for IDs; emulate the browser's stable ID index.
const staticIds=new Map([...document.querySelectorAll('[id]')].map(e=>[e.id,e]));
const findId=document.getElementById.bind(document);
document.getElementById=id=>{if(staticIds.has(id))return staticIds.get(id);const e=findId(id);if(e&&!id.startsWith('ja-'))staticIds.set(id,e);return e;};
const sha=v=>crypto.createHash('sha256').update(v).digest('hex');
const data=JSON.parse(document.getElementById('translation-data').textContent);
const baseline=new Map([...document.querySelectorAll('#source-svg-pool > svg')].map(e=>[e.id,sha(e.outerHTML)]));
function matrix(a=1,b=0,c=0,d=1,e=0,f=0){return {a,b,c,d,e,f,inverse(){const q=a*d-b*c;return matrix(d/q,-b/q,-c/q,a/q,(c*f-d*e)/q,(b*e-a*f)/q);}};}
function multiply(m,n){return matrix(m.a*n.a+m.c*n.b,m.b*n.a+m.d*n.b,m.a*n.c+m.c*n.d,m.b*n.c+m.d*n.d,m.a*n.e+m.c*n.f+m.e,m.b*n.e+m.d*n.f+m.f);}
function transform(value){let result=matrix();for(const part of String(value||'').matchAll(/(matrix|translate|scale|rotate)\(([^)]+)\)/g)){const n=part[2].trim().split(/[ ,]+/).map(Number);let m=matrix();if(part[1]==='matrix')m=matrix(...n);if(part[1]==='translate')m=matrix(1,0,0,1,n[0],n[1]||0);if(part[1]==='scale')m=matrix(n[0],0,0,n[1]??n[0],0,0);if(part[1]==='rotate'){const angle=n[0]*Math.PI/180;m=matrix(Math.cos(angle),Math.sin(angle),-Math.sin(angle),Math.cos(angle));if(n.length===3)m=multiply(multiply(matrix(1,0,0,1,n[1],n[2]),m),matrix(1,0,0,1,-n[1],-n[2]));}result=multiply(result,m);}return result;}
window.SVGElement.prototype.getCTM=function(){const parents=[];let el=this;while(el&&el.localName!=='body'){parents.unshift(el);el=el.parentElement;}return parents.reduce((m,p)=>multiply(m,transform(p.getAttribute?.('transform'))),matrix());};
window.HTMLElement.prototype.getBoundingClientRect=function(){return {x:0,y:0,top:0,left:0,right:768,bottom:500,width:768,height:500};};
window.HTMLElement.prototype.scrollIntoView=function(){};
window.scrollBy=function(){};
window.atob=v=>Buffer.from(v,'base64').toString('binary');
const blobs=[],downloads=[];
const URLs={createObjectURL(blob){blobs.push(blob);return 'blob:full-document-'+blobs.length;},revokeObjectURL(){}};
window.HTMLAnchorElement.prototype.click=function(){downloads.push({href:this.getAttribute('href'),name:this.getAttribute('download')});};
class Observer{constructor(fn){this.fn=fn;}observe(){}unobserve(){}disconnect(){}}
const context={window,document,globalThis:window,console,URL:URLs,Blob,Uint8Array,Map,Set,Date,Number,String,Array,Math,JSON,Object,setTimeout,clearTimeout,requestAnimationFrame:fn=>fn(),IntersectionObserver:Observer};
const start=Date.now();vm.runInNewContext(source,context,{filename:'viewer.js'});
const api=window.CKBookReader;assert.ok(api);const audit=api.audit();
assert.equal(audit.units,9499);assert.equal(audit.displayed_units,9499);assert.equal(audit.missing_unit_ids.length,0);assert.equal(audit.source_pages,472);assert.equal(blobs.length,0);
const samples=new Set([1,12,18,24,32,38,48,60,66,73,92,111,129,161,184,213,224,229,257,275,299,328,337,355,370,423,454,460,468]);
const labelStats=[],geometryFailures=[],navigation=[],svgExports=[];let maxCache=0;
function shapeSignature(el,prefix=''){return [...el.attributes].filter(a=>a.name!=='id').map(a=>[a.name,a.value.replaceAll(prefix,'')]).sort();}
for(let p=1;p<=472;p++){
  api.jumpToPage(p);assert.equal(api.getState().page,p);maxCache=Math.max(maxCache,document.getElementById('translated-svg-pool').childElementCount);
  const id='source-svg-'+String(p).padStart(4,'0');assert.equal(sha(document.getElementById(id).outerHTML),baseline.get(id));
  const clone=document.getElementById('ja-'+id);
  if(clone){
    const shapes=el=>[...el.querySelectorAll('path,rect,image,line,polygon,polyline,circle,ellipse')].filter(e=>!e.closest('[data-ja-unit]'));
    const a=shapes(document.getElementById(id)),b=shapes(clone),prefix='ja-p'+String(p).padStart(4,'0')+'-';
    if(a.length!==b.length)geometryFailures.push({page:p,reason:'shape count'});
    else for(let i=0;i<a.length;i++)if(JSON.stringify(shapeSignature(a[i]))!==JSON.stringify(shapeSignature(b[i],prefix))){geometryFailures.push({page:p,index:i,reason:'shape attributes'});break;}
    for(const label of clone.querySelectorAll('[data-ja-unit]'))labelStats.push({id:label.dataset.jaUnit,page:p,truncated:label.getAttribute('data-truncated')==='true',font_size:Number(label.querySelector('text')?.getAttribute('font-size')),text:label.querySelector('title')?.textContent,drawn_lines:[...label.querySelectorAll('tspan')].map(e=>e.textContent),escaped_text_clip:label.getAttribute('data-escaped-text-clip'),retained_ancestor_clip:label.parentElement.closest('[clip-path]')?.getAttribute('clip-path') || null});
    if(samples.has(p)||process.env.CK_SAVE_ALL_SVG==='1'){
      // LinkeDOM's HTML serializer leaves ampersands raw in attributes. Escape
      // those references for the standalone XML/SVG validation fixture.
      const value=clone.outerHTML.replace(/&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-f]+);)/gi,'&amp;').replace(/([\w:.-]+)="([^"]*)"/g,(_,name,value)=>name+'="'+value.replaceAll('<','&lt;')+'"').replace(/<(\/?)clippath(?=[\s>])/g,'<$1clipPath').replace(/\sviewbox=/g,' viewBox=');
      fs.writeFileSync(path.join(sampleDir,'page-'+String(p).padStart(4,'0')+'.svg'),value);svgExports.push({page:p,sha256:sha(value)});
    }
  }
  if(p===1||p%40===0||p===472){api.openReference('svg');assert.equal(document.querySelector('#reference-content use').getAttribute('href'),'#'+id);navigation.push(p);}
}
assert.deepEqual(geometryFailures,[]);assert.ok(maxCache<=10);
const escapedClipLabels=labelStats.filter(label=>label.escaped_text_clip);assert.equal(escapedClipLabels.length,12);
assert.ok(escapedClipLabels.every(label=>!label.retained_ancestor_clip),'text-only clips must not truncate multiline Japanese');
const keptShapeClipLabels=labelStats.filter(label=>label.retained_ancestor_clip);assert.equal(keptShapeClipLabels.length,6);assert.ok(keptShapeClipLabels.every(label=>label.page===59));
for(const [id,entry] of Object.entries(data.label_line_breaks?.entries || {}))assert.deepEqual(labelStats.find(label=>label.id===id).drawn_lines,entry.lines);
for(const [id,hash]of baseline)assert.equal(sha(document.getElementById(id).outerHTML),hash);
api.jumpToPage(18);api.setMode('en');assert.equal(document.querySelector('#page-0018 .figure-svg use').getAttribute('href'),'#source-svg-0018');
api.setMode('parallel');assert.equal(document.body.dataset.readingMode,'parallel');api.setMode('ja');
api.jumpToPage(329);api.openReference('pdf');assert.equal(blobs.length,1);assert.match(document.querySelector('#reference-content iframe').src,/#page=329&/);
api.jumpToPage(472);assert.match(document.querySelector('#reference-content iframe').src,/#page=472&/);assert.equal(blobs.length,1);
const duplicated=[...document.querySelectorAll('[id]')].map(e=>e.id);assert.equal(new Set(duplicated).size,duplicated.length);
(async()=>{
  const pdf=Buffer.from(await blobs[0].arrayBuffer());assert.equal(sha(pdf),'57f4c8aca4a951f56b3f519631581425704cf2d700a5c7663ce4255afdd4e489');assert.equal(pdf.length,13158151);
  const result={status:'PASS',input,html_sha256:sha(html),viewer_sha256:sha(source),duration_ms:Date.now()-start,
    method:'Node + LinkeDOM with modeled transforms, all real 472 pages and 9499 units. This is DOM emulation, not live browser layout.',
    audit,navigated_pages:472,original_reference_navigation_samples:navigation,maximum_translated_page_cache:maxCache,
    source_svg_pages_unchanged:baseline.size,figure_shapes_unchanged:geometryFailures.length===0,source_pdf_bytes:pdf.length,source_pdf_sha256:sha(pdf),
    translated_svg_label_count:labelStats.length,truncated_or_shortened_label_count:labelStats.filter(x=>x.truncated).length,text_only_clip_escapes:escapedClipLabels.length,retained_shape_clip_labels:keptShapeClipLabels.length,reviewed_line_breaks_checked:Object.keys(data.label_line_breaks?.entries || {}).length,label_stats:labelStats,svg_exports:svgExports,
    preview:!!data.preview,limitations:['Actual font rendering, SVG hit testing, responsive viewport layout and browser native PDF viewer are not executed.']};
  fs.writeFileSync(report,JSON.stringify(result,null,2));
  console.log(JSON.stringify({...result,label_stats:undefined,svg_exports:undefined},null,2));
})().catch(e=>{console.error(e);process.exitCode=1;});
