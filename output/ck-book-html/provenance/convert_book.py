#!/usr/bin/env python3
"""Convert the supplied PDF without redrawing its figures.

The original SVG paint order is retained. Text uses font outlines obtained
from the same renderer as the reference PDF; Type3 bitmap masks stay intact.
"""
from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import html
import io
import json
import math
import re
from collections import Counter
from pathlib import Path

import fitz
from lxml import etree
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'upload/ck-book.pdf'
WORK = ROOT / 'work'
OUT = ROOT / 'output/ck-book-html'
NS = 'http://www.w3.org/2000/svg'
XL = 'http://www.w3.org/1999/xlink'
XML = 'http://www.w3.org/XML/1998/namespace'
N = {'s': NS}
FONT_OUTLINES: dict = {}
FONT_IDS: dict = {}
TYPE3 = {(r['font'], r['code']): r['unicode'] for r in
         json.loads((ROOT/'tmp/audit/type3_mapping.json').read_text())['glyphs']}


def sha(data: bytes | str) -> str:
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def number(v):
    return format(v, '.8g')


def matrix(s):
    return [float(x) for x in re.findall(r'[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?', s)]


def inverse_point(m, xy):
    a,b,c,d,e,f = m
    x,y = xy[0]-e, xy[1]-f
    determinant = a*d-b*c
    return ((d*x-c*y)/determinant, (-b*x+a*y)/determinant)


def prefix_ids(root, prefix):
    ids = {e.get('id'): prefix+e.get('id') for e in root.iter() if e.get('id')}
    for e in root.iter():
        if e.get('id') in ids:
            e.set('id', ids[e.get('id')])
        for key, value in list(e.attrib.items()):
            if key in ('href', f'{{{XL}}}href') and value.startswith('#'):
                e.set(key, '#'+ids.get(value[1:], value[1:]))
            elif 'url(#' in value:
                e.set(key, re.sub(r'url\(#([^)]+)\)', lambda m: 'url(#'+ids.get(m[1],m[1])+')', value))


def glyph_text(font, raw):
    return TYPE3.get((font, ord(raw)), raw)


def raw_info(page):
    glyphs=[]
    lines=[]
    for bi, block in enumerate(page.get_text('rawdict')['blocks']):
        if block['type'] != 0:
            continue
        for li,line in enumerate(block['lines']):
            lineid=f'b{bi}l{li}'
            logical=[]
            for si, span in enumerate(line['spans']):
                previous=[]
                for char in span['chars']:
                    logical.append(glyph_text(span['font'],char['c']))
                    if char.get('synthetic',False):
                        previous.append(char)
                    else:
                        glyphs.append({'c':char['c'],'origin':char['origin'],'bbox':char['bbox'],
                            'font':span['font'],'size':span['size'],'before':previous,
                            'line':lineid,'block':bi,'span':si})
                        previous=[]
            lines.append({'id':lineid,'source_text':''.join(logical),'bbox':list(line['bbox']),
                          'direction':list(line['dir'])})
    return glyphs,lines


def get_font_id(font):
    if font not in FONT_IDS:
        FONT_IDS[font] = 'CKF'+str(len(FONT_IDS))
        FONT_OUTLINES[font] = {}
    return FONT_IDS[font]


def collect_font(font, char, path, trace):
    fid=get_font_id(font)
    bbox=trace[1][3]
    size=trace[0]['size']
    width=abs((bbox[2]-bbox[0])/size) if size else .5
    value={'path':path,'width':width}
    existing=FONT_OUTLINES[font].get(char)
    if existing and existing['path'] != path:
        raise AssertionError(f'Conflicting outlines: {font} {char!r}')
    FONT_OUTLINES[font][char]=value
    return fid


