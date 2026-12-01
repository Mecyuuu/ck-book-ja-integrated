#!/usr/bin/env python3
"""Verify the final HTML, including all inline SVGs, fonts and edit records."""
from pathlib import Path
import base64
import hashlib
import json
import re
from collections import Counter
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/ck-book-html'


def main():
    path=OUT/'ck-book.html';source=path.read_text()
    root=etree.HTML(source,etree.HTMLParser(huge_tree=True))
    pages=root.xpath('//section[contains(concat(" ",normalize-space(@class)," ")," book-page ")]')
    assert [int(e.get('data-page')) for e in pages]==list(range(1,473))
    data=json.loads(root.xpath('//script[@id="book-data"]')[0].text)
    assert len(data['records'])==25210
    byid={r['id']:r for r in data['records']}
    assert len(byid)==25210
    editors=root.xpath('//div[contains(concat(" ",normalize-space(@class)," ")," editable ")]')
    assert len(editors)==25210
    for e in editors:
        r=byid[e.get('data-target')]
        assert ''.join(e.itertext())==r['source_text'],r['id']
        assert e.get('contenteditable')==('false' if r['kind']=='symbol' else 'true'),r['id']
    ids=[e.get('id') for e in root.iter() if e.get('id')]
    duplicates=[i for i,n in Counter(ids).items() if n>1]
    assert not duplicates,duplicates
    all_svgs=re.findall(r'<svg\b.*?</svg>',source,re.S)
    embedded_svgs=[s for s in all_svgs if 'class="page-svg"' in s[:s.index('>')]]
    assert len(embedded_svgs)==472
    glyph_count=0
    for pn,svg in enumerate(embedded_svgs,1):
        original=(ROOT/'work/converted-svg'/f'page-{pn:04}.svg').read_text()
        restored=svg.replace(f'<svg id="source-svg-{pn:04}" ', '<svg ', 1)
        assert restored==original,('inline svg mismatch',pn)
        parsed=etree.fromstring(svg.encode(),etree.XMLParser(huge_tree=True))
        for e in parsed.xpath('//*[@data-kind="native"]'):
            assert ''.join(e.itertext())==byid[e.get('id')]['source_text'],e.get('id')
            glyph_count+=int(e.get('data-source-glyphs'))
    assert glyph_count==788977,glyph_count
    fontlist=json.loads((ROOT/'work/fonts.json').read_text())
    font_check=[]
    for f in fontlist:
        pattern=r'@font-face\{font-family:'+re.escape(f['family'])+r';src:url\("data:font/woff;base64,([^"\)]+)"\)'
        found=re.search(pattern,source)
        assert found,f['family']
        actual=base64.b64decode(found[1]);expected=(OUT/'fonts'/f['file']).read_bytes()
        assert actual==expected,f['family']
        font_check.append({'family':f['family'],'sha256':hashlib.sha256(actual).hexdigest(),'pass':True})
    assert (ROOT/'work/viewer.js').read_text() in source,'wrong viewer script'
    assert not re.search(r'<(?:script|link|iframe)\b[^>]*(?:src|href)=["\']https?://',source,re.I)
    assert not re.search(r'url\(["\']?https?://',source,re.I)
    translated=json.loads((OUT/'translations.json').read_text())
    assert len(translated['records'])==25210
    assert all(r['translation'] is None for r in translated['records'])
    assert {r['id'] for r in translated['records']}==set(byid)
    output={'passed':True,'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
        'size_bytes':path.stat().st_size,'pages_verified':472,'inline_svg_exact_matches':472,
        'native_glyphs':glyph_count,'translation_segments':len(byid),'editable_native_segments':sum(r['kind']=='native' for r in byid.values()),
        'special_symbol_segments':sum(r['kind']=='symbol' for r in byid.values()),
        'ocr_segments':sum(r['kind']=='ocr' for r in byid.values()),
        'editor_source_matches':len(editors),'duplicate_ids':duplicates,'embedded_fonts':font_check,
        'no_external_resource_dependencies':True,'browser_live_test':False,
        'reading_figure_crops':sum('class="flow-figure"' in s[:s.index('>')] for s in all_svgs),
        'reading_inline_symbols':sum('class="flow-symbol-svg"' in s[:s.index('>')] for s in all_svgs),
        'reading_source_spans':len(root.xpath('//*[@data-source-id]')),
        'source_svg_comparison':'Byte-for-byte original SVG equality after removing only the new root reference id.',
        'limitation':'Static HTML/asset validation and separate SVG rendering, not an executed browser test.'}
    (OUT/'verification/html-verification.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in output.items() if k!='embedded_fonts'},ensure_ascii=False))


if __name__=='__main__':main()
