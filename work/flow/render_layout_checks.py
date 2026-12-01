#!/usr/bin/env python3
"""Render screen-style reading fixtures with a local HTML-to-PDF engine.

WeasyPrint does not resolve SVG <use> across separate inline SVG roots. For
these QA fixtures only, source definitions are copied into each figure SVG.
The delivered HTML keeps one original SVG per source page.
"""
from pathlib import Path
import json
import logging
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'work/flow-renderer'))
sys.path.insert(0, str(ROOT/'work'))
from weasyprint import HTML
import fitz
from assemble_book import load_records, font_css
from flow.render_flow import ReadingRenderer

logging.getLogger('weasyprint').setLevel(logging.ERROR)
OUT=ROOT/'tmp/flow-layout'
OUT.mkdir(exist_ok=True)


def main():
    reader=ReadingRenderer(load_records())
    fonts=json.loads((ROOT/'work/fonts.json').read_text())
    css=font_css(fonts)+(ROOT/'work/viewer.css').read_text()
    screen_css=css[:css.index('@media print')]
    mobile=screen_css.split('@media (max-width: 680px) {',1)[1].rsplit('}',1)[0]
    checks=[('prose', [10,11],960),('chapter', [18,19],960),('table',[66],960),
            ('diagram',[240],960),('screen',[329],960),('references',[458],960),
            ('prose-mobile',[10,11],390),('table-mobile',[66],390),('diagram-mobile',[240],390)]
    results=[]
    for name,pages,width in checks:
        content=[]
        for pn in pages:
            source=(ROOT/f'work/converted-svg/page-{pn:04}.svg').read_text().replace('<svg ',f'<svg id="source-svg-{pn:04}" ',1)
            flow=reader.content(pn)
            # Exact original source is inserted unchanged inside each fixture's
            # local SVG definitions. This is a renderer compatibility adapter.
            flow=flow.replace('<use href=', '<defs>'+source+'</defs><use href=')
            content.append(f'<section class="book-page" data-page="{pn}">'+reader.boundary(pn,f'PDF {pn} / 472')+flow+'</section>')
        extra=f'@page {{size:{width}px 24000px;margin:0}}'
        extra+='html,body{margin:0} .book-page{content-visibility:visible;contain:none} main{padding-bottom:0}'
        if width<=680:
            extra+=mobile
        document='<!doctype html><html lang="en"><meta charset="utf-8"><style>'+screen_css+extra+'</style><body data-view="reading"><main>'+''.join(content)+'</main></body></html>'
        (OUT/f'{name}.html').write_text(document)
        rendered=HTML(string=document,base_url=str(ROOT),media_type='screen').render()
        page=rendered.pages[0]
        bottom=0
        overflow=[]
        for box in page._page_box.descendants():
            element=getattr(box,'element',None)
            if element is not None and element.tag not in ('html','body','main'):
                bottom=max(bottom,box.position_y+box.height)
                if box.width>0 and (box.position_x < -1 or box.position_x+box.width>width+1):
                    overflow.append({'tag':element.tag,'class':element.get('class'),'x':round(box.position_x,2),'width':round(box.width,2)})
        pdf=OUT/f'{name}.pdf'
        rendered.write_pdf(pdf)
        doc=fitz.open(pdf)
        # Preview is a crop of the local render, not a live-browser screenshot.
        clip=fitz.Rect(0,0,width*.75,min(24000,bottom+25)*.75)
        pix=doc[0].get_pixmap(matrix=fitz.Matrix(4/3,4/3),clip=clip,alpha=False)
        pix.save(OUT/f'{name}.png')
        results.append({'name':name,'source_pages':pages,'viewport_css_pixels':width,
                        'rendered_pdf_pages':len(doc),'height_css_pixels':round(bottom,2),
                        'horizontal_overflow':overflow,'preview':f'{name}.png'})
        print(name, round(bottom,1), 'overflow',len(overflow),flush=True)
    result={'method':'Local WeasyPrint 70.0 HTML/CSS rendering; not a live browser test',
            'adaptations':['Cross-root SVG references expanded into local SVG definitions in QA fixtures only.',
                           'Narrow-screen media rules applied explicitly because this renderer does not evaluate viewport media queries.'],
            'cases':results,'no_horizontal_overflow':all(not x['horizontal_overflow'] for x in results)}
    (OUT/'layout-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