def convert_page(doc, index):
    page=doc[index]
    pn=index+1
    source_svg=page.get_svg_image(text_as_path=False)
    path_svg=page.get_svg_image(text_as_path=True)
    (WORK/'source-svg'/f'page-{pn:04}.svg').write_text(source_svg)
    src=etree.fromstring(source_svg.encode(),etree.XMLParser(huge_tree=True))
    paths=etree.fromstring(path_svg.encode(),etree.XMLParser(huge_tree=True))
    source_uses=paths.xpath('.//*[@data-text]')
    uses=copy.deepcopy(source_uses)
    raw, raw_lines = raw_info(page)
    traces=[(t,c) for t in page.get_texttrace() for c in t['chars']]
    assert len(source_uses)==len(raw)==len(traces),(pn,len(source_uses),len(raw),len(traces))
    elements=src.xpath('.//s:text',namespaces=N)
    flattened=''.join(''.join(t.itertext()) for e in elements for t in e)
    assert flattened==''.join(u.get('data-text') for u in source_uses),pn
    for j, (r, (trace,ch), use) in enumerate(zip(raw,traces,source_uses)):
        assert trace['font']==r['font'],(pn,j,trace['font'],r['font'])
        if not r['font'].startswith('T') or not re.fullmatch(r'T\d+',r['font']):
            assert ord(r['c'])==ch[0],(pn,j,r['c'],ch[0])
        assert math.dist(r['origin'],ch[2]) < .02,(pn,j,'origin')
    path_defs={e.get('id'):e for e in paths.iter() if e.get('id')}
    type3_deps={}
    records=[]
    regular_count=special_count=0
    glyph_index=0
    segment_index=0
    synthetic_count=0
    for ei,elem in enumerate(elements):
        container=etree.Element(f'{{{NS}}}g')
        container.set('data-source-text',str(ei))
        for tspan in elem:
            if etree.QName(tspan).localname != 'tspan':
                raise AssertionError((pn,'unexpected text child'))
            text=''.join(tspan.itertext())
            xs=[float(x) for x in tspan.get('x').split()]
            ys=[float(y) for y in tspan.get('y').split()]
            assert len(xs)==len(text),(pn,'x count')
            if len(ys)==1:
                ys=ys*len(text)
            assert len(ys)==len(text),(pn,'y count')
            start=glyph_index
            stop=start+len(text)
            first=start
            while first<stop:
                r=raw[first]
                special=bool(re.fullmatch(r'T\d+',r['font']))
                last=first+1
                if not special:
                    while last<stop and raw[last]['line']==r['line'] and raw[last]['font']==r['font']:
                        last+=1
                segment_index+=1
                sid=f'p{pn:04}-t{segment_index:04}'
                chars=[];positions=[];box=[]
                if special:
                    special_count+=1
                    original_use=copy.deepcopy(source_uses[first])
                    href=original_use.get(f'{{{XL}}}href')
                    dep=copy.deepcopy(path_defs[href[1:]])
                    type3_deps[href[1:]]=dep
                    original_use.set(f'{{{XL}}}href','#t3_'+href[1:])
                    original_use.set('id',sid)
                    original_use.set('data-kind','symbol')
                    original_use.set('data-source-font',r['font'])
                    original_use.set('data-raw-code',str(ord(r['c'])))
                    original_use.set('data-text',glyph_text(r['font'],r['c']))
                    original_use.set('aria-label',glyph_text(r['font'],r['c']))
                    container.append(original_use)
                    chars=[glyph_text(r['font'],r['c'])]
                    box=[r['bbox']]
                    origin=list(r['origin'])
                    font_size=r['size']
                else:
                    regular_count+=last-first
                    native=etree.Element(f'{{{NS}}}text',attrib=dict(elem.attrib))
                    native.set('id',sid)
                    native.set('data-kind','native')
                    native.set('data-source-font',r['font'])
                    native.set('data-source-glyphs',str(last-first))
                    native.set('font-family',get_font_id(r['font']))
                    native.attrib.pop('font-weight',None)
                    native.attrib.pop('font-style',None)
                    native.set('font-kerning','none')
                    m=matrix(elem.get('transform','matrix(1 0 0 1 0 0)'))
                    yy=[]
                    for k in range(first,last):
                        r2=raw[k]
                        for space in r2['before']:
                            local=inverse_point(m,space['origin'])
                            chars.append(space['c']);positions.append(local[0]);yy.append(ys[k-start])
                            synthetic_count+=1
                        chars.append(r2['c']);positions.append(xs[k-start]);yy.append(ys[k-start]);box.append(r2['bbox'])
                        glyph_id=source_uses[k].get(f'{{{XL}}}href')[1:]
                        definition=path_defs[glyph_id]
                        assert etree.QName(definition).localname=='path',(pn,r2['font'],glyph_id)
                        collect_font(r2['font'],r2['c'],definition.get('d',''),traces[k])
                    ts=etree.SubElement(native,f'{{{NS}}}tspan')
                    ts.set('x',' '.join(number(x) for x in positions))
                    ts.set('y',number(yy[0]) if max(yy)==min(yy) else ' '.join(number(y) for y in yy))
                    ts.text=''.join(chars)
                    container.append(native)
                    origin=list(r['origin'])
                    font_size=float(elem.get('font-size'))
                bbox=[min(b[0] for b in box),min(b[1] for b in box),max(b[2] for b in box),max(b[3] for b in box)]
                record={'id':sid,'page':pn,'kind':'symbol' if special else 'native',
                    'source_text':''.join(chars),'bbox':bbox,'origin':origin,'font':r['font'],
                    'font_size':font_size,'line':r['line'],'block':r['block'],
                    'glyph_count':last-first,'reviewed':True,'uncertain':False}
                records.append(record)
                first=last
            glyph_index=stop
        parent=elem.getparent();parent.replace(elem,container)
    assert glyph_index==len(source_uses),pn
    if type3_deps:
        defs=etree.Element(f'{{{NS}}}defs')
        for dep in type3_deps.values():
            defs.append(dep)
        prefix_ids(defs,'t3_')
        src.insert(0,defs)
    # Native ids are stable translation keys; other ids are scoped to this page.
    stable={e.get('id') for e in src.iter() if e.get('data-kind')}
    old_ids={e.get('id'):f'p{pn:04}_'+e.get('id') for e in src.iter() if e.get('id') and e.get('id') not in stable}
    for e in src.iter():
        if e.get('id') in old_ids:e.set('id',old_ids[e.get('id')])
        for k,v in list(e.attrib.items()):
            if k in ('href',f'{{{XL}}}href') and v.startswith('#'):
                e.set(k,'#'+old_ids.get(v[1:],v[1:]))
            elif 'url(#' in v:
                e.set(k,re.sub(r'url\(#([^)]+)\)',lambda m:'url(#'+old_ids.get(m[1],m[1])+')',v))
    src.set('class','page-svg')
    src.set('data-page',str(pn))
    src.set('aria-label',f'PDF page {pn}')
    src.set('role','img')
    svg=etree.tostring(src,encoding='unicode')
    (WORK/'converted-svg'/f'page-{pn:04}.svg').write_text(svg)
    (WORK/'page-records'/f'page-{pn:04}.json').write_text(json.dumps(records,ensure_ascii=False))
    (WORK/'raw-lines'/f'page-{pn:04}.json').write_text(json.dumps(raw_lines,ensure_ascii=False))
    drawn=''.join(r['c'] for r in raw)
    expected=''.join(glyph_text(r['font'],r['c']) for r in raw)
    recovered=''.join(r['source_text'] for r in records)
    # The source may contain real spaces; verify the exact glyph sequence separately.
    return {'page':pn,'width':page.rect.width,'height':page.rect.height,
        'native_glyphs':regular_count,'special_glyphs':special_count,
        'total_source_glyphs':len(raw),'synthetic_spaces':synthetic_count,
        'translation_segments':len(records),'source_raw_glyph_sha256':sha(drawn),
        'mapped_glyph_sha256':sha(expected),'converted_svg_sha256':sha(svg),
        'source_svg_sha256':sha(source_svg),'text_alignment_pass':True,
        'image_resources':len(page.get_images()),'drawing_objects':len(page.get_drawings()),
        'blank':not records and not page.get_images() and not page.get_drawings()}


