/* CommonKADS integrated reader: local text, original SVG and embedded source PDF. */
(function (global) {
  "use strict";
  const SVG = "http://www.w3.org/2000/svg";
  const XLINK = "http://www.w3.org/1999/xlink";
  const FORMAT = "ck-book-ja-translations-v1";
  const FONT = 'CKJapanese, CKSymbols, "Noto Sans CJK JP", "Noto Sans JP", "Yu Gothic", Meiryo, sans-serif';
  let labelMetrics=null;

  function normalizeQuery(value) {
    return String(value || "").normalize("NFKC").replace(/\u00ad/g, "").replace(/\s+/g, " ").trim().toLocaleLowerCase();
  }
  function sourceText(unit) { return String(unit.en ?? unit.source_text ?? ""); }
  function translatedText(unit) { return String(unit.ja ?? unit.translation ?? ""); }
  function indexReferences(value,continuation=false) {
    value=String(value);const token="(?:\\d+(?:[–-]\\d+)?|[ivxlcdm]+)";
    let tail=value.match(new RegExp("(?:,\\s*"+token+")+(?:,\\s*)?\\s*$"));
    if(continuation){const standalone=value.match(new RegExp("^\\s*"+token+"(?:,\\s*"+token+")*(?:,\\s*)?\\s*$"));if(standalone)tail=standalone;}
    return tail ? [...tail[0].matchAll(/\d+|[ivxlcdm]+/g)].map(m=>({label:m[0],index:tail.index+m.index})) : [];
  }
  function displaySegmentText(segment,byid,language="ja",currentText=null) {
    const lookup=id=>byid instanceof Map ? byid.get(id) : byid[id];
    const text=id=>String(language==="ja" && currentText ? currentText(id) : lookup(id)?.[language] ?? "");
    const suffixes=new Map((segment.bibliography_suffixes || []).map(row=>[row.id,row]));
    const unchanged=id=>{const suffix=suffixes.get(id);return !!suffix && text(id)===suffix.ja_prefix+suffix.exact_suffix;};
    const piece=id=>language==="ja" && unchanged(id) ? suffixes.get(id).ja_prefix : text(id);
    const parts=segment.ids.map(piece);
    let value=parts[0] || "";
    for(let i=1;i<parts.length;i++) {
      const join=segment.joins[i-1];
      let rule=join[language];
      if(language==="ja" && suffixes.size && !(unchanged(join.from) && unchanged(join.to)))rule={joiner:" ",remove_trailing_hyphen:false};
      if(rule.remove_trailing_hyphen && value.endsWith("-"))value=value.slice(0,-1);
      value+=rule.joiner+parts[i];
    }
    if(language==="ja" && segment.suffix_final_segment) {
      const seen=new Set();
      for(const suffix of suffixes.values()) {
        if(unchanged(suffix.id) && suffix.exact_suffix && !seen.has(suffix.exact_suffix)) {
          value+=suffix.exact_suffix;seen.add(suffix.exact_suffix);
        }
      }
    }
    return value;
  }
  function physicalPages(unit) {
    const values = Array.isArray(unit.pages) ? unit.pages : Array.from({ length: Math.max(1, Number(unit.page_end || unit.page) - Number(unit.page) + 1) }, (_, i) => Number(unit.page) + i);
    return [...new Set(values.map(Number).filter(p => Number.isInteger(p) && p > 0))].sort((a,b) => a-b);
  }
  function unionBoxes(boxes) {
    const valid = boxes.filter(b => Array.isArray(b) && b.length === 4 && b.every(Number.isFinite));
    return valid.length ? [Math.min(...valid.map(b=>b[0])), Math.min(...valid.map(b=>b[1])), Math.max(...valid.map(b=>b[2])), Math.max(...valid.map(b=>b[3]))] : null;
  }
  function characterWidth(char) {
    if(labelMetrics) return labelMetrics.advances_em[String(char.codePointAt(0))] ?? labelMetrics.default_advance_em ?? 1;
    if (/\s/.test(char)) return .32;
    if (/^[\x20-\x7e]$/.test(char)) return /[ilI.,:;'!|]/.test(char) ? .3 : /[MW@]/.test(char) ? .85 : .58;
    return 1;
  }
  function characterBounds(char) {
    return labelMetrics?.bounds_em?.[String(char.codePointAt(0))] || (/\s/.test(char) ? [0,0,0,0] : [0,-.12,characterWidth(char),.9]);
  }
  function lineExtent(value) {
    let advance=0,left=0,right=0,ascent=0,descent=0;
    for(const char of value) {
      const b=characterBounds(char);left=Math.min(left,advance+b[0]);right=Math.max(right,advance+b[2]);
      ascent=Math.max(ascent,b[3]);descent=Math.max(descent,-b[1]);advance+=characterWidth(char);right=Math.max(right,advance);
    }
    return {width:right-left,left,right,ascent,descent};
  }
  function lineWidth(value) { return lineExtent(value).width; }
  function wrapText(value, capacity) {
    const lines=[];
    for (const paragraph of String(value).split(/\r?\n/)) {
      let line="", advance=0, left=0, right=0;
      for (const char of paragraph) {
        const next=characterWidth(char),bounds=characterBounds(char);
        const nextLeft=Math.min(left,advance+bounds[0]),nextRight=Math.max(right,advance+bounds[2],advance+next);
        if (line && nextRight-nextLeft>capacity) { lines.push(line.trimEnd()); line=""; advance=0;left=0;right=0; }
        if (!line && /\s/.test(char)) continue;
        left=Math.min(left,advance+bounds[0]);right=Math.max(right,advance+bounds[2],advance+next);line+=char;advance+=next;
      }
      lines.push(line.trimEnd());
    }
    return lines.length ? lines : [""];
  }
  function fitLabel(value, box, requestedSize=9, rotation=0) {
    const text=String(value), vertical=Math.abs(Math.sin(rotation*Math.PI/180))>.85;
    const width=Math.max(1,vertical ? box[3]-box[1] : box[2]-box[0]);
    const height=Math.max(1,vertical ? box[2]-box[0] : box[3]-box[1]);
    const extent=lineExtent(text+"…"),ascent=Math.max(.1,extent.ascent),descent=Math.max(0,extent.descent);
    const lineHeight=Math.max(1.2,ascent+descent+.06),availableWidth=Math.max(.2,width-.6),availableHeight=Math.max(.2,height-.6);
    let size=Math.max(.1,Math.min(32,Number(requestedSize)||9,availableHeight/(ascent+descent)));
    const minimum=Math.min(size,[...text].length<=14 ? 3.5 : 6,Math.max(3.5,height*.86));
    let lines, maxLines;
    while (true) {
      lines=wrapText(text,availableWidth/size);
      maxLines=Math.max(1,1+Math.floor((availableHeight-size*(ascent+descent))/(size*lineHeight)+1e-9));
      if ((lines.length<=maxLines && lines.every(line=>lineWidth(line)*size<=availableWidth+1e-9)) || size<=minimum+.001) break;
      size=Math.max(minimum,size-.25);
    }
    const truncated=lines.length>maxLines || lines.some(line=>lineWidth(line)*size>availableWidth+1e-9);
    if (truncated) {
      lines=lines.slice(0,maxLines);
      const chars=[...lines[lines.length-1]];
      while(chars.length && lineWidth(chars.join("")+"…")>availableWidth/size) chars.pop();
      lines[lines.length-1]=chars.join("")+"…";
      const widest=Math.max(...lines.map(lineWidth));if(widest*size>availableWidth)size=availableWidth/widest;
    }
    return {text,lines,fontSize:size,width,height,rotation,truncated,ascent,descent,lineHeight,lineExtents:lines.map(lineExtent),minDisplayScale:12/size};
  }
  function rewriteReference(value, idMap) {
    let result=String(value);
    if (result[0]==="#" && idMap.has(result.slice(1))) result="#"+idMap.get(result.slice(1));
    return result.replace(/url\(\s*(['"]?)#([^)'"\s]+)\1\s*\)/g, (all,quote,id)=>idMap.has(id) ? "url(#"+idMap.get(id)+")" : all);
  }
  function validateImport(payload, data) {
    if (!payload || typeof payload!=="object" || payload.format!==FORMAT) throw new Error("この日本語版の翻訳JSONではありません。");
    if (payload.source_sha256!==data.source_sha256) throw new Error("元PDFの識別情報が一致しません。");
    if (!Array.isArray(payload.units)) throw new Error("翻訳単位の一覧がありません。");
    const known=new Map(data.units.map(u=>[u.id,u])), seen=new Set(), accepted=[];
    for (const entry of payload.units) {
      if (!entry || typeof entry.id!=="string" || seen.has(entry.id)) throw new Error("翻訳IDが不正、または重複しています。");
      seen.add(entry.id);
      const original=known.get(entry.id);
      if (!original) throw new Error("元データにない翻訳IDです："+entry.id);
      if (entry.en!==undefined && entry.en!==sourceText(original)) throw new Error("英語原文が変更されています："+entry.id);
      if (entry.page!==undefined && Number(entry.page)!==Number(original.page)) throw new Error("ページの対応が一致しません："+entry.id);
      if (entry.source_ids!==undefined && JSON.stringify(entry.source_ids)!==JSON.stringify(original.source_ids || [])) throw new Error("元の文字IDの対応が一致しません："+entry.id);
      const value=entry.ja ?? entry.translation;
      if (value===null || value===undefined) continue;
      if (typeof value!=="string") throw new Error("訳文が文字列ではありません："+entry.id);
      if (original.protected && value!==translatedText(original)) throw new Error("原表記を保持する項目は変更できません："+entry.id);
      accepted.push([entry.id,value]);
    }
    return accepted;
  }
  const core={normalizeQuery,sourceText,translatedText,indexReferences,displaySegmentText,physicalPages,unionBoxes,characterWidth,characterBounds,lineExtent,lineWidth,wrapText,fitLabel,rewriteReference,validateImport,FORMAT};
  if (typeof module!=="undefined" && module.exports) module.exports=core;
  if (!global.document) return;

  const document=global.document;
  const json=document.getElementById("translation-data");
  if (!json) return;
  let data, sourceBook;
  try { data=JSON.parse(json.textContent); sourceBook=JSON.parse(document.getElementById("book-data")?.textContent || '{"records":[]}'); }
  catch (_) { return; }
  if (!Array.isArray(data.units)) return;
  labelMetrics=data.label_metrics || null;
  const units=new Map(data.units.map(u=>[u.id,u]));
  const readingGroups=new Map((data.display_groups || []).map(group=>[group.id,group]));
  const records=new Map((sourceBook.records || []).map(r=>[r.id,r]));
  const pageElements=[...document.querySelectorAll(".book-page[data-page]")];
  const pages=new Map(pageElements.map(e=>[Number(e.dataset.page),e]));
  const unitElements=new Map([...document.querySelectorAll(".translation-unit[data-unit-id]")].map(e=>[e.dataset.unitId,e]));
  const pageCount=Number(data.pages) || pages.size;
  const changes=new Map(), figureUnits=new Map(), pageFigureUnits=new Map(), translatedPages=new Map();
  const visiblePages=new Set();
  let currentPage=1, currentUnit=null, mode="ja", figureLanguage="ja", zoom=1, editing=false;
  let referenceOpen=false, referenceTab="svg", referencePage=1, followReference=true, pdfUrl=null;
  let lastScrollNavigation=0, searchResults=[], searchIndex=-1, searchTimer=0, messageTimer=0;
  let unsaved=false, bootstrapping=true, printing=false;

  function figureId(unit) { return unit.display_as_prose ? null : unit.figure_id || unit.figureId || (String(unit.kind).match(/figure|table|ocr|label/) ? unit.item_id : null); }
  const visibleFigureIds=new Set([...document.querySelectorAll(".bilingual-figure, .flow-figure-wrap")].map(figure=>figure.dataset.figureId || figure.querySelector("svg")?.dataset.itemId || figure.id));
  for (const unit of data.units) {
    const id=figureId(unit);
    if (!id || !visibleFigureIds.has(id)) continue;
    if (!figureUnits.has(id)) figureUnits.set(id,[]);
    figureUnits.get(id).push(unit);
    const page=Number(unit.page);
    if (!pageFigureUnits.has(page)) pageFigureUnits.set(page,[]);
    pageFigureUnits.get(page).push(unit);
  }
  function getText(id) { return changes.has(id) ? changes.get(id) : translatedText(units.get(id) || {}); }
  function create(tag, attrs={}, text) {
    const el=document.createElement(tag);
    for (const [key,value] of Object.entries(attrs)) el.setAttribute(key,String(value));
    if (text!==undefined) el.textContent=text;
    return el;
  }
  function getSource(page) { return document.getElementById("source-svg-"+String(page).padStart(4,"0")); }
  function printedPage(page) {
    const label=data.page_labels?.[page] ?? data.page_labels?.[String(page)] ?? pages.get(page)?.dataset.printedPage;
    if (label!==undefined && label!==null && label!=="") return String(label);
    return page>=18 ? String(page-17) : "前付";
  }
  function pageDescription(page) { return `PDF ${page} / ${pageCount} · 原本 ${printedPage(page)}`; }
  function unitPageDescription(unit) {
    const p=physicalPages(unit);
    return p.length>1 ? `PDF ${p[0]}–${p[p.length-1]} · 原本 ${printedPage(p[0])}–${printedPage(p[p.length-1])}` : pageDescription(Number(unit.page));
  }

  function makeUI() {
    let toolbar=document.getElementById("reader-toolbar");
    if (!toolbar) {
      toolbar=create("header",{id:"reader-toolbar",lang:"ja",translate:"no"});
      toolbar.innerHTML='<div class="reader-primary"><a class="reader-brand" href="#reader-top">CommonKADS <small>日本語・原文対照版</small></a>'+
        '<div class="reader-modes" role="group" aria-label="本文の表示"><button data-reader-action="mode-ja" aria-pressed="true">日本語</button><button data-reader-action="mode-parallel" aria-pressed="false">対訳</button><button data-reader-action="mode-en" aria-pressed="false">英語原文</button></div>'+
        '<div class="reader-reference-buttons"><button data-reader-action="reference-svg">原本配置</button><button data-reader-action="reference-pdf">PDFを確認</button></div>'+
        '<button data-reader-action="glossary">用語・概念</button><details class="reader-tools"><summary>表示・保存</summary><div class="reader-tools-menu">'+
        '<label>文字の大きさ <select id="reader-zoom"><option value=".9">90%</option><option value="1" selected>100%</option><option value="1.15">115%</option><option value="1.3">130%</option><option value="1.5">150%</option></select></label>'+
        '<label>図中の文字 <select id="reader-figure-language"><option value="ja">日本語</option><option value="en">英語原文</option></select></label>'+
        '<button data-reader-action="edit-toggle" aria-pressed="false">訳文を編集</button><button data-reader-action="export-json">訳文JSONを保存</button><button data-reader-action="import-json">訳文JSONを読込</button><button data-reader-action="export-html">このHTMLを保存</button><button data-reader-action="download-pdf">元PDFを保存</button>'+ 
        '<p>編集後はHTMLまたはJSONを保存すると変更を残せます。図の省略された訳文はラベル一覧で全文を確認できます。</p></div></details></div>'+
        '<div class="reader-navigation"><select id="reader-chapter" aria-label="章へ移動"><option value="">章へ移動</option></select>'+
        '<div class="page-navigation"><button data-reader-action="previous" aria-label="前のPDFページ">‹</button><label>PDF <input id="reader-page" type="number" min="1" value="1" inputmode="numeric"></label><span id="reader-page-total"></span><button data-reader-action="next" aria-label="次のPDFページ">›</button><span id="reader-printed-page"></span></div>'+
        '<form id="reader-search-form" role="search"><input id="reader-search" type="search" placeholder="日本語・英語を検索" aria-label="日本語・英語を検索"><button type="submit">検索</button><button type="button" data-reader-action="search-next" title="次の検索結果">次へ</button></form></div>'+
        '<output id="reader-status" role="status" aria-live="polite"></output>';
      document.body.prepend(toolbar);
    }
    let reference=document.getElementById("reference-panel");
    if (!reference) {
      reference=create("aside",{id:"reference-panel",lang:"ja",translate:"no","aria-label":"原文とPDFの照合",hidden:""});
      reference.innerHTML='<div class="reference-heading"><strong>原本を確認</strong><button data-reader-action="reference-close" aria-label="照合パネルを閉じる">×</button></div>'+
        '<div class="reference-tabs" role="tablist"><button data-reader-action="reference-svg" role="tab" aria-selected="true">原本配置（SVG）</button><button data-reader-action="reference-pdf" role="tab" aria-selected="false">元PDF</button></div>'+
        '<div class="reference-navigation"><button data-reader-action="reference-previous" aria-label="原本の前ページ">‹</button><label>PDF <input id="reference-page" type="number" min="1" value="1" inputmode="numeric"></label><button data-reader-action="reference-next" aria-label="原本の次ページ">›</button><label class="reference-follow"><input id="reference-follow" type="checkbox" checked>本文に追従</label></div>'+
        '<p id="reference-caption"></p><div id="reference-content"></div><div class="reference-footer"><button data-reader-action="pdf-new-window">PDFを別タブで開く</button><button data-reader-action="jump-reference">このページの本文へ</button></div>';
      document.body.append(reference);
    }
    let searchPanel=document.getElementById("reader-search-results");
    if (!searchPanel) { searchPanel=create("section",{id:"reader-search-results",hidden:"",lang:"ja",translate:"no","aria-label":"検索結果"}); document.body.append(searchPanel); }
    let glossary=document.getElementById("glossary-dialog");
    if (!glossary) {
      glossary=create("dialog",{id:"glossary-dialog",lang:"ja",translate:"no"});
      glossary.innerHTML='<div class="dialog-heading"><h2>用語・概念</h2><button data-reader-action="glossary-close" aria-label="用語集を閉じる">×</button></div><p>訳語、定義、概念の関係、原本の参照位置を確認できます。</p><input id="glossary-search" type="search" placeholder="日本語・英語の用語を検索" aria-label="用語を検索"><div id="glossary-results"></div>';
      document.body.append(glossary);
    }
    let detail=document.getElementById("unit-dialog");
    if (!detail) { detail=create("dialog",{id:"unit-dialog",lang:"ja",translate:"no"}); document.body.append(detail); }
    let clones=document.getElementById("translated-svg-pool");
    if (!clones) { clones=create("div",{id:"translated-svg-pool","aria-hidden":"true","data-reader-runtime":"true"}); document.body.append(clones); }
    const upload=create("input",{type:"file",accept:".json,application/json",hidden:"","data-reader-runtime":"true"});
    document.body.append(upload);
    return {toolbar,reference,searchPanel,glossary,detail,clones,upload};
  }
  const ui=makeUI();
  const pageInput=document.getElementById("reader-page"), chapterSelect=document.getElementById("reader-chapter");
  const searchInput=document.getElementById("reader-search"), refInput=document.getElementById("reference-page");
  pageInput.max=refInput.max=String(pageCount);
  document.getElementById("reader-page-total").textContent="/ "+pageCount;
  chapterSelect.replaceChildren(create("option",{value:""},"章へ移動"));
  for (const chapter of data.chapters || []) {
    const option=create("option",{value:chapter.id || "page-"+String(chapter.page).padStart(4,"0"),"data-page":chapter.page},chapter.title_ja || chapter.title_en || chapter.title || "");
    chapterSelect.append(option);
  }

  function status(message="", error=false) {
    const output=document.getElementById("reader-status");
    output.textContent=message || `${pageDescription(currentPage)}${changes.size ? " · 編集 "+changes.size+"件" : ""}`;
    output.classList.toggle("is-error",error);
    ui.toolbar.querySelector('[data-reader-action="previous"]').disabled=currentPage<=1;
    ui.toolbar.querySelector('[data-reader-action="next"]').disabled=currentPage>=pageCount;
    document.getElementById("reader-printed-page").textContent="原本 "+printedPage(currentPage);
  }
  function announce(message,error=false) {
    clearTimeout(messageTimer);status(message,error);
    if (!error) messageTimer=setTimeout(()=>status(),4500);
  }
  function measureToolbar() { document.documentElement.style.setProperty("--reader-toolbar-height",Math.ceil(ui.toolbar.getBoundingClientRect().height)+"px"); }
  function closeDialog(dialog) { if (typeof dialog.close==="function") dialog.close(); else dialog.removeAttribute("open"); }
  function openDialog(dialog) { if (typeof dialog.showModal==="function") { if (!dialog.open) dialog.showModal(); } else dialog.setAttribute("open",""); }
  function safeScroll(element) { if (element) { lastScrollNavigation=Date.now(); element.scrollIntoView({block:"start",behavior:"auto"}); } }
  function keepReadingPosition(change) {
    const selected=units.get(currentUnit);
    const anchor=selected && Number(selected.page)===currentPage ? unitElements.get(currentUnit) : pages.get(currentPage);
    const top=anchor?.getBoundingClientRect().top;
    change();
    if(!bootstrapping && anchor && Number.isFinite(top) && typeof global.scrollBy==="function") {
      lastScrollNavigation=Date.now();
      requestAnimationFrame(()=>{const delta=anchor.getBoundingClientRect().top-top;if(Math.abs(delta)>.5)global.scrollBy({top:delta,behavior:"auto"});});
    }
  }

  function selectPage(value,{scroll=false,reference=true}={}) {
    const page=Math.max(1,Math.min(pageCount,Math.round(Number(value)||1)));
    if (!pages.has(page)) return;
    if(currentUnit && Number(units.get(currentUnit)?.page)!==page){unitElements.get(currentUnit)?.classList.remove("is-selected");currentUnit=null;}
    pages.get(currentPage)?.classList.remove("is-current"); currentPage=page;
    pages.get(page).classList.add("is-current");
    if (document.activeElement!==pageInput) pageInput.value=String(page);
    updateFigureReferences(page);
    if (reference && referenceOpen && followReference) setReferencePage(page);
    if (scroll) safeScroll(pages.get(page));
    status();
  }
  function selectUnit(id,{scroll=false,openReference=false}={}) {
    const unit=units.get(id), element=unitElements.get(id);
    if (!unit) return;
    if (currentUnit) unitElements.get(currentUnit)?.classList.remove("is-selected");
    currentUnit=id;element?.classList.add("is-selected");
    selectPage(Number(unit.page),{reference:!openReference});
    if (scroll) { const details=element?.closest("details"); if (details) details.open=true; safeScroll(element || pages.get(Number(unit.page))); }
    if (openReference) { referencePage=Number(unit.page); openReferencePanel(referenceTab); }
  }
  function setMode(value) {
    mode=["ja","en","parallel"].includes(value) ? value : "ja";
    keepReadingPosition(()=>{document.body.dataset.readingMode=mode;});
    for (const button of ui.toolbar.querySelectorAll(".reader-modes button")) button.setAttribute("aria-pressed",String(button.dataset.readerAction==="mode-"+mode));
    for (const page of visiblePages.size ? visiblePages : [currentPage]) updateFigureReferences(page);
    measureToolbar();
  }
  function setZoom(value) {
    zoom=Math.max(.8,Math.min(1.8,Number(value)||1));
    document.documentElement.style.setProperty("--reader-zoom",String(zoom));
    document.getElementById("reader-zoom").value=String(zoom);
  }

  function getUnitBox(unit) {
    const direct=unit.label_bbox || unit.bbox || unit.source_bbox || unit.box;
    return Array.isArray(direct) && direct.length===4 ? direct.map(Number) : unionBoxes((unit.source_ids || []).map(id=>records.get(id)?.bbox).filter(Boolean));
  }
  function getUnitFontSize(unit) {
    const supplied=Number(unit.font_size || unit.fontSize);
    if (supplied>1) return supplied;
    const sizes=(unit.source_ids || []).map(id=>Number(records.get(id)?.font_size)).filter(n=>n>2);
    return sizes.length ? Math.min(...sizes) : 9;
  }
  function newSvg(tag,attrs={}) {
    const element=document.createElementNS(SVG,tag);
    for (const [key,value] of Object.entries(attrs)) element.setAttribute(key,String(value));
    return element;
  }
  function cloneOriginal(page) {
    const source=getSource(page);
    if (!source) return null;
    const copy=source.cloneNode(true), idMap=new Map();
    const prefix="ja-p"+String(page).padStart(4,"0")+"-";
    const elements=[copy,...copy.querySelectorAll("*")];
    for (const element of elements) if (element.id) idMap.set(element.id,element===copy ? "ja-source-svg-"+String(page).padStart(4,"0") : prefix+element.id);
    for (const element of elements) {
      if (element.id) element.id=idMap.get(element.id);
      for (const attr of [...element.attributes]) {
        if (attr.name==="id") continue;
        const value=rewriteReference(attr.value,idMap);
        if (value!==attr.value) element.setAttributeNS(attr.namespaceURI,attr.name,value);
      }
    }
    copy.classList.remove("page-svg");copy.classList.add("translated-page-svg");
    copy.setAttribute("aria-hidden","true");copy.setAttribute("translate","no");
    const copied=new Map(elements.filter(e=>e.id).map(e=>[e.id,e]));
    ui.clones.append(copy);
    return {copy,idMap,copied,minFonts:new Map(),labelStates:new Map(),touched:Date.now()};
  }
  function inferredRotation(unit, anchor) {
    if (Number.isFinite(Number(unit.rotation))) return Number(unit.rotation);
    const m=String(anchor?.getAttribute("transform") || "").match(/matrix\(\s*([-+.\deE]+)[,\s]+([-+.\deE]+)/);
    return m ? Math.atan2(Number(m[2]),Number(m[1]))*180/Math.PI : 0;
  }
  function textClipBoundary(anchor,root) {
    let boundary=null;
    for(let parent=anchor?.parentElement;parent && parent!==root;parent=parent.parentElement) {
      if(parent.hasAttribute("clip-path") && !parent.querySelector("path,rect,image,use,line,polygon,polyline,circle,ellipse"))boundary=parent;
    }
    return boundary;
  }
  function insertLabel(state,unit) {
    const value=getText(unit.id);
    let displayValue=!changes.has(unit.id) && typeof unit.ja_short==="string" && unit.ja_short ? unit.ja_short : value;
    const reviewedLines=data.label_line_breaks?.entries?.[unit.id];
    const preserveReviewedLines=reviewedLines && reviewedLines.lines.join("")===value;
    if(preserveReviewedLines)displayValue=reviewedLines.lines.join("\n");
    let box=getUnitBox(unit);
    if (!box || !value || unit.protected || value===sourceText(unit)) return;
    const sourceElements=(unit.source_ids || []).map(id=>state.copied.get(state.idMap.get(id))).filter(Boolean);
    const native=sourceElements.filter(e=>e.getAttribute("data-kind")==="native");
    const isOCR=unit.kind==="ocr" || (!native.length && (unit.source_ids || []).some(id=>records.get(id)?.kind==="ocr"));
    if (!native.length && !isOCR) return;
    const symbols=sourceElements.filter(e=>e.getAttribute("data-kind")==="symbol");
    const firstSymbolId=(unit.source_ids || []).find(id=>records.get(id)?.kind==="symbol");
    const leadingBullet=firstSymbolId && records.get(firstSymbolId)?.source_text==="•" && /^\s*[•●·・]/.test(sourceText(unit));
    if(leadingBullet) {
      displayValue=displayValue.replace(/^\s*[•●·・]\s*/,"");
      box=unionBoxes((unit.source_ids || []).filter(id=>records.get(id)?.kind==="native").map(id=>records.get(id).bbox)) || box;
    }
    const anchor=native[0] || null;
    const rotation=inferredRotation(unit,anchor);
    const fitted=fitLabel(displayValue,box,getUnitFontSize(unit),rotation);
    const group=newSvg("g",{"data-ja-unit":unit.id,"data-fit-box":box.join(" "),class:"ja-figure-label",role:"button",tabindex:"-1","aria-label":value});
    const title=newSvg("title");title.textContent=value;group.append(title);
    const centerX=(box[0]+box[2])/2,centerY=(box[1]+box[3])/2;
    let container=state.copy;
    if (anchor?.parentElement) {
      const clippedText=textClipBoundary(anchor,state.copy);
      container=clippedText ? clippedText.parentElement : anchor.parentElement;
      try {
        const matrix=container.getCTM();
        if (matrix) { const inv=matrix.inverse(); group.setAttribute("transform",`matrix(${inv.a} ${inv.b} ${inv.c} ${inv.d} ${inv.e} ${inv.f})`); }
      } catch (_) { /* Root coordinates are the fallback for untransformed source groups. */ }
      if(clippedText) {
        group.setAttribute("data-escaped-text-clip",clippedText.getAttribute("clip-path"));
        container.insertBefore(group,clippedText.nextSibling);
      } else container.insertBefore(group,anchor);
    } else container.append(group);
    for (const element of native) { element.setAttribute("visibility","hidden"); element.setAttribute("display","none"); }
    for (const element of symbols) if(!leadingBullet || element.id!==state.idMap.get(firstSymbolId)) { element.setAttribute("visibility","hidden"); element.setAttribute("display","none"); }
    if (isOCR) {
      const maskBox=data.label_rule_insets?.[unit.id]?.base_bbox || box;
      group.append(newSvg("rect",{x:maskBox[0],y:maskBox[1],width:maskBox[2]-maskBox[0],height:maskBox[3]-maskBox[1],fill:"white","fill-opacity":.94}));
    }
    const positioning=newSvg("g",{transform:`translate(${centerX} ${centerY}) rotate(${rotation})`});group.append(positioning);
    const blockHeight=((fitted.lines.length-1)*fitted.lineHeight+fitted.ascent+fitted.descent)*fitted.fontSize;
    const baseline=-blockHeight/2+fitted.ascent*fitted.fontSize;
    const text=newSvg("text",{x:-fitted.width/2+.3,y:baseline,"font-size":fitted.fontSize,"font-family":FONT,"font-weight":400,fill:"#162c38","font-kerning":"none","font-variant-ligatures":"none"});
    text.setAttributeNS("http://www.w3.org/XML/1998/namespace","xml:space","preserve");
    fitted.lines.forEach((line,index)=>{
      const left=preserveReviewedLines ? -fitted.lineExtents[index].width*fitted.fontSize/2 : -fitted.width/2+.3;
      const span=newSvg("tspan",{x:left-fitted.lineExtents[index].left*fitted.fontSize,y:baseline+index*fitted.fontSize*fitted.lineHeight});span.textContent=line;text.append(span);
    });
    positioning.append(text);
    const shortened=!preserveReviewedLines && displayValue!==value && !(leadingBullet && displayValue===value.replace(/^\s*[•●·・]\s*/,""));
    if (fitted.truncated || shortened) group.setAttribute("data-truncated","true");
    if (unit.uncertain || (unit.source_ids || []).some(id=>records.get(id)?.uncertain) || unit.review_status==="source_uncertain") group.setAttribute("data-source-uncertain","true");
    const id=figureId(unit);
    state.minFonts.set(id,Math.min(state.minFonts.get(id) || Infinity,fitted.fontSize));
    state.labelStates.set(unit.id,{truncated:fitted.truncated || shortened,fontSize:fitted.fontSize,ocr:isOCR});
  }
  function prepareFigurePage(page) {
    if (!pageFigureUnits.has(page)) return;
    if (!translatedPages.has(page)) {
      const state=cloneOriginal(page);if (!state) return;
      for (const unit of pageFigureUnits.get(page)) insertLabel(state,unit);
      translatedPages.set(page,state);
    }
    translatedPages.get(page).touched=Date.now();
    updateFigureReferences(page,true);
    if (!printing && translatedPages.size>10) {
      const candidates=[...translatedPages].filter(([p])=>!visiblePages.has(p) && p!==currentPage).sort((a,b)=>a[1].touched-b[1].touched);
      while(translatedPages.size>10 && candidates.length) { const [p,state]=candidates.shift();state.copy.remove();translatedPages.delete(p); }
    }
  }
  function updateFigureReferences(page,prepared=false) {
    const useJapanese=figureLanguage==="ja" && mode!=="en";
    if (useJapanese && !prepared && pageFigureUnits.has(page)) { prepareFigurePage(page);return; }
    const section=pages.get(page);if (!section) return;
    for (const figure of section.querySelectorAll(".bilingual-figure, .flow-figure-wrap")) {
      const svg=figure.querySelector("svg.figure-svg, svg.flow-figure");
      const use=svg?.querySelector(":scope > use");if (!use) continue;
      const id=figure.dataset.figureId || svg.dataset.itemId || figure.id;
      const state=translatedPages.get(page);
      const translated=useJapanese && state && state.minFonts.has(id);
      const href="#"+(translated ? "ja-source-svg-" : "source-svg-")+String(page).padStart(4,"0");
      use.setAttribute("href",href);use.setAttributeNS(XLINK,"xlink:href",href);
      const crop=String(svg.getAttribute("viewBox") || "").split(/[ ,]+/).map(Number);
      svg.style.minWidth=translated ? Math.ceil(crop[2]*12/state.minFonts.get(id))+"px" : "";
      figure.dataset.figureLanguage=translated ? "ja" : "en";
      const label=figure.querySelector(".figure-language-label");if (label) label.textContent=translated ? "図内：日本語" : "図内：英語原文";
    }
  }
  function invalidateTranslationPage(page) {
    const state=translatedPages.get(page);if(state) state.copy.remove();translatedPages.delete(page);
    if (visiblePages.has(page) || page===currentPage) updateFigureReferences(page);
  }

  function setReferencePage(value) {
    referencePage=Math.max(1,Math.min(pageCount,Math.round(Number(value)||1)));
    refInput.value=String(referencePage);
    document.getElementById("reference-caption").textContent=pageDescription(referencePage);
    if (!referenceOpen) return;
    const host=document.getElementById("reference-content");
    if (referenceTab==="pdf") {
      const url=getPdfUrl();if (!url) { host.replaceChildren(create("p",{},"元PDFのデータがありません。原本配置の表示で内容を確認できます。"));return; }
      let frame=host.querySelector("iframe");
      if (!frame) { frame=create("iframe",{title:"元PDFのページ","data-reader-runtime":"true"});host.replaceChildren(frame); }
      frame.src=url+"#page="+referencePage+"&view=FitH&toolbar=1";
    } else {
      const source=getSource(referencePage);if(!source) return;
      const svg=newSvg("svg",{viewBox:source.getAttribute("viewBox"),class:"reference-original-svg",role:"img","aria-label":"英語原本の配置、PDF "+referencePage});
      const use=newSvg("use",{href:"#"+source.id,width:source.getAttribute("width"),height:source.getAttribute("height")});
      use.setAttributeNS(XLINK,"xlink:href","#"+source.id);svg.append(use);host.replaceChildren(svg);
      const selected=units.get(currentUnit);
      const selectedBox=selected && unionBoxes((selected.source_ids || []).map(id=>records.get(id)).filter(r=>r && Number(r.page)===referencePage).map(r=>r.bbox));
      if(selectedBox)svg.append(newSvg("rect",{x:selectedBox[0]-1,y:selectedBox[1]-1,width:selectedBox[2]-selectedBox[0]+2,height:selectedBox[3]-selectedBox[1]+2,fill:"#e9bd56","fill-opacity":.16,stroke:"#bb8a24","stroke-width":1,"vector-effect":"non-scaling-stroke",class:"reference-unit-highlight"}));
    }
  }
  function openReferencePanel(tab="svg") {
    referenceTab=tab==="pdf" ? "pdf" : "svg";
    if (!referenceOpen && followReference) referencePage=currentPage;
    referenceOpen=true;keepReadingPosition(()=>{ui.reference.hidden=false;document.body.dataset.referenceOpen="true";});
    for (const button of ui.reference.querySelectorAll('[role="tab"]')) button.setAttribute("aria-selected",String(button.dataset.readerAction==="reference-"+referenceTab));
    setReferencePage(referencePage);
  }
  function closeReference() {
    referenceOpen=false;keepReadingPosition(()=>{ui.reference.hidden=true;document.body.dataset.referenceOpen="false";});
    document.getElementById("reference-content").replaceChildren();
  }
  function getPdfUrl() {
    if (pdfUrl) return pdfUrl;
    const element=document.getElementById("source-pdf-data");if (!element) return null;
    const encoded=element.textContent.replace(/\s/g,"");
    const chunks=[], step=1024*1024;
    for(let i=0;i<encoded.length;i+=step) {const raw=global.atob(encoded.slice(i,i+step));const bytes=new Uint8Array(raw.length);for(let j=0;j<raw.length;j++) bytes[j]=raw.charCodeAt(j);chunks.push(bytes);}
    pdfUrl=URL.createObjectURL(new Blob(chunks,{type:"application/pdf"}));
    return pdfUrl;
  }
  function downloadUrl(url,name,revoke=false) {
    const a=create("a",{href:url,download:name,"data-reader-runtime":"true"});document.body.append(a);a.click();a.remove();
    if(revoke)setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  function downloadBlob(blob,name) { downloadUrl(URL.createObjectURL(blob),name,true); }

  function showUnitDetails(id) {
    const unit=units.get(id);if(!unit) return;
    const head=create("div",{class:"dialog-heading"});head.append(create("h2",{},"訳文と原文"),create("button",{"data-reader-action":"unit-close","aria-label":"閉じる"},"×"));
    const location=create("p",{class:"unit-location"},unitPageDescription(unit));
    const ja=create("div",{class:"detail-ja",lang:"ja"},getText(id));
    const en=create("div",{class:"detail-en",lang:"en"},sourceText(unit));
    const controls=create("div",{class:"unit-detail-actions"});
    controls.append(create("button",{"data-reader-action":"compare-unit","data-unit-id":id},"元の位置を確認"));
    if(unitElements.has(id)) controls.append(create("button",{"data-reader-action":"jump-unit","data-unit-id":id},"本文・ラベル一覧へ"));
    ui.detail.replaceChildren(head,location,create("h3",{},"日本語"),ja,create("h3",{},"英語原文"),en);
    if(unit.source_correction) {
      const correction=create("details",{class:"unit-review-details"});
      correction.append(create("summary",{},"原PDFとの照合で訂正した転記"),create("p",{},unit.source_correction.note_ja),create("p",{lang:"en"},"訂正前の転記: "+unit.source_en));
      ui.detail.append(correction);
    }
    if(unit.uncertain || (unit.source_ids || []).some(id=>records.get(id)?.uncertain)) ui.detail.append(create("p",{class:"source-uncertain-note"},"元画像の文字に判読未確定の箇所があります。原画像も合わせて確認できます。"));
    const notes=Array.isArray(unit.notes) ? unit.notes.join("\n") : unit.notes;
    if(notes) {
      const details=create("details",{class:"unit-review-details"});details.append(create("summary",{},"翻訳上の注記"));
      const displayNotes=String(notes).replace(/\bu\d{4}-\d+\b/g,id=>units.has(id) ? "PDF "+units.get(id).page+"の対応箇所" : "対応箇所");
      details.append(create("p",{class:"unit-review-note"},displayNotes));ui.detail.append(details);
    }
    ui.detail.append(controls);openDialog(ui.detail);selectUnit(id);
  }
  function termEntries() { return Array.isArray(data.glossary) ? data.glossary : data.glossary?.terms || data.glossary?.entries || []; }
  const relationshipLabels={subtype_of:"上位の型",component_of:"構成要素として属する",part_of:"部分として属する",grouped_under:"分類上の所属",instance_of:"具体例の型",catalog_kind_of:"カタログ上の上位分類",specialization_of:"特殊化元",generalization_of:"一般化の対象",distinct_from:"区別する概念",contrasts_with:"対照する概念",has_component:"構成要素",construct_of:"構成概念として属する",component_used_by:"利用するモデル",combines:"組み合わせる要素",defines_types_used_by:"定義した型の利用先",contains_instances_defined_by:"含まれる実体の定義元",uses:"利用する概念",maps_to:"対応先",realizes:"具体化する概念",defines:"定義する概念",partial_model_of:"部分モデルの対象",implements:"実装する概念"};
  const categoryLabels={proper_methodology:"固有の方法論",proper_notation:"固有の表記法",proper_language:"固有の言語",proper_architecture:"固有のアーキテクチャ",proper_system:"固有のシステム",proper_product:"製品名",proper_technology:"固有の技術",model:"モデル",model_group:"モデルの分類",knowledge_category:"知識の分類",knowledge_group:"知識の構成",knowledge_concept:"知識に関する概念",knowledge_role:"知識ロール",knowledge_role_type:"知識ロールの種類",domain_construct:"領域知識の構成概念",domain_model:"領域モデル",domain_schema_type:"領域スキーマの種類",domain_instance:"領域の実体",type_relation:"型の関係",type_constraint:"型の制約",constraint:"制約",rule_component:"規則の構成要素",task_type:"タスク型",analytic_task_type:"分析的タスク型",synthetic_task_type:"総合的タスク型",task_construct:"タスクの構成概念",inference_name:"推論名",inference_construct:"推論の構成概念",transfer_function_type:"情報転送機能の種類",method_name:"手法名",reasoning_method:"推論の手法",functional_construct:"機能の構成概念",problem_solving_construct:"問題解決の構成概念",communication_construct:"コミュニケーションの構成概念",design_construct:"設計の構成概念",implementation_construct:"実装の構成概念",context_construct:"文脈の構成概念",case_concept:"事例固有の概念",management_construct:"管理の構成概念",management_activity:"管理活動",knowledge_activity:"知識に関する活動",knowledge_engineering_activity:"知識工学の活動",elicitation_technique:"知識獲得の技法",construction_stage:"構築段階",quality_activity:"品質確認の活動",person_role:"人の役割",agent_characteristic:"エージェントの特性",knowledge_characteristic:"知識の特性",role_concept:"ロールに関する概念",meta_concept:"メタ概念",system_type:"システムの種類",specification:"仕様",reusable_component:"再利用可能な構成要素",software_concept:"ソフトウェアの概念",discipline:"学問・専門分野",activity:"活動",principle:"原則",mapping:"対応関係",assessment_construct:"判定の構成概念",diagnostic_construct:"診断の構成概念",analysis_level:"分析の水準",explanation:"説明",documentation:"文書化",design_implementation:"設計・実装"};
  Object.assign(relationshipLabels,data.glossary?.relationship_labels || {});
  Object.assign(categoryLabels,data.glossary?.category_labels || {});
  function termTitle(value) {
    const match=termEntries().find(t=>[t.id,t.en,t.english,t.term].some(v=>v && normalizeQuery(v)===normalizeQuery(value)));
    return match ? `${match.ja || ""}（${match.en || match.english || match.term || value}）` : String(value || "");
  }
  function renderGlossary() {
    const query=normalizeQuery(document.getElementById("glossary-search").value), host=document.getElementById("glossary-results");
    const entries=termEntries().filter(t=>normalizeQuery([t.en,t.english,t.term,t.ja,t.definition_ja,t.definition,...(t.contextual_definitions || []).map(d=>d.definition_ja)].join(" ")).includes(query));
    const fragment=document.createDocumentFragment();
    fragment.append(create("p",{class:"results-count"},`${entries.length}件`));
    for(const term of entries) {
      const article=create("article",{class:"glossary-entry"}), title=create("h3",{},term.ja || term.translation || "");
      title.append(create("small",{},term.en || term.english || term.term || term.id || ""));article.append(title);
      const definition=term.definition_ja || term.definition;if(definition)article.append(create("p",{},definition));
      for(const contextual of term.contextual_definitions || []) {
        const detail=create("details",{class:"term-context"});
        const pages=contextual.source_pdf_pages || [];
        detail.append(create("summary",{},"使用箇所ごとの説明"+(pages.length ? "（PDF "+pages.join("・")+"）" : "")),create("p",{},contextual.definition_ja));
        article.append(detail);
      }
      const category=term.conceptual_category || term.category;
      if(categoryLabels[category])article.append(create("p",{class:"term-category"},categoryLabels[category]));
      const relations=term.relations || (term.parent ? [{type:"上位概念",target:term.parent}] : []);
      if(Array.isArray(relations) && relations.length) {
        const related=create("div",{class:"term-relations"});
        for(const relation of relations) {
          const target=typeof relation==="string" ? relation : relation.target_en || relation.target || relation.concept || relation.label;
          if(!target)continue;
          const label=typeof relation==="string" ? "関連概念" : relationshipLabels[relation.type || relation.relation] || "関連概念";
          related.append(create("button",{"data-reader-action":"glossary-term","data-term":target},`${label}：${termTitle(target)}`));
          for(const note of term.relation_scope_notes || []) {
            if(note.type===relation.type && normalizeQuery(note.target_en || note.target)===normalizeQuery(target))related.append(create("p",{class:"term-scope"},note.scope));
          }
        }
        article.append(related);
      }
      const children=termEntries().filter(t=>(t.relations || []).some(r=>r.type==="subtype_of" && normalizeQuery(r.target_en || r.target)===normalizeQuery(term.en || term.english || term.term)));
      if(children.length) {
        const subtypes=create("div",{class:"term-relations"});
        for(const child of children)subtypes.append(create("button",{"data-reader-action":"glossary-term","data-term":child.en || child.english || child.term},"下位の型："+termTitle(child.en || child.english || child.term)));
        article.append(subtypes);
      }
      const refs=term.source_pdf_pages || term.pages || [];
      if(Array.isArray(refs)) for(const p of refs.slice(0,8))article.append(create("button",{"data-reader-action":"glossary-page","data-page":p},"PDF "+p));
      fragment.append(article);
    }
    host.replaceChildren(fragment);
  }

  const searchCorpus=data.units.map(unit=>({id:unit.id,page:Number(unit.page),en:normalizeQuery(sourceText(unit)),ja:normalizeQuery(translatedText(unit))}));
  function runSearch() {
    const query=normalizeQuery(searchInput.value);
    if(!query){searchResults=[];ui.searchPanel.hidden=true;return;}
    searchResults=searchCorpus.filter(item=>item.en.includes(query) || normalizeQuery(getText(item.id)).includes(query));searchIndex=-1;
    const header=create("div",{class:"search-results-heading"});header.append(create("strong",{},`検索結果 ${searchResults.length}件`),create("button",{"data-reader-action":"search-close","aria-label":"検索結果を閉じる"},"×"));
    const list=create("ol");
    for(const item of searchResults.slice(0,100)) {
      const unit=units.get(item.id), li=create("li"),button=create("button",{"data-reader-action":"search-result","data-unit-id":item.id});
      button.append(create("small",{},unitPageDescription(unit)),create("span",{},getText(item.id).slice(0,115) || sourceText(unit).slice(0,160)));li.append(button);list.append(li);
    }
    ui.searchPanel.replaceChildren(header,list);
    if(searchResults.length>100)ui.searchPanel.append(create("p",{},"一覧は先頭100件です。「次へ」で全件を順に移動できます。"));
    ui.searchPanel.hidden=false;
  }
  function nextSearch() {
    if(!searchResults.length)runSearch();
    if(!searchResults.length)return;
    searchIndex=(searchIndex+1)%searchResults.length;selectUnit(searchResults[searchIndex].id,{scroll:true});
    announce(`検索結果 ${searchIndex+1} / ${searchResults.length}`);
  }

  function refreshReadingGroups(changedId) {
    for(const group of document.querySelectorAll("[data-reading-group]")) {
      const definition=readingGroups.get(group.dataset.readingGroup);
      if(!definition || (changedId && !(definition.group_unit_ids || definition.ids).includes(changedId)))continue;
      const value=displaySegmentText(definition,units,"ja",getText),target=group.querySelector(".flow-ja");
      if(!target)continue;
      let labels;
      if(group.dataset.groupKind==="inference-catalog")labels=["処理内容：","例：","静的知識：","典型的なタスク型：","使用されるテンプレート：","制御上の振る舞い：","計算手法：","備考："];
      else if(group.dataset.groupKind==="task-characterization")labels=["目標　","典型例　","用語　","入力　","出力　","特徴　","出典　"];
      else {target.textContent=value;continue;}
      const positions=labels.map(label=>({label,index:value.indexOf(label)})).filter(p=>p.index>=0).sort((a,b)=>a.index-b.index);
      const fragment=document.createDocumentFragment();let cursor=0;
      for(const part of positions) {
        fragment.append(document.createTextNode(value.slice(cursor,part.index)),create("strong",{class:"catalog-field"},part.label));
        cursor=part.index+part.label.length;
      }
      fragment.append(document.createTextNode(value.slice(cursor)));target.replaceChildren(fragment);
    }
  }
  function applyTranslation(id,value) {
    const unit=units.get(id);if(!unit || unit.protected)return false;
    value=String(value);
    if(value===translatedText(unit))changes.delete(id);else changes.set(id,value);
    const element=unitElements.get(id)?.querySelector(".unit-ja");
    if(element && element.textContent!==value)element.textContent=value;
    if(unit.kind==="index_entry" && !editing)renderIndexLinks(element,value,unit);
    unitElements.get(id)?.classList.toggle("is-user-edited",changes.has(id));
    refreshReadingGroups(id);
    if(figureId(unit))invalidateTranslationPage(Number(unit.page));
    unsaved=!bootstrapping;status();return true;
  }
  function flushEditors() {
    for(const [id,element] of unitElements) {
      const target=element.querySelector('.unit-ja[contenteditable="true"]');
      if(target && target.textContent!==getText(id))applyTranslation(id,target.textContent);
    }
  }
  function setEditing(value) {
    flushEditors();editing=Boolean(value);document.body.dataset.editing=String(editing);
    for(const details of document.querySelectorAll(".flow-unit-details")) {
      if(editing && !details.open) {details.open=true;details.dataset.editOpened="true";}
      else if(!editing && details.dataset.editOpened) {details.open=false;delete details.dataset.editOpened;}
    }
    for(const [id,element] of unitElements) {
      const target=element.querySelector(".unit-ja");if(!target)continue;
      target.contentEditable=String(editing && !units.get(id)?.protected);target.spellcheck=false;
      if(units.get(id)?.kind==="index_entry") {
        if(editing)target.textContent=getText(id);else renderIndexLinks(target,getText(id),units.get(id));
      }
    }
    const button=ui.toolbar.querySelector('[data-reader-action="edit-toggle"]');button.setAttribute("aria-pressed",String(editing));button.textContent=editing ? "編集を終了" : "訳文を編集";
  }
  function translationExport() {
    flushEditors();
    return {format:FORMAT,source_sha256:data.source_sha256,units:data.units.map(u=>({id:u.id,page:u.page,source_ids:u.source_ids || [],en:sourceText(u),ja:getText(u.id),review_status:changes.has(u.id) ? "user_edited" : u.review_status || null}))};
  }
  function exportJson() { downloadBlob(new Blob([JSON.stringify(translationExport(),null,2)],{type:"application/json;charset=utf-8"}),"ck-book-ja-translations.json");unsaved=false;announce("日本語訳のJSONを保存しました。"); }
  async function importJson(file) {
    if(!file)return;
    try {
      if(file.size>30*1024*1024)throw new Error("この読み込み欄は翻訳JSON用です。ファイルが大きすぎます。");
      const accepted=validateImport(JSON.parse(await file.text()),data);flushEditors();
      let count=0;
      for(const [id,value] of accepted){if(getText(id)!==value && applyTranslation(id,value))count++;if(count && count%200===0)await new Promise(resolve=>requestAnimationFrame(resolve));}
      announce(`${count}件の訳文を反映しました。HTMLまたはJSONを保存すると変更を残せます。`);
    } catch(error){announce(error.message || "JSONを読み込めませんでした。",true);} finally{ui.upload.value="";}
  }
  function currentState() { return {page:currentPage,unit:currentUnit,mode,figure_language:figureLanguage,zoom,reference_open:referenceOpen,reference_tab:referenceTab,reference_page:referencePage,follow_reference:followReference}; }
  function renderIndexLinks(element,value,unit) {
    if(!element)return;
    const fragment=document.createDocumentFragment();let cursor=0;
    for(const match of indexReferences(value,!!unit?.index_continuation_of)) {
      fragment.append(document.createTextNode(value.slice(cursor,match.index)));
      const label=match.label,page=data.printed_page_targets?.[label] || (/^\d+$/.test(label) && Number(label)>=1 && Number(label)<=455 ? Number(label)+17 : Object.keys(data.page_labels || {}).find(p=>data.page_labels[p]===label));
      fragment.append(page ? create("a",{href:"#page-"+String(page).padStart(4,"0"),"data-reader-action":"index-page","data-page":page,title:`原本 ${label} · PDF ${page}`},label) : document.createTextNode(label));
      cursor=match.index+label.length;
    }
    fragment.append(document.createTextNode(value.slice(cursor)));element.replaceChildren(fragment);
  }
  function exportHtml() {
    flushEditors();
    const copy=document.documentElement.cloneNode(true);
    copy.querySelectorAll('[data-reader-runtime="true"]').forEach(e=>e.remove());
    copy.querySelector("#reference-content")?.replaceChildren();
    copy.querySelector("#reader-search-results")?.replaceChildren();
    copy.querySelector("#reader-search-results")?.setAttribute("hidden","");
    copy.querySelectorAll("dialog[open]").forEach(e=>e.removeAttribute("open"));
    copy.querySelectorAll('[contenteditable="true"]').forEach(e=>e.setAttribute("contenteditable","false"));
    const editButton=copy.querySelector('[data-reader-action="edit-toggle"]');
    if(editButton){editButton.setAttribute("aria-pressed","false");editButton.textContent="訳文を編集";}
    const savedSearch=copy.querySelector("#reader-search");if(savedSearch){savedSearch.value="";savedSearch.setAttribute("value","");}
    copy.querySelectorAll(".translation-unit.is-selected").forEach(e=>e.classList.remove("is-selected"));
    copy.querySelectorAll("svg.figure-svg, svg.flow-figure").forEach(svg=>{
      const use=svg.querySelector(":scope > use");if(!use)return;
      const page=Number(svg.dataset.page || svg.closest("[data-page]")?.dataset.page);
      if(!page)return;const href="#source-svg-"+String(page).padStart(4,"0");use.setAttribute("href",href);use.setAttributeNS(XLINK,"xlink:href",href);svg.style.minWidth="";
    });
    const saved={...data,units:data.units.map(u=>{
      const item={...u,ja:getText(u.id),review_status:changes.has(u.id) ? "user_edited" : u.review_status};
      if(changes.has(u.id))delete item.ja_short;
      if(u.kind==="index_entry")renderIndexLinks(copy.querySelector(`.translation-unit[data-unit-id="${u.id}"] .unit-ja`),item.ja,u);
      return item;
    })};
    copy.querySelector("#translation-data").textContent=JSON.stringify(saved).replace(/</g,"\\u003c");
    copy.querySelector("#reader-state")?.remove();
    const state=create("script",{id:"reader-state",type:"application/json"});state.textContent=JSON.stringify(currentState());copy.querySelector("body").append(state);
    copy.querySelector("body").dataset.editing="false";
    downloadBlob(new Blob(["<!doctype html>\n"+copy.outerHTML],{type:"text/html;charset=utf-8"}),"ck-book-ja-integrated.html");unsaved=false;announce("日本語訳・英語原文・元PDFを含むHTMLを保存しました。");
  }

  document.addEventListener("click",event=>{
    const label=event.target.closest?.("[data-ja-unit]");if(label){showUnitDetails(label.dataset.jaUnit);return;}
    const clickedFigure=event.target.closest?.("svg.figure-svg, svg.flow-figure");
    if(clickedFigure && figureLanguage==="ja" && mode!=="en") {
      const wrapper=clickedFigure.closest(".bilingual-figure, .flow-figure-wrap");
      const id=wrapper?.dataset.figureId || clickedFigure.dataset.itemId || wrapper?.id;
      try {
        const point=clickedFigure.createSVGPoint();point.x=event.clientX;point.y=event.clientY;
        const local=point.matrixTransform(clickedFigure.getScreenCTM().inverse());
        const matching=(figureUnits.get(id) || []).map(u=>[u,getUnitBox(u)]).filter(([,b])=>b && local.x>=b[0] && local.x<=b[2] && local.y>=b[1] && local.y<=b[3]).sort((a,b)=>(a[1][2]-a[1][0])*(a[1][3]-a[1][1])-(b[1][2]-b[1][0])*(b[1][3]-b[1][1]));
        if(matching.length){showUnitDetails(matching[0][0].id);return;}
      }catch(_){/* The full bilingual label table remains available without SVG hit testing. */}
    }
    const button=event.target.closest?.("[data-reader-action]");
    if(!button){const unit=event.target.closest?.(".translation-unit[data-unit-id]");if(unit)selectUnit(unit.dataset.unitId);return;}
    const action=button.dataset.readerAction;
    if(action.startsWith("mode-"))setMode(action.slice(5));
    else if(action==="previous")selectPage(currentPage-1,{scroll:true});
    else if(action==="next")selectPage(currentPage+1,{scroll:true});
    else if(action==="index-page"){event.preventDefault();if(!editing)selectPage(Number(button.dataset.page),{scroll:true});}
    else if(action==="reference-svg" || action==="reference-pdf")openReferencePanel(action.slice(10));
    else if(action==="reference-close")closeReference();
    else if(action==="reference-previous" || action==="reference-next"){followReference=false;document.getElementById("reference-follow").checked=false;setReferencePage(referencePage+(action.endsWith("next") ? 1:-1));}
    else if(action==="jump-reference")selectPage(referencePage,{scroll:true,reference:false});
    else if(action==="compare-unit"){closeDialog(ui.detail);selectUnit(button.dataset.unitId,{openReference:true});}
    else if(action==="jump-unit"){closeDialog(ui.detail);selectUnit(button.dataset.unitId,{scroll:true});}
    else if(action==="unit-details")showUnitDetails(button.dataset.unitId);
    else if(action==="unit-close")closeDialog(ui.detail);
    else if(action==="pdf-new-window"){const url=getPdfUrl();if(url)global.open(url+"#page="+referencePage,"_blank","noopener");}
    else if(action==="download-pdf"){const url=getPdfUrl();if(url)downloadUrl(url,"ck-book-original.pdf");}
    else if(action==="search-next")nextSearch();
    else if(action==="search-close")ui.searchPanel.hidden=true;
    else if(action==="search-result"){searchIndex=searchResults.findIndex(r=>r.id===button.dataset.unitId);ui.searchPanel.hidden=true;selectUnit(button.dataset.unitId,{scroll:true});}
    else if(action==="glossary"){renderGlossary();openDialog(ui.glossary);document.getElementById("glossary-search").focus();}
    else if(action==="glossary-close")closeDialog(ui.glossary);
    else if(action==="glossary-term"){document.getElementById("glossary-search").value=button.dataset.term;renderGlossary();document.getElementById("glossary-results").scrollIntoView({block:"start"});}
    else if(action==="glossary-page"){closeDialog(ui.glossary);referencePage=Number(button.dataset.page);followReference=false;document.getElementById("reference-follow").checked=false;openReferencePanel("svg");}
    else if(action==="edit-toggle")setEditing(!editing);
    else if(action==="export-json")exportJson();
    else if(action==="export-html")exportHtml();
    else if(action==="import-json")ui.upload.click();
  });
  document.addEventListener("keydown",event=>{
    const label=event.target.closest?.("[data-ja-unit]");if(label && (event.key==="Enter" || event.key===" ")){event.preventDefault();showUnitDetails(label.dataset.jaUnit);}
    if(event.key==="Escape")ui.searchPanel.hidden=true;
  });
  document.addEventListener("input",event=>{
    const editable=event.target.closest?.('.unit-ja[contenteditable="true"]');
    if(editable){const id=editable.closest("[data-unit-id]")?.dataset.unitId;if(id)applyTranslation(id,editable.textContent);}
  });
  pageInput.addEventListener("change",()=>selectPage(pageInput.value,{scroll:true}));
  refInput.addEventListener("change",()=>{followReference=false;document.getElementById("reference-follow").checked=false;setReferencePage(refInput.value);});
  document.getElementById("reference-follow").addEventListener("change",event=>{followReference=event.target.checked;if(followReference)setReferencePage(currentPage);});
  document.getElementById("reader-zoom").addEventListener("change",event=>setZoom(event.target.value));
  document.getElementById("reader-figure-language").addEventListener("change",event=>{figureLanguage=event.target.value==="en" ? "en":"ja";for(const page of visiblePages.size ? visiblePages:[currentPage])updateFigureReferences(page);});
  chapterSelect.addEventListener("change",()=>{const option=chapterSelect.selectedOptions[0];if(option?.dataset.page)selectPage(Number(option.dataset.page),{scroll:true});});
  searchInput.addEventListener("input",()=>{clearTimeout(searchTimer);searchTimer=setTimeout(runSearch,220);});
  document.getElementById("reader-search-form").addEventListener("submit",event=>{event.preventDefault();runSearch();nextSearch();});
  document.getElementById("glossary-search").addEventListener("input",renderGlossary);
  ui.upload.addEventListener("change",()=>importJson(ui.upload.files?.[0]));
  if(typeof ResizeObserver!=="undefined")new ResizeObserver(measureToolbar).observe(ui.toolbar);
  global.addEventListener("resize",measureToolbar,{passive:true});
  global.addEventListener("beforeunload",event=>{if(unsaved){event.preventDefault();event.returnValue="";}});
  global.addEventListener("pagehide",()=>{if(pdfUrl)URL.revokeObjectURL(pdfUrl);});
  if(typeof IntersectionObserver!=="undefined") {
    const visibility=new IntersectionObserver(entries=>{
      for(const entry of entries){const page=Number(entry.target.dataset.page);if(entry.isIntersecting){visiblePages.add(page);updateFigureReferences(page);}else visiblePages.delete(page);}
      if(Date.now()-lastScrollNavigation<600)return;
      const candidates=[...visiblePages].map(p=>[p,pages.get(p).getBoundingClientRect()]).filter(([,r])=>r.bottom>ui.toolbar.getBoundingClientRect().bottom+30).sort((a,b)=>a[1].top-b[1].top);
      if(candidates.length)selectPage(candidates[0][0]);
    },{rootMargin:"180px 0px 180px 0px",threshold:0});
    pageElements.forEach(p=>visibility.observe(p));
  }
  global.addEventListener("beforeprint",()=>{printing=true;if(figureLanguage==="ja" && mode!=="en")for(const page of pageFigureUnits.keys())prepareFigurePage(page);});
  global.addEventListener("afterprint",()=>{printing=false;prepareFigurePage(currentPage);});
  try {
    const saved=JSON.parse(document.getElementById("reader-state")?.textContent || "{}");
    if(saved.mode)mode=saved.mode;if(saved.figure_language)figureLanguage=saved.figure_language;if(saved.zoom)zoom=saved.zoom;
    if(pages.has(Number(saved.page)))currentPage=Number(saved.page);
    if(saved.reference_tab)referenceTab=saved.reference_tab;if(saved.reference_page)referencePage=saved.reference_page;
    followReference=saved.follow_reference!==false;
    document.getElementById("reference-follow").checked=followReference;
    document.getElementById("reader-figure-language").value=figureLanguage;
    setZoom(zoom);setMode(mode);selectPage(currentPage);
    if(saved.reference_open)openReferencePanel(referenceTab);
    if(units.has(saved.unit) && Number(units.get(saved.unit).page)===currentPage)selectUnit(saved.unit,{scroll:true});
    else if(pages.has(Number(saved.page)))selectPage(currentPage,{scroll:true});
  }catch(_){setMode("ja");selectPage(1);}
  if(document.fonts?.ready)document.fonts.ready.then(()=>{for(const page of [...translatedPages.keys()])invalidateTranslationPage(page);});
  measureToolbar();bootstrapping=false;
  global.CKBookReader={jumpToPage:p=>selectPage(p,{scroll:true}),jumpToUnit:id=>selectUnit(id,{scroll:true}),openReference:tab=>openReferencePanel(tab),setMode,getState:currentState,
    audit:()=>({units:units.size,displayed_units:unitElements.size,missing_unit_ids:[...units.keys()].filter(id=>!unitElements.has(id)),source_pages:[...pages.keys()].filter(p=>getSource(p)).length,translated_page_cache:translatedPages.size})};
})(typeof window!=="undefined" ? window : globalThis);
