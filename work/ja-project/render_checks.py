#!/usr/bin/env python3
"""Local Japanese layout fixtures. This renderer is not a live browser."""
from pathlib import Path
import argparse,copy,hashlib,json,logging,re,sys
from lxml import html,etree
PROJECT=Path(__file__).resolve().parent;ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
from weasyprint import HTML
import fitz
logging.getLogger('weasyprint').setLevel(logging.ERROR)

def screen_css(css,width):
    parts=[];cursor=0
    while (m:=re.search(r'@media\s*([^{}]+)\{',css[cursor:])):
        start=cursor+m.start();body_start=cursor+m.end();depth=1;end=body_start
        while depth:
            if css[end]=='{':depth+=1
            elif css[end]=='}':depth-=1
            end+=1
        parts.append(css[cursor:start]);condition=m[1]
        maximum=re.search(r'max-width:\s*(\d+)px',condition)
        if 'print' not in condition and (not maximum or width<=int(maximum[1])):parts.append(css[body_start:end-1])
        cursor=end
    parts.append(css[cursor:]);return ''.join(parts)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'tmp/ja-preview/ck-book.html');ap.add_argument('--quick',action='store_true');args=ap.parse_args()
    text=args.html.read_text();css=re.search(r'<style>(.*?)</style>',text,re.S)[1]
    reading=html.fromstring(text.split('<div id="source-svg-pool"')[0]+'</body></html>')
    stats_raw=(PROJECT/'reports/full-document-dom.json').read_bytes();stats=json.loads(stats_raw);data=json.loads(re.search(r'<script type="application/json" id="translation-data">(.*?)</script>',text,re.S)[1]);units={u['id']:u for u in data['units']}
    html_hash=hashlib.sha256(text.encode()).hexdigest()
    if stats['html_sha256']!=html_hash:raise ValueError('DOM/SVG export belongs to a different HTML build')
    exported={x['page']:x['sha256'] for x in stats.get('svg_exports',[])}
    figures={}
    for s in stats['label_stats']:
        u=units[s['id']];f=u.get('figure_id') or u.get('item_id')
        if s.get('font_size'):figures[f]=min(figures.get(f,99),s['font_size'])
    out=ROOT/'tmp/ja-layout';out.mkdir(exist_ok=True)
    cases=[('chapter-ja',[18,19],960,'ja'),('chapter-parallel',[18],1280,'parallel'),('chapter-mobile',[18,19],390,'ja'),('labels-ja',[24],960,'ja'),('table-ja',[66],960,'ja'),('table-mobile',[66],390,'ja')]
    if args.quick:cases=cases[:3]
    else:cases += [('extracted-prose',[33],960,'ja'),('inline-prose',[125,127],960,'ja'),('task-characterization',[160],960,'parallel'),('knowledge-model',[111],960,'ja'),('inference',[161],960,'ja'),('screenshot',[229],960,'ja'),('implementation',[328],960,'ja'),('guidelines',[341],960,'ja'),('catalog',[349,350],960,'parallel'),('advanced',[355],960,'parallel'),('notation',[454],960,'ja'),('references',[458,459],960,'ja'),('references-continuation',[460,461,462],960,'parallel'),('index',[468],390,'ja')]
    results=[]
    for name,pages,width,mode in cases:
        sections=[]
        for pn in pages:
            section=copy.deepcopy(reading.get_element_by_id(f'page-{pn:04}'))
            for fig in section.xpath('.//figure'):
                svg=fig.xpath('.//*[local-name()="svg"]')[0];use=svg.xpath('./*[local-name()="use"]')[0]
                source_path=PROJECT/f'reports/translated-svg-samples/page-{pn:04}.svg'
                if pn in exported:
                    source=source_path.read_text();ref=f'#ja-source-svg-{pn:04}'
                    if hashlib.sha256(source.encode()).hexdigest()!=exported[pn]:raise ValueError('SVG export hash mismatch on page '+str(pn))
                else:source=(ROOT/f'work/converted-svg/page-{pn:04}.svg').read_text().replace('<svg ',f'<svg id="source-svg-{pn:04}" ',1);ref=f'#source-svg-{pn:04}'
                defs=etree.Element('defs');defs.append(etree.fromstring(source.encode(),etree.XMLParser(huge_tree=True)));svg.insert(0,defs)
                use.set('href',ref);use.set('xlink:href',ref)
                bbox=list(map(float,(svg.get('viewBox') or svg.get('viewbox')).split()));fsize=figures.get(fig.get('id'))
                if fsize:svg.set('style',f'min-width:{bbox[2]*12/fsize:.1f}px')
            sections.append(etree.tostring(section,encoding='unicode',method='html'))
        extra=f'@page{{size:{width}px 30000px;margin:0}}html,body{{margin:0}}.book-page{{content-visibility:visible;contain:none}}#reader-main{{padding-bottom:0}}'
        # Keep figures clipped inside their intended horizontal scroll viewport;
        # the renderer cannot scroll but preserves the full SVG in its fixture.
        extra+='.figure-viewport{overflow:hidden} .unit-tools{opacity:1} details:not([open])>:not(summary){display:none}'
        document='<!doctype html><html lang="ja"><meta charset="utf-8"><style>'+screen_css(css,width)+extra+'</style><body data-reading-mode="'+mode+'" data-reference-open="false"><main id="reader-main">'+''.join(sections)+'</main></body></html>'
        (out/(name+'.html')).write_text(document)
        rendered=HTML(string=document,base_url=str(ROOT),media_type='screen').render();bottom=0;overflow=[];intentional=[]
        for page in rendered.pages:
            for box in page._page_box.descendants():
                element=getattr(box,'element',None)
                if element is None or element.tag in ('html','body','main'):continue
                bottom=max(bottom,box.position_y+box.height)
                if box.width>0 and (box.position_x < -1 or box.position_x+box.width>width+1):
                    detail={'tag':element.tag,'class':element.get('class'),'x':round(box.position_x,2),'width':round(box.width,2)}
                    if element.get('class')=='figure-svg':intentional.append(detail)
                    else:overflow.append(detail)
        target=out/(name+'.pdf');rendered.write_pdf(target);pdf=fitz.open(target)
        clip=fitz.Rect(0,0,width*.75,min(30000,bottom+25)*.75);pdf[0].get_pixmap(matrix=fitz.Matrix(4/3,4/3),clip=clip,alpha=False).save(out/(name+'.png'))
        results.append({'case':name,'source_pages':pages,'mode':mode,'viewport_css_pixels':width,'height_css_pixels':round(bottom,2),'rendered_pages':len(pdf),'unexpected_horizontal_overflow':overflow,'intentional_figure_scroll_widths':intentional,'png':str(out/(name+'.png')),'png_sha256':hashlib.sha256((out/(name+'.png')).read_bytes()).hexdigest()})
        print(json.dumps({'case':name,'height':round(bottom),'overflow':len(overflow),'wide_figures':len(intentional)}),flush=True)
    result={'method':'Local WeasyPrint 70 screen-style HTML/CSS rendering, not a live browser','preview':data['preview'],'adaptations':['SVG originals/translated copies are expanded into each local fixture definition to support this renderer.','Screen-width media rules are applied explicitly.','Wide figures are clipped at the scroll container because this renderer has no interactive scrolling.'],'cases':results,'all_cases_without_unexpected_overflow':all(not c['unexpected_horizontal_overflow'] for c in results)}
    result['html_sha256']=html_hash
    result['dom_inventory_sha256']=hashlib.sha256(stats_raw).hexdigest()
    result['status']='PASS' if result['all_cases_without_unexpected_overflow'] else 'FAIL'
    (PROJECT/'reports/layout-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
