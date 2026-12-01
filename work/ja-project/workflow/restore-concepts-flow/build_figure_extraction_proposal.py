from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parents[2];W=P.parent.parent;U={u['id']:u for u in json.loads((P/'corpus/units.json').read_text())};S=json.loads((W/'work/flow/structure.json').read_text());items={i['id']:i for p in S['pages']for i in p['items']};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
specs=[(33,'003',['004'],[]),(62,'016',['017'],[]),(71,'010',['011'],[]),(88,'010',['011','012'],[['013','014']]),(90,'010',['011'],[]),(239,'005',['006'],[]),(240,'012',['013'],[]),(244,'010',[],[['011','012']]),(409,'009',[],[['010','011'],['012','013']]),(410,'022',['023'],[])]
entries=[]
for p,cap,prose,headings in specs:
 uid=lambda n:f'u{p:04d}-{n}';item=f'p{p:04d}-flow-001';orig=items[item];b=orig['crop_bbox'].copy();b[3]=round(U[uid(cap)]['bbox'][3]+4,5);extracted=[uid(n)for n in prose]+[uid(n)for g in headings for n in g]
 assert all(U[k]['figure_id']==item for k in extracted)
 entries.append({'item_id':item,'pdf_page':p,'source_crop_bbox':orig['crop_bbox'],'display_crop_bbox':b,'caption_id':uid(cap),'prose_unit_ids':[uid(n)for n in prose],'heading_groups':[[uid(n)for n in g]for g in headings],'extracted_unit_ids':extracted,'source_en_sha256':{k:U[k]['en_sha256']for k in extracted+[uid(cap)]},'reason_ja':'原PDFを目視し、図のキャプションの下に置かれた通常本文／節見出しであり、図の構成要素ではないことを確認。原図とキャプションまでを表示用に切り出し、その下の文言を同じ原ページの本文として表示する。原SVG・原文単位は変更しない。','source_image':f'tmp/visual-verification/pdf/page-{p:04d}.png','source_image_sha256':sha(W/f'tmp/visual-verification/pdf/page-{p:04d}.png')})
proposal={'agent':'/root/restore_concepts_flow','status':'pending_independent_review','source_corpus_sha256':sha(P/'corpus/units.json'),'source_structure_sha256':sha(W/'work/flow/structure.json'),'figure_extractions':entries,'visual_evidence':[{'file':str((P/f'workflow/restore-concepts-flow/flow-source-contact-{n}.png').relative_to(W)),'sha256':sha(P/f'workflow/restore-concepts-flow/flow-source-contact-{n}.png')}for n in (1,2)],'summary':{'source_figures':len(entries),'extracted_units':sum(len(e['extracted_unit_ids'])for e in entries),'source_geometry_changed':False}}
f=P/'workflow/restore-figure-prose-extractions-proposal.json';f.write_text(json.dumps(proposal,ensure_ascii=False,indent=2)+'\n');print(f,sha(f))
orders=[]
for item,ns in [('p0125-flow-003',['009','007','008','005','006','010','011']),('p0127-flow-007',['023','020','021','022'])]:
 prefix='u'+item[1:5]+'-';order=[prefix+n for n in ns];original=[u['id']for u in U.values()if u['item_id']==item]
 assert set(order)==set(original)
 orders.append({'item_id':item,'proposed_by':'/root/restore_concepts_flow','original_unit_order':original,'unit_order':order,'source_en_sha256':{k:U[k]['en_sha256']for k in order},'reason_ja':'原PDFの通常本文行を左から右へ実読。SVG保存のために分割された語句が抽出順で前後しているので、原版の文の順番だけを表示側で復元する。原文内容と原ページは不変。'})
f=P/'workflow/restore-reading-order-proposal.json';f.write_text(json.dumps(orders,ensure_ascii=False,indent=2)+'\n');print(f,sha(f))