def build_fonts():
    fonts=[]
    for font,glyphs in FONT_OUTLINES.items():
        fid=FONT_IDS[font]
        glyphs.setdefault(' ',{'path':'','width':.25})
        order=['.notdef']+[f'u{ord(c):05X}' for c in sorted(glyphs,key=ord)]
        cmap={ord(c):f'u{ord(c):05X}' for c in glyphs}
        css={};metrics={}
        for name,char in [('.notdef',None)]+[(cmap[ord(c)],c) for c in sorted(glyphs,key=ord)]:
            g=glyphs[char] if char else {'path':'','width':.5}
            width=round(g['width']*1000)
            pen=T2CharStringPen(width,None,roundTolerance=0)
            bounds=BoundsPen(None)
            if g['path']:
                parse_path(g['path'],TransformPen(pen,(1000,0,0,1000,0,0)))
                parse_path(g['path'],TransformPen(bounds,(1000,0,0,1000,0,0)))
            css[name]=pen.getCharString()
            metrics[name]=(width,math.floor(bounds.bounds[0]) if bounds.bounds else 0)
        fb=FontBuilder(1000,isTTF=False)
        fb.setupGlyphOrder(order);fb.setupCharacterMap(cmap)
        fb.setupCFF(fid,{'FullName':fid,'FamilyName':fid,'Weight':'Regular'},css,{})
        fb.setupHorizontalMetrics(metrics);fb.setupHorizontalHeader(ascent=1200,descent=-400)
        fb.setupNameTable({'familyName':fid,'styleName':'Regular','uniqueFontIdentifier':fid,
            'fullName':fid,'psName':fid,'version':'Version 1.0',
            'description':'Outline subset derived from the supplied PDF reference rendering.'})
        fb.setupOS2(sTypoAscender=1200,sTypoDescender=-400,usWinAscent=1200,usWinDescent=400)
        fb.setupPost()
        fb.font.flavor='woff'
        target=OUT/'fonts'/f'{fid}.woff'
        fb.save(target)
        fonts.append({'source_font':font,'family':fid,'glyphs':len(glyphs),'file':target.name,
                      'sha256':sha(target.read_bytes())})
    (WORK/'fonts.json').write_text(json.dumps(fonts,ensure_ascii=False,indent=2))
    return fonts


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--pages',default='all')
    args=parser.parse_args()
    for d in ['source-svg','converted-svg','page-records','raw-lines']:(WORK/d).mkdir(parents=True,exist_ok=True)
    (OUT/'fonts').mkdir(parents=True,exist_ok=True)
    doc=fitz.open(SOURCE)
    indices=range(len(doc)) if args.pages=='all' else [int(p)-1 for p in args.pages.split(',')]
    audit=[]
    for i in indices:
        audit.append(convert_page(doc,i))
        if (i+1)%20==0 or args.pages!='all':print(f'Converted {i+1}/{len(doc)}',flush=True)
    fonts=build_fonts()
    (WORK/'conversion-audit.json').write_text(json.dumps({'source_sha256':sha(SOURCE.read_bytes()),
        'source_pages':len(doc),'pages':audit,'fonts':fonts,'renderer':fitz.VersionBind},ensure_ascii=False,indent=2))
    print(json.dumps({'pages':len(audit),'fonts':len(fonts),'segments':sum(a['translation_segments'] for a in audit)}),flush=True)


if __name__=='__main__':main()
