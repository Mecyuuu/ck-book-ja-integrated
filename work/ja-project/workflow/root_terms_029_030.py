import json
from pathlib import Path
P=Path(__file__).resolve().parents[1]
terms=[]
def add(en,ja,definition,ids,category='technical_term',relations=()):
 terms.append(dict(en=en,ja=ja,definition_ja=definition,source_unit_ids=ids,source_pdf_pages=sorted({int(i[1:5]) for i in ids}),conceptual_category=category,relations=[dict(type=a,target_en=b) for a,b in relations]))
add('schema modularization','スキーマのモジュール化','大きな領域スキーマを部分・モジュールに分割して扱うこと。USES構成要素では、他のスキーマ全体、または選択した定義だけを取り込める。型の一般化とは区別する。',['u0344-011','u0344-012','u0345-006','u0345-007','u0345-009'],relations=[('acts_on','domain schema')])
add('universal quantification','全称量化','ある型のすべてのインスタンスに対して成り立つ記述として扱うこと。住宅申請のルール前件では暗黙に仮定されるが、概念自体の値について述べる後件には同じ仮定がそのまま適用されないと本文は説明する。',['u0343-009','u0343-010','u0343-012','u0344-003'],relations=[('related_to','rule type')])
add('logical variable','論理変数','形式記述の中で、ある型のインスタンスを参照するために導入する変数。住宅申請の例ではx、従業員の例ではxとyを使い、同じ型の異なる対象を区別する。',['u0343-010','u0343-011','u0344-003','u0344-006','u0344-007'],relations=[('related_to','universal quantification')])
add('representation core','表現の中核','あるタスク型に対する各手法固有の領域スキーマに共通する、最低限必要な概念化の部分。構成設計の例では図13.9の灰色でない領域に当たり、タスク固有の領域スキーマを構成する。',['u0347-029','u0347-030'],relations=[('related_to','task-specific domain schema')])
add('empirical-validation pattern','実証的妥当性確認のパターン','世界の状態について仮説を立て、データ収集によって検査し、仮説と実際の観測を比較して採用または棄却する反復可能な推論パターン。PSMはタスク固有の専門用語に依存せずこのパターンを捉えられる。',['u0359-009'],relations=[('related_to','problem-solving method')])
add('organization-specific task template','組織固有のタスクテンプレート','各アプリケーションで使うタスクと手法を記録し、組織の領域や用語に合わせて蓄積するテンプレート。汎用的なテンプレートとは利用範囲が異なり、カタログの開始・開発・維持は通常知識管理者の責任に置くべきとされる。',['u0359-004','u0359-005','u0359-006'],relations=[('specialization_of','task template')])
add('task-selection task','タスク選択タスク','複数の手法を切り替えるために間に設けるタスク。このタスクの手法の制御構造に特別な推論や伝達関数を置き、その出力を用いて手法を選択する。手法を選ぶ仕組みだが、本文の名称task-selection taskを保持する。',['u0360-006','u0360-007','u0360-008','u0360-009'],relations=[('related_to','task method')])
add('method configuration','手法の構成','複数のPSMから、あるタスク型に合う手法のパッケージを組み立てる過程。タスク知識の仕様をPSMから構築する場合は、知識技術者が行う必要がある。',['u0359-010','u0360-003'],relations=[('uses','problem-solving method'),('results_in','task template')])
add('NMF','NMF','数学モデルのためのneutral model format（中立モデル形式）。モデルと実行環境を区別し、非専門家が理解・表現しやすくすることを主要な目的とする。CommonKADSの知識モデリング言語では等式・式・数学モデルの記述に利用する。',['u0341-007','u0341-008','u0341-009','u0341-010'],category='proper_language',relations=[('used_by','CommonKADS')])
(P/'standards/proposals/draft_029_030_terms.json').write_text(json.dumps(terms,ensure_ascii=False,indent=2))
print(len(terms),'term proposals')
