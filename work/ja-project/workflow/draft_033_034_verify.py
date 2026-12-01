import json,hashlib,re,collections
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit={'agent':'/root/draft_033_034','stage':'draft_self_check','scope_pdf_pages':[385,408],'method':'全430件の原文を個別実読して手作業で翻訳した後、保存済み訳文を原文と並べて全件再読。意味、数値、否定、限定、主体、識別子、図表参照、用語と概念関係、ページ境界を照合し、修正箇所を再読した。機械検査はID・保護単位・数字列等の補助検査。','packets':[],'visual_pdf_pages':[385,386,387,388,389,391,392,395,396,397,399,400,401,402,404,405,406,407,408],'boundary_checks':[
{'from':'u0385-018','to':'u0386-008','result':'特定のシステムを表す枠という説明を接続。長方形の枠と配置の内容は元のPDF385の単位に保持。'},
{'from':'u0387-018','to':'u0388-011','result':'クラス図構成要素の例示の括弧を接続。静的情報構造の説明を元のPDF387の単位に保持。'},
{'from':'u0390-012','to':'u0391-024','result':'双方の確認後の判定点、両方OKの場合だけ登録する条件を保持。'},
{'from':'u0391-027','to':'u0393-003','result':'PDF392は図のみ。大学DBへ要求し、承認された場合のみローカルDBを更新する条件を接続。'},
{'from':'u0396-011','to':'u0397-012','result':'強みであると同時に弱点という接続を確認。'},
{'from':'u0397-013','to':'u0398-003','result':'連続するサイクルが前サイクルの経験により調整可能という接続。'},
{'from':'u0398-012','to':'u0399-012','result':'計画立案活動の説明を、タスク分解・日程・資源・受入れ基準の列挙へ接続。'},
{'from':'u0399-015','to':'u0400-018','result':'リスク評価段階の目的を接続。'},
{'from':'u0400-021','to':'u0401-025','result':'目標を表し測定する基準が次サイクルで達成するモデル完成度であることを接続。'},
{'from':'u0403-008','to':'u0405-006','result':'PDF404は品質特性図。知識の利用可能性の枝と利用者・受益者の視点を接続。'},
{'from':'u0405-009','to':'u0406-006','result':'成果物の分割・統合をスパイラル型開発アプローチへ接続。'},
{'from':'u0408-069','to':'PDF409','result':'PDF408は表15.8で完結。担当後のPDF409へ続く文はない。'}],
'noted_source_issues':[
{'ids':['u0386-004','u0386-010','u0387-008'],'issue':'lenderの一般語義と図書館利用者の文脈のずれ。','handling':'貸出利用者と訳し、原名と通常の語義をnotesに明示。'},
{'ids':['u0390-007','u0400-018','u0401-010','u0405-004'],'issue':'原文の文法的誤記または語句重複。','handling':'原文を変更せず、notesに箇所を明示したうえで文意を訳した。'},
{'ids':['u0406-004'],'issue':'PM-1/PM-2と表15.1/15.2の参照不整合が2か所。','handling':'訳文の原番号を保持し、notesに照合結果を記載。'},
{'ids':['u0408-034'],'issue':'Organization model (target)のtargetの具体的範囲が表中で明示されない。','handling':'対象と訳し、notesに限定を明示。'}],
'unresolved_translation_blockers':[],
'pending_independent_review':['全draftの独立原文照合と最終校正','standards/proposals/draft_033_034_terms.jsonの28件の採否','workflow/reading-order-proposal-p0408.jsonの表15.7見出し順入替え提案']}
for start,end in [(385,396),(397,408)]:
 source=R/f'corpus/packets/pages-{start}-{end}-compact.json';target=R/f'translations/draft/pp{start}-{end}.json';p=json.loads(source.read_text());d=json.loads(target.read_text());ids=[t['id'] for t in d['translations']];by={t['id']:t for t in d['translations']}
 assert ids==p['target_ids'];assert len(ids)==len(set(ids));assert all(v is True for v in d['self_check'].values())
 for u in p['units']:
  t=by[u['id']];assert hashlib.sha256(u['en'].encode()).hexdigest()==u['en_sha256'];assert t['ja'] or not u['en'];assert not u['protected'] or t['ja']==u['en'];assert t['ja']!=u['en'] or t.get('preserved_reason')
  ennums=collections.Counter(re.findall(r'\d+(?:\.\d+)*',u['en']));janums=collections.Counter(re.findall(r'\d+(?:\.\d+)*',t['ja']));assert not (ennums-janums),(u['id'],ennums-janums)
 row={'packet_id':p['packet_id'],'source_path':str(source.relative_to(R)),'source_file_sha256':sha(source),'draft_path':str(target.relative_to(R)),'draft_file_sha256':sha(target),'target_count':len(ids),'protected_count':sum(u['protected'] for u in p['units']),'source_unchanged_units_sha256_verified':True,'reviewed_ids':ids,'all_target_ids':True,'protected_text_exact':True,'all_preserved_units_have_reason':True,'no_missing_numeric_token':True}
 audit['packets'].append(row)
 print(p['packet_id'],len(ids),'protected',row['protected_count'],'source',row['source_file_sha256'],'draft',row['draft_file_sha256'])
(R/'workflow/draft_033_034_selfcheck.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print('terms sha256',sha(R/'standards/proposals/draft_033_034_terms.json'))
print('selfcheck sha256',sha(R/'workflow/draft_033_034_selfcheck.json'))
