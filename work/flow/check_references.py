#!/usr/bin/env python3
"""Compare actual SVG <use> instances to direct source crops in Inkscape."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json, os, subprocess, sys
from lxml import etree as E
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'work'))
from verify_visual import compare
NS='http://www.w3.org/2000/svg'
XL='http://www.w3.org/1999/xlink'
OUT=ROOT/'tmp/flow-reference-check'
OUT.mkdir(exist_ok=True)


def main():
    structure=json.loads((ROOT/'work/flow/structure.json').read_text())
    boxes=json.loads((ROOT/'work/flow/ink-bounds.json').read_text())['records']
    checks=[]
    for pn in [5,21,66,240,279,458]:
        figs=[i for i in structure['pages'][pn-1]['items'] if i['kind']=='figure']
        item=next((i for i in figs if i['source_ids']),figs[0])
        checks.append((item['id'],pn,item['crop_bbox'],f'source-svg-{pn:04}',2))
    for identifier in ['p0005-t0013','p0005-t0025','p0012-t0010','p0102-t0024','p0120-t0012','p0249-t0026','p0377-t0036']:
        x0,y0,x1,y1=boxes[identifier]
        checks.append((identifier,int(identifier[1:5]),[x0-.15,y0-.15,x1+.15,y1+.15],identifier,20))

    def check(item):
        label,pn,box,target,scale=item
        source=E.parse(str(ROOT/f'work/converted-svg/page-{pn:04}.svg'),E.XMLParser(huge_tree=True)).getroot()
        source.set('id',f'source-svg-{pn:04}')
        x0,y0,x1,y1=box
        width,height=x1-x0,y1-y0
        direct=deepcopy(source)
        direct.set('viewBox',f'{x0} {y0} {width} {height}')
        direct.set('width',str(width));direct.set('height',str(height))
        wrapper=E.Element(f'{{{NS}}}svg',nsmap={None:NS,'xlink':XL},width=str(width),height=str(height),viewBox=f'{x0} {y0} {width} {height}')
        E.SubElement(wrapper,f'{{{NS}}}defs').append(source)
        use=E.SubElement(wrapper,f'{{{NS}}}use',href='#'+target)
        use.set(f'{{{XL}}}href','#'+target)
        if target.startswith('source-svg'):
            use.set('width',source.get('width'));use.set('height',source.get('height'))
        env=dict(os.environ,FONTCONFIG_FILE=str(ROOT/'work/fonts.conf'),XDG_CACHE_HOME=str(ROOT/'work/cache'),INKSCAPE_PROFILE_DIR=str(ROOT/'work/inkscape'),TMPDIR=str(ROOT/'tmp'))
        for name,node in [('direct',direct),('use',wrapper)]:
            path=OUT/f'{label}-{name}.svg';png=OUT/f'{label}-{name}.png'
            path.write_bytes(E.tostring(node))
            subprocess.run(['inkscape',str(path),'--export-type=png','--export-filename='+str(png),
                            '--export-width='+str(round(width*scale)),'--export-background=white','--export-background-opacity=1'],
                           env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True,timeout=60)
        return {'id':label,'page':pn,'target':target,**compare(OUT/f'{label}-direct.png',OUT/f'{label}-use.png')}
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(check,checks))
    result={'renderer':'Inkscape 1.4','method':'Direct original crop versus local SVG <use> reference instance, same renderer and output size.',
            'not_a_browser_test':True,'cases':results,
            'all_pixel_identical':all(x.get('same_size') and x['max_abs_0_255']==0 for x in results)}
    (OUT/'reference-checks.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
