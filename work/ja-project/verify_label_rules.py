#!/usr/bin/env python3
"""Find glyph/rule contacts; require source-image review for every candidate."""
from pathlib import Path
import argparse,hashlib,json,sys
from lxml import etree
import fitz
PROJECT=Path(__file__).resolve().parent;ROOT=PROJECT.parents[1]
sys.path.insert(0,str(ROOT/'work/flow-renderer'))
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from verify_label_bounds import matrix,mul,transform_point
from label_rule_geometry import pdf_rules
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--html',type=Path,default=ROOT/'output/ck-book-ja/ck-book.html');parser.add_argument('--review',type=Path,default=PROJECT/'reviews/global/label-rule-overlap-review.json');args=parser.parse_args()
    stats_path=PROJECT/'reports/full-document-dom.json';stats=json.loads(stats_path.read_text());html_sha=sha(args.html)
    if stats['html_sha256']!=html_sha:raise ValueError('SVG inventory is stale')
    font_files=[args.html.parent/'fonts'/name for name in ['CKJapanese-Regular.woff2','CKSymbols-Regular.woff2']]
    fonts=[TTFont(p) for p in font_files];cmaps=[f.getBestCmap() for f in fonts];cache={};missing=[]
    def glyph(char):
        if char in cache:return cache[char]
        for font,cmap in zip(fonts,cmaps):
            if ord(char) not in cmap:continue
            name=cmap[ord(char)];em=font['head'].unitsPerEm;glyphs=font.getGlyphSet();pen=BoundsPen(glyphs);glyphs[name].draw(pen)
            cache[char]=(font['hmtx'].metrics[name][0]/em,tuple(x/em for x in pen.bounds) if pen.bounds else None);return cache[char]
        missing.append(char);return (0,None)
    pages=[];candidates=[];labels=0
    with fitz.open(ROOT/'upload/ck-book.pdf') as pdf:
        for exported in stats['svg_exports']:
            pn=exported['page'];file=PROJECT/f'reports/translated-svg-samples/page-{pn:04}.svg'
            if sha(file)!=exported['sha256']:raise ValueError('SVG changed '+str(pn))
            root=etree.fromstring(file.read_bytes(),etree.XMLParser(huge_tree=True));rules=pdf_rules(pdf[pn-1]);page_ids=[]
            for group in root.xpath('//*[@data-ja-unit]'):
                labels+=1;uid=group.get('data-ja-unit');letters=[]
                for line,span in enumerate(group.xpath('.//*[local-name()="tspan"]')):
                    parent=span.getparent();size=float(parent.get('font-size'));x=float(span.get('x',parent.get('x','0')));y=float(span.get('y',parent.get('y','0')));m=(1,0,0,1,0,0)
                    for element in list(reversed(list(span.iterancestors())))+[span]:m=mul(m,matrix(element.get('transform')))
                    for char in ''.join(span.itertext()):
                        advance,b=glyph(char)
                        if b:
                            pts=[transform_point(m,a,c) for a,c in [(x+b[0]*size,y-b[3]*size),(x+b[2]*size,y-b[3]*size),(x+b[0]*size,y-b[1]*size),(x+b[2]*size,y-b[1]*size)]]
                            letters.append({'char':char,'line':line,'bbox':[min(v[0] for v in pts),min(v[1] for v in pts),max(v[0] for v in pts),max(v[1] for v in pts)]})
                        x+=advance*size
                if not letters:continue
                for rule in rules:
                    b=rule['bbox'];hits=[];near=[]
                    for letter in letters:
                        a=letter['bbox'];ox=min(a[2],b[2])-max(a[0],b[0]);oy=min(a[3],b[3])-max(a[1],b[1])
                        if ox>.005 and oy>.005:hits.append(letter)
                        elif (ox>0 and -.4<=oy<=.005) or (oy>0 and -.4<=ox<=.005):near.append(letter)
                    if hits or near:
                        pair=f'{uid}|{rule["id"]}';page_ids.append(pair)
                        candidates.append({'pair_id':pair,'id':uid,'page':pn,'rule':rule,'strict_glyph_hits':hits,'near_glyphs':near,'drawn_lines':[''.join(x.itertext()) for x in group.xpath('.//*[local-name()="tspan"]')],'fit_box':list(map(float,group.get('data-fit-box').split()))})
            pages.append({'page':pn,'svg_sha256':exported['sha256'],'rule_count':len(rules),'candidate_pairs':page_ids})
    for f in fonts:f.close()
    hashes={'html_sha256':html_sha,'source_pdf_sha256':sha(ROOT/'upload/ck-book.pdf'),'svg_inventory_sha256':sha(stats_path),'candidate_set_sha256':digest(candidates)}
    decisions=[];review_errors=[];confirmed=[]
    if args.review.exists():
        review=json.loads(args.review.read_text())
        if any(review.get(k)!=v for k,v in hashes.items()):review_errors.append('review hashes are stale')
        decisions=review.get('decisions',[]);ids=[d.get('pair_id') for d in decisions];expected={c['pair_id'] for c in candidates}
        if len(ids)!=len(set(ids)) or set(ids)!=expected:review_errors.append('review must cover every candidate exactly once')
        for d in decisions:
            if d.get('decision')=='requires_fix':confirmed.append(d['pair_id'])
            elif d.get('decision') not in ['no_visible_collision','source_intentional']:review_errors.append('unresolved classification '+str(d.get('pair_id')))
            if not d.get('reason_ja') or not d.get('evidence_files'):review_errors.append('missing review evidence '+str(d.get('pair_id')))
            for evidence in d.get('evidence_files',[]):
                p=ROOT/evidence['file']
                if not p.is_file() or sha(p)!=evidence['sha256']:review_errors.append('changed evidence '+evidence['file'])
    elif candidates:review_errors.append('candidate review missing')
    report={**hashes,'status':'PASS' if not missing and not review_errors and not confirmed else 'REVIEW_REQUIRED','preview':bool(stats['preview']),
            'viewer_sha256':stats['viewer_sha256'],'geometry_helper_sha256':sha(PROJECT/'label_rule_geometry.py'),'diagnostic_script_sha256':sha(Path(__file__)),
            'font_files_sha256':{p.name:sha(p) for p in font_files},'checked_svg_pages':len(pages),'checked_labels':labels,'missing_glyphs':sorted(set(missing)),
            'candidate_labels':len({c['id'] for c in candidates}),'candidate_pairs':len(candidates),'candidates':candidates,'pages':pages,
            'review':{'file':str(args.review.relative_to(PROJECT)) if args.review.is_relative_to(PROJECT) else str(args.review),'sha256':sha(args.review) if args.review.exists() else None,'errors':review_errors,'confirmed_layout_issue_pairs':confirmed,'decisions':decisions},
            'limits':['Candidate test uses individual glyph outline bounding boxes, not raster pixels or interior contour intersections.','Only extracted axis-aligned vector rules and thin one-pixel image rules are diagnosed. Curves, masking and paint order require visual review.','This is not live browser rendering.']}
    path=PROJECT/'reports/label-rule-overlap.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','html_sha256','checked_svg_pages','checked_labels','candidate_labels','candidate_pairs','missing_glyphs']},ensure_ascii=False))
    print('candidate_pages',sorted({c['page'] for c in candidates}));raise SystemExit(0 if report['status']=='PASS' else 2)
if __name__=='__main__':main()
