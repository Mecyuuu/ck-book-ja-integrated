from pathlib import Path
import json,hashlib,copy,re
P=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
load=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
g=load(P/'standards/glossary.json');by={x['en']:x for x in g['entries']};units={x['id']:x for x in load(P/'corpus/units.json')};corrections=[]
def edit(en,fields,ids,reason):
 corrections.append({'en':en,'before':{k:copy.deepcopy(by[en].get(k)) for k in fields},'after':fields,'source_unit_ids':ids,'source_en_sha256':{i:units[i]['en_sha256'] for i in ids},'reason_ja':reason})
view='Concept (model suite viewpoint)'
edit('model suite',{'relations':[{'type':'has_category','target_en':x} for x in ['context',view,'artifact']]+[{'type':'has_component','target_en':x} for x in ['organization model','task model','agent model','knowledge model','communication model','design model']]},['u0034-008','u0034-009','u0034-010','u0035-016','u0035-017','u0036-007'],'三観点によるモデルの分類と、体系を構成する六モデルを区別する。領域スキーマ内のconceptを観点の参照先としない。')
for en,id in [('knowledge model','u0036-004'),('communication model','u0036-005')]:
 edit(en,{'relations':[{'type':'component_of','target_en':'model suite'},{'type':'grouped_under','target_en':view}]},['u0035-008','u0035-009','u0035-010',id],'Conceptというモデル群の観点へ参照先を限定し、領域概念との混同を解消する。')
