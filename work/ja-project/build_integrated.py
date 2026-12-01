#!/usr/bin/env python3
"""Build an offline bilingual edition from immutable source and reviewed units."""
from __future__ import annotations
from pathlib import Path
from collections import defaultdict
import argparse, base64, hashlib, html, json, re, shutil, sys

PROJECT=Path(__file__).resolve().parent
ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
sys.path.insert(0,str(ROOT/'work'))
from assemble_book import font_css
from source_corrections import load_corrections, apply_correction
from translation_corrections import load_translation_corrections
from display_reviews import load_reading_orders, load_display_groups, load_label_line_breaks
from display_groups_overlay import load_display_groups_overlay, display_segment_text
from flow_overlay import load_figure_extractions, load_page_reference_targets, load_boundary_flow, index_reference_spans
from label_layout import label_layouts
from label_safe_areas import label_rule_insets, reviewed_label_overrides, label_clip_insets


def load(path):return json.loads(Path(path).read_text())
def esc(value):return html.escape(str(value),quote=True)
def dumps(value):return json.dumps(value,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_translations(preview):
    result={};stages={}
    for stage in (['draft','revised','final'] if preview else ['final']):
        for p in sorted((PROJECT/'translations'/stage).glob('pp*.json')):
            for item in load(p).get('translations',[]):
                result[item['id']]=item;stages[item['id']]=stage
    return result,stages


def japanese_font(text, out):
    from fontTools.ttLib import TTFont
    from fontTools import subset
    output=[];fallback_chars=set()
    chars=set(text)|set('日本語対訳英語原文元PDF確認表示章前後次頁検索用語定義上位下位概念保存編集校正済未確定印刷閉じる固定追従図内全文戻す読み込む')
    for weight,name in [(400,'Regular'),(700,'Bold')]:
        font=TTFont(f'/usr/share/fonts/opentype/noto/NotoSansCJK-{name}.ttc',fontNumber=0)
        cmap=font.getBestCmap()
        missing=sorted(c for c in chars if ord(c)>31 and ord(c) not in cmap)
        fallback_chars.update(missing)
        options=subset.Options(retain_gids=True)
        options.layout_features=['*']
        sub=subset.Subsetter(options=options);sub.populate(text=''.join(chars));sub.subset(font)
        font.flavor='woff2'
        target=out/f'CKJapanese-{name}.woff2';font.save(target)
        output.append({'weight':weight,'file':target.name,'sha256':sha(target),'bytes':target.stat().st_size,'missing_characters':missing})
    if fallback_chars:
        font=TTFont('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf');cmap=font.getBestCmap()
        uncovered=sorted(c for c in fallback_chars if ord(c) not in cmap)
        sub=subset.Subsetter();sub.populate(text=''.join(fallback_chars));sub.subset(font);font.flavor='woff2'
        target=out/'CKSymbols-Regular.woff2';font.save(target)
        output.append({'weight':400,'family':'CKSymbols','file':target.name,'sha256':sha(target),'bytes':target.stat().st_size,
                       'covers_characters':sorted(fallback_chars-set(uncovered)),'missing_characters':uncovered})
    return output


def japanese_label_metrics(text):
    """Use the embedded face's advances, rather than estimated character widths."""
    from fontTools.ttLib import TTFont
    from fontTools.pens.boundsPen import BoundsPen
    font=TTFont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',fontNumber=0)
    fallback=TTFont('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    cmap=font.getBestCmap();fallback_cmap=fallback.getBestCmap();widths={};bounds={}
    for c in set(text):
        selected=font if ord(c) in cmap else fallback
        selected_cmap=cmap if selected is font else fallback_cmap
        if ord(c) not in selected_cmap:continue
        em=selected['head'].unitsPerEm;name=selected_cmap[ord(c)];advance=selected['hmtx'].metrics[name][0]
        if advance!=em:widths[str(ord(c))]=round(advance/em,6)
        glyphs=selected.getGlyphSet();pen=BoundsPen(glyphs);glyphs[name].draw(pen)
        bounds[str(ord(c))]=[round(v/em,6) for v in pen.bounds] if pen.bounds else [0,0,0,0]
    font.close();fallback.close()
    return {'font_family':'CKJapanese','font_weight':400,'default_advance_em':1,'advances_em':widths,'bounds_em':bounds,'kerning':'none','ligatures':'none'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');ap.add_argument('--skip-fonts',action='store_true');args=ap.parse_args()
    units=load(PROJECT/'corpus/units.json');translations,stages=read_translations(args.preview)
    translation_correction_manifest,translation_corrections=load_translation_corrections(units)
    for uid,correction in translation_corrections.items():
        if stages.get(uid)!='final':raise ValueError('Editorial correction requires a final translation: '+uid)
        translations[uid]={**translations[uid],**correction['after']}
    source_correction_manifest,source_corrections=load_corrections(units)
    reading_orders=load_reading_orders(units)
    original_display_groups=load_display_groups(units)
    missing=[u['id'] for u in units if u['id'] not in translations]
    if missing and not args.preview:raise SystemExit(f'Incomplete translation: {len(missing)} units')
    out=ROOT/('tmp/ja-preview' if args.preview else 'output/ck-book-ja');out.mkdir(parents=True,exist_ok=True)
    (out/'fonts').mkdir(exist_ok=True)
    book=load(ROOT/'output/ck-book-html/verification/book-records.json')
    structure=load(ROOT/'work/flow/structure.json');pages=load(PROJECT/'corpus/pages.json')
    figure_extractions=load_figure_extractions(units,structure)
    extracted={uid:entry for entry in figure_extractions['entries'].values() for uid in entry['extracted_unit_ids']}
    heading_groups={uid:group for entry in figure_extractions['entries'].values() for group in entry['heading_groups'] for uid in group}
    page_references=load_page_reference_targets(units,pages)
    boundary_flow=load_boundary_flow(units)
    follows={e['to']:e['from'] for e in boundary_flow['continuations']}
    precedes={e['from']:e['to'] for e in boundary_flow['continuations']}
    glossary=load(PROJECT/'standards/glossary.json')
    source_note_translations=load(PROJECT/'standards/source-notes-ja.json')
    normalized=[]
    for u in units:
        t=translations.get(u['id'],{})
        row={k:u[k] for k in ['id','page','pages','page_end','kind','item_id','figure_id','source_ids','en','en_sha256','bbox','font_size','protected','printed_page','continuation_from','continuation_to','continuation_group'] if k in u}
        row.update(ja=t.get('ja','【翻訳作業中】'),review_status='proofread' if stages.get(u['id'])=='final' else stages.get(u['id'],'untranslated'),
                   uncertain=bool(u.get('uncertain_source')),notes=list(dict.fromkeys(t.get('notes',[])+[source_note_translations.get(n,n) for n in u.get('source_notes',[])])),source_notes=u.get('source_notes',[]))
        for key in ['ja_short','preserved_reason']:
            if key in t:row[key]=t[key]
        if u['kind']=='index_entry':
            for note in row['notes']:
                parent=re.search(r'索引の字下げによる親項目は(u\d{4}-\d{3})',note)
                continuation=re.search(r'前単位(u\d{4}-\d{3}).*参照ページ一覧の続き',note)
                if parent:row['index_parent_id']=parent[1]
                if continuation:row['index_continuation_of']=continuation[1]
        if u['id'] in translation_corrections:row['translation_correction']=translation_corrections[u['id']]
        if u['id'] in source_corrections:apply_correction(row,source_corrections[u['id']])
        if u['id'] in follows:row['display_continuation_from']=follows[u['id']]
        if u['id'] in precedes:row['display_continuation_to']=precedes[u['id']]
        if u['id'] in page_references['toc_targets']:row['contents_target']=page_references['toc_targets'][u['id']]
        if u['id'] in extracted:
            row['display_as_prose']=True
            row['display_kind']='heading' if u['id'] in heading_groups else 'paragraph'
            if u['id'] in heading_groups:
                heading_number=next(x['en'] for x in units if x['id']==heading_groups[u['id']][0])
                row['display_heading_level']=min(3,heading_number.count('.')+1)
        normalized.append(row)
    display_overlay=load_display_groups_overlay(normalized,structure,original_display_groups)
    display_groups=display_overlay['groups']
    group_starts={g['ids'][0]:g for g in display_groups}
    grouped_ids={uid for g in display_groups for uid in g['ids']}
    for row in normalized:
        if row.get('item_id') in display_overlay['display_as_prose']:
            row['display_as_prose']=True
            row['display_kind']='paragraph'
    label_layout=label_layouts(normalized,ROOT/'upload/ck-book.pdf')
    for row in normalized:
        if row['id'] in label_layout:row['label_bbox']=label_layout[row['id']]['bbox']
    label_insets=label_rule_insets(normalized,ROOT/'upload/ck-book.pdf')
    for row in normalized:
        if row['id'] in label_insets:row['label_bbox']=label_insets[row['id']]['bbox']
    label_overrides=reviewed_label_overrides(normalized)
    for row in normalized:
        if row['id'] in label_overrides['entries']:row['label_bbox']=label_overrides['entries'][row['id']]['bbox']
    label_clips=label_clip_insets(normalized,ROOT/'work/converted-svg')
    for row in normalized:
        if row['id'] in label_clips:row['label_bbox']=label_clips[row['id']]['bbox']
    label_line_breaks=load_label_line_breaks(normalized)
    byid={u['id']:u for u in normalized};byitem=defaultdict(list);bypage=defaultdict(list)
    for u in normalized:
        bypage[u['page']].append(u)
        if u.get('item_id'):byitem[u['item_id']].append(u)
    for item,review in reading_orders.items():
        byitem[item]=[byid[uid] for uid in review['approved_unit_order']]
    chapters=load(PROJECT/'corpus/chapters.json')
    for chapter in chapters:
        candidates=[u for u in bypage[chapter['page']] if u['kind']=='heading' and not re.fullmatch(r'\d+',u['en'])]
        chapter['title_ja']=' / '.join(u['ja'] for u in candidates) if candidates else {'front':'前付','index':'索引'}.get(chapter['id'],chapter['title_en'])
    data={'format':'ck-book-ja-v1','source_sha256':book['source_sha256'],'pages':472,'page_labels':{str(p['page']):p['printed_page'] or '前付' for p in pages},
          'units':normalized,'chapters':chapters,'glossary':glossary,'preview':args.preview,
          'corpus_sha256':sha(PROJECT/'corpus/units.json'),'additional_continuations':boundary_flow['continuations'],'boundary_review':boundary_flow,
          'source_corrections':source_correction_manifest,'reading_order_reviews':reading_orders,
          'display_groups':display_groups,'display_group_review':{k:v for k,v in display_overlay.items() if k!='groups'},'translation_corrections':translation_correction_manifest,
          'figure_extractions':figure_extractions,'printed_page_targets':page_references['targets'],'page_reference_review':page_references,
          'label_layout':label_layout,'label_rule_insets':label_insets,'label_safe_overrides':label_overrides,
          'label_clip_insets':label_clips,'label_line_breaks':label_line_breaks}
    ja_text=''.join(u['ja']+(u.get('ja_short') or '')+''.join(u.get('notes',[])) for u in normalized)+dumps(glossary)+(PROJECT/'ui/viewer.js').read_text()+(PROJECT/'ui/viewer.css').read_text()+Path(__file__).read_text()
    data['label_metrics']=japanese_label_metrics(ja_text)
    font_manifest_path=out/'fonts/japanese-font-manifest.json'
    font_manifest=load(font_manifest_path) if args.skip_fonts and font_manifest_path.exists() else japanese_font(ja_text,out/'fonts')
    font_manifest_path.write_text(json.dumps(font_manifest,ensure_ascii=False,indent=2))
    css=font_css(load(ROOT/'work/fonts.json'))
    for f in font_manifest:
        encoded=base64.b64encode((out/'fonts'/f['file']).read_bytes()).decode()
        css+=f'\n@font-face{{font-family:{f.get("family","CKJapanese")};src:url(data:font/woff2;base64,{encoded}) format("woff2");font-weight:{f["weight"]};font-display:swap}}'
    css+='\n'+(PROJECT/'ui/viewer.css').read_text()
    css+='\n.page-boundary .translation-unit{display:inline}.page-boundary .unit-ja,.page-boundary .unit-en{margin:0}.page-boundary .unit-en{display:none}body[data-reading-mode="en"] .page-boundary .unit-en{display:inline}body[data-reading-mode="en"] .page-boundary .unit-ja{display:none}.unit-notes{font-size:12px;color:#687f8b;line-height:1.7}.page-jump{font-size:11px}.inline-continuation{font-size:11px;color:#80949d}.typographic-fragment{margin-top:-.65em}.plain-index-entry{font-size:16px;margin-bottom:.4em}.cover-figure{max-width:340px;margin-inline:auto}.ornamental-rule{margin:.25em 0}.ornamental-rule .figure-viewport{padding:0}.prose-unit .unit-ja,.prose-unit .unit-en{min-width:0}\n'
    chunks=['<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CommonKADS — 日本語・英語・原本PDF 統合版</title><style>',css,'</style></head><body data-reading-mode="ja" data-reference-open="false"><main id="reader-main">',
            '<header class="book-introduction" id="reader-top"><h1>知識工学と知識管理</h1><p class="book-subtitle">The CommonKADS Methodology</p><p>日本語で読み、英語原文と元PDFを同じ位置で確認できます。</p>',
            '<details><summary>この日本語版について</summary><p>全472ページの本文・図表・付録・文献・索引を対象としています。元のページ位置は薄い区切り線で示します。「対訳」で原文と並べ、「原本」で英語の元配置またはPDFを確認できます。</p><p>訳文の長さに合わせて本文を折り返します。図の長いラベルは対照表に全文を保持しています。コード・識別子・固有名は原表記を維持します。画像内文字の判読が未確定の箇所には注記があります。</p></details></header>']
    if args.preview:chunks.append('<p class="source-uncertain-note">内部確認用：翻訳・校正は進行中です。</p>')
    seen=[]

    def index_links(value,unit):
        chunks=[];cursor=0
        for start,end,label in index_reference_spans(value,bool(unit.get('index_continuation_of'))):
            chunks.append(esc(value[cursor:start]))
            page=page_references['targets'].get(label)
            chunks.append(f'<a href="#page-{page:04d}" data-reader-action="index-page" data-page="{page}" title="原本 {label} · PDF {page}">{label}</a>' if page else esc(label));cursor=end
        chunks.append(esc(value[cursor:]));return ''.join(chunks)

    def unit_markup(u, item=None, row=False, small=False):
        seen.append(u['id']);kind=u.get('display_kind',u['kind']);uid=esc(u['id'])
        note='<span class="uncertain-badge">原画像の判読未確定</span>' if u.get('uncertain') else ''
        attrs=f'id="{uid}" data-unit-id="{uid}" data-page="{u["page"]}"'
        ja=esc(u['ja']);en=esc(u['en'])
        if kind=='index_entry':
            ja=index_links(u['ja'],u);en=index_links(u['en'],u)
            if u.get('index_parent_id'):attrs+=f' data-index-parent="{u["index_parent_id"]}"'
            if u.get('index_continuation_of'):attrs+=f' data-index-continuation="{u["index_continuation_of"]}"'
        if row:
            return f'<tr class="translation-unit figure-label-unit" {attrs}><td class="unit-ja" lang="ja" translate="no">{ja}</td><td class="unit-en" lang="en" translate="no">{en}{note}</td><td class="label-tools"><button data-reader-action="unit-details" data-unit-id="{uid}" aria-label="このラベルの訳文・原文・注記を確認">詳細</button></td></tr>'
        if small:
            return f'<span class="translation-unit" {attrs}><span class="unit-ja" lang="ja" translate="no">{ja}</span><span class="unit-en" lang="en" translate="no">{en}</span></span>'
        classes=['translation-unit','prose-unit'];tag='p';level=''
        if kind=='heading':
            n=int(u.get('display_heading_level',(item or {}).get('level',2)));classes.append('heading-unit');level=f' data-level="{n}"';tag=f'h{min(4,n+1)}'
            if u['en'].isdigit():classes.append('chapter-number')
        if kind=='caption':classes.append('caption-unit')
        if 458<=u['page']<=463:classes.append('reference-unit')
        if kind=='code':classes.append('code-unit');tag='pre'
        if kind in ['contents_entry','index_entry']:classes.append('plain-index-entry')
        if kind=='index_entry':classes.append('index-entry')
        if kind=='text_fragment':classes.append('typographic-fragment')
        continuation=''
        if u.get('display_continuation_from'):
            previous=byid[u['display_continuation_from']]
            if previous['page']!=u['page']:continuation=f'<a class="inline-continuation" href="#{esc(previous["id"])}">前のページから続く</a>'
        following=''
        if u.get('display_continuation_to'):
            next_unit=byid[u['display_continuation_to']]
            if next_unit['page']!=u['page']:following=f'<a class="inline-continuation" href="#{esc(next_unit["id"])}">PDF {next_unit["page"]}の本文へ続く</a>'
        note_texts=[re.sub(r'\bu\d{4}-\d+\b',lambda m:f'PDF {byid[m[0]]["page"]}の対応箇所' if m[0] in byid else '対応箇所',n) for n in u.get('notes',[]) if isinstance(n,str) and not (kind=='index_entry' and ('索引の字下げによる親項目は' in n or '参照ページ一覧の続き' in n))]
        notes=('<details class="unit-notes"><summary>翻訳上の注記</summary>'+''.join(f'<p>{esc(n)}</p>' for n in note_texts)+'</details>') if note_texts else ''
        original_label='原本' if kind=='index_entry' else '原本を確認'
        compare_label='対訳' if kind=='index_entry' else '訳文と原文'
        contents_link=(f'<button data-reader-action="jump-unit" data-unit-id="{u["contents_target"]["unit_id"]}">本文へ</button>' if u.get('contents_target') else '')
        return (f'<div class="{" ".join(classes)}" {attrs}{level}>{continuation}'
            f'<{tag} class="unit-ja" lang="ja" translate="no">{ja}</{tag}>'
            f'<{tag} class="unit-en" lang="en" translate="no">{en}</{tag}>{note}{notes}{following}'
            f'<div class="unit-tools" translate="no">{contents_link}<button data-reader-action="compare-unit" data-unit-id="{uid}" aria-label="この項目の原本を確認">{original_label}</button>'
            f'<button data-reader-action="unit-details" data-unit-id="{uid}" aria-label="この項目の訳文・原文・注記">{compare_label}</button></div></div>')

    def display_group_markup(group):
        members=[byid[uid] for uid in group['ids']]
        ja=display_segment_text(group,byid,'ja');en=display_segment_text(group,byid,'en')
        def fields(value,language):
            value=esc(value)
            if group['kind']=='inference-catalog':
                labels=(['処理内容：','例：','静的知識：','典型的なタスク型：','使用されるテンプレート：','制御上の振る舞い：','計算手法：','備考：']
                    if language=='ja' else ['Operation:','Example:','Static knowledge:','Typical task types:','Used in templates:','Control behavior:','Computational methods:','Remarks:'])
            elif group['kind']=='task-characterization':
                labels=(['目標　','典型例　','用語　','入力　','出力　','特徴　','出典　'] if language=='ja'
                        else ['Goal ','Typical example ','Terminology ','Input ','Output ','Features ','Reference '])
            else:return value
            for label in labels:value=value.replace(label,'<strong class="catalog-field">'+label+'</strong>',1)
            return value
        continuation=''
        if group['continues'] and group['heading_id']:
            heading=byid[group['heading_id']]
            continuation=f'<p class="flow-continuation"><a href="#{esc(heading["id"])}">{esc(heading["ja"])} · 続き</a></p>'
        elif members[0].get('display_continuation_from'):
            previous=byid[members[0]['display_continuation_from']]
            if previous['page']!=members[0]['page']:continuation=f'<p class="flow-continuation"><a href="#{previous["id"]}">PDF {previous["page"]}の本文から続く</a></p>'
        following=''
        if members[-1].get('display_continuation_to'):
            next_unit=byid[members[-1]['display_continuation_to']]
            if next_unit['page']!=members[-1]['page']:following=f'<p class="flow-continuation"><a href="#{next_unit["id"]}">PDF {next_unit["page"]}の本文へ続く</a></p>'
        return (f'<div class="reading-flow-group" id="{group["id"]}" data-reading-group="{group["id"]}" data-group-kind="{group["kind"]}" data-unit-ids="{" ".join(group["ids"])}">'
                +continuation+'<div class="flow-texts">'
                +f'<div class="flow-ja" lang="ja" translate="no">{fields(ja,"ja")}</div><div class="flow-en" lang="en" translate="no">{fields(en,"en")}</div></div>'+following
                +'<details class="flow-unit-details"><summary>文ごとの対訳・注記・原本の位置</summary>'
                +''.join(unit_markup(u) for u in members)+'</details></div>')

    for p,info in zip(structure['pages'],pages):
        pn=p['page'];printed=info['printed_page'];label=f'PDF {pn} / 472'+(f' · 原本 {printed}' if printed else ' · 前付')
        chunks.append(f'<section class="book-page{" is-blank" if p["blank"] else ""}" id="page-{pn:04}" data-page="{pn}" data-printed-page="{esc(printed or "")}"><header class="page-boundary"><span class="page-label">{esc(label)}</span>')
        for u in bypage[pn]:
            if u['kind'] in ['running_header','page_number']:
                chunks.append('<span class="running-header">'+unit_markup(u,small=True)+'</span>')
        chunks.append('</header>')
        for item in p['items']:
            if item['id'] in display_overlay['inline_decorations']:continue
            members=byitem[item['id']]
            extraction=figure_extractions['entries'].get(item['id'])
            if extraction:members=[u for u in members if not u.get('display_as_prose')]
            natural=(item['id'] in display_overlay['display_as_prose'] or item['kind']!='figure' or (members and all(u['kind'] in ['contents_entry','index_entry','text_fragment','code_comment'] for u in members)))
            if natural:
                for u in members:
                    if u['id'] in group_starts:chunks.append(display_group_markup(group_starts[u['id']]))
                    elif u['id'] not in grouped_ids:chunks.append(unit_markup(u,item))
                continue
            x0,y0,x1,y1=extraction['display_crop_bbox'] if extraction else item['crop_bbox'];width=x1-x0;height=y1-y0
            extra=' cover-figure' if pn==1 else (' ornamental-rule' if height<8 and not members else '')
            chunks.append(f'<figure class="bilingual-figure{extra}" id="{item["id"]}" data-figure-id="{item["id"]}" data-page="{pn}"><div class="figure-viewport">'
                f'<svg class="figure-svg" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" data-page="{pn}" viewBox="{x0:.5f} {y0:.5f} {width:.5f} {height:.5f}" width="{width:.5f}" height="{height:.5f}" role="img" aria-label="PDF {pn}の図表">'
                f'<use href="#source-svg-{pn:04}" xlink:href="#source-svg-{pn:04}" width="{p["width"]:g}" height="{p["height"]:g}"/></svg></div>')
            if members:
                chunks.append('<div class="figure-toolbar"><span class="figure-language-label">図内：日本語</span><span>長いラベルは一覧で全文を確認できます</span></div><details class="figure-labels"><summary>図の日本語ラベルと原文</summary><table><thead><tr><th>日本語</th><th>英語原文</th><th class="label-tools">照合</th></tr></thead><tbody>')
                for u in members:chunks.append(unit_markup(u,row=True))
                chunks.append('</tbody></table></details>')
            chunks.append('</figure>')
            if extraction:
                for uid in extraction['extracted_unit_ids']:
                    if uid in group_starts:chunks.append(display_group_markup(group_starts[uid]))
                    elif uid not in grouped_ids:chunks.append(unit_markup(byid[uid],item))
        chunks.append('</section>')
    assert len(seen)==len(units) and set(seen)==set(byid) and len(set(seen))==len(seen)
    chunks.append('</main><div id="source-svg-pool" aria-hidden="true">')
    for page in range(1,473):
        source=(ROOT/f'work/converted-svg/page-{page:04}.svg').read_text()
        chunks.append(source.replace('<svg ',f'<svg id="source-svg-{page:04}" ',1))
    chunks.append('</div><script type="application/json" id="book-data">'+dumps(book)+'</script>')
    chunks.append('<script type="application/json" id="translation-data">'+dumps(data)+'</script>')
    pdf=ROOT/'upload/ck-book.pdf'
    assert sha(pdf)==book['source_sha256']
    chunks.append('<script type="application/octet-stream" id="source-pdf-data">'+base64.b64encode(pdf.read_bytes()).decode()+'</script>')
    chunks.append('<script>'+(PROJECT/'ui/viewer.js').read_text()+'</script></body></html>')
    target=out/'ck-book.html';target.write_text(''.join(chunks))
    (out/'translation-data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print(json.dumps({'path':str(target),'bytes':target.stat().st_size,'sha256':sha(target),'translated_units':len(translations),'missing_units':len(missing),'preview':args.preview},ensure_ascii=False))

if __name__=='__main__':main()
