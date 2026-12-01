/* Offline viewer and translation editor. No network requests or persistent browser storage. */
(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const XML_NS = "http://www.w3.org/XML/1998/namespace";
  const FORMAT = "ck-book-translation-v1";
  const STATE_FORMAT = "ck-book-editor-state-v1";
  const JAPANESE_FALLBACK = '"Noto Sans CJK JP", "Noto Sans JP", "Yu Gothic", Meiryo, sans-serif';
  const dataElement = document.getElementById("book-data");
  if (!dataElement) return;

  let book;
  try { book = JSON.parse(dataElement.textContent); } catch (_) { return; }
  if (!book || !Array.isArray(book.records)) return;

  const records = new Map();
  const pageRecords = new Map();
  for (const item of book.records) {
    if (!item || typeof item.id !== "string" || typeof item.source_text !== "string") continue;
    if (records.has(item.id)) continue;
    records.set(item.id, item);
    if (!pageRecords.has(Number(item.page))) pageRecords.set(Number(item.page), []);
    pageRecords.get(Number(item.page)).push(item);
  }
  const sections = [...document.querySelectorAll(".book-page[data-page]")];
  const sectionsByPage = new Map(sections.map(element => [Number(element.dataset.page), element]));
  const totalPages = Number(book.pages) || sections.length;
  const changes = new Map();
  const originals = new Map();
  const editors = new Map();
  const pendingEditors = new Set();
  let selectedPage = 1;
  let activePanel = null;
  let observerTimer = 0;
  let currentZoom = 1;
  let currentView = document.body.dataset.view === "source" ? "source" : "reading";
  let composing = false;
  let busy = false;
  let lastMessage = "";
  let lastMessageIsError = false;

  function getText(id) {
    return changes.has(id) ? changes.get(id) : records.get(id).source_text;
  }

  function getEditor(id) {
    if (editors.has(id)) return editors.get(id);
    const record = records.get(id);
    const section = record && sectionsByPage.get(Number(record.page));
    if (!section) return null;
    for (const element of section.querySelectorAll(".editable[data-target]")) {
      editors.set(element.dataset.target, element);
    }
    return editors.get(id) || null;
  }

  function createToolbar() {
    let toolbar = document.getElementById("book-toolbar");
    if (toolbar) return toolbar;
    toolbar = document.createElement("nav");
    toolbar.id = "book-toolbar";
    toolbar.setAttribute("aria-label", "ページと翻訳の操作");
    toolbar.setAttribute("translate", "no");
    // This is a fixed, local interface template. Document strings are never inserted as markup.
    toolbar.innerHTML = '<div class="toolbar-controls">' +
      '<div class="toolbar-group view-controls" role="group" aria-label="表示方法">' +
      '<button type="button" data-action="reading-view" aria-pressed="true">読みやすい表示</button>' +
      '<button type="button" data-action="source-view" aria-pressed="false">原本レイアウト</button></div>' +
      '<div class="toolbar-group"><button type="button" data-action="previous" title="前のページへ">前へ</button>' +
      '<label>PDFページ <input id="book-page-number" type="number" min="1" value="1" inputmode="numeric"></label>' +
      '<span id="book-page-total"></span><button type="button" data-action="next" title="次のページへ">次へ</button></div>' +
      '<div class="toolbar-group"><label>文字・図 <select id="book-zoom">' +
      '<option value="0.8">80%</option><option value="1" selected>100%</option><option value="1.2">120%</option>' +
      '<option value="1.5">150%</option><option value="2">200%</option></select></label></div>' +
      '<details class="toolbar-tools"><summary>翻訳・保存</summary><div class="toolbar-tools-content">' +
      '<div class="toolbar-group">' +
      '<button type="button" data-action="toggle-editor" aria-expanded="false">このページの翻訳・編集</button>' +
      '<button type="button" data-action="reset-page">このページを原文に戻す</button></div>' +
      '<div class="toolbar-group"><button type="button" data-action="export-json">JSONを書き出す</button>' +
      '<button type="button" data-action="import-json">JSONを読み込む</button>' +
      '<button type="button" data-action="export-html">編集後のHTMLを保存</button></div>' +
      '<p class="toolbar-note">本文は画面幅に合わせて折り返します。翻訳用テキストを編集すると本文と原本表示に反映されます。図中と原本表示の訳文は元の幅に収めます。変更を残すにはJSONまたはHTMLを保存してください。</p>' +
      '</div></details></div><output id="book-status" role="status" aria-live="polite"></output>';
    document.body.prepend(toolbar);
    return toolbar;
  }

  const toolbar = createToolbar();
  toolbar.setAttribute("translate", "no");
  const pageInput = document.getElementById("book-page-number");
  const pageTotal = document.getElementById("book-page-total");
  const zoomSelect = document.getElementById("book-zoom");
  const statusElement = document.getElementById("book-status");
  if (pageInput) pageInput.max = String(totalPages);
  if (pageTotal) pageTotal.textContent = `/ ${totalPages}`;

  const uploadInput = document.createElement("input");
  uploadInput.type = "file";
  uploadInput.accept = ".json,application/json";
  uploadInput.hidden = true;
  uploadInput.dataset.viewerTemporary = "true";
  toolbar.append(uploadInput);

  function showStatus(message = "", error = false) {
    lastMessage = message;
    lastMessageIsError = error;
    if (statusElement) {
      const summary = `PDF ${selectedPage} / ${totalPages}　変更 ${changes.size}件`;
      statusElement.textContent = message ? `${summary}　${message}` : summary;
      statusElement.classList.toggle("is-error", error);
    }
    const previous = toolbar.querySelector('[data-action="previous"]');
    const next = toolbar.querySelector('[data-action="next"]');
    if (previous) previous.disabled = selectedPage <= 1;
    if (next) next.disabled = selectedPage >= totalPages;
    const editButton = toolbar.querySelector('[data-action="toggle-editor"]');
    const panel = sectionsByPage.get(selectedPage)?.querySelector(".translation-panel");
    if (editButton) editButton.setAttribute("aria-expanded", String(Boolean(panel?.open)));
  }

  function measureToolbar() {
    document.documentElement.style.setProperty("--toolbar-height", `${Math.ceil(toolbar.getBoundingClientRect().height + 12)}px`);
  }
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(measureToolbar).observe(toolbar);
  window.addEventListener("resize", measureToolbar, { passive: true });

  for (const section of sections) {
    const svg = section.querySelector("svg.page-svg");
    if (svg) svg.setAttribute("translate", "no");
    const width = svg?.viewBox?.baseVal?.width || Number(svg?.getAttribute("width")) || 612;
    const height = svg?.viewBox?.baseVal?.height || Number(svg?.getAttribute("height")) || 792;
    section.style.setProperty("--page-width", `${width}px`);
    section.style.setProperty("--source-page-height", `${height + 45}px`);
    section.style.containIntrinsicSize = "";
    const header = section.querySelector(":scope > header");
    if (header) header.setAttribute("translate", "no");
    const summary = section.querySelector(".translation-panel > summary");
    if (summary) summary.setAttribute("translate", "no");
    const flow = section.querySelector(".flow-content");
    if (flow) flow.setAttribute("translate", "yes");
  }

  function setView(value, { scroll = false } = {}) {
    currentView = value === "source" ? "source" : "reading";
    document.body.dataset.view = currentView;
    for (const section of sections) {
      section.querySelector(".source-view")?.setAttribute("aria-hidden", String(currentView !== "source"));
      section.querySelector(".flow-content")?.setAttribute("aria-hidden", String(currentView !== "reading"));
    }
    for (const button of toolbar.querySelectorAll('[data-action="reading-view"], [data-action="source-view"]')) {
      button.setAttribute("aria-pressed", String(button.dataset.action === `${currentView}-view`));
    }
    if (scroll) sectionsByPage.get(selectedPage)?.scrollIntoView({ block: "start", behavior: "auto" });
    measureToolbar();
  }

  function syncFlowText(record, value) {
    if (record.kind === "symbol") return false;
    const section = sectionsByPage.get(Number(record.page));
    if (!section) return false;
    let changed = false;
    for (const element of section.querySelectorAll(".flow-text[data-source-id]")) {
      if (element.dataset.sourceId !== record.id) continue;
      if (element.textContent !== value) { element.textContent = value; changed = true; }
      element.classList.toggle("is-translated", value !== record.source_text);
    }
    return changed;
  }

  function snapshotElement(element) {
    return {
      tag: element.localName,
      attrs: [...element.attributes].map(attr => [attr.name, attr.value]),
      children: [...element.childNodes].map(node => node.nodeType === Node.TEXT_NODE
        ? { text: node.textContent }
        : node.nodeType === Node.ELEMENT_NODE ? snapshotElement(node) : null).filter(Boolean)
    };
  }

  function safeSnapshot(value, depth = 0) {
    if (!value || typeof value !== "object" || depth > 4) return false;
    if (Object.hasOwn(value, "text")) return typeof value.text === "string";
    if (!["text", "tspan", "textPath"].includes(value.tag) || !Array.isArray(value.attrs) || !Array.isArray(value.children)) return false;
    return value.attrs.every(pair => Array.isArray(pair) && pair.length === 2 &&
      typeof pair[0] === "string" && typeof pair[1] === "string" &&
      !/^on/i.test(pair[0]) && !/^(?:href|xlink:href)$/i.test(pair[0])) &&
      value.children.every(child => safeSnapshot(child, depth + 1));
  }

  function setAttribute(element, name, value) {
    if (name === "xml:space") element.setAttributeNS(XML_NS, name, value);
    else element.setAttribute(name, value);
  }

  function makeSnapshotNode(value) {
    if (Object.hasOwn(value, "text")) return document.createTextNode(value.text);
    const element = document.createElementNS(SVG_NS, value.tag);
    for (const [name, content] of value.attrs) setAttribute(element, name, content);
    for (const child of value.children) element.append(makeSnapshotNode(child));
    return element;
  }

  function restoreElement(element, snapshot) {
    for (const attribute of [...element.attributes]) element.removeAttribute(attribute.name);
    for (const [name, value] of snapshot.attrs) setAttribute(element, name, value);
    element.replaceChildren(...snapshot.children.map(makeSnapshotNode));
  }

  function firstCoordinate(value) {
    const first = String(value || "").trim().split(/[\s,]+/)[0];
    return first && Number.isFinite(Number(first)) ? first : null;
  }

  function rememberOriginal(record, target) {
    if (originals.has(record.id)) return originals.get(record.id);
    let width = 0;
    try { width = target.getBBox().width; } catch (_) { /* Page metadata is the fallback. */ }
    if (!(width > 0)) width = Math.max(0, Number(record.bbox?.[2]) - Number(record.bbox?.[0]));
    const original = { element: snapshotElement(target), width };
    originals.set(record.id, original);
    return original;
  }

  function applyNative(record, value) {
    const target = document.getElementById(record.id);
    if (!target || target.namespaceURI !== SVG_NS || target.localName !== "text") return false;
    const original = rememberOriginal(record, target);
    restoreElement(target, original.element);
    if (value === record.source_text) return true;
    const firstSpan = target.querySelector("tspan");
    const span = firstSpan ? firstSpan.cloneNode(false) : document.createElementNS(SVG_NS, "tspan");
    for (const axis of ["x", "y"]) {
      const coordinate = firstCoordinate(span.getAttribute(axis) || target.getAttribute(axis));
      if (coordinate !== null) span.setAttribute(axis, coordinate);
    }
    span.removeAttribute("dx");
    span.removeAttribute("dy");
    span.removeAttribute("rotate");
    span.removeAttribute("textLength");
    span.removeAttribute("lengthAdjust");
    span.textContent = value.replace(/\r?\n/g, " ");
    target.replaceChildren(span);
    if (original.width > 0 && value.length > 0) {
      target.setAttribute("textLength", String(original.width));
      target.setAttribute("lengthAdjust", "spacingAndGlyphs");
    }
    const family = target.getAttribute("font-family") || "serif";
    target.setAttribute("font-family", `${family}, ${JAPANESE_FALLBACK}`);
    target.setAttribute("data-translated", "true");
    target.setAttributeNS(XML_NS, "xml:space", "preserve");
    return true;
  }

  function findOverlay(record) {
    const element = document.getElementById(`${record.id}-translation-overlay`);
    return element?.getAttribute("data-translation-for") === record.id ? element : null;
  }

  function applyOcr(record, value) {
    findOverlay(record)?.remove();
    if (value === record.source_text) return true;
    const section = sectionsByPage.get(Number(record.page));
    const svg = section?.querySelector("svg.page-svg");
    if (!svg || !Array.isArray(record.bbox) || record.bbox.length !== 4) return false;
    const [x0, y0, x1, y1] = record.bbox.map(Number);
    if (![x0, y0, x1, y1].every(Number.isFinite) || x1 <= x0 || y1 <= y0) return false;
    const width = x1 - x0;
    const height = y1 - y0;
    const group = document.createElementNS(SVG_NS, "g");
    group.id = `${record.id}-translation-overlay`;
    group.setAttribute("class", "translation-overlay");
    group.setAttribute("data-translation-for", record.id);
    const cover = document.createElementNS(SVG_NS, "rect");
    cover.setAttribute("x", String(x0));
    cover.setAttribute("y", String(y0));
    cover.setAttribute("width", String(width));
    cover.setAttribute("height", String(height));
    const background = record.background_color || record.background;
    cover.setAttribute("fill", typeof background === "string" && /^#[0-9a-f]{3,8}$/i.test(background) ? background : "#fff");
    group.append(cover);
    if (value.length) {
      const text = document.createElementNS(SVG_NS, "text");
      const angle = Number(record.rotation) || 0;
      const vertical = Math.abs(Math.sin(angle * Math.PI / 180)) > .7;
      const fontSize = Number(record.font_size) > 0 ? Number(record.font_size) : Math.max(3, Math.min(14, height * .78));
      const suppliedOrigin = Array.isArray(record.origin) && record.origin.length === 2 && record.origin.every(value => Number.isFinite(Number(value)));
      const origin = suppliedOrigin ? record.origin.map(Number) : [x0, y1 - height * .17];
      text.setAttribute("x", String(origin[0]));
      text.setAttribute("y", String(origin[1]));
      text.setAttribute("font-family", JAPANESE_FALLBACK);
      text.setAttribute("font-size", String(fontSize));
      text.setAttribute("fill", "#000");
      text.setAttribute("textLength", String(vertical ? height : width));
      text.setAttribute("lengthAdjust", "spacingAndGlyphs");
      text.setAttributeNS(XML_NS, "xml:space", "preserve");
      if (angle) text.setAttribute("transform", `rotate(${angle} ${origin[0]} ${origin[1]})`);
      text.textContent = value.replace(/\r?\n/g, " ");
      group.append(text);
    }
    svg.append(group);
    return true;
  }

  function applyText(id, value, { syncEditor = true, quiet = false } = {}) {
    const record = records.get(id);
    if (!record || typeof value !== "string") return false;
    if (record.kind === "symbol") return value === record.source_text;
    if (getText(id) === value) return true;
    const section = sectionsByPage.get(Number(record.page));
    const savedVisibility = section?.style.contentVisibility;
    if (section) section.style.contentVisibility = "visible";
    const applied = record.kind === "ocr" ? applyOcr(record, value) : applyNative(record, value);
    if (section) section.style.contentVisibility = savedVisibility || "";
    if (!applied) return false;
    if (value === record.source_text) changes.delete(id);
    else changes.set(id, value);
    syncFlowText(record, value);
    const editor = getEditor(id);
    if (editor) {
      if (syncEditor && editor.textContent !== value) editor.textContent = value;
      editor.classList.toggle("is-modified", changes.has(id));
    }
    if (!quiet) showStatus();
    return true;
  }

  function preparePanel(panel) {
    for (const editor of panel.querySelectorAll(".editable[data-target]")) {
      const id = editor.dataset.target;
      const record = records.get(id);
      if (!record) { editor.contentEditable = "false"; continue; }
      editors.set(id, editor);
      editor.setAttribute("role", "textbox");
      editor.setAttribute("aria-multiline", "true");
      editor.setAttribute("aria-label", `PDF ${record.page}、${id}の翻訳用テキスト`);
      editor.setAttribute("spellcheck", "false");
      editor.setAttribute("translate", record.kind === "symbol" ? "no" : "yes");
      if (record.kind === "symbol") {
        editor.contentEditable = "false";
        editor.setAttribute("aria-readonly", "true");
        editor.title = "特殊記号は原文の形を保持します。";
      } else {
        editor.contentEditable = "true";
        editor.title = record.uncertain ? `画像内文字の確認が必要です。${record.note || ""}` : "原文に戻す場合は、元の文言を入力するか、このページを原文に戻す操作を使ってください。";
      }
      editor.dataset.uncertain = String(Boolean(record.uncertain));
      editor.classList.toggle("is-modified", changes.has(id));
    }
  }

  function queueEditor(element) {
    if (!element || !element.matches?.('.editable[data-target][contenteditable="true"]')) return;
    pendingEditors.add(element);
    window.clearTimeout(observerTimer);
    observerTimer = window.setTimeout(flushEditors, 80);
  }

  function flushEditors() {
    if (composing) return;
    window.clearTimeout(observerTimer);
    const pending = [...pendingEditors];
    pendingEditors.clear();
    let failed = 0;
    for (const editor of pending) {
      const value = editor.textContent;
      if (!applyText(editor.dataset.target, value, { syncEditor: false, quiet: true })) failed++;
    }
    if (pending.length) showStatus(failed ? `${failed}件はページに反映できませんでした。` : "", failed > 0);
  }

  function flushAllEditors() {
    // Capture visible reading-text changes before editor updates synchronize the
    // same source IDs. This also preserves a browser translator's plain text.
    const readingChanges = [];
    for (const element of document.querySelectorAll(".flow-text[data-source-id]")) {
      const record = records.get(element.dataset.sourceId);
      if (record && record.kind !== "symbol" && element.textContent !== getText(record.id)) {
        readingChanges.push([record.id, element.textContent]);
      }
    }
    flushEditors();
    // A one-time scan on explicit save/import catches a browser translator that
    // changed a non-active panel. Only the active panel is continuously observed.
    for (const editor of document.querySelectorAll(".editable[data-target]")) {
      const id = editor.dataset.target;
      const record = records.get(id);
      if (!record || record.kind === "symbol" || editor.textContent === getText(id)) continue;
      applyText(id, editor.textContent, { syncEditor: false, quiet: true });
    }
    for (const [id, value] of readingChanges) applyText(id, value, { quiet: true });
  }

  const panelObserver = new MutationObserver(mutations => {
    for (const mutation of mutations) {
      const element = mutation.target.nodeType === Node.ELEMENT_NODE ? mutation.target : mutation.target.parentElement;
      const editor = element?.closest(".editable[data-target]");
      if (editor) queueEditor(editor);
      else if (element && activePanel?.contains(element)) {
        for (const candidate of element.querySelectorAll(".editable[data-target]")) queueEditor(candidate);
      }
    }
  });

  function observePanel(panel) {
    flushEditors();
    panelObserver.disconnect();
    activePanel = panel?.open ? panel : null;
    if (!activePanel) return;
    preparePanel(activePanel);
    const list = activePanel.querySelector(".editor-list") || activePanel;
    panelObserver.observe(list, { subtree: true, childList: true, characterData: true });
    // Also catch browser translation performed while a different panel was active.
    for (const editor of activePanel.querySelectorAll('.editable[data-target][contenteditable="true"]')) {
      if (records.has(editor.dataset.target) && editor.textContent !== getText(editor.dataset.target)) queueEditor(editor);
    }
  }

  function selectPage(page, { scroll = false, observe = true } = {}) {
    const value = Math.max(1, Math.min(totalPages, Math.round(Number(page) || 1)));
    if (!sectionsByPage.has(value)) return;
    if (selectedPage !== value) sectionsByPage.get(selectedPage)?.classList.remove("is-current");
    selectedPage = value;
    const section = sectionsByPage.get(value);
    section.classList.add("is-current");
    if (pageInput && document.activeElement !== pageInput) pageInput.value = String(value);
    if (observe) observePanel(section.querySelector(".translation-panel"));
    if (scroll) section.scrollIntoView({ block: "start", behavior: "auto" });
    showStatus();
  }

  document.addEventListener("toggle", event => {
    const panel = event.target;
    if (!panel.matches?.(".translation-panel")) return;
    const section = panel.closest(".book-page");
    section?.classList.toggle("editing", panel.open);
    if (panel.open) selectPage(Number(section.dataset.page));
    else if (panel === activePanel) observePanel(null);
    showStatus();
  }, true);

  document.addEventListener("focusin", event => {
    const editor = event.target.closest?.(".editable[data-target]");
    if (!editor) return;
    const record = records.get(editor.dataset.target);
    if (record && selectedPage !== Number(record.page)) selectPage(record.page);
    const panel = editor.closest(".translation-panel");
    if (panel !== activePanel) observePanel(panel);
  });
  document.addEventListener("input", event => queueEditor(event.target.closest?.(".editable[data-target]")));
  document.addEventListener("compositionstart", event => { if (event.target.closest?.(".editable")) composing = true; });
  document.addEventListener("compositionend", event => {
    if (!event.target.closest?.(".editable")) return;
    composing = false;
    queueEditor(event.target.closest(".editable[data-target]"));
  });
  document.addEventListener("paste", event => {
    const editor = event.target.closest?.('.editable[data-target][contenteditable="true"]');
    if (!editor || !event.clipboardData) return;
    event.preventDefault();
    const text = event.clipboardData.getData("text/plain");
    const selection = window.getSelection();
    if (selection && selection.rangeCount && editor.contains(selection.getRangeAt(0).commonAncestorContainer)) {
      const range = selection.getRangeAt(0);
      range.deleteContents();
      const node = document.createTextNode(text);
      range.insertNode(node);
      range.setStartAfter(node);
      range.collapse(true);
      selection.removeAllRanges();
      selection.addRange(range);
    } else editor.append(document.createTextNode(text));
    queueEditor(editor);
  });

  document.addEventListener("click", event => {
    const target = event.target.closest?.('svg.page-svg text[data-kind="native"], .flow-text[data-source-id]');
    const id = target?.dataset?.sourceId || target?.id;
    if (!target || !records.has(id)) return;
    const section = target.closest(".book-page");
    const panel = section?.querySelector(".translation-panel");
    if (!panel?.open) return;
    selectPage(Number(section.dataset.page));
    const editor = getEditor(id);
    editor?.scrollIntoView({ block: "center" });
    editor?.focus({ preventScroll: true });
  });

  function setZoom(value) {
    const zoom = Math.max(.8, Math.min(2, Number(value) || 1));
    currentZoom = zoom;
    document.documentElement.style.setProperty("--book-zoom", String(zoom));
    if (zoomSelect) zoomSelect.value = String(zoom);
    showStatus();
  }

  if (pageInput) {
    pageInput.addEventListener("change", () => {
      const value = Math.max(1, Math.min(totalPages, Number(pageInput.value) || 1));
      pageInput.value = String(value);
      selectPage(value, { scroll: true });
    });
    pageInput.addEventListener("keydown", event => {
      if (event.key === "Enter") { pageInput.blur(); selectPage(pageInput.value, { scroll: true }); }
    });
  }
  zoomSelect?.addEventListener("change", () => {
    const selected = selectedPage;
    setZoom(zoomSelect.value);
    selectPage(selected, { scroll: true });
  });

  if (typeof IntersectionObserver !== "undefined") {
    const visible = new Set();
    let animation = 0;
    const intersection = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      if (animation) return;
      animation = requestAnimationFrame(() => {
        animation = 0;
        if (!visible.size || document.activeElement?.closest?.(".editable")) return;
        const top = toolbar.getBoundingClientRect().bottom + 20;
        let nearest = null;
        let best = Infinity;
        for (const section of visible) {
          const rect = section.getBoundingClientRect();
          const distance = rect.top <= top && rect.bottom > top ? 0 : Math.abs(rect.top - top);
          if (distance < best) { best = distance; nearest = section; }
        }
        const page = Number(nearest?.dataset.page);
        if (page && page !== selectedPage) selectPage(page);
      });
    }, { threshold: [0, .15, .6] });
    sections.forEach(section => intersection.observe(section));
  }

  function download(blob, filename) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 15000);
  }

  function exportJson() {
    flushAllEditors();
    const result = {
      format: FORMAT,
      source_sha256: book.source_sha256 || null,
      pages: totalPages,
      instructions: "各recordsのtranslationに訳文を入力してください。nullは未変更、空文字は文字の削除を表します。idとsource_textは変更しないでください。kind=symbolは原文を保持します。",
      records: [...records.values()].map(record => ({
        id: record.id, page: record.page, kind: record.kind, source_text: record.source_text,
        translation: changes.has(record.id) ? changes.get(record.id) : null,
        ...(record.uncertain ? { uncertain: true, note: record.note || "画像内文字の確認が必要です。" } : {})
      }))
    };
    download(new Blob([JSON.stringify(result, null, 2)], { type: "application/json;charset=utf-8" }), "ck-book-translations.json");
    showStatus("全文と編集内容のJSONを書き出しました。");
  }

  function parseImport(input) {
    if (!input || typeof input !== "object" || Array.isArray(input)) throw new Error("JSONの形式を確認してください。");
    if (input.source_sha256 && book.source_sha256 && input.source_sha256 !== book.source_sha256) throw new Error("元PDFの識別情報が一致しません。");
    let entries;
    if (Array.isArray(input.records)) {
      entries = input.records.map(item => {
        if (!item || typeof item !== "object") throw new Error("文字列の項目を確認してください。");
        const value = Object.hasOwn(item, "translation") ? item.translation : item.text;
        return { id: item.id, value, source: item.source_text };
      });
    } else if (input.translations && typeof input.translations === "object" && !Array.isArray(input.translations)) {
      entries = Object.entries(input.translations).map(([id, value]) => ({ id, value }));
    } else throw new Error("records配列またはtranslationsオブジェクトが必要です。");
    if (entries.length > records.size) throw new Error("項目数が元の文書を超えています。");
    const seen = new Set();
    let readonly = 0;
    const accepted = [];
    for (const entry of entries) {
      if (typeof entry.id !== "string" || !records.has(entry.id)) throw new Error("この文書に存在しない文字列IDが含まれています。");
      if (seen.has(entry.id)) throw new Error("同じ文字列IDが重複しています。");
      seen.add(entry.id);
      const record = records.get(entry.id);
      if (entry.source !== undefined && entry.source !== record.source_text) throw new Error(`${entry.id}の原文が一致しません。`);
      if (entry.value === null) continue;
      if (typeof entry.value !== "string" || entry.value.length > 250000) throw new Error(`${entry.id}の訳文を確認してください。`);
      if (record.kind === "symbol" && entry.value !== record.source_text) readonly++;
      else accepted.push([entry.id, entry.value]);
    }
    return { accepted, readonly };
  }

  const nextFrame = () => new Promise(resolve => requestAnimationFrame(resolve));

  async function importJson(file) {
    if (!file || busy) return;
    busy = true;
    try {
      if (file.size > 100 * 1024 * 1024) throw new Error("JSONファイルは100MB以内にしてください。");
      const parsed = parseImport(JSON.parse(await file.text()));
      flushAllEditors();
      let applied = 0;
      let failed = 0;
      for (let index = 0; index < parsed.accepted.length; index++) {
        const [id, value] = parsed.accepted[index];
        if (getText(id) !== value) {
          if (applyText(id, value, { quiet: true })) applied++;
          else failed++;
        }
        if (index && index % 150 === 0) {
          showStatus(`読み込み中：${index} / ${parsed.accepted.length}件`);
          await nextFrame();
        }
      }
      const note = `${applied}件を反映しました。` + (parsed.readonly ? `特殊記号${parsed.readonly}件は原文を保持しました。` : "") + (failed ? `${failed}件は反映できませんでした。` : "");
      showStatus(note, failed > 0);
    } catch (error) {
      showStatus(`読み込めませんでした：${error.message || "JSONの内容を確認してください。"}`, true);
    } finally {
      busy = false;
      uploadInput.value = "";
    }
  }
  uploadInput.addEventListener("change", () => importJson(uploadInput.files?.[0]));

  async function exportHtml() {
    if (busy) return;
    busy = true;
    try {
      flushAllEditors();
      showStatus("HTMLを準備しています。");
      await nextFrame();
      const state = {
        format: STATE_FORMAT,
        source_sha256: book.source_sha256 || null,
        selected_page: selectedPage,
        zoom: currentZoom,
        view: currentView,
        translations: Object.fromEntries(changes),
        originals: Object.fromEntries([...originals].filter(([id]) => changes.has(id)))
      };
      const clone = document.documentElement.cloneNode(true);
      clone.querySelectorAll('[data-viewer-temporary="true"]').forEach(element => element.remove());
      clone.querySelector("#book-editor-state")?.remove();
      const stateElement = document.createElement("script");
      stateElement.type = "application/json";
      stateElement.id = "book-editor-state";
      stateElement.textContent = JSON.stringify(state).replace(/</g, "\\u003c");
      const clonedData = clone.querySelector("#book-data");
      if (clonedData) clonedData.after(stateElement);
      else clone.querySelector("body").prepend(stateElement);
      clone.querySelectorAll(".editable[data-target]").forEach(editor => {
        const id = editor.dataset.target;
        if (records.has(id)) editor.textContent = getText(id);
      });
      clone.querySelectorAll(".flow-text[data-source-id]").forEach(element => {
        const id = element.dataset.sourceId;
        if (records.has(id) && records.get(id).kind !== "symbol") element.textContent = getText(id);
      });
      const html = "<!doctype html>\n" + clone.outerHTML;
      download(new Blob([html], { type: "text/html;charset=utf-8" }), "ck-book-translated.html");
      showStatus("編集後のHTMLを書き出しました。原文に戻すための情報も含まれています。");
    } catch (error) {
      showStatus(`HTMLを保存できませんでした：${error.message || "保存処理に失敗しました。"}`, true);
    } finally { busy = false; }
  }

  function resetPage() {
    flushEditors();
    let restored = 0;
    for (const record of pageRecords.get(selectedPage) || []) {
      if (changes.has(record.id) && applyText(record.id, record.source_text, { quiet: true })) restored++;
      else if (syncFlowText(record, record.source_text)) restored++;
    }
    showStatus(`このページの${restored}件を原文に戻しました。`);
  }

  toolbar.addEventListener("click", event => {
    const button = event.target.closest("button[data-action]");
    if (!button || button.disabled) return;
    const action = button.dataset.action;
    if (action === "previous") selectPage(selectedPage - 1, { scroll: true });
    else if (action === "next") selectPage(selectedPage + 1, { scroll: true });
    else if (action === "reading-view") { flushAllEditors(); setView("reading", { scroll: true }); }
    else if (action === "source-view") { flushAllEditors(); setView("source", { scroll: true }); }
    else if (action === "toggle-editor") {
      const panel = sectionsByPage.get(selectedPage)?.querySelector(".translation-panel");
      if (panel) {
        panel.open = !panel.open;
        observePanel(panel);
        if (panel.open) panel.scrollIntoView({ block: "start", behavior: "auto" });
        const toolsPanel = button.closest(".toolbar-tools");
        if (toolsPanel) toolsPanel.open = false;
      }
    } else if (action === "reset-page") resetPage();
    else if (action === "export-json") exportJson();
    else if (action === "import-json") { if (!busy) uploadInput.click(); }
    else if (action === "export-html") exportHtml();
  });

  function restoreSavedState() {
    const element = document.getElementById("book-editor-state");
    if (!element) return;
    try {
      const state = JSON.parse(element.textContent);
      if (state.format !== STATE_FORMAT || (state.source_sha256 && book.source_sha256 && state.source_sha256 !== book.source_sha256)) throw new Error("保存された編集情報の識別情報が一致しません。");
      const parsed = parseImport({ source_sha256: state.source_sha256, translations: state.translations || {} });
      for (const [id, saved] of Object.entries(state.originals || {})) {
        if (!records.has(id) || records.get(id).kind !== "native" || !saved || !safeSnapshot(saved.element) || !(Number(saved.width) >= 0)) continue;
        const snapshotId = saved.element.attrs.find(([name]) => name === "id")?.[1];
        if (snapshotId !== id || saved.element.tag !== "text") continue;
        originals.set(id, { element: saved.element, width: Number(saved.width) });
      }
      for (const [id, value] of parsed.accepted) {
        const record = records.get(id);
        if (record.kind === "native" && value !== record.source_text && !originals.has(id)) throw new Error(`${id}の原文情報がありません。`);
        applyText(id, value, { quiet: true });
      }
      if (Number.isFinite(Number(state.zoom))) setZoom(state.zoom);
      if (state.view === "reading" || state.view === "source") currentView = state.view;
      if (sectionsByPage.has(Number(state.selected_page))) selectedPage = Number(state.selected_page);
    } catch (error) {
      lastMessage = `保存された編集情報の復元を確認してください：${error.message}`;
      lastMessageIsError = true;
    }
  }

  restoreSavedState();
  setView(currentView);
  const startupMessage = lastMessage;
  const startupError = lastMessageIsError;
  selectPage(selectedPage);
  measureToolbar();
  showStatus(startupMessage, startupError);
})();
