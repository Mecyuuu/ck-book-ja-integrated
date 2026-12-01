#!/usr/bin/env python3
"""Exact native glyph outline bounds from the embedded source fonts and SVG."""
from pathlib import Path
import json
import re
from lxml import etree
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

ROOT = Path(__file__).resolve().parents[2]
NS = '{http://www.w3.org/2000/svg}'


def box_union(boxes):
    boxes = [b for b in boxes if b is not None]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes)] if boxes else None


def multiply(a, b):
    aa,ab,ac,ad,ae,af=a
    ba,bb,bc,bd,be,bf=b
    return (aa*ba+ac*bb, ab*ba+ad*bb, aa*bc+ac*bd, ab*bc+ad*bd,
            aa*be+ac*bf+ae, ab*be+ad*bf+af)


def matrix(string):
    if not string:
        return (1,0,0,1,0,0)
    result=(1,0,0,1,0,0)
    for kind, args in re.findall(r'(\w+)\(([^)]+)\)',string):
        vals=[float(x) for x in re.split(r'[,\s]+',args.strip())]
        if kind=='matrix':
            m=tuple(vals)
        elif kind=='translate':
            m=(1,0,0,1,vals[0],vals[1] if len(vals)>1 else 0)
        elif kind=='scale':
            m=(vals[0],0,0,vals[-1],0,0)
        else:
            raise ValueError((kind,args))
        result=multiply(result,m)
    return result


def transform_box(b, m):
    a,c,d,e=b
    aa,ab,ac,ad,ae,af=m
    points=[(aa*x+ac*y+ae,ab*x+ad*y+af) for x,y in [(a,c),(a,e),(d,c),(d,e)]]
    return [min(x[0] for x in points),min(x[1] for x in points),
            max(x[0] for x in points),max(x[1] for x in points)]


def build():
    fonts={}
    for path in (ROOT/'work/fonts-otf').glob('*.otf'):
        f=TTFont(path); gs=f.getGlyphSet(); cmap=f.getBestCmap(); bounds={}
        for code, name in cmap.items():
            pen=BoundsPen(gs);gs[name].draw(pen)
            bounds[chr(code)]=pen.bounds
        fonts[path.stem]={'bounds':bounds,'units':f['head'].unitsPerEm}
    out={}; stats={'native_records':0,'glyphs':0,'space_glyphs':0,'symbols':0}
    canonical=json.loads((ROOT/'output/ck-book-html/verification/book-records.json').read_text())['records']
    recs={r['id']:r for r in canonical}
    for path in sorted((ROOT/'work/converted-svg').glob('page-*.svg')):
        root=etree.parse(str(path), etree.XMLParser(huge_tree=True))
        by_id={e.get('id'):e for e in root.iter() if e.get('id')}
        for text in root.iter(NS+'text'):
            rid=text.get('id')
            if rid not in recs:
                continue
            font=fonts[text.get('font-family')]
            scale=float(text.get('font-size'))/font['units']
            ancestors=list(text.iterancestors())[::-1]
            tm=(1,0,0,1,0,0)
            for a in ancestors+[text]:
                tm=multiply(tm,matrix(a.get('transform')))
            glyph_boxes=[]
            for span in text.iter(NS+'tspan'):
                content=span.text or ''
                xs=[float(v) for v in re.split(r'[,\s]+',span.get('x','').strip()) if v]
                ys=[float(v) for v in re.split(r'[,\s]+',span.get('y','').strip()) if v]
                assert len(xs)==len(content),(rid,len(xs),len(content))
                assert len(ys) in (1,len(content)),(rid,'y')
                for i,char in enumerate(content):
                    stats['glyphs']+=1
                    glyph=font['bounds'].get(char)
                    assert char in font['bounds'],(rid,repr(char))
                    if glyph is None or (glyph[0]==glyph[2] and glyph[1]==glyph[3]):
                        stats['space_glyphs']+=1
                        continue
                    x=xs[i];y=ys[min(i,len(ys)-1)]; gx0,gy0,gx1,gy1=glyph
                    gb=[x+gx0*scale,y-gy1*scale,x+gx1*scale,y-gy0*scale]
                    glyph_boxes.append(transform_box(gb,tm))
            bound=box_union(glyph_boxes)
            out[rid]=[round(v,7) for v in bound] if bound else None
            stats['native_records']+=1
        for use in root.iter(NS+'use'):
            rid=use.get('id')
            if rid not in recs or recs[rid]['kind']!='symbol':
                continue
            definition=by_id[use.get('{http://www.w3.org/1999/xlink}href')[1:]]
            um=(1,0,0,1,0,0)
            for a in list(use.iterancestors())[::-1]+[use]:
                um=multiply(um,matrix(a.get('transform')))
            mask_boxes=[]
            for rect in definition.iter(NS+'rect'):
                if not rect.get('mask'):
                    continue
                x=float(rect.get('x','0'));y=float(rect.get('y','0'))
                w=float(rect.get('width'));h=float(rect.get('height'))
                ancestors=[];current=rect
                while current is not None:
                    ancestors.append(current)
                    if current is definition:
                        break
                    current=current.getparent()
                tm=um
                for a in ancestors[::-1]:
                    tm=multiply(tm,matrix(a.get('transform')))
                mask_boxes.append(transform_box([x,y,x+w,y+h],tm))
            assert mask_boxes,(rid,'No Type3 mask rectangle')
            out[rid]=[round(v,7) for v in box_union(mask_boxes)]
            stats['symbols']+=1
    assert stats['symbols']==sum(r['kind']=='symbol' for r in recs.values())
    result={'format':'ck-native-ink-bounds-v1','method':'Source OTF glyph BoundsPen outlines scaled and transformed by exact converted SVG glyph coordinates; Type3 uses the transformed original SVG bitmap mask rectangle.',
            'stats':stats,'records':out}
    (ROOT/'work/flow/ink-bounds.json').write_text(json.dumps(result,separators=(',',':')))
    print(json.dumps(stats))
    return result


if __name__=='__main__':
    build()
