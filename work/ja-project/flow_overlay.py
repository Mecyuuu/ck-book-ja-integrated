"""Reviewed reading-view changes, keeping all source identities immutable."""
from pathlib import Path
import hashlib
import json
import re

PROJECT=Path(__file__).resolve().parent
ROOT=PROJECT.parents[1]
def read(path):return json.loads(Path(path).read_text())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def index_reference_spans(value,continuation=False):
    token=r'(?:\d+(?:[–-]\d+)?|[ivxlcdm]+)'
    match=re.search(r'(?:,\s*'+token+r')+(?:,\s*)?\s*$',value)
    if continuation:
        standalone=re.fullmatch(r'\s*'+token+r'(?:,\s*'+token+r')*(?:,\s*)?\s*',value)
        if standalone:match=standalone
    if not match:return []
    return [(match.start()+m.start(),match.start()+m.end(),m[0]) for m in re.finditer(r'\d+|[ivxlcdm]+',match[0])]


def approved_proposal(stem,stages=('source','final')):
    path=PROJECT/'workflow'/(stem+'-proposal.json')
    proposal=read(path)
    author=proposal[0]['proposed_by'] if isinstance(proposal,list) else proposal.get('agent',proposal.get('proposed_by'))
    actors=[author];receipts=[]
    for stage in stages:
        review_path=PROJECT/'reviews/global'/(stem+'-'+stage+'.json');review=read(review_path)
        if review.get('status')!='approved' or review.get('proposal_sha256')!=sha(path) or not review.get('agent') or review['agent'] in actors:
            raise ValueError('Reading-view proposal lacks independent review: '+str(review_path))
        actors.append(review['agent']);receipts.append({'file':str(review_path.relative_to(PROJECT)),'sha256':sha(review_path),'agent':review['agent'],'approved_ids':review.get('approved_ids',[])})
    return proposal,{'proposal_file':str(path.relative_to(PROJECT)),'proposal_sha256':sha(path),'proposed_by':author,'reviews':receipts}


def load_figure_extractions(units,structure):
    proposal,provenance=approved_proposal('restore-figure-prose-extractions')
    if proposal['source_corpus_sha256']!=sha(PROJECT/'corpus/units.json') or proposal['source_structure_sha256']!=sha(ROOT/'work/flow/structure.json'):
        raise ValueError('Figure extraction source changed')
    byid={u['id']:u for u in units};items={i['id']:i for p in structure['pages'] for i in p['items']};entries={};owned=set()
    for entry in proposal['figure_extractions']:
        item=entry['item_id'];original=items[item]['crop_bbox'];box=entry['display_crop_bbox'];ids=entry['extracted_unit_ids']
        if item in entries or entry['source_crop_bbox']!=original or box[:3]!=original[:3] or not original[1]<box[3]<original[3]:raise ValueError('Invalid reading figure crop: '+item)
        if len(ids)!=len(set(ids)) or set(ids)!=set(entry['prose_unit_ids']+sum(entry['heading_groups'],[])):raise ValueError('Invalid extracted ownership')
        for uid in ids:
            u=byid[uid]
            if uid in owned or u['item_id']!=item or u['page']!=entry['pdf_page'] or u['bbox'][1]<=box[3]:raise ValueError('Extraction overlaps retained source figure: '+uid)
            owned.add(uid)
        if any(byid[uid]['en_sha256']!=value for uid,value in entry['source_en_sha256'].items()):raise ValueError('Figure extraction source text differs')
        if any(item not in r['approved_ids'] for r in provenance['reviews']):raise ValueError('Figure extraction approval missing')
        entries[item]=entry
    if any(set(r['approved_ids'])!=set(entries) for r in provenance['reviews']):raise ValueError('Unexpected figure extraction approval')
    return {'entries':entries,**provenance}


def load_extra_reading_orders(units):
    proposal,provenance=approved_proposal('restore-reading-order');byid={u['id']:u for u in units};result={}
    for entry in proposal:
        item=entry['item_id'];original=[u['id'] for u in units if u.get('item_id')==item];ordered=entry['unit_order']
        if entry['original_unit_order']!=original or len(ordered)!=len(original) or set(ordered)!=set(original) or item in result:raise ValueError('Extra reading order changes ownership')
        if any(byid[uid]['en_sha256']!=value for uid,value in entry['source_en_sha256'].items()):raise ValueError('Extra reading order source differs')
        if any(item not in r['approved_ids'] for r in provenance['reviews']):raise ValueError('Extra reading order approval missing')
        result[item]={'approved_unit_order':ordered,'original_unit_order':original,**provenance}
    if any(set(r['approved_ids'])!=set(result) for r in provenance['reviews']):raise ValueError('Unexpected reading order approval')
    return result


