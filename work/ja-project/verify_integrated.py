#!/usr/bin/env python3
"""Independent structural checks for the complete Japanese reading edition.

These checks establish coverage, unchanged originals and review provenance.
They do not substitute for bilingual semantic review or a live browser render.
"""
from __future__ import annotations
import argparse, base64, collections, hashlib, json, re
from pathlib import Path
from lxml import html
from source_corrections import load_corrections
from translation_corrections import load_translation_corrections
from display_reviews import load_reading_orders, load_display_groups, load_label_line_breaks
from display_groups_overlay import load_display_groups_overlay, display_segment_text
from flow_overlay import load_figure_extractions, load_page_reference_targets, load_boundary_flow
from label_layout import label_layouts
from label_safe_areas import label_rule_insets, reviewed_label_overrides, label_clip_insets

PROJECT=Path(__file__).resolve().parent
ROOT=PROJECT.parents[1]
def read(path): return json.loads(Path(path).read_text())
def digest(value): return hashlib.sha256(value).hexdigest()
def filehash(path): return digest(Path(path).read_bytes())
def jsdata(text,identifier):
    match=re.search(r'<script\b[^>]*\bid="'+re.escape(identifier)+r'"[^>]*>(.*?)</script>',text,re.S)
    if not match: raise ValueError('Missing data: '+identifier)
    return match.group(1)

