"""Adjust only translated text areas; original rules, clips and images stay exact."""
from collections import defaultdict
from pathlib import Path
import hashlib,json,math,re
import fitz
from lxml import etree
from label_rule_geometry import pdf_rules
PROJECT=Path(__file__).resolve().parent


def label_clip_insets(units,svg_dir,clearance=.4):
    bypage=defaultdict(list);result={};shapes={'path','rect','image','use','line','polygon','polyline','circle','ellipse'}
    number=r'([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)'
    for unit in units:
        if unit.get('figure_id') and unit.get('bbox') and not unit.get('protected') and not unit.get('display_as_prose') and unit['kind']!='code' and unit['ja']!=unit['en']:
            bypage[unit['page']].append(unit)
    for page,members in bypage.items():
        root=etree.fromstring((Path(svg_dir)/f'page-{page:04}.svg').read_bytes(),etree.XMLParser(huge_tree=True))
        nodes={e.get('id'):e for e in root.iter() if e.get('id')}
        for unit in members:
            anchors=[nodes[id] for id in unit['source_ids'] if id in nodes and nodes[id].get('data-kind')=='native']
            if not anchors:continue
            base=list(unit.get('label_bbox',unit['bbox']));target=list(base);clips=[]
            for ancestor in anchors[0].iterancestors():
                reference=ancestor.get('clip-path')
                if not reference or not any(etree.QName(e).localname in shapes for e in ancestor.iterdescendants()):continue
                match=re.fullmatch(r'url\(#([^()]+)\)',reference);clip=nodes.get(match[1]) if match else None
                if clip is None or len(clip)!=1 or clip.get('clipPathUnits','userSpaceOnUse')!='userSpaceOnUse':raise ValueError('Shared clip needs geometry review: '+unit['id'])
                path=clip[0]
                rect=re.fullmatch(r'M\s*'+number+r'[ ,]+'+number+r'\s*H\s*'+number+r'\s*V\s*'+number+r'\s*H\s*'+number+r'\s*Z',path.get('d',''))
                transform=re.fullmatch(r'matrix\(([^)]+)\)',path.get('transform','matrix(1,0,0,1,0,0)'))
                if etree.QName(path).localname!='path' or rect is None or transform is None or clip.get('transform') or any(e.get('transform') for e in [ancestor,*ancestor.iterancestors()]):raise ValueError('Unsupported shared clip transform: '+unit['id'])
                x0,y0,x1,y1,xclose=map(float,rect.groups());matrix=list(map(float,re.split(r'[ ,]+',transform[1].strip())))
                if len(matrix)!=6 or matrix[1]!=0 or matrix[2]!=0 or xclose!=x0:raise ValueError('Shared clip is not axis-aligned: '+unit['id'])
                a,_,_,d,e,f=matrix;xs=[a*x0+e,a*x1+e];ys=[d*y0+f,d*y1+f];bounds=[min(xs),min(ys),max(xs),max(ys)]
                target=[max(target[0],bounds[0]+clearance),max(target[1],bounds[1]+clearance),min(target[2],bounds[2]-clearance),min(target[3],bounds[3]-clearance)]
                clips.append({'id':clip.get('id'),'bbox':bounds})
            if not clips:continue
            if target[2]-target[0]<1 or target[3]-target[1]<1:raise ValueError('Shared clip leaves no text area: '+unit['id'])
            result[unit['id']]={'base_bbox':base,'bbox':target,'source_bbox':unit['bbox'],'clearance_points':clearance,'retained_clips':clips}
    return result


def reviewed_label_overrides(units):
    byid={u['id']:u for u in units};entries={};receipts=[];digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    for proposal_path in sorted((PROJECT/'workflow').glob('label-safe-area-*-proposal.json')):
        approval_path=PROJECT/'reviews/global'/proposal_path.name.replace('-proposal.json','-final.json')
        proposal=json.loads(proposal_path.read_text());approval=json.loads(approval_path.read_text())
        if not(approval['status']=='approved' and approval['agent']!=proposal['proposed_by'] and approval['proposal_sha256']==digest(proposal_path)):raise ValueError('Safe-area proposal lacks independent approval')
        local_ids=[]
        for entry in proposal['entries']:
            unit=byid[entry['id']];base=list(unit.get('label_bbox',unit['bbox']));box=list(base)
            if not(entry['id'] not in entries and entry['id'] in approval['approved_ids'] and entry['source_bbox']==unit['bbox'] and entry['source_en_sha256']==unit['en_sha256'] and entry['source_ja']==unit['ja']):raise ValueError('Safe-area source mismatch: '+entry['id'])
            for edge,value in entry['constraints'].items():
                if edge not in ['left','top','right','bottom'] or not math.isfinite(value):raise ValueError('Invalid diagram boundary')
                i=['left','top','right','bottom'].index(edge);box[i]=(max if i<2 else min)(box[i],value)
            if box[2]-box[0]<1 or box[3]-box[1]<1:raise ValueError('Empty diagram safe area')
            entries[entry['id']]={'base_bbox':base,'bbox':box,'constraints':entry['constraints'],'source_bbox':unit['bbox'],'reason':entry['reason']};local_ids.append(entry['id'])
        if set(local_ids)!=set(approval['approved_ids']):raise ValueError('Unexpected safe-area approval')
        receipts.append({'proposal_file':str(proposal_path.relative_to(PROJECT)),'proposal_sha256':digest(proposal_path),'review_file':str(approval_path.relative_to(PROJECT)),'review_sha256':digest(approval_path)})
    return {'entries':entries,'reviews':receipts}


def label_rule_insets(units,pdf_path,clearance=.4):
    bypage=defaultdict(list);result={}
    for unit in units:
        if unit.get('figure_id') and unit.get('bbox') and not unit.get('protected') and not unit.get('display_as_prose') and unit['kind']!='code' and unit['ja']!=unit['en']:
            bypage[unit['page']].append(unit)
    with fitz.open(pdf_path) as document:
        for page,members in bypage.items():
            rules=[r for r in pdf_rules(document[page-1]) if r['boundary_eligible']]
            for unit in members:
                base=list(unit.get('label_bbox',unit['bbox']));target=list(base);applied=[]
                for rule in rules:
                    r=rule['bbox'];horizontal=rule['orientation']=='horizontal';a,b=(0,2) if horizontal else (1,3);lo,hi=(1,3) if horizontal else (0,2)
                    coverage=max(0,min(base[b],r[b])-max(base[a],r[a]))/(base[b]-base[a])
                    if coverage<.75:continue
                    near=min(4.,(base[hi]-base[lo])*.34);center=(r[lo]+r[hi])/2;side=None
                    if base[lo]-clearance<=center<=base[lo]+near and r[hi]+clearance>target[lo]:target[lo]=r[hi]+clearance;side='top' if horizontal else 'left'
                    elif base[hi]-near<=center<=base[hi]+clearance and r[lo]-clearance<target[hi]:target[hi]=r[lo]-clearance;side='bottom' if horizontal else 'right'
                    if side:applied.append({'side':side,'coverage_fraction':round(coverage,8),'rule':rule})
                if not applied:continue
                if target[2]-target[0]<2 or target[3]-target[1]<2:raise ValueError('Original rules leave no safe area: '+unit['id'])
                result[unit['id']]={'base_bbox':base,'bbox':target,'source_bbox':unit['bbox'],'clearance_points':clearance,'applied_rules':applied}
    return result
