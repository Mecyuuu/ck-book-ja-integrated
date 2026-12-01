"""Load independently approved reading-order changes without changing the corpus."""
from pathlib import Path
import hashlib
import json

PROJECT=Path(__file__).resolve().parent


def load_label_line_breaks(units):
    proposal_path=PROJECT/'workflow/label-line-breaks-proposal.json';review_path=PROJECT/'reviews/global/label-line-breaks-final.json'
    if not proposal_path.exists():return {'entries':{}}
    proposal=json.loads(proposal_path.read_text());review=json.loads(review_path.read_text());digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if review['status']!='approved' or review['agent']==proposal['proposed_by'] or review['proposal_sha256']!=digest(proposal_path):raise ValueError('Label line breaks lack independent approval')
    byid={u['id']:u for u in units};entries={}
    for e in proposal['entries']:
        u=byid[e['id']]
        if e['id'] not in review['approved_ids'] or e['source_en_sha256']!=u['en_sha256'] or e['source_bbox']!=u['bbox'] or e['source_ja']!=u['ja'] or ''.join(e['lines'])!=u['ja'] or len(e['lines'])!=2 or not all(e['lines']):raise ValueError('Label line break source mismatch: '+e['id'])
        entries[e['id']]={'lines':e['lines'],'alignment':'center','reason':e['reason']}
    if set(entries)!=set(review['approved_ids']):raise ValueError('Unexpected line-break approval')
    return {'entries':entries,'proposal_file':str(proposal_path.relative_to(PROJECT)),'proposal_sha256':digest(proposal_path),'review_file':str(review_path.relative_to(PROJECT)),'review_sha256':digest(review_path)}


def load_reading_orders(units):
    result={}
    for path in sorted((PROJECT/'reviews/source').glob('reading-order-*.json')):
        review=json.loads(path.read_text())
        if review.get('status')!='approved':continue
        proposals_path=(PROJECT/review['proposal_file']).resolve()
        if proposals_path.parent!=(PROJECT/'workflow').resolve():
            raise ValueError('Reading-order proposal must be in workflow: '+str(proposals_path))
        proposals=json.loads(proposals_path.read_text())
        proposal_hash=hashlib.sha256(proposals_path.read_bytes()).hexdigest()
        item=review['item_id']
        matches=[p for p in proposals if p['item_id']==item]
        if len(matches)!=1 or item in result:
            raise ValueError('Ambiguous reading-order approval: '+item)
        proposal=matches[0]
        original=[u['id'] for u in units if u.get('item_id')==item]
        approved=review['approved_unit_order']
        if not (review['proposal_hash']==proposal_hash
                and review['agent']!=proposal['proposed_by']
                and original==review['original_unit_order']
                and approved==proposal['unit_order']
                and len(approved)==len(original) and set(approved)==set(original)):
            raise ValueError('Invalid reading-order approval: '+item)
        result[item]=review
    from flow_overlay import load_extra_reading_orders
    extra=load_extra_reading_orders(units)
    if set(extra)&set(result):raise ValueError('Duplicate reading-order overlays')
    result.update(extra)
    return result


def load_display_groups(units):
    """Only combine fragments approved by both source and final reviewers."""
    byid={u['id']:u for u in units};result=[];owned=set()
    for final_path in sorted((PROJECT/'reviews/final').glob('pp*.json')):
        final=json.loads(final_path.read_text())
        groups=final.get('display_groups',[])
        if not groups:continue
        source_path=PROJECT/'reviews/source'/final_path.name
        source=json.loads(source_path.read_text())
        if not (source.get('display_groups')==groups
                and source.get('agent')!=final.get('agent')
                and final.get('display_group_verification',{}).get('independently_verified')):
            raise ValueError('Display groups lack independent approval: '+final_path.name)
        for group in groups:
            ids=group.get('body_ids',group.get('ids',[]))
            if not ids or any(i not in byid or i in owned for i in ids):
                raise ValueError('Invalid display group ownership: '+str(ids))
            owned.update(ids)
            segments=group.get('page_segments') or [{'pdf_page':byid[ids[0]]['page'],'ids':ids}]
            if [i for s in segments for i in s['ids']]!=ids:
                raise ValueError('Display group segments differ from reviewed order')
            for n,segment in enumerate(segments):
                page=segment['pdf_page'];members=segment['ids']
                if any(byid[i]['page']!=page for i in members):
                    raise ValueError('Display group changes page attribution')
                page_ids=[u['id'] for u in units if u['page']==page]
                start=page_ids.index(members[0])
                if page_ids[start:start+len(members)]!=members:
                    raise ValueError('Display group is not contiguous on its source page')
                result.append({'id':'flow-'+members[0], 'kind':group.get('kind','inference-catalog'),
                               'ids':members,'page':page,'heading_id':group.get('heading_id'),
                               'continues':n>0,'source_review':str(source_path.relative_to(PROJECT)),
                               'final_review':str(final_path.relative_to(PROJECT)),
                               'source_review_sha256':hashlib.sha256(source_path.read_bytes()).hexdigest(),
                               'final_review_sha256':hashlib.sha256(final_path.read_bytes()).hexdigest()})
    return result
