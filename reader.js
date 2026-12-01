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

async function fetchFigure(page) {
  const response = await fetch(`figures/${page}.svg`);
  if (!response.ok) throw new Error(`HTTP ${response.status}`);
  const markup = await response.text();
  const svg = new DOMParser().parseFromString(markup, "image/svg+xml").documentElement;
  if (svg.localName !== "svg" || svg.id !== `source-svg-${page}`) {
    throw new Error("図表の SVG が不正です。");
  }
  pool.append(document.importNode(svg, true));
}

async function showFigure(viewport) {
  const page = viewport.dataset.figurePage;
  const status = viewport.querySelector(".figure-status");
  status.textContent = "図表を読み込み中…";
  if (!loads.has(page)) loads.set(page, fetchFigure(page));
  const pending = loads.get(page);
  try {
    await pending;
    const statuses = document.querySelectorAll(`[data-figure-page="${page}"] .figure-status`);
    statuses.forEach(message => { message.textContent = ""; });
  } catch (error) {
    if (loads.get(page) === pending) loads.delete(page);
    status.textContent = "図表を読み込めませんでした。";
    const retry = document.createElement("button");
    retry.type = "button";
    retry.textContent = "再試行";
    retry.addEventListener("click", () => showFigure(viewport), { once: true });
    status.append(" ", retry);
    console.error(`図表 ${page}`, error);
  }
}

const cover = document.querySelector(".cover");
if (cover) {
  cover.addEventListener("toggle", function loadCover() {
    if (!cover.open) return;
    cover.removeEventListener("toggle", loadCover);
    cover.querySelectorAll("[data-figure-page]").forEach(showFigure);
  });
}
const figures = document.querySelectorAll(".bilingual-figure:not(.cover-figure) [data-figure-page]");
if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) {
        observer.unobserve(entry.target);
        showFigure(entry.target);
      }
    }
  }, { rootMargin: "200px" });
  figures.forEach(figure => observer.observe(figure));
} else {
  figures.forEach(showFigure);
}