def load_page_reference_targets(units,pages):
    proposal,provenance=approved_proposal('restore-page-reference',stages=('source',))
    if proposal['corpus_sha256']!=sha(PROJECT/'corpus/units.json') or proposal['page_metadata_sha256']!=sha(PROJECT/'corpus/pages.json') or proposal['source_pdf_sha256']!=sha(ROOT/'upload/ck-book.pdf'):
        raise ValueError('Printed page map source differs')
    if proposal['toc_proposal_sha256']!=sha(PROJECT/proposal['toc_proposal_file']):raise ValueError('Printed page TOC dependency differs')
    targets={p['printed_page']:p['page'] for p in pages if p['printed_page']};byid={u['id']:u for u in units}
    for extra in proposal['additional_reference_targets']:
        if not(extra['printed_reference']=='ix' and extra['target_pdf_page']==10 and extra['source_toc_id']=='u0006-002' and byid[extra['source_toc_id']]['en']==extra['source_toc_en']=='Preface ix' and byid[extra['target_heading_id']]['en']==extra['target_heading_en']=='Preface' and byid[extra['target_heading_id']]['page']==10 and pages[9]['printed_page'] is None and pages[10]['printed_page']=='x'):
            raise ValueError('Unverified inferred printed-page target')
        targets[extra['printed_reference']]=extra['target_pdf_page']
    if proposal['targets']!=targets:raise ValueError('Printed-page targets differ from exact source labels')
    toc,toc_review=approved_proposal('restore-global-toc')
    toc_targets={}
    for entry in toc['toc_pairs']:
        if targets[entry['printed_reference']]!=entry['target_pdf_page'] or byid[entry['target_title_id']]['page']!=entry['target_pdf_page']:raise ValueError('TOC target page differs')
        toc_targets[entry['toc_id']]={'unit_id':entry['target_title_id'],'pdf_page':entry['target_pdf_page'],'printed_reference':entry['printed_reference']}
    if len(toc_targets)!=139:raise ValueError('Incomplete TOC targets')
    return {'targets':targets,'toc_targets':toc_targets,'toc_review':toc_review,**provenance}


def load_boundary_flow(units):
    proposal,provenance=approved_proposal('restore-boundary-flow',stages=('source',))
    if proposal['source_corpus_sha256']!=sha(PROJECT/'corpus/units.json') or any(sha(PROJECT/k)!=v for k,v in proposal['input_sha256'].items()):raise ValueError('Boundary source changed')
    byid={u['id']:u for u in units};seen=set();outgoing=set();incoming=set()
    for entry in proposal['continuations']:
        if entry['id'] in seen or entry['from'] in outgoing or entry['to'] in incoming:raise ValueError('Ambiguous continuation')
        seen.add(entry['id']);outgoing.add(entry['from']);incoming.add(entry['to'])
        if entry['pages']!=[byid[entry['from']]['page'],byid[entry['to']]['page']] or entry['pages'][0]>entry['pages'][1]:raise ValueError('Continuation changes source page order')
        if any(byid[k]['en_sha256']!=v for k,v in entry['source_en_sha256'].items()):raise ValueError('Continuation source text differs')
        if entry['en_joiner'] not in ['', ' '] or entry['ja_joiner'] not in ['', ' ']:raise ValueError('Invalid continuation separator')
        if entry.get('left_en_drop_suffix') and (entry['left_en_drop_suffix']!='-' or not byid[entry['from']]['en'].endswith('-')):raise ValueError('Invalid reviewed dehyphenation')
    if set(provenance['reviews'][0]['approved_ids'])!=seen:raise ValueError('Continuation approvals differ')
    boundaries=proposal['physical_boundaries']
    if [(e['left_pdf_page'],e['right_pdf_page']) for e in boundaries]!=[(i,i+1) for i in range(1,472)]:raise ValueError('Physical boundary audit incomplete')
    for entry in boundaries:
        if any(byid[k]['en_sha256']!=v for k,v in entry['source_en_sha256'].items()) or any(k not in seen for k in entry['continuation_ids']):raise ValueError('Boundary audit source differs')
    return {'continuations':proposal['continuations'],'physical_boundaries':boundaries,'rejected_existing_candidates':proposal['rejected_existing_candidates'],'summary':proposal['summary'],**provenance}
