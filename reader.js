"use strict";

const mode = document.getElementById("mode");
const allowedModes = new Set(["ja", "parallel", "en"]);
const menu = document.querySelector(".chapter-menu");
const mobile = matchMedia("(max-width: 850px)");
const drawer = document.getElementById("mobile-menu");
const trigger = document.getElementById("open-menu");
const outline = menu.querySelector("nav");

function adaptMenu() {
  const useDrawer = mobile.matches && typeof drawer.showModal === "function";
  if (drawer.open) drawer.close();
  trigger.hidden = !useDrawer;
  menu.hidden = useDrawer;
  (useDrawer ? drawer : menu).append(outline);
}
adaptMenu();
mobile.addEventListener("change", adaptMenu);
trigger.addEventListener("click", () => drawer.showModal());
document.getElementById("close-menu").addEventListener("click", () => drawer.close());
outline.addEventListener("click", event => {
  if (drawer.open && event.target.closest("a")) drawer.close();
});

try {
  const saved = localStorage.getItem("commonkads-reading-mode");
  if (allowedModes.has(saved)) mode.value = saved;
} catch (error) {
  // silent-ok: 読書モードの保存は任意 / 操作時には表示が切り替わり、開発者向け警告も出る
  console.warn("読書モードを読み戻せませんでした。", error);
}
document.body.dataset.mode = mode.value;
document.getElementById("mode-control").hidden = false;
mode.addEventListener("change", () => {
  document.body.dataset.mode = mode.value;
  try {
    localStorage.setItem("commonkads-reading-mode", mode.value);
  } catch (error) {
    // silent-ok: 読書モードの保存は任意 / 操作時には表示が切り替わり、開発者向け警告も出る
    console.warn("読書モードを保存できませんでした。", error);
  }
});

const pool = document.getElementById("figures");
const loads = new Map();

const nearby = new Set();
const overrides = new WeakMap();

function languageOf(viewport) {
  if (!viewport.hasAttribute("data-has-ja")) return "en";
  return overrides.get(viewport) ?? (mode.value === "en" ? "en" : "ja");
}

async function fetchFigure(path, id) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const markup = await response.text();
  const svg = new DOMParser().parseFromString(markup, "image/svg+xml").documentElement;
  if (svg.localName !== "svg" || svg.id !== id) throw new Error("図表の SVG が不正です。");
  pool.append(document.importNode(svg, true));
}

async function showFigure(viewport) {
  const page = viewport.dataset.figurePage;
  const japanese = languageOf(viewport) === "ja";
  const id = (japanese ? "ja-source-svg-" : "source-svg-") + page;
  const path = `figures/${japanese ? "ja/" : ""}${page}.svg`;
  const status = viewport.querySelector(".figure-status");
  viewport.dataset.requested = id;
  status.textContent = "図表を読み込み中…";
  if (!loads.has(id)) loads.set(id, fetchFigure(path, id));
  const pending = loads.get(id);
  try {
    await pending;
    for (const target of document.querySelectorAll(`[data-requested="${id}"]`)) {
      const use = target.querySelector("use");
      use.setAttribute("href", "#" + id);
      use.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", "#" + id);
      target.querySelector(".figure-status").textContent = "";
    }
  } catch (error) {
    if (loads.get(id) === pending) loads.delete(id);
    if (viewport.dataset.requested === id) {
      status.textContent = "図表を読み込めませんでした。";
      const retry = document.createElement("button");
      retry.type = "button";
      retry.textContent = "再試行";
      retry.addEventListener("click", () => showFigure(viewport), { once: true });
      status.append(" ", retry);
    }
    console.error(path, error);
  }
}

const translated = document.querySelectorAll("[data-has-ja]");
for (const viewport of translated) {
  const label = document.createElement("label");
  label.className = "figure-mode";
  const select = document.createElement("select");
  select.add(new Option("日本語", "ja"));
  select.add(new Option("英語", "en"));
  select.value = languageOf(viewport);
  select.addEventListener("change", () => {
    overrides.set(viewport, select.value);
    showFigure(viewport);
  });
  label.append("図の言語 ", select);
  viewport.before(label);
}
mode.addEventListener("change", () => {
  for (const viewport of translated) {
    overrides.delete(viewport);
    viewport.previousElementSibling.querySelector("select").value = languageOf(viewport);
    if (nearby.has(viewport)) showFigure(viewport);
    else delete viewport.dataset.requested;
  }
});

const cover = document.querySelector(".cover");
if (cover) {
  cover.addEventListener("toggle", () => {
    for (const viewport of cover.querySelectorAll("[data-figure-page]")) {
      if (cover.open) {
        nearby.add(viewport);
        showFigure(viewport);
      } else {
        nearby.delete(viewport);
      }
    }
  });
}
const figures = document.querySelectorAll(".bilingual-figure:not(.cover-figure) [data-figure-page]");
if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        nearby.add(entry.target);
        showFigure(entry.target);
      } else {
        nearby.delete(entry.target);
      }
    }
  }, { rootMargin: "200px" });
  figures.forEach(figure => observer.observe(figure));
} else {
  for (const figure of figures) {
    nearby.add(figure);
    showFigure(figure);
  }
}
