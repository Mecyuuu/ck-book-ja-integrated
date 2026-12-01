from pathlib import Path
import json,hashlib,collections
P=Path(__file__).resolve().parents[2];O=Path(__file__).parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(p.read_text())
U=load(P/'corpus/units.json');by={u['id']:u for u in U};old=load(O/'continuation-decisions.json');more=[json.loads(l)for l in (O/'additional-crosspage-review.jsonl').read_text().splitlines()]
remove={3:'commitment',18:'Relations',21:'knowledge',49:'separate',58:'described',66:'following'}
retain={20:'visible-state',28:'case-specific',55:'five-point',79:'method-specific'}
accepted=[]
for r in old:
 if r['decision']=='continue':accepted.append({**r,'origin':'existing_candidate_rechecked','id':'cont-'+r['from']+'-'+r['to']})
for d in more:
 n=d['n'];a=by[d['from']];b=by[d['to']];r={k:d[k]for k in ('from','to','pages')};r.update(id='cont-'+a['id']+'-'+b['id'],origin='physical_boundary_rescan',decision='continue',en_joiner=' ',ja_joiner='',source_en_sha256={a['id']:a['en_sha256'],b['id']:b['en_sha256']},reason_ja='全471物理ページ境界の端点実読で検出し、前後の日英を対照。図表・コードの挿入後へ続く、同一の文または段落であることを確認。原ページ属性を保持した継続リンクとして表示する。')
 if n in remove:r.update(en_joiner='',left_en_drop_suffix='-',joined_token=remove[n],join_reason_ja='本文の単語が改頁位置で分割されている。表示用の接続時だけ左末尾のハイフンを除く。')
 if n in retain:r.update(en_joiner='',joined_token=retain[n],join_reason_ja='複合語または型識別子のハイフンを保持して空白なしで接続する。')
 if n==59:r.update(intervening_content_ids=['u0279-003'],join_policy='preserve_intervening_code',reason_ja='抽象化ルールの説明文の主語と述語が、原版に掲示されたコードを挟んで継続する。コードを元位置に残し、両段落の関連を示す。コードを飛ばした文字列連結は行わない。')
 if n==100:r.update(kind='bibliography',ja_joiner=' ',notes_policy='Render every Japanese title note visibly after the joined citation, deduplicating exact repeats.')
 accepted.append(r)
# Explicit within-page prose resumes from the large figure extraction.
extraction_pairs=[('u0062-017','u0062-018','methodology'),('u0090-011','u0090-012',None),('u0239-006','u0239-007',None),('u0240-013','u0240-014',None),('u0410-023','u0410-024',None)]
# These are recorded as additional same-page candidates for the separate independent reviewer.
for a,b,word in extraction_pairs:
 assert a in by and b in by
# Classify every physical boundary; no absence of candidate is presented as a semantic guarantee.
raw=load(O/'physical-boundaries-review-input.json');physical=[]
code_boundaries={436,438,439,440,441,442,443,444,446,448};index_boundaries={464,467,471};contents_boundaries={6,7,8};lists={62,87,88,92,126,149,161,166,174,177,191,195,201,202,206,234,242,291,298,300,306,313,317,329,334,341,342,345,352,353,354,355,357,365,374,376,389,395,401,411,413}
for r in raw:
 p=r['boundary'];edges=[e for e in accepted if e['pages'][0]<=p<e['pages'][-1]]
 if edges:kind='text_continuation';reason='原文の文が次の本文単位へ継続する。図表や空白ページは保持し、続きへの対応を明示する。'
 elif p in code_boundaries:kind='formal_code_continuation';reason='付録の形式構文・コード構成要素が改頁位置を越えて続く。コードは原綴り・改行を保持し、通常本文の結合処理を適用しない。'
 elif p in index_boundaries:kind='index_subentry_sequence';reason='索引の上位見出しに属する下位項目の列が続く。独立項目と参照ページを保持する。'
 elif p in contents_boundaries:kind='contents_sequence';reason='目次項目の列が続く。別の目次項目を一つの文へ結合しない。'
 elif p in lists:kind='structured_or_paragraph_sequence';reason='列挙・指針・カタログ欄・別段落の続きであり、文の途中の分断としては扱わない。独立した構造を保持する。'
 elif not r['left']or not r['right']:kind='separate_graphic_blank_or_section';reason='図表のみのページ・空白ページ・章境界を含む。今回確認した継続辺はこの境界を跨がない。'
 else:kind='separate_paragraph_or_section';reason='端点の文と見出し・段落構造を実読し、異なる文段落または節の区切りとして維持する。'
 ids=list(dict.fromkeys([x['id']for side in ('left','right')for x in r[side]]+[uid for e in edges for uid in (e['from'],e['to'])]))
 physical.append({'left_pdf_page':p,'right_pdf_page':p+1,'classification':kind,'continuation_ids':[e['id']for e in edges],'checked_endpoint_ids':ids,'source_en_sha256':{uid:by[uid]['en_sha256']for uid in ids},'reason_ja':reason})
new_proposal={'agent':'/root/restore_concepts_flow','status':'pending_independent_review','source_corpus_sha256':sha(P/'corpus/units.json'),'review_method':'All 471 physical boundaries screened through source endpoint text and kind; 126 existing candidates reread bilingually; 101 additional cross-page pairs reread bilingually; graphics containing ordinary prose visually checked separately. Same-page display aggregation is a separate proposal. This ledger states examined scope and does not claim infallible interpretation.','continuations':accepted,'rejected_existing_candidates':[r for r in old if r['decision']=='separate'],'physical_boundaries':physical,'input_sha256':{str(f.relative_to(P)):sha(f)for f in [O/'continuation-review-input.jsonl',O/'additional-crosspage-review.jsonl',O/'physical-boundaries-review-input.json',P/'workflow/restore-figure-prose-extractions-proposal.json',P/'workflow/restore-reading-order-proposal.json']},'japanese_join_corrections_required':[],'summary':{'physical_boundaries_reviewed':len(physical),'existing_true_continuations':sum(r['decision']=='continue'for r in old),'existing_rejected_continuations':sum(r['decision']=='separate'for r in old),'additional_crosspage_continuations':len(more),'accepted_continuations':len(accepted),'physical_boundary_classes':dict(collections.Counter(r['classification']for r in physical))}}
f=P/'workflow/restore-boundary-flow-proposal.json';f.write_text(json.dumps(new_proposal,ensure_ascii=False,indent=2)+'\n');print(new_proposal['summary']);print(sha(f))
