"""Generate the chapter reader from the released integrated HTML."""
import argparse
import os
import subprocess
import tempfile
from html import escape, unescape
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def title(chapter):
    heading = chapter["title_ja"].split(" / ", 1)[0]
    if chapter["id"].startswith("ch"):
        return f'第{int(chapter["id"][2:])}章　{heading}'
    return heading


def chapter_link(chapter, active=False, direction=None):
    current = ' aria-current="page"' if active else ""
    relation = f' rel="{direction}"' if direction else ""
    labels = {"prev": "前の章", "next": "次の章"}
    prefix = f'<span class="direction">{labels[direction]}</span>' if direction else ""
    return f'<a href="{chapter["id"]}.html"{current}{relation}>{prefix}{escape(title(chapter))}</a>'


def chapter_list(chapters, current=None):
    return '<ul class="chapters">' + ''.join(
        f'<li>{chapter_link(chapter, chapter == current)}</li>' for chapter in chapters
    ) + '</ul>'


def sidebar(chapters, current, outlines):
    entries = []
    for chapter in chapters:
        path = chapter["id"] + ".html"
        active = chapter == current
        items = [f'<li><a href="{path}#chapter-title">章の先頭</a></li>']
        for uid, heading in outlines[chapter["id"]]:
            nested = ' class="subsection"' if re.match(r"^(?:[A-Z]|\d+)\.\d+\.\d+", heading) else ""
            items.append(f'<li{nested}><a href="{path}#{uid}">{escape(heading)}</a></li>')
        opened = " open" if active else ""
        entries.append(f'<li><details{opened}><summary>{escape(title(chapter))}</summary>'
                       f'<ul>{"".join(items)}</ul></details></li>')
    return '<ul class="chapters outline">' + "".join(entries) + '</ul>'


def document(title, body, script=False):
    js = '<script src="reader.js" defer></script>' if script else ""
    return ('<!doctype html><html lang="ja"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<title>{escape(title)} | CommonKADS</title><link rel="stylesheet" href="reader.css">'
            f'{js}</head><body data-mode="ja">{body}</body></html>')


def export_japanese_figures(destination, units):
    ui = ROOT / "work/ja-project/ui"
    if not (ui / "test-deps/node_modules/linkedom").is_dir():
        raise RuntimeError(f"Install the SVG renderer first: npm ci --prefix {ui / 'test-deps'}")
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        # Run the released renderer in its expected directory layout, keeping
        # its verification reports outside the archived distribution.
        project = Path(temp) / "work/ja-project"
        runtime = project / "ui"
        runtime.mkdir(parents=True)
        shutil.copyfile(ui / "test-full-document.cjs", runtime / "test-full-document.cjs")
        for name in ("viewer.js", "test-deps"):
            (runtime / name).symlink_to(ui / name)
        subprocess.run(
            ["node", str(runtime / "test-full-document.cjs"), str(ROOT / "output/ck-book-ja/ck-book.html")],
            env={**os.environ, "CK_SAVE_ALL_SVG": "1"}, check=True,
        )
        reports = project / "reports"
        report = json.loads((reports / "full-document-dom.json").read_text())
        by_id = {unit["id"]: unit for unit in units}
        translated = set()
        pages = set()
        for label in report["label_stats"]:
            unit = by_id[label["id"]]
            translated.add(unit.get("figure_id") or unit["item_id"])
            pages.add(label["page"])
        for number in sorted(pages):
            name = f"{number:04d}.svg"
            shutil.copyfile(reports / "translated-svg-samples" / ("page-" + name), destination / name)
        if not translated:
            raise ValueError("No translated figures were exported")
        return translated