def verify(target,preview=False):
    raw=target.read_bytes();text=raw.decode('utf-8')
    units=read(PROJECT/'corpus/units.json');byid={u['id']:u for u in units}
    correction_manifest,corrections=load_corrections(units)
    translation_correction_manifest,translation_corrections=load_translation_corrections(units)
    reading_orders=load_reading_orders(units)
    original_display_groups=load_display_groups(units)
    packets=read(PROJECT/'corpus/packet-index.json')
    book=read(ROOT/'output/ck-book-html/verification/book-records.json')
    baseline_path=ROOT/'output/ck-book-html/verification/reading-baseline.json'
    baseline=read(baseline_path)
    issues=[];checks={};reviews=[]
    def check(name,condition,detail=None):
        checks[name]={'pass':bool(condition),'detail':detail}
        if not condition:issues.append(name)
    embedded=json.loads(jsdata(text,'translation-data'))
    embedded_book=json.loads(jsdata(text,'book-data'))
    embedded_units={u['id']:u for u in embedded['units']}
    source_pages=read(PROJECT/'corpus/pages.json')
    structure=read(ROOT/'work/flow/structure.json')
    figure_extractions=load_figure_extractions(units,structure)
    display_overlay=load_display_groups_overlay(embedded['units'],structure,original_display_groups)
    display_groups=display_overlay['groups']
    page_references=load_page_reference_targets(units,source_pages)
    boundary_flow=load_boundary_flow(units)
    check('source_records_exact',embedded_book==book,len(book['records']))
    check('previous_verified_source_baseline_unchanged',filehash(baseline_path)=='8368fa359eb7497818116048a516c3d01a4c2b08b642cc36a7ee659b5c0df88f')
    check('unit_coverage_exact',len(embedded['units'])==len(units) and set(embedded_units)==set(byid),len(embedded['units']))
    check('approved_source_corrections_exact',embedded.get('source_corrections')==correction_manifest,{'count':len(corrections)})
    check('approved_editorial_corrections_exact',embedded.get('translation_corrections')==translation_correction_manifest
          and all(embedded_units[u['id']].get('translation_correction')==translation_corrections.get(u['id']) for u in units),{'count':len(translation_corrections)})
    mismatches=[]
    for u in units:
        v=embedded_units.get(u['id'],{})
        for key in ['en','en_sha256','source_ids','page','pages','page_end','bbox','kind','item_id','figure_id']:
            expected=u.get(key)
            correction=corrections.get(u['id'])
            if correction and key in ['en','en_sha256']:
                expected=correction['after' if key=='en' else 'corrected_en_sha256']
                if v.get('source_'+key)!=u[key]:mismatches.append({'id':u['id'],'field':'source_'+key})
            if key in u and v.get(key)!=expected:mismatches.append({'id':u['id'],'field':key})
        if v.get('source_correction')!=corrections.get(u['id']):mismatches.append({'id':u['id'],'field':'source_correction'})
    check('source_unit_metadata_exact',not mismatches,mismatches)
    layout_errors=[]
    for uid,layout in embedded.get('label_layout',{}).items():
        original=byid.get(uid,{}).get('bbox');box=layout['bbox'];container=layout['container_bbox']
        if not original or layout['source_bbox']!=original:
            layout_errors.append({'id':uid,'issue':'original or display box differs'});continue
        if not (abs((box[0]+box[2])-(original[0]+original[2]))<.00003
                and abs(box[1]-original[1])<.00003 and abs(box[3]-original[3])<.00003
                and box[0]<=original[0] and box[2]>=original[2]
                and box[0]>=container[0]+1 and box[2]<=container[2]-1
                and box[1]>=container[1] and box[3]<=container[3]):
            layout_errors.append({'id':uid,'issue':'expansion leaves its unchanged node or moves the text center'})
        for other in units:
            if other['id']==uid or other['page']!=byid[uid]['page'] or not other.get('figure_id') or not other.get('bbox'):continue
            b=other['bbox']
            if b[1]<box[3] and b[3]>box[1] and b[0]<box[2] and b[2]>box[0]:
                layout_errors.append({'id':uid,'issue':'overlap with another source text area','other':other['id']})
    check('expanded_labels_stay_inside_original_nodes',not layout_errors,{'expanded_labels':len(embedded.get('label_layout',{})),'errors':layout_errors})
    derived=[{k:v for k,v in u.items() if k!='label_bbox'} for u in embedded['units']]
    expected_layout=label_layouts(derived,ROOT/'upload/ck-book.pdf')
    for u in derived:
        if u['id'] in expected_layout:u['label_bbox']=expected_layout[u['id']]['bbox']
    expected_insets=label_rule_insets(derived,ROOT/'upload/ck-book.pdf')
    for u in derived:
        if u['id'] in expected_insets:u['label_bbox']=expected_insets[u['id']]['bbox']
    expected_overrides=reviewed_label_overrides(derived)
    for u in derived:
        if u['id'] in expected_overrides['entries']:u['label_bbox']=expected_overrides['entries'][u['id']]['bbox']
    expected_clips=label_clip_insets(derived,ROOT/'work/converted-svg')
    for u in derived:
        if u['id'] in expected_clips:u['label_bbox']=expected_clips[u['id']]['bbox']
    expected_breaks=load_label_line_breaks(derived)
    check('reviewed_label_geometry_applied',embedded.get('label_layout')==expected_layout and embedded.get('label_rule_insets')==expected_insets and embedded.get('label_safe_overrides')==expected_overrides and embedded.get('label_clip_insets')==expected_clips and embedded.get('label_line_breaks')==expected_breaks and all(u.get('label_bbox')==embedded_units[u['id']].get('label_bbox') for u in derived),{'expanded':len(expected_layout),'rule_insets':len(expected_insets),'reviewed_overrides':len(expected_overrides['entries']),'shared_clips':len(expected_clips),'reviewed_line_breaks':len(expected_breaks['entries'])})
    ownership=collections.Counter(r for u in units for r in u['source_ids'])
    source_ids={r['id'] for r in book['records']}
    check('source_record_ownership_exact_once',set(ownership)==source_ids and all(n==1 for n in ownership.values()),len(ownership))
    source_svg_hashes=[];svg_errors=[]
    pool=text.split('<div id="source-svg-pool" aria-hidden="true">',1)[1].split('</div><script',1)[0]
    for page in range(1,473):
        match=re.search(r'<svg id="source-svg-'+f'{page:04}'+r'" .*?</svg>',pool,re.S)
        source_text=(ROOT/f'work/converted-svg/page-{page:04}.svg').read_text()
        expected=source_text.replace('<svg ',f'<svg id="source-svg-{page:04}" ',1)
        actual=match.group(0) if match else ''
        if actual.rstrip()!=expected.rstrip() or digest(source_text.encode())!=baseline['page_svg_sha256'][str(page)]:svg_errors.append(page)
        source_svg_hashes.append({'page':page,'sha256':digest(actual.encode())})
    check('source_svg_all_472_unchanged',not svg_errors,{'pages':472,'mismatches':svg_errors})
    pdf=base64.b64decode(jsdata(text,'source-pdf-data'),validate=True)
    source_pdf=ROOT/'upload/ck-book.pdf'
    check('source_pdf_byte_exact',pdf==source_pdf.read_bytes(),{'bytes':len(pdf),'sha256':digest(pdf)})
    check('source_pdf_identity',digest(pdf)==book['source_sha256']==embedded['source_sha256'])
    # Exclude large embedded originals/scripts while examining the actual reading DOM.
    reading=text.split('<div id="source-svg-pool"',1)[0]+'</body></html>'
    tree=html.fromstring(reading)
    extracted_ids={uid for e in figure_extractions['entries'].values() for uid in e['extracted_unit_ids']};extraction_errors=[]
    for item,entry in figure_extractions['entries'].items():
        figures=tree.xpath('//figure[@id=$id]',id=item)
        if len(figures)!=1:extraction_errors.append(item);continue
        node=figures[0];svgs=node.xpath('.//*[local-name()="svg"]');actual=list(map(float,svgs[0].get('viewbox',svgs[0].get('viewBox','')).split())) if len(svgs)==1 else []
        b=entry['display_crop_bbox'];expected=[b[0],b[1],b[2]-b[0],b[3]-b[1]]
        if len(actual)!=4 or any(abs(x-y)>.00002 for x,y in zip(actual,expected)):extraction_errors.append(item)
        if any(uid in node.xpath('.//*[@data-unit-id]/@data-unit-id') for uid in entry['extracted_unit_ids']):extraction_errors.append(item)
    inline_prose_ids={uid for entry in display_overlay['display_as_prose'].values() for uid in entry['unit_order']}
    if {u['id'] for u in embedded['units'] if u.get('display_as_prose')}!=extracted_ids|inline_prose_ids:extraction_errors.append('unit-classification')
    check('reviewed_figure_prose_extractions_exact',embedded.get('figure_extractions')==figure_extractions and not extraction_errors,{'figures':len(figure_extractions['entries']),'units':len(extracted_ids),'errors':extraction_errors})
    reading_omissions=list(display_overlay['display_as_prose'])+list(display_overlay['inline_decorations'])
    check('reviewed_inline_prose_and_underline_reflow',not any(tree.xpath('//figure[@id=$id]',id=item) for item in reading_omissions) and all(embedded_units[uid].get('display_kind')=='paragraph' for uid in inline_prose_ids),{'prose_items':len(display_overlay['display_as_prose']),'prose_units':len(inline_prose_ids),'underline_items':len(display_overlay['inline_decorations'])})
    check('printed_page_reference_map_exact',embedded.get('page_reference_review')==page_references and embedded.get('printed_page_targets')==page_references['targets'] and embedded['page_labels']['10']=='前付',{'targets':len(page_references['targets']),'additional_reference':'ix → PDF10; visible label stays absent'})
    toc_errors=[];toc_proposal=read(PROJECT/'workflow/restore-global-toc-proposal.json')
    for pair in toc_proposal['toc_pairs']:
        uid=pair['toc_id'];entry=page_references['toc_targets'][uid];nodes=tree.xpath('//*[@class and @data-unit-id=$uid and contains(concat(" ",normalize-space(@class)," ")," translation-unit ")]',uid=uid)
        buttons=nodes[0].xpath('.//button[@data-reader-action="jump-unit"]') if len(nodes)==1 else []
        if embedded_units[uid].get('contents_target')!=entry or len(buttons)!=1 or buttons[0].get('data-unit-id')!=entry['unit_id']:toc_errors.append(uid)
        if embedded_units[uid]['ja']!=pair['toc_ja_proposed'] or embedded_units[entry['unit_id']]['ja']!=pair['target_ja_proposed']:toc_errors.append(uid)
    check('all_toc_titles_and_links_match_body',not toc_errors,{'entries':139,'errors':toc_errors})
    expected_from={e['to']:e['from'] for e in boundary_flow['continuations']};expected_to={e['from']:e['to'] for e in boundary_flow['continuations']}
    check('all_page_boundaries_audited_and_continuations_exact',embedded.get('boundary_review')==boundary_flow and embedded.get('additional_continuations')==boundary_flow['continuations'] and all(u.get('display_continuation_from')==expected_from.get(u['id']) and u.get('display_continuation_to')==expected_to.get(u['id']) for u in embedded['units']),boundary_flow['summary'])
    glossary_report=read(PROJECT/'reports/glossary-final.json')
    check('reviewed_glossary_exact',embedded['glossary']==read(PROJECT/'standards/glossary.json') and glossary_report.get('status')=='PASS',{'entries':len(embedded['glossary']['entries']),'report_sha256':filehash(PROJECT/'reports/glossary-final.json')})
    order_errors=[]
    dom_unit_order=tree.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," translation-unit ")][@data-unit-id]/@data-unit-id')
    for item,review in reading_orders.items():
        actual=[uid for uid in dom_unit_order if byid.get(uid,{}).get('item_id')==item]
        if actual!=review['approved_unit_order']:order_errors.append(item)
    check('approved_reading_order_applied',embedded.get('reading_order_reviews')==reading_orders and not order_errors,{'changed_items':len(reading_orders),'mismatches':order_errors})
    group_errors=[]
    for group in display_groups:
        matches=tree.xpath('//*[@data-reading-group=$group]',group=group['id'])
        if len(matches)!=1:group_errors.append({'id':group['id'],'issue':'group missing or duplicated'});continue
        node=matches[0]
        if node.get('data-unit-ids','').split()!=group['ids']:group_errors.append({'id':group['id'],'issue':'unit order differs'})
        for language in ['ja','en']:
            field=node.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," flow-'+language+' ")]')
            expected=display_segment_text(group,embedded_units,language)
            if len(field)!=1 or ''.join(field[0].itertext())!=expected:group_errors.append({'id':group['id'],'language':language,'issue':'derived text differs'})
    check('approved_continuous_display_groups_exact',embedded.get('display_groups')==display_groups and embedded.get('display_group_review')=={k:v for k,v in display_overlay.items() if k!='groups'} and not group_errors,{'page_segments':len(display_groups),'units':sum(len(g['ids']) for g in display_groups),'errors':group_errors})
    nodes=tree.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," translation-unit ")][@data-unit-id]')
    counts=collections.Counter(n.get('data-unit-id') for n in nodes)
    check('reading_dom_unit_coverage_exact_once',set(counts)==set(byid) and all(n==1 for n in counts.values()),len(nodes))
    dom_mismatches=[]
    for node in nodes:
        uid=node.get('data-unit-id');value=embedded_units.get(uid,{})
        for lang,key in [('ja','ja'),('en','en')]:
            fields=node.xpath('./*[contains(concat(" ",normalize-space(@class)," ")," unit-'+lang+' ")]')
            field_text=''.join(fields[0].xpath('.//text()[not(ancestor::*[contains(concat(" ",normalize-space(@class)," ")," uncertain-badge ")])]')) if len(fields)==1 else None
            if field_text!=value.get(key):dom_mismatches.append({'id':uid,'language':lang})
    check('visible_full_translations_and_english_exact',not dom_mismatches,dom_mismatches)
    index_errors=[];parent_count=0;index_link_count=0
    page_labels=embedded['page_labels']
    for node in nodes:
        unit=embedded_units[node.get('data-unit-id')]
        if unit['kind']!='index_entry':continue
        notes='\n'.join(unit.get('notes',[]))
        parent=re.search(r'索引の字下げによる親項目は(u\d{4}-\d{3})',notes)
        expected_parent=parent[1] if parent else None
        if node.get('data-index-parent')!=expected_parent or unit.get('index_parent_id')!=expected_parent:index_errors.append({'id':unit['id'],'issue':'index parent differs from independently reviewed annotation'})
        if parent:parent_count+=1
        for link in node.xpath('.//a[@data-reader-action="index-page"]'):
            label=''.join(link.itertext());page=int(link.get('data-page'));index_link_count+=1
            valid=page_references['targets'].get(label)==page
            if not valid or link.get('href')!=f'#page-{page:04d}':index_errors.append({'id':unit['id'],'issue':'printed/PDF reference mismatch','label':label,'page':page})
    check('index_hierarchy_and_page_links_exact',not index_errors,{'parent_entries':parent_count,'page_links':index_link_count,'errors':index_errors})
    sections=tree.xpath('//section[contains(concat(" ",normalize-space(@class)," ")," book-page ")]')
    check('all_physical_pages_mapped',list(map(lambda n:int(n.get('data-page')),sections))==list(range(1,473)),len(sections))
    full_ids=tree.xpath('//@id')
    check('reading_dom_ids_unique',len(full_ids)==len(set(full_ids)),[k for k,v in collections.Counter(full_ids).items() if v>1])
    final_values={};completed={stage:0 for stage in ['draft','revised','final']}
    provenance_errors=[];changes={stage:0 for stage in ['source','final']};unresolved=[]
    for packet in packets:
        batch=f'pp{packet["page_start"]:03}-{packet["page_end"]:03}'
        compact=PROJECT/'corpus/packets'/packet['compact_file'];full=PROJECT/'corpus/packets'/packet['file']
        expected=read(compact)['target_ids'];accepted_source_hashes={filehash(compact),filehash(full)}
        stage_data={};stage_paths={}
        for stage in completed:
            p=PROJECT/'translations'/stage/(batch+'.json');stage_paths[stage]=p
            if not p.exists():continue
            d=read(p);items=d.get('translations',[]);ids=[x['id'] for x in items]
            invalid_text=any(not isinstance(x.get('ja'),str) or (not x['ja'].strip() and not (byid.get(x['id'],{}).get('protected') and x['ja']==byid[x['id']]['en'] and not byid[x['id']]['en'].strip())) for x in items)
            if ids!=expected or invalid_text:
                if not preview:provenance_errors.append({'packet':batch,'stage':stage,'issue':'missing/extra/duplicate/empty translation'})
                continue
            completed[stage]+=1;stage_data[stage]=d
            if stage=='final':final_values.update({x['id']:x for x in items})
        for review_stage,input_stage,output_stage in [('source','draft','revised'),('final','revised','final')]:
            path=PROJECT/'reviews'/review_stage/(batch+'.json')
            if not path.exists():
                if not preview:provenance_errors.append({'packet':batch,'stage':review_stage,'issue':'missing review receipt'})
                continue
            r=read(path);reviewed=r.get('reviewed_ids',[])
            errors=[]
            if collections.Counter(reviewed)!=collections.Counter(expected):errors.append('reviewed IDs do not cover exactly once')
            if r.get('source_hash') not in accepted_source_hashes:errors.append('source hash mismatch')
            hashkey=input_stage+'_hash'
            if not stage_paths[input_stage].exists() or r.get(hashkey)!=filehash(stage_paths[input_stage]):errors.append(hashkey+' mismatch')
            outputkey=output_stage+'_hash'
            if outputkey in r and (not stage_paths[output_stage].exists() or r[outputkey]!=filehash(stage_paths[output_stage])):errors.append(outputkey+' mismatch')
            author=stage_data.get('draft',{}).get('agent');reviewer=r.get('agent')
            if not reviewer or reviewer==author:errors.append('review is not independent of draft author')
            if review_stage=='final':
                source_receipt=PROJECT/'reviews/source'/(batch+'.json')
                source_reviewer=read(source_receipt).get('agent') if source_receipt.exists() else None
                if not source_reviewer or reviewer==source_reviewer:
                    errors.append('final review is not independent of source reviewer')
            changes[review_stage]+=len(r.get('changes',[]))
            unresolved.extend(dict(packet=batch,review_stage=review_stage,**u) if isinstance(u,dict) else {'packet':batch,'review_stage':review_stage,'issue':u} for u in r.get('unresolved',[]))
            reviews.append({'packet':batch,'stage':review_stage,'agent':reviewer,'reviewed_units':len(reviewed),'changes':len(r.get('changes',[])),'errors':errors})
            provenance_errors.extend({'packet':batch,'stage':review_stage,'issue':e} for e in errors)
    check('review_receipts_and_hashes_valid',not provenance_errors,provenance_errors)
    if not preview:
        check('all_stages_all_packets_complete',all(n==40 for n in completed.values()),completed)
        check('all_9499_units_final_proofread',len(final_values)==9499 and all(u.get('review_status')=='proofread' for u in embedded['units']))
        check('embedded_final_translation_exact',all(embedded_units[k]['ja']==translation_corrections.get(k,{}).get('after',{}).get('ja',v['ja']) for k,v in final_values.items()))
        check('protected_source_code_unchanged',all(embedded_units[u['id']]['ja']==u['en'] for u in units if u.get('protected')),{'units':sum(bool(u.get('protected')) for u in units)})
        check('no_work_in_progress_placeholders','【翻訳作業中】' not in text and not embedded.get('preview'))
    fontmanifest=target.parent/'fonts/japanese-font-manifest.json'
    if fontmanifest.exists():
        fonts=read(fontmanifest)
        fallback_chars={c for f in fonts for c in f.get('covers_characters',[])}
        missing={c for f in fonts for c in f['missing_characters']}-fallback_chars
        check('japanese_font_glyph_coverage',not missing,{'fonts':fonts,'uncovered_characters':sorted(missing)})
    result={'status':'PASS' if not issues else 'FAIL','scope':'preview structural checks' if preview else 'complete edition structural and review provenance checks',
            'html':str(target),'html_bytes':len(raw),'html_sha256':digest(raw),'source_pdf_sha256':digest(pdf),'source_units':len(units),'source_records':len(source_ids),
            'completed_packets':completed,'review_change_counts':changes,'checks':checks,'failures':issues,'reviews':reviews,'unresolved_source_or_translation_notes':unresolved,
            'original_svg_sha256':source_svg_hashes,'limitations':['Semantic correctness depends on the recorded bilingual reviews; hashes establish correspondence, not meaning.','No live browser rendering or native PDF viewer execution is claimed.']}
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--preview',action='store_true');ap.add_argument('--html',type=Path);args=ap.parse_args()
    target=args.html or ROOT/('tmp/ja-preview/ck-book.html' if args.preview else 'output/ck-book-ja/ck-book.html')
    result=verify(target,args.preview);out=PROJECT/'reports/integrated-verification.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:result[k] for k in ['status','scope','html_bytes','source_units','source_records','completed_packets','review_change_counts','failures']},ensure_ascii=False))
    raise SystemExit(0 if result['status']=='PASS' else 1)
