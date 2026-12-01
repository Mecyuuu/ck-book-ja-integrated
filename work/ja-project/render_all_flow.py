#!/usr/bin/env python3
"""Render every reading unit and expanded label table for overflow/coverage QA."""
from pathlib import Path
import argparse,hashlib,json,logging,re,sys,time
from collections import Counter
PROJECT=Path(__file__).resolve().parent;ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
from weasyprint import HTML
from render_checks import screen_css
logging.getLogger('weasyprint').setLevel(logging.ERROR)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'output/ck-book-ja/ck-book.html');ap.add_argument('--width',type=int,required=True);ap.add_argument('--mode',choices=['ja','parallel'],default='ja');args=ap.parse_args()
    start=time.time();text=args.html.read_text();css=re.search(r'<style>(.*?)</style>',text,re.S)[1]
    content=text.split('<main id="reader-main">',1)[1].split('</main>',1)[0]
    data=json.loads(re.search(r'<script type="application/json" id="translation-data">(.*?)</script>',text,re.S)[1]);units={u['id']:u for u in data['units']}
    stats=json.loads((PROJECT/'reports/full-document-dom.json').read_text());sizes={}
    if stats['html_sha256']!=hashlib.sha256(text.encode()).hexdigest():raise ValueError('DOM/SVG export belongs to a different HTML build')
    exported={x['page']:x['sha256'] for x in stats.get('svg_exports',[])}
    for label in stats['label_stats']:
        unit=units[label['id']];identifier=unit.get('figure_id') or unit.get('item_id')
        sizes[identifier]=min(sizes.get(identifier,100),label['font_size'])
    adapted=0;translated_pages=set();svg_cache={}
    pattern=r'(<figure\b[^>]*\bid="([^"]+)"[^>]*><div class="figure-viewport">)(<svg class="figure-svg"[^>]*>)(<use[^>]*/>)(</svg>)'
    def expand(match):
        nonlocal adapted
        opening,identifier,svg,use,closing=match.groups();pn=int(re.search(r'data-page="(\d+)"',svg)[1]);bbox=list(map(float,re.search(r'viewBox="([^"]+)"',svg)[1].split()))
        if pn not in svg_cache:
            file=PROJECT/f'reports/translated-svg-samples/page-{pn:04}.svg'
            if pn in exported:
                value=file.read_text()
                if hashlib.sha256(value.encode()).hexdigest()!=exported[pn]:raise ValueError('SVG export hash mismatch on page '+str(pn))
                svg_cache[pn]=(value,f'ja-source-svg-{pn:04}');translated_pages.add(pn)
            else:
                if any(u['page']==pn and u.get('figure_id')==identifier and not u.get('protected') and u['ja']!=u['en'] for u in data['units']):raise ValueError('Missing translated SVG export on page '+str(pn))
                svg_cache[pn]=((ROOT/f'work/converted-svg/page-{pn:04}.svg').read_text().replace('<svg ',f'<svg id="source-svg-{pn:04}" ',1),f'source-svg-{pn:04}')
        source,source_id=svg_cache[pn];use=re.sub(r'(?:ja-)?source-svg-\d{4}',source_id,use)
        if identifier in sizes:svg=svg[:-1]+f' style="min-width:{bbox[2]*12/sizes[identifier]:.2f}px">'
        adapted+=1;return opening+svg+'<defs>'+source+'</defs>'+use+closing
    content=re.sub(pattern,expand,content)
    # Include every full label translation and note in the layout coverage check.
    content=re.sub(r'<details(?![^>]*\bopen\b)([^>]*)>',r'<details open\1>',content)
    width=args.width
    extra=f'@page{{size:{width}px 30000px;margin:0}}html,body{{margin:0}}.book-page{{content-visibility:visible;contain:none}}#reader-main{{padding-bottom:0}}.figure-viewport{{overflow:hidden}}.unit-tools{{opacity:1}}'
    document='<!doctype html><html lang="ja"><meta charset="utf-8"><style>'+screen_css(css,width)+extra+'</style><body data-reading-mode="'+args.mode+'" data-reference-open="false"><main id="reader-main">'+content+'</main></body></html>'
    out=ROOT/'tmp/ja-all-flow';out.mkdir(exist_ok=True);fixture=out/f'all-{args.mode}-{width}.html';fixture.write_text(document)
    print(json.dumps({'phase':'fixture_ready','width':width,'mode':args.mode,'figures':adapted,'bytes':fixture.stat().st_size}),flush=True)
    rendered=HTML(string=document,base_url=str(ROOT),media_type='screen').render()
    found_units=set();found_pages=set();overflow=[];wide=set();text_boxes=0
    for number,page in enumerate(rendered.pages,1):
        for box in page._page_box.descendants():
            element=getattr(box,'element',None)
            if element is None:continue
            uid=element.get('data-unit-id')
            if uid in units:found_units.add(uid)
            if element.get('id','').startswith('page-'):found_pages.add(element.get('id'))
            if type(box).__name__=='TextBox':text_boxes+=1
            if element.tag in ('html','body','main') or box.width<=0:continue
            if box.position_x<-.75 or box.position_x+box.width>width+.75:
                if element.get('class')=='figure-svg':wide.add((element.get('data-page'),round(box.width,2)))
                else:overflow.append({'rendered_page':number,'tag':str(element.tag),'class':element.get('class'),'id':uid or element.get('id'),'x':round(box.position_x,2),'width':round(box.width,2)})
        print(json.dumps({'phase':'layout_page_checked','page':number,'of':len(rendered.pages)}),flush=True)
    missing=sorted(set(units)-found_units)
    result={'status':'PASS' if not overflow and not missing and len(found_pages)==472 else 'FAIL','method':'WeasyPrint 70 local HTML/CSS layout; all label tables and notes expanded. Not a live browser.',
        'html_sha256':hashlib.sha256(text.encode()).hexdigest(),'dom_inventory_sha256':hashlib.sha256((PROJECT/'reports/full-document-dom.json').read_bytes()).hexdigest(),
        'width_css_pixels':width,'mode':args.mode,'preview':data.get('preview'), 'source_pages_found':len(found_pages),'units_found':len(found_units),'expected_units':len(units),'missing_units':missing,
        'rendered_layout_pages':len(rendered.pages),'text_boxes':text_boxes,'unexpected_horizontal_overflow':overflow,'intentional_wide_figure_count':len(wide),
        'fixture_svg_figures':adapted,'translated_svg_pages':len(translated_pages),'seconds':round(time.time()-start,2),
        'adaptations':['Original or translated SVG page is embedded into local figure definitions for renderer reference resolution.','Viewport media queries are applied explicitly.','Figure scroll containers clip the wide SVG in this static renderer.','All details are expanded to check every full translation and note.']}
    target=PROJECT/f'reports/all-flow-{args.mode}-{width}.json';target.write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['unexpected_horizontal_overflow','adaptations']}),flush=True)
    raise SystemExit(0 if result['status']=='PASS' else 1)

if __name__=='__main__':main()
