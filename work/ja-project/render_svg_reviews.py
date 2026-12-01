#!/usr/bin/env python3
"""Render exact embedded glyph outlines for independent figure inspection."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,sys
from lxml import etree
PROJECT=Path(__file__).resolve().parent;ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
NS='http://www.w3.org/2000/svg'

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'output/ck-book-ja/ck-book.html');ap.add_argument('--pages',required=True);ap.add_argument('--output',type=Path,default=ROOT/'tmp/label-rule-review');args=ap.parse_args()
    args.output=args.output.resolve()
    stats=json.loads((PROJECT/'reports/full-document-dom.json').read_text());html_sha=hashlib.sha256(args.html.read_bytes()).hexdigest()
    if stats['html_sha256']!=html_sha:raise ValueError('Stale SVG inventory')
    exports={e['page']:e['sha256'] for e in stats['svg_exports']};args.output.mkdir(parents=True,exist_ok=True)
    fonts={p.stem:TTFont(p) for p in (ROOT/'output/ck-book-html/fonts').glob('*.woff')}
    fonts.update({p.stem.replace('-Regular',''):TTFont(p) for p in (args.html.parent/'fonts').glob('*-Regular.woff2')});cache={}
    def glyph(family,char):
        key=(family,char)
        if key in cache:return cache[key]
        font=fonts.get(family,fonts['CKJapanese'])
        if ord(char) not in font.getBestCmap():font=fonts.get('CKSymbols',font)
        name=font.getBestCmap().get(ord(char))
        if not name:raise ValueError('Missing outline '+family+' '+char)
        glyphs=font.getGlyphSet();pen=SVGPathPen(glyphs);glyphs[name].draw(pen)
        cache[key]=(pen.getCommands(),font['hmtx'].metrics[name][0],font['head'].unitsPerEm);return cache[key]
    records=[]
    for pn in [int(x) for x in args.pages.split(',')]:
        file=PROJECT/f'reports/translated-svg-samples/page-{pn:04}.svg';raw=file.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=exports[pn]:raise ValueError('Changed SVG '+str(pn))
        value=re.sub(rb'<(/?)clippath(?=[\s>])',rb'<\1clipPath',raw);value=value.replace(b' viewbox=',b' viewBox=')
        root=etree.fromstring(value,etree.XMLParser(huge_tree=True));count=0
        for text in root.xpath('//*[local-name()="text"]'):
            if text.get('display')=='none' or text.get('visibility')=='hidden':continue
            family=text.get('font-family','CKJapanese').split(',')[0].strip(' "');size=float(text.get('font-size','9'));replacement=etree.Element('{'+NS+'}g',attrib=dict(text.attrib))
            replacement.attrib.pop('font-family',None);replacement.attrib.pop('font-size',None)
            for span in text:
                if etree.QName(span).localname!='tspan':continue
                xs=[float(x) for x in re.split(r'[ ,]+',span.get('x',text.get('x','0')).strip())];ys=[float(x) for x in re.split(r'[ ,]+',span.get('y',text.get('y','0')).strip())];x=xs[0];y=ys[0]
                target=replacement
                if span.get('transform'):target=etree.SubElement(replacement,'{'+NS+'}g',transform=span.get('transform'))
                for i,char in enumerate(''.join(span.itertext())):
                    if i<len(xs):x=xs[i]
                    if i<len(ys):y=ys[i]
                    d,advance,em=glyph(family,char);scale=size/em
                    if d:etree.SubElement(target,'{'+NS+'}path',d=d,transform=f'translate({x} {y}) scale({scale} {-scale})')
                    x+=advance*scale
            text.getparent().replace(text,replacement);count+=1
        target=args.output/f'page-{pn:04}-outlined.svg';target.write_bytes(etree.tostring(root))
        png=args.output/f'page-{pn:04}-ja.png'
        subprocess.run(['inkscape',str(target),'--export-type=png','--export-filename='+str(png),'--export-width=1224'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        records.append({'page':pn,'source_svg_sha256':exports[pn],'outline_file':str(target.relative_to(ROOT)),'outline_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'png':str(png.relative_to(ROOT)),'png_sha256':hashlib.sha256(png.read_bytes()).hexdigest(),'outlined_text_nodes':count})
    for f in fonts.values():f.close()
    (args.output/'render-manifest.json').write_text(json.dumps({'html_sha256':html_sha,'method':'Inkscape with native and translated font glyphs converted to paths at their original advances and transforms. Source HTML is unchanged.','pages':records},ensure_ascii=False,indent=2)+'\n');print('rendered',len(records),'pages')
if __name__=='__main__':main()
