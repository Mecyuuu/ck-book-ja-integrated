#!/usr/bin/env python3
"""Render every page, comparing the editable SVG to source outlines and PDF."""
from pathlib import Path
import concurrent.futures
import json
import os
import subprocess
import time

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
TMP=ROOT/'tmp/visual-verification'


def compare(a,b):
    x=np.asarray(Image.open(a).convert('RGB'),dtype=np.int16)
    y=np.asarray(Image.open(b).convert('RGB'),dtype=np.int16)
    if x.shape!=y.shape:return {'same_size':False,'a':list(x.shape),'b':list(y.shape)}
    delta=np.abs(x-y)
    p=delta.max(axis=2)
    ink=(x.min(axis=2)<245)|(y.min(axis=2)<245)
    return {'same_size':True,'mean_abs_0_255':round(float(delta.mean()),7),
            'max_abs_0_255':int(delta.max()),
            'different_pixels_pct':round(float((p>0).mean()*100),7),
            'pixels_error_gt16_pct':round(float((p>16).mean()*100),7),
            'pixels_error_gt64_pct':round(float((p>64).mean()*100),7),
            'ink_mean_abs_0_255':round(float(delta[ink].mean()),7) if ink.any() else 0}


def render_page(pn):
    doc=fitz.open(ROOT/'upload/ck-book.pdf')
    page=doc[pn-1]
    reference=TMP/'source-svg'/f'page-{pn:04}.svg'
    reference.write_text(page.get_svg_image(text_as_path=True))
    pdf_png=TMP/'pdf'/f'page-{pn:04}.png'
    page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(pdf_png)
    env=dict(os.environ)
    env['FONTCONFIG_FILE']=str(WORK/'fonts.conf')
    env['XDG_CACHE_HOME']=str(WORK/'cache')
    env['INKSCAPE_PROFILE_DIR']=str(WORK/'inkscape')
    env['TMPDIR']=str(ROOT/'tmp')
    for kind,path in [('reference',reference),('converted',WORK/'converted-svg'/f'page-{pn:04}.svg')]:
        dest=TMP/kind/f'page-{pn:04}.png'
        cmd=['inkscape',str(path),'--export-type=png','--export-filename='+str(dest),
             '--export-width='+str(round(page.rect.width*2)),
             '--export-background=white','--export-background-opacity=1']
        result=subprocess.run(cmd,env=env,capture_output=True,timeout=60)
        if result.returncode or not dest.exists():
            raise RuntimeError(f'page {pn} {kind}: '+result.stderr.decode()[-1000:])
    reference_png=TMP/'reference'/f'page-{pn:04}.png'
    converted_png=TMP/'converted'/f'page-{pn:04}.png'
    return {'page':pn,'source_pdf_vs_source_svg':compare(pdf_png,reference_png),
            'source_svg_vs_editable_svg':compare(reference_png,converted_png),
            'source_pdf_vs_editable_svg':compare(pdf_png,converted_png)}


def contact_sheets():
    font=ImageFont.load_default()
    for start in range(1,473,20):
        sheet=Image.new('RGB',(5*210,4*300),'#dfe3e8')
        draw=ImageDraw.Draw(sheet)
        for k,pn in enumerate(range(start,min(start+20,473))):
            im=Image.open(TMP/'converted'/f'page-{pn:04}.png').convert('RGB')
            im.thumbnail((202,272))
            x=(k%5)*210+(210-im.width)//2;y=(k//5)*300+22
            sheet.paste(im,(x,y))
            draw.text(((k%5)*210+8,(k//5)*300+5),f'PDF {pn}',font=font,fill='black')
        sheet.save(TMP/'contact'/f'pages-{start:04}-{min(start+19,472):04}.jpg',quality=88)


def main():
    for name in ['source-svg','pdf','reference','converted','contact']:(TMP/name).mkdir(parents=True,exist_ok=True)
    results=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(render_page,pn) for pn in range(1,473)]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
            if len(results)%20==0:print(f'Visually rendered {len(results)}/472',flush=True)
    results.sort(key=lambda x:x['page'])
    summary={}
    for key in ['source_pdf_vs_source_svg','source_svg_vs_editable_svg','source_pdf_vs_editable_svg']:
        summary[key]={'max_mean_abs':max(r[key]['mean_abs_0_255'] for r in results),
                      'average_mean_abs':sum(r[key]['mean_abs_0_255'] for r in results)/len(results),
                      'max_pixels_error_gt64_pct':max(r[key]['pixels_error_gt64_pct'] for r in results),
                      'largest_differences':sorted([{'page':r['page'],**r[key]} for r in results],key=lambda x:-x['mean_abs_0_255'])[:20]}
    output={'pages':472,'scale':2,'resolution_dpi':144,'pdf_renderer':'PyMuPDF '+fitz.VersionBind,
            'svg_renderer':'Inkscape 1.4','fonts':'Local outline-matched OpenType fonts, same outlines as embedded WOFF',
            'summary':summary,'results':results}
    (WORK/'visual-verification.json').write_text(json.dumps(output,indent=2))
    contact_sheets()
    print(json.dumps(summary,indent=2),flush=True)


if __name__=='__main__':main()
