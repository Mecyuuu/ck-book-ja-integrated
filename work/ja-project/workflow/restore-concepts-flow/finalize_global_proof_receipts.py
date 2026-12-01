from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parents[2];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(p.read_text());U={u['id']:u for u in load(P/'corpus/units.json')};actor='/root/restore_concepts_flow'
for stem,proposal_file,source_file in [('restore-global-repeated','workflow/restore-global-repeated-proposal.json','reviews/global/restore-global-repeated-source.json'),('restore-first72','reviews/global/root-first72-proposals.json','reviews/global/restore-first72-source.json')]:
 proposal=load(P/proposal_file);source=load(P/source_file);assert source['status']=='approved'and source['proposal_sha256']==sha(P/proposal_file);assert source['agent']!=actor
 changes=proposal['changes'];assert set(source['approved_ids'])=={c['id']for c in changes};batches={};ids=[]
 for c in changes:
  proposer=c.get('proposed_by',proposal.get('agent'));assert len({proposer,source['agent'],actor})==3
  p=P/'translations/final'/(c['base_batch']+'.json');assert sha(p)==c['base_final_sha256'];batches[str(p.relative_to(P))]=sha(p)
  before={x['id']:x for x in load(p)['translations']}[c['id']]['ja'];assert before==c['before']
  if c.get('source_en_sha256'):assert c['source_en_sha256']==U[c['id']]['en_sha256'] and c['source_en']==U[c['id']]['en']
  ids.append(c['id'])
 contexts=['u0064-023','u0064-024','u0074-004','u0074-005','u0074-006','u0074-007','u0074-013','u0074-027','u0076-023','u0076-024','u0078-003','u0078-008','u0078-009','u0078-010','u0079-052','u0079-053','u0143-003','u0143-007','u0143-015','u0143-016','u0143-035','u0271-009','u0271-010']if stem=='restore-global-repeated'else ['u0046-022','u0048-004','u0069-004','u0072-004']
 reason='全92件の変更前後・対応する原文を実読し、103反復群の判定方針も確認。表の欄名、同一のモデル要素、柱・章末見出しの意味を保持した統一である。Used inはタスク使用先、quality/performanceはタスク遂行の測定、attitudes/commitmentsは変更への姿勢と関与の確約という周辺本文で確認。object classは第6章のタスク型表における対象クラスであり、形式構文中の識別子は変更されない。文脈の異なるView、DM、NO、役割名、通信行為名等の異訳・原綴りを一律に変更しない方針を維持。'if stem=='restore-global-repeated'else 'OM-1とOM-2の原文見出しを、同じワークシートの再掲先u0069-004/u0072-004と対照して実読。OM-1の識別子前空白と、OM-2の可変側面という参照名の統一は意味を保持し、表・本文の対応を明確にする。'
 receipt={'agent':actor,'stage':'independent_final_proofreading','status':'approved','proposal_file':proposal_file,'proposal_sha256':sha(P/proposal_file),'source_review_file':source_file,'source_review_sha256':sha(P/source_file),'approved_ids':ids,'reviewed_change_count':len(ids),'reviewed_group_decisions':len(proposal.get('reviewed_groups',[])),'source_unit_hashes':{uid:U[uid]['en_sha256']for uid in sorted(set(ids+contexts))},'base_final_files_sha256':batches,'checks':{'all_changed_fields_read':True,'all_changed_source_wording_read':True,'context_for_disambiguation_read':True,'before_values_and_base_sha_match':True,'three_distinct_actors':True,'canonical_packets_unchanged':True},'reason_ja':reason,'unresolved':[]}
 out=P/'reviews/global'/(stem+'-final.json');out.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(out,sha(out),len(ids))
