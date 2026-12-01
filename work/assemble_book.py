#!/usr/bin/env python3
"""Assemble a self-contained HTML and a reproducible inspection bundle."""
from __future__ import annotations

import base64
import csv
import hashlib
import html
import json
import shutil
from collections import Counter,defaultdict
from pathlib import Path

from lxml import etree
from flow.render_flow import ReadingRenderer

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
OUT=ROOT/'output/ck-book-html'


def dumps(value):
    return json.dumps(value,ensure_ascii=False,separators=(',',':'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_records():
    records=[]
    for p in sorted((WORK/'page-records').glob('page-*.json')):
        records.extend(json.loads(p.read_text()))
    a=json.loads((ROOT/'tmp/ocr_a/ocr-reviewed.json').read_text())
    b=json.loads((ROOT/'tmp/ocr_b/ocr-reviewed.json').read_text())
    ocr=[]
    for page in a['pages']:
        for line in page['lines']:
            item=dict(line);item['page']=page['page'];ocr.append(item)
    ocr.extend(b['lines'])
    counter=Counter()
    for line in ocr:
        page=line['page'];counter[page]+=1
        box=line['bbox']
        item={'id':f'p{page:04}-ocr{counter[page]:04}','page':page,'kind':'ocr',
              'source_text':line['source_text'],'bbox':box,'origin':[box[0],box[3]],
              'font_size':max(3,(box[3]-box[1])*.8),'reviewed':line.get('reviewed',False),
              'uncertain':bool(line.get('uncertain',False))}
        for key in ['rotation','note','confidence']:
            if key in line:item[key]=line[key]
        records.append(item)
    records.sort(key=lambda r:(r['page'],r['kind']=='ocr'))
    assert len(records)==25210,len(records)
    assert len({r['id'] for r in records})==len(records)
    return records


def font_css(fonts, embedded=True):
    rules=[]
    for f in fonts:
        url=('data:font/woff;base64,'+base64.b64encode((OUT/'fonts'/f['file']).read_bytes()).decode()
             if embedded else '../fonts/'+f['file'])
        rules.append('@font-face{font-family:'+f['family']+';src:url("'+url+'") format("woff");font-weight:normal;font-style:normal;font-display:block;}')
    return '\n'.join(rules)+'\n.page-svg text{font-kerning:none;font-variant-ligatures:none;white-space:pre;}\n'


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    fonts=json.loads((WORK/'fonts.json').read_text())
    audit=json.loads((WORK/'conversion-audit.json').read_text())
    geometry=json.loads((ROOT/'tmp/audit/geometry-verification.json').read_text())
    font_check=json.loads((ROOT/'tmp/audit/font-verification.json').read_text())
    assert geometry['passed'] and geometry['checked_page_count']==472
    records=load_records()
    reading=ReadingRenderer(records)
    bypage=defaultdict(list)
    for r in records:bypage[r['page']].append(r)
    compact=[]
    for r in records:
        compact.append({k:v for k,v in r.items() if k in ['id','page','kind','source_text','bbox','origin','font_size','rotation','uncertain','note']})
    book={'format':'ck-book-source-v1','pages':472,'source_name':'ck-book.pdf',
          'source_sha256':audit['source_sha256'],'records':compact}
    translation={'format':'ck-book-translation-v1','source_sha256':audit['source_sha256'],
        'records':[{'id':r['id'],'page':r['page'],'kind':r['kind'],'source_text':r['source_text'],
                    'translation':None,'uncertain':r.get('uncertain',False)} for r in records]}
    (OUT/'translations.json').write_text(json.dumps(translation,ensure_ascii=False,indent=2))
    with (OUT/'translations.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['id','pdf_page','kind','source_text','translation','uncertain','note'])
        for r in records:writer.writerow([r['id'],r['page'],r['kind'],r['source_text'],'',r.get('uncertain',False),r.get('note','')])
    intro='''<header class="book-introduction" translate="no" lang="ja">
<h1>Knowledge Engineering and Management</h1>
<p class="book-subtitle">The CommonKADS Methodology</p>
<p class="book-reading-note">本文は続けて読みやすい段落表示、図表は原本の形のまま。薄い区切り線から元のPDFページを確認できます。</p>
<details><summary>使い方・検証範囲</summary>
<p>「読みやすい表示」と「原本の配置」を切り替えられます。読みやすい表示では本文が画面幅に合わせて折り返され、図表は拡大・縮小して表示されます。元の改行位置のハイフンは文言の保持を優先して残しています。</p>
<p>各ページの「翻訳用テキスト・編集」を開き、文字を変更してください。本文の段落と原本の配置へ同時に反映されます。JSONの一括書き出し・読み込みにも対応します。編集した内容は「編集後のHTMLを保存」で保存します。未編集の状態は元の文言です。</p>
<p>全472ページの描画文字789,569個、図形・画像・重なり順を照合しています。通常文字639種類の輪郭を10個の埋込フォントで保持し、特殊記号592個は元のマスクを保持しています。</p>
<p>無条件の完全一致は保証していません。画像内文字の未確定転記はPDF 12ページに2領域、329ページに1領域あり、329ページ下端には判読できない領域もあります。原画像はすべて保持しています。罫線の濃さや文字の縁は、PDFとSVGの描画方式で差が出ます。実ブラウザの動作はこの実行環境では確認できていません。</p>
<p>読みやすい表示の本文は訳文の長さに応じて折り返します。図表内と原本の配置では長い訳文を元の幅に合わせて縮小します。画像上の訳文は文字領域を覆って表示するため、背景や罫線を一部覆う場合があります。図形の一致の検証対象は原文の状態です。</p>
</details></header>'''
    intro=intro.replace('</header>',reading.contents_navigation()+'</header>')
    css=font_css(fonts)+(WORK/'viewer.css').read_text()
    # Printing uses the source's physical paper size, independently of screen zoom.
    css+='\n@media print{@page book{size:612pt 792pt;margin:0}@page cover{size:595pt 842pt;margin:0}body[data-view="source"] .book-page{page:book}body[data-view="source"] .book-page[data-page="1"]{page:cover}body[data-view="source"] .page-svg{width:var(--page-width-pt)!important;height:var(--page-height-pt)!important}}\n'
    chunks=['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="All 472 pages of the supplied CommonKADS book, with continuous reading, translatable text and original SVG figures."><title>CommonKADS — 連続表示・翻訳用HTML</title><style>',css,'</style></head><body data-view="reading">',intro,
        '<noscript lang="ja">原文の全ページは表示できます。翻訳の反映と書き出しにはJavaScriptを有効にしてください。</noscript><main id="book-pages">']
    (OUT/'pages').mkdir(exist_ok=True)
    external_css=font_css(fonts,False)
    expected_svg_hashes={}
    for pg in audit['pages']:
        pn=pg['page'];w=pg['width'];h=pg['height']
        svgpath=WORK/'converted-svg'/f'page-{pn:04}.svg'
        svg=svgpath.read_text()
        expected_svg_hashes[str(pn)]=sha(svgpath)
        label=f'PDF {pn} / 472'+(f' · 本文 {pn-17}' if pn>=18 else ' · 表紙・前付')+(' · 原本の空白ページ' if pg['blank'] else '')
        blank_class=' is-blank' if pg['blank'] else ''
        chunks.append(f'<section class="book-page{blank_class}" id="page-{pn:04}" data-page="{pn}" style="--page-width:{w:g}px;--page-width-pt:{w:g}pt;--page-height-pt:{h:g}pt">')
        chunks.append(reading.boundary(pn,label))
        chunks.append(reading.content(pn))
        chunks.append('<div class="source-view" aria-hidden="true">'+svg.replace('<svg ',f'<svg id="source-svg-{pn:04}" ',1)+'</div>')
        chunks.append('<details class="translation-panel"><summary lang="ja" translate="no">翻訳用テキスト・編集</summary><div class="editor-list">')
        previous_kind=None
        for r in bypage[pn]:
            if r['kind']=='ocr' and previous_kind!='ocr':
                chunks.append('<p class="editor-label" lang="ja" translate="no">画像内の文字（原画像を保持した目視文字起こし）</p>')
            elif previous_kind is None:
                chunks.append('<p class="editor-label" lang="ja" translate="no">本文・図表の文字／灰色の特殊記号は読み取り専用です</p>')
            readonly=r['kind']=='symbol'
            attrs=(f'data-target="{r["id"]}" data-kind="{r["kind"]}" data-uncertain="{str(r.get("uncertain",False)).lower()}" '
                  f'contenteditable="{str(not readonly).lower()}" spellcheck="false" translate="{"no" if readonly else "yes"}"')
            title='特殊記号（原本の形状を保持）' if readonly else r['id']
            if r.get('uncertain'):title+=' / 画像の読み取り未確定'
            if r.get('note'):title+=' / '+r['note']
            chunks.append(f'<div class="editable" {attrs} title="{html.escape(title,quote=True)}">{html.escape(r["source_text"])}</div>')
            previous_kind=r['kind']
        if not bypage[pn]:chunks.append('<p class="editor-label" lang="ja" translate="no">元PDFの空白ページです。</p>')
        chunks.append('</div></details></section>')
        # The zip's SVG pages retain editable text and use its adjacent font directory.
        insertion=svg.index('>')+1
        standalone=svg[:insertion]+'<style>'+external_css+'</style>'+svg[insertion:]
        (OUT/'pages'/f'page-{pn:04}.svg').write_text(standalone)
    chunks.append('</main><script type="application/json" id="book-data">'+dumps(book).replace('<','\\u003c')+'</script><script>')
    chunks.append((WORK/'viewer.js').read_text())
    chunks.append('</script></body></html>')
    target=OUT/'ck-book.html'
    target.write_text(''.join(chunks))
    (WORK/'assembled-svg-hashes.json').write_text(json.dumps(expected_svg_hashes,indent=2))
    # Companion data and reproducibility evidence, kept in one portable directory.
    (OUT/'verification').mkdir(exist_ok=True)
    for source,name in [
        (ROOT/'tmp/audit/geometry-verification.json','geometry-verification.json'),
        (ROOT/'tmp/audit/font-verification.json','font-verification.json'),
        (WORK/'visual-verification.json','visual-verification.json'),
        (WORK/'conversion-audit.json','conversion-audit.json'),
        (ROOT/'tmp/audit/type3_mapping.json','type3-mapping.json'),
        (WORK/'normalization-log.json','normalization-log.json'),
        (WORK/'translation-text-notes.json','translation-text-notes.json'),
        (ROOT/'tmp/ocr_a/ocr-reviewed.json','image-transcription-a.json'),
        (ROOT/'tmp/ocr_b/ocr-reviewed.json','image-transcription-b.json')]:
        shutil.copyfile(source,OUT/'verification'/name)
    shutil.copyfile(WORK/'normalized-text.txt',OUT/'source-text.txt')
    shutil.copyfile(ROOT/'upload/ck-book.pdf',OUT/'source.pdf')
    (OUT/'verification'/'book-records.json').write_text(json.dumps(book,ensure_ascii=False,indent=2))
    shutil.copyfile(WORK/'flow/structure.json',OUT/'verification/reading-structure.json')
    reading.write_log(OUT/'verification/reading-layout-log.json')
    print(json.dumps({'html_bytes':target.stat().st_size,'records':len(records),'ocr_records':sum(r['kind']=='ocr' for r in records),'html_sha256':sha(target)},indent=2))


if __name__=='__main__':main()