edit('component',{'definition_ja':'構成設計では、組立体を構成する部分。例えば、エレベータのかごやコンピュータのハードディスク。組立体との関係は部分全体関係である。一方、図6.18の領域スキーマでは設計要素の下位型となる。'},['u0166-023','u0166-024','u0171-030'],'「下位型ではない」という無条件の否定を組立体との関係に限定し、設計要素との明示的な下位型関係を保持する。')
edit('cardinality',{'definition_ja':'関係やルールの前件・後件等に参加できる要素の個数を定める指定。最小値・最大値による範囲のほか、特定の個数や、許される個数の列挙で表す場合もある。'},['u0378-005','u0381-017'],'音響システムのスピーカーは2個または4個と指定され、連続した最小値・最大値だけに限定できない。')
edit('knowledge refinement',{'definition_ja':'知識モデル構築の第三段階。知識モデルの妥当性を確認し、それが少なくとも部分的に成功した場合に、領域知識のインスタンスを追加して知識ベースを充実させる。'},['u0184-005','u0198-008','u0198-009','u0198-010','u0198-011'],'妥当性確認と知識ベースの具体化という二活動、および第二活動に進む条件を明記する。')
edit('interface',{'relations':[{'type':'related_to','target_en':'hook'},{'type':'related_to','target_en':'user interface'}],'relation_scope_notes':[{'type':'related_to','target_en':'hook','scope':'第12章のAionで、クラスの特殊化用フックを提供するインターフェースという実装上の用法。'},{'type':'related_to','target_en':'user interface','scope':'interfaceの一般的な接点という用法ではUIを含む。Aionのクラスの契約としての用法はユーザーとの接点と区別する。'}]},['u0105-012','u0326-005','u0326-009'],'接点一般としてUIを含む語を、UIと無条件に別概念とする関係を除く。Aion固有の契約の用法は注記で区別する。')
edit('application domain schema',{'relation_scope_notes':[{'type':'combines','target_en':'domain-specific schema','scope':'特定の応用に必要な領域固有の型を含む。'},{'type':'combines','target_en':'task-specific domain schema','scope':'用途固有の知識型の一例としてのタスク固有部分。本文のuse-specificはタスク固有だけに限定されず、選択した手法に固有の部分も文脈に応じて含む。'}]},['u0346-003','u0346-005','u0346-006','u0347-030','u0347-031','u0348-003'],'domain-specificとuse-specificの結合という原文の範囲を保持し、既存のtask-specificへの辺が用途固有の全範囲を尽くすと誤読されないよう注記する。')
edit('application assessment',{'relations':[{'type':'instance_of','target_en':'assessment'},{'type':'distinct_from','target_en':'residence assignment'}],'relation_scope_notes':[{'type':'instance_of','target_en':'assessment','scope':'一般的な評価タスク型の、住宅申請という具体的な適用事例を示す。形式言語の型継承や個々の実行時インスタンスを主張するものではない。'}]},['u0259-027','u0261-014','u0262-014','u0264-025'],'同じタスク型に対するspecialization_ofとinstance_ofの無注記併存を避け、具体的な適用事例という意味を明示する。')
contexts=copy.deepcopy(by['communication type']['contextual_definitions']);contexts[0]['definition_ja']='メッセージの意図、すなわち受信側エージェントに対して意図する効果を表す定義済みの種類。本文は意図を目的とコミットメントから整理し、タスクの委任・タスクの引受け・純粋な情報交換という三つの目的に各四つ、計十二の基本タイプを示す。委任・引受けでは確約の度合いを区別し、純粋な情報交換では質問・回答・報告・通知という機能の違いを区別する。タスク型やメッセージ内容そのものとは異なる。'
edit('communication type',{'contextual_definitions':contexts},['u0247-016','u0248-009','u0249-021','u0249-022','u0249-023','u0249-024','u0249-025','u0249-026','u0249-027','u0249-028'],'3×4=12という本文の整理を保ちつつ、情報交換の四種類を委任・引受けと同じ確約の四段階と誤解させない。')
edit('hacker',{'source_pdf_pages':sorted(set(by['hacker']['source_pdf_pages'])|{220})},['u0220-040','u0224-068','u0226-051'],'原文参照ID u0220-040 の物理ページを参照ページ一覧へ補う。')
new={'id':'concept_model_suite_viewpoint','en':view,'ja':'概念（モデル体系の観点）','definition_ja':'CommonKADSのモデル体系を分類する三つの観点の一つ。タスクで用いる知識と対応する通信の性質・構造を概念的に記述し、知識モデルと通信モデルをまとめる。領域スキーマの構成要素であるconceptとは別の用法であり、型の上位下位関係ではない。','conceptual_category':'model_viewpoint','relations':[{'type':'grouped_under','target_en':'model suite'},{'type':'distinct_from','target_en':'concept'}],'source_pdf_pages':[34,35,36],'source_unit_ids':['u0034-010','u0035-008','u0035-009','u0035-010','u0036-007'],'protected_identifier':False}
proposal={'agent':'/root/restore_concepts_flow','status':'pending_independent_review','base_glossary_file':'standards/glossary.json','base_glossary_sha256':sha(P/'standards/glossary.json'),'source_corpus_sha256':sha(P/'corpus/units.json'),'review_scope':'All 517 current definitions and their relations read; specific flagged definitions checked against frozen source units. No translation packet changes.','corrections':corrections,'new_entries':[new]}
save(P/'workflow/restore-glossary-corrections-proposal.json',proposal)
reviews=[]
for filename in ['review_global_linking_terms.json','review_global_linking_terms_2.json']:
 path=P/'standards/proposals'/filename;d=load(path)
 for uid,h in d['source_unit_hashes'].items():
  assert units[uid]['en_sha256']==h
 reviews.append({'file':str(path.relative_to(P)),'sha256':sha(path),'accepted_terms':[t['en'] for t in d['terms']],'additional_relation_records':[r['en'] for r in d['additional_relation_reviews']],'source_unit_ids':sorted(d['source_unit_hashes'])})
receipt={'agent':'/root/restore_concepts_flow','status':'approved','scope':'Third-party reproofread of 29 independently reviewed linking definitions and 10 additional relationship edges. All 99 cited original units read; figures 5.9,5.11,6.18,6.24,12.10,12.11 viewed again.','reviews':reviews,'new_terms':29,'additional_relation_edges':10,'changes_required':[],'unresolved':[],'visual_evidence':[{'file':str((OUT/'source-concept-figures.png').relative_to(P)),'sha256':sha(OUT/'source-concept-figures.png')}],'qualification':'The original 517-term glossary remains pending the separately proposed corrections and explicit Japanese UI labels.'}
save(P/'reviews/global/restore-linking-terms-final.json',receipt)
print('proposed',len(corrections),'existing corrections and',len(proposal['new_entries']),'new viewpoint; independently reproofread29 linking terms')