def prepare(markup, chapter, targets, translated):
    def href(target):
        destination = targets[target]
        path = f"{destination}.html" if destination != chapter else ""
        return f"{path}#{target}"

    def tools(match):
        target = re.search(r'data-reader-action="jump-unit" data-unit-id="([^"]+)"', match[1])
        return f'<a class="text-link" href="{href(target[1])}">本文へ</a>' if target else ""

    markup = re.sub(r'(<a\b[^>]*?\bhref=")#([^"]+)"', lambda m: f'{m[1]}{href(m[2])}"', markup)
    markup = re.sub(r'<div class="unit-tools"[^>]*>(.*?)</div>', tools, markup, flags=re.S)
    markup = re.sub(r'<td class="label-tools">.*?</td>|<th class="label-tools">.*?</th>', "", markup, flags=re.S)
    markup = re.sub(r'<div class="figure-toolbar">.*?</div>', "", markup, flags=re.S)
    markup = markup.replace("文ごとの対訳・注記・原本の位置", "文ごとの対訳・注記")
    markup = re.sub(
        r'(<figure class="bilingual-figure cover-figure".*?</figure>)',
        r'<details class="cover"><summary>表紙を表示（約13 MB）</summary>\1</details>',
        markup, flags=re.S,
    )
    def viewport(match):
        figure_id, svg, page = match[2], match[3], int(match[4])
        has_ja = " data-has-ja" if figure_id in translated else ""
        return (f'{match[1]}<div class="figure-viewport" data-figure-page="{page:04d}"{has_ja}>{svg}'
                '<span class="figure-status" role="status"></span></div>')

    return re.sub(
        r'(<figure\b[^>]*\sid="([^"]+)"[^>]*>)<div class="figure-viewport">(<svg\b[^>]*data-page="(\d+)"[^>]*>.*?</svg>)</div>',
        viewport, markup, flags=re.S,
    )


def local_contents(markup):
    headings = []
    pattern = (r'<div class="translation-unit prose-unit heading-unit" id="([^"]+)"[^>]*data-level="([23])">'
               r'.*?<h[34] class="unit-ja"[^>]*>(.*?)</h[34]>')
    for match in re.finditer(pattern, markup, re.S):
        heading = unescape(match[3]).strip()
        if re.match(r"^(?:[A-Z]|\d+)\.\d+[\s　]", heading):
            headings.append(f'<li class="level-{match[2]}"><a href="#{match[1]}">{escape(heading)}</a></li>')
    if headings:
        return '<details class="sections"><summary>この章の目次</summary><ul>' + ''.join(headings) + '</ul></details>'
    return ""


def chapter_document(chapters, index, markup, outlines):
    chapter = chapters[index]
    heading = title(chapter)
    previous = chapter_link(chapters[index - 1], direction="prev") if index else ""
    following = chapter_link(chapters[index + 1], direction="next") if index + 1 < len(chapters) else ""
    body = ('<a class="skip" href="#chapter-title">本文へ</a>'
            '<header class="toolbar"><button type="button" id="open-menu" hidden aria-haspopup="dialog">章・節目次</button><a href="index.html">全体の目次</a>'
            '<label hidden id="mode-control">表示 <select id="mode">'
            '<option value="ja">日本語</option><option value="parallel">対訳</option>'
            '<option value="en">英語</option></select></label></header>'
            '<div class="layout"><aside><details class="chapter-menu" open><summary>章一覧</summary>'
            f'<nav aria-label="章一覧">{sidebar(chapters, chapter, outlines)}</nav></details></aside>'
            '<dialog id="mobile-menu" aria-labelledby="menu-title"><header><strong id="menu-title">章・節目次</strong>'
            '<button type="button" id="close-menu">閉じる</button></header></dialog>'
            f'<main><header class="chapter-title"><h1 id="chapter-title" tabindex="-1">{escape(heading)}</h1>'
            f'<p lang="en">{escape(chapter["title_en"])}</p>{local_contents(markup)}</header>'
            '<noscript><p>図表の表示と本文の言語切り替えには JavaScript が必要です。</p></noscript>'
            f'{markup}<nav class="pagination" aria-label="前後の章"><div>{previous}</div><div>{following}</div></nav>'
            '</main></div><div id="figures" aria-hidden="true"></div>')
    return document(heading, body, script=True)


