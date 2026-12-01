#!/usr/bin/env python3
"""Check the actual embedded font outlines against every generated label box."""
from pathlib import Path
import argparse,hashlib,json,math,re,sys
from lxml import etree
PROJECT=Path(__file__).resolve().parent;ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

def mul(a,b):
    return (a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5])
def matrix(value):
    out=(1,0,0,1,0,0)
    for op,args in re.findall(r'(matrix|translate|scale|rotate)\(([^)]+)\)',value or ''):
        n=list(map(float,re.split(r'[ ,]+',args.strip())))
        if op=='matrix':m=tuple(n)
        elif op=='translate':m=(1,0,0,1,n[0],n[1] if len(n)>1 else 0)
        elif op=='scale':m=(n[0],0,0,n[1] if len(n)>1 else n[0],0,0)
        else:
            r=math.radians(n[0]);m=(math.cos(r),math.sin(r),-math.sin(r),math.cos(r),0,0)
            if len(n)==3:m=mul(mul((1,0,0,1,n[1],n[2]),m),(1,0,0,1,-n[1],-n[2]))
        out=mul(out,m)
    return out
def transform_point(m,x,y):return (m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5])

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--html',type=Path,default=ROOT/'output/ck-book-ja/ck-book.html');args=ap.parse_args()
    stats=json.loads((PROJECT/'reports/full-document-dom.json').read_text());raw=args.html.read_bytes()
    if stats['html_sha256']!=hashlib.sha256(raw).hexdigest():raise ValueError('Different HTML build from exported SVGs')
    data=json.loads(re.search(rb'<script\b[^>]*\bid="translation-data"[^>]*>(.*?)</script>',raw,re.S)[1])
    retained_clips=data.get('label_clip_insets',{});clip_checked=[];clip_failures=[]
    fontpath=args.html.parent/'fonts/CKJapanese-Regular.woff2';font=TTFont(fontpath);em=font['head'].unitsPerEm;cmap=font.getBestCmap();glyphs=font.getGlyphSet();hmtx=font['hmtx'].metrics;cache={}
    fallback_path=args.html.parent/'fonts/CKSymbols-Regular.woff2'
    fallback=TTFont(fallback_path) if fallback_path.exists() else None
    def glyph(char):
        cp=ord(char)
        if cp not in cache:
            selected=font if cp in cmap else fallback
            if selected is None or cp not in selected.getBestCmap():return None
            selected_glyphs=selected.getGlyphSet();selected_em=selected['head'].unitsPerEm
            name=selected.getBestCmap()[cp];pen=BoundsPen(selected_glyphs);selected_glyphs[name].draw(pen)
            cache[cp]=(selected['hmtx'].metrics[name][0]/selected_em,tuple(x/selected_em for x in pen.bounds) if pen.bounds else None)
        return cache[cp]
    failures=[];checked=[];missing=[];maximum_overflow=0
    for exported in stats['svg_exports']:
        pn=exported['page'];file=PROJECT/f'reports/translated-svg-samples/page-{pn:04}.svg';value=file.read_bytes()
        if hashlib.sha256(value).hexdigest()!=exported['sha256']:raise ValueError('Changed SVG export '+str(pn))
        root=etree.fromstring(value,etree.XMLParser(huge_tree=True))
        for group in root.xpath('//*[@data-ja-unit]'):
            uid=group.get('data-ja-unit');expected=list(map(float,group.get('data-fit-box').split()));ink=[]
            for span in group.xpath('.//*[local-name()="tspan"]'):
                text=span.getparent();size=float(text.get('font-size'));x=float(span.get('x',text.get('x','0')));y=float(span.get('y',text.get('y','0')))
                chain=list(reversed(list(span.iterancestors())))+[span];m=(1,0,0,1,0,0)
                for element in chain:m=mul(m,matrix(element.get('transform')))
                for char in ''.join(span.itertext()):
                    g=glyph(char)
                    if g is None:missing.append({'unit':uid,'character':char,'codepoint':ord(char)});continue
                    advance,bounds=g
                    if bounds:
                        x0=x+bounds[0]*size;x1=x+bounds[2]*size;y0=y-bounds[3]*size;y1=y-bounds[1]*size
                        ink.extend(transform_point(m,a,b) for a,b in [(x0,y0),(x0,y1),(x1,y0),(x1,y1)])
                    x+=advance*size
            if not ink:continue
            actual=[min(v[0] for v in ink),min(v[1] for v in ink),max(v[0] for v in ink),max(v[1] for v in ink)]
            overflow=max(expected[0]-actual[0],expected[1]-actual[1],actual[2]-expected[2],actual[3]-expected[3],0)
            maximum_overflow=max(maximum_overflow,overflow)
            entry={'id':uid,'page':pn,'font_outline_box':[round(v,5) for v in actual],'source_label_box':expected,'overflow_points':round(overflow,6)}
            checked.append(entry)
            if overflow>.03:failures.append(entry)
            if uid in retained_clips:
                for clip in retained_clips[uid]['retained_clips']:
                    b=clip['bbox'];clearance=retained_clips[uid]['clearance_points']
                    beyond=max(b[0]+clearance-actual[0],b[1]+clearance-actual[1],actual[2]-b[2]+clearance,actual[3]-b[3]+clearance,0)
                    clip_entry={'id':uid,'clip_id':clip['id'],'clip_bbox':b,'font_outline_box':actual,'clearance_points':clearance,'overflow_points':round(beyond,6)}
                    clip_checked.append(clip_entry)
                    if beyond>.03:clip_failures.append(clip_entry)
    font.close()
    if fallback:fallback.close()
    result={'status':'PASS' if not failures and not missing and not clip_failures and {x['id'] for x in clip_checked}==set(retained_clips) else 'FAIL','html_sha256':stats['html_sha256'],'font_sha256':hashlib.sha256(fontpath.read_bytes()).hexdigest(),
        'fallback_font_sha256':hashlib.sha256(fallback_path.read_bytes()).hexdigest() if fallback_path.exists() else None,
        'method':'Actual WOFF2 glyph outlines and advances (Japanese face and embedded symbol fallback), transformed through the generated SVG. Kerning and ligatures are disabled for these labels.',
        'checked_svg_pages':len(stats['svg_exports']),'checked_labels':len(checked),'maximum_overflow_points':maximum_overflow,'tolerance_points':.03,'missing_glyphs':missing,'outside_label_box':failures,'labels':checked,
        'shared_shape_clip_labels_checked':len(clip_checked),'shared_shape_clip_checks':clip_checked,'outside_shared_shape_clips':clip_failures,
        'preview':stats['preview'],'scope':'The visible full or explicitly shortened label fits its display box. Horizontally expanded boxes are separately checked to remain inside their unchanged source nodes without overlapping other text. Full translations remain in the paired text table; this check does not assert translation meaning or live browser rasterization.'}
    (PROJECT/'reports/translated-label-bounds.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in result.items() if k not in ['labels','outside_label_box','missing_glyphs']}));print('outside',len(failures),'missing',len(missing))
    raise SystemExit(0 if result['status']=='PASS' else 1)

if __name__=='__main__':main()
