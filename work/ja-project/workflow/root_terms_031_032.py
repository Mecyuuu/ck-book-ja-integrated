import json
from pathlib import Path
P=Path(__file__).resolve().parents[1];terms=[]
def t(en,ja,definition,ids,rels=None,category='technical_term'):
 terms.append({'en':en,'ja':ja,'definition_ja':definition,'source_unit_ids':ids,'source_pdf_pages':sorted({int(x[1:5]) for x in ids}),'conceptual_category':category,'relations':[{'type':a,'target_en':b} for a,b in (rels or [])]})
t('strategic reasoning','戦略的推論','目標達成のためにタスクをどう組み合わせるかについての推論。タスクや手法を扱うメタレベルのタスクであり、手法の動的構成もこの推論とみなせる。',['u0361-015','u0361-016','u0362-006'],[('related_to','method configuration')])
t('activity state','アクティビティ状態','活動やタスクを実行する状態。作業の完了によって終了する点で、通常は外部イベントによって終了する状態図の状態と区別する。',['u0366-009','u0366-010'],[('part_of','activity diagram')])
t('activity (UML)','アクティビティ','UMLの状態内で実行する、時間を要し、状態遷移を引き起こすイベントによって中断されうる処理。瞬時かつ中断不可と仮定するアクションと区別する。',['u0371-010','u0371-014'],[('contrasts_with','action (UML)')])
t('action (UML)','アクション','UMLのモデリング上、瞬時に行われ、中断できないと仮定する処理。状態内にはentry、exit、イベントに基づくアクションを定義でき、状態遷移にもアクションを付けられる。',['u0371-010','u0371-011','u0371-012','u0371-013','u0372-022'],[('contrasts_with','activity (UML)')])
t('guard','ガード','状態遷移に付く条件。この条件が真の場合に限り遷移できる。通常は状態変数を参照し、状態内の処理結果に応じた分岐を表す。アクティビティ図の決定にも使う。',['u0366-013','u0367-014','u0372-021'],[('related_to','state transition')])
t('decision (UML)','決定','アクティビティ図で制御の選択をモデル化する要素。一つの入力遷移と二つ以上の出力遷移を持ち、出力のガード条件によって分岐が決まる。',['u0366-012','u0366-013','u0367-014'],[('part_of','activity diagram'),('uses','guard')])
t('swim lane','スイムレーン','アクティビティ図の副プロセスを、担当エージェントや組織単位ごとの長方形の領域に分ける表記。一つのアクティビティ状態は一つの領域に属し、状態遷移は領域を横断できる。',['u0368-012','u0368-013','u0369-019'],[('part_of','activity diagram')])
t('object flow','オブジェクトフロー','アクティビティ図で情報オブジェクトの生成や入力依存関係を表すフロー。破線で状態遷移へ接続し、特定の場合には状態間の遷移を中間オブジェクトの入出力で置き換える。',['u0369-018','u0369-023','u0370-009','u0370-010'],[('part_of','activity diagram')])
t('sending signal','送信シグナル','アクティビティ図に外部との相互作用を取り入れるシグナルの送信側。状態遷移の副作用として示し、凸六角形を使う。対応する受信側を持つべきである。',['u0370-013'],[('paired_with','receiving signal')])
t('receiving signal','受信シグナル','アクティビティ図におけるシグナルの受信側。凹六角形を使う。送信シグナルと対をなし、外部イベントがプロセス制御に及ぼす影響を表せる。',['u0370-013','u0371-003','u0371-004'],[('paired_with','sending signal')])
t('association class','関連クラス','関連を独立した情報オブジェクトとして扱い、属性や操作など通常のクラスと同様の特性を持たせる構成。属性を関連の引数へ適切に置けない場合などに必要になる。',['u0378-008','u0378-009','u0379-027','u0379-028','u0380-024'],[('related_to','association'),('related_to','class')])
t('cardinality','多重度','関連の引数クラスのオブジェクトが、その関連に何回参加できるかを示す指定。本文ではmultiplicityとも呼び、省略時はちょうど一つと仮定する。',['u0378-005','u0381-017'],[('property_of','association')])
t('argument role','引数ロール','ある関連の中で、参加するオブジェクトが担う役割。married-toにおけるhusbandとwife、works-forにおけるemployerとemployeeなどを指す。知識ロールとは文脈が異なる。',['u0378-006'],[('related_to','association')])
t('composition','コンポジション','集約の強い形で、部分の存在が全体に依存し、全体の削除によって部分も存在しなくなるとする構成。黒い菱形で示す。この依存関係はアプリケーションの観点による。',['u0383-010','u0383-011'],[('specialization_of','aggregation')])
t('mereology','メレオロジー','部分全体関係を扱う学問。本書ではコンポジションの存在依存性について触れる際に言及するが、詳細は扱わない。',['u0383-011'],[('related_to','composition')])
t('object class (UML)','オブジェクトクラス','UMLのクラス図で、似た情報構造を共有するオブジェクトの集まりを表すクラス。分類タスクで分類先を指すobject classの用法とは文脈を区別する。',['u0376-012','u0376-014','u0377-026','u0378-003'],[('related_to','class'),('contrasts_with','object class')])
t('float (document model)','フロート','文書モデルの段落型の一つ。図14.17ではキャプションと番号を属性に持ち、tableとfigureのスーパークラスとして示される。',['u0382-008','u0382-011','u0382-012','u0382-013','u0382-015'],[('related_to','generalization')])
(P/'standards/proposals/draft_031_032_terms.json').write_text(json.dumps(terms,ensure_ascii=False,indent=2))
print(len(terms))