def build(out):
    source = (ROOT / "output/ck-book-ja/ck-book.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script type="application/json" id="translation-data">(.*?)</script>', source, re.S)[1])
    main = source.split('<main id="reader-main">', 1)[1].split("</main>", 1)[0]
    pages = {int(m[1]): m[0] for m in re.finditer(
        r'<section class="book-page[^"]*" id="page-(\d{4})"[^>]*>.*?</section>', main, re.S
    )}
    chapters = [{**chapter, "id": "book-index"} if chapter["id"] == "index" else chapter
                for chapter in data["chapters"]]
    targets = {}
    chapter_pages = {}
    for chapter in chapters:
        for page in range(chapter["page"], chapter["page_end"] + 1):
            if page in chapter_pages:
                raise ValueError(f"Page {page} belongs to multiple chapters")
            chapter_pages[page] = chapter["id"]
            for target in re.findall(r'\sid="([^"]+)"', pages[page]):
                targets[target] = chapter["id"]
    if set(chapter_pages) != set(pages) or len(pages) != data["pages"]:
        raise ValueError("Chapter ranges do not cover the entire book")

    out.mkdir(parents=True, exist_ok=True)
    (out / ".nojekyll").touch()
    for name in ("reader.css", "reader.js"):
        shutil.copyfile(HERE / name, out / name)
    home = ('<main class="contents"><header class="book-title"><p lang="en">The CommonKADS Methodology</p>'
            '<h1>知識工学と知識管理</h1><p>日本語版・英語原文</p></header>'
            f'<nav aria-label="全体の目次"><h2>目次</h2>{chapter_list(chapters)}</nav>'
            '<p class="full-version"><a href="integrated.html">従来の統合版（PDF付き、約77 MB）</a></p></main>')
    (out / "index.html").write_text(document("目次", home), encoding="utf-8")

    outlines = {chapter["id"]: [] for chapter in chapters}
    chapter_titles = {chapter["id"]: chapter["title_ja"].split(" / ", 1)[0] for chapter in chapters}
    for unit in data["units"]:
        if unit.get("display_kind", unit["kind"]) == "heading":
            chapter_id = targets[unit["id"]]
            heading = unit["ja"].strip()
            if heading and not heading.isdecimal() and heading != chapter_titles[chapter_id]:
                outlines[chapter_id].append((unit["id"], heading))
    translated = export_japanese_figures(out / "figures/ja", data["units"])
    figure_pages = set()
    for index, chapter in enumerate(chapters):
        chapter_id = chapter["id"]
        markup = "".join(prepare(pages[p], chapter_id, targets, translated)
                         for p in range(chapter["page"], chapter["page_end"] + 1))
        figure_pages.update(re.findall(r'data-figure-page="(\d{4})"', markup))
        (out / f"{chapter_id}.html").write_text(chapter_document(chapters, index, markup, outlines), encoding="utf-8")

    figures = out / "figures"
    figures.mkdir(exist_ok=True)
    for page in sorted(figure_pages):
        svg = (ROOT / f"work/converted-svg/page-{page}.svg").read_text(encoding="utf-8")
        if not svg.startswith("<svg "):
            raise ValueError(f"Invalid source SVG for page {page}")
        (figures / f"{page}.svg").write_text(svg.replace("<svg ", f'<svg id="source-svg-{page}" ', 1), encoding="utf-8")
    fonts = figures / "fonts"
    fonts.mkdir(exist_ok=True)
    for name in ("CKJapanese-Regular.woff2", "CKSymbols-Regular.woff2"):
        shutil.copyfile(ROOT / "output/ck-book-ja/fonts" / name, fonts / name)
    for index in range(10):
        name = f"CKF{index}.woff"
        shutil.copyfile(ROOT / "output/ck-book-html/fonts" / name, fonts / name)
    shutil.copyfile(ROOT / "output/ck-book-ja/ck-book.html", out / "integrated.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
