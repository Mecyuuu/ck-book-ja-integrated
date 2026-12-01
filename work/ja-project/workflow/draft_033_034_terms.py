import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
terms=[]
def term(en,ja,definition,ids,relations=()):
 terms.append({'en':en,'ja':ja,'definition_ja':definition,'source_unit_ids':ids,'source_pdf_pages':sorted({int(i[1:5]) for i in ids}),'conceptual_category':'technical_term','relations':[{'type':r,'target_en':v} for r,v in relations]})
term('use case','ユースケース','システムが提供するサービス。ソフトウェアに限らないシステムの機能を外部から捉え、その外にいるアクターと相互作用する。楕円をシステム境界の枠内に描いて表す。',['u0385-015','u0385-018','u0386-008'],[('related_to','actor'),('related_to','use-case diagram')])
term('use-case diagram','ユースケース図','システムに期待するサービスと、それを利用または支援する外部アクターとの相互作用を表すUML図。主に要求工学の初期段階で用い、エージェントモデルの相互作用の要約にも使える。',['u0385-015','u0385-016','u0386-012','u0386-013'],[('related_to','agent model'),('related_to','UML')])
term('actor','アクター','システムのサービスを利用し、またはサービスに情報を提供する、人間やコンピュータプログラムのエージェント。個体ではなくクラスの水準で定義し、アプリケーションで担うロールを表す。1人が複数のアクターとなりうる。',['u0386-010','u0386-013'],[('related_to','agent'),('related_to','use case'),('distinct_from','knowledge role')])
term('stereotype','ステレオタイプ','新しいメタ型を定義し、クラスやアクティビティ状態などの部分集合を区別するための、UMLの拡張機構。原文は大まかに上位型の一種と捉えられると述べるが、厳密な型継承関係と同一視しない。',['u0387-015','u0387-016','u0388-008'],[('related_to','metatype'),('related_to','supertype')])
term('annotation','注釈','定義済みのUML表記では容易にモデル化できない追加情報を、任意のUML図に記すための汎用構成要素。本文では形式的な地位を持たないものとする。',['u0387-018','u0388-009','u0388-011'],[('related_to','UML')])
term('model state','モデル状態','CommonKADSモデルの完成度を表す概念。次のプロジェクトサイクルで達成する出力を、モデル名、対象構成要素を表す状態変数、完成度を表す状態値、品質尺度等により記述する。モデルの下位型ではない。',['u0400-021','u0401-008','u0401-010','u0401-012','u0401-019','u0401-025'],[('related_to','model suite'),('related_to','project management')])
term('state variable (project model state)','状態変数','PM-2では、プロジェクト作業の対象となる、選択したモデルの部分または構成要素を指す。例えば知識モデルの推論層である。UMLの状態図におけるtimerなどの状態変数とは文脈を区別する。',['u0401-009','u0401-010','u0393-003'],[('component_of','model state')])
term('state value (project model state)','状態値','PM-2では、選択したモデル構成要素に対する作業によって達成する完成度の指標。空、同定済み、記述済み、妥当性確認済み、完了という定性的な5段階を用いる。これらはモデルの型階層ではない。',['u0401-011','u0401-012','u0401-013','u0401-014','u0401-015','u0401-016','u0401-017'],[('component_of','model state')])
for en,ja,definition,uid in [
('Empty (model state value)','空','まだ作業を行っていない初期の状態値。','u0401-013'),
('Identified (model state value)','同定済み','対象モデル構成要素の基本的特徴、外部要求や入力などを列挙した状態値。','u0401-014'),
('Described (model state value)','記述済み','モデリングまたは実装の作業を一通り行い、完全な初版または草稿ができた水準の状態値。妥当性確認や受入れの完了までは意味しない。','u0401-015'),
('Validated (model state value)','妥当性確認済み','外部基準や情報源に照らして、実施した作業のテスト・検証・妥当性確認を行った状態値。','u0401-016'),
('Completed (model state value)','完了','確立した受入れ基準に従ってモデル構成要素の作業を完了した状態値。例えば顧客レビュー後の受入れと承認を含む。','u0401-017')]:
 term(en,ja,definition,[uid],[('grouped_under','state value (project model state)')])
term('project management cycle','プロジェクト管理サイクル','レビュー、リスク、計画立案、監視という4つの活動からなり、各サイクルでこれらを繰り返す。レビューで目標を定め、リスク評価を計画に反映し、開発成果の監視・評価を次のレビューへの入力とする。',['u0398-009','u0398-010','u0398-011','u0398-012','u0399-013'],[('related_to','spiral model'),('related_to','project management')])
term('project control','統制','第15章では、プロジェクトの進捗、予算、工数、品質などを管理し、目標達成を確かにすること。知識モデルの制御構造におけるcontrolとは文脈を区別する。',['u0394-010','u0396-008','u0407-007'],[('related_to','project management'),('distinct_from','control structure')])
term('quality plan','品質計画','最初のプロジェクトサイクルで全体のプロジェクト計画と併せて策定する計画。品質特性・尺度、レビュー、品質保証、構成管理、検証と妥当性確認などを含む。',['u0398-010','u0403-008','u0405-004','u0407-003'],[('related_to','project management'),('related_to','quality metrics')])
term('quality metrics','品質尺度','品質計画に従い、目標とするモデル状態に到達したかを測定するために用いる尺度。PM-2では、その確認手順も記す。属性の種類である品質特性と、測定の尺度を区別する。',['u0401-018','u0401-019','u0407-003'],[('related_to','model state'),('distinct_from','quality feature')])
term('quality feature','品質特性','図15.6で、知識の把握、知識の利用可能性、および一般情報システムの機能性・信頼性・使用性・効率性・保守性・移植性という観点に整理する品質上の特性。六つのCommonKADSモデルの型階層ではない。',['u0403-008','u0404-013','u0404-020'],[('related_to','quality plan')])
term('knowledge capture','知識の把握','プロジェクトチームの知識技術者が行う知識獲得、モデリング、妥当性確認の活動に関する品質特性の観点。図15.6では適切性、構造化の程度、妥当性、網羅性、試験可能性を含む。知識獲得だけの同義語ではない。',['u0403-008','u0404-003','u0404-004'],[('grouped_under','quality feature'),('related_to','knowledge acquisition'),('distinct_from','knowledge usability')])
term('knowledge usability','知識の利用可能性','構築予定のシステムに組み込まれる知識の品質特性を表す観点で、将来の利用者・受益者の立場に対応する。有効性、完全性、信頼性、確実性、アクセス可能性、移転可能性を含む。一般ソフトウェアの使用性とは別の枝である。',['u0403-008','u0404-005','u0404-006','u0405-006'],[('grouped_under','quality feature'),('distinct_from','knowledge capture'),('distinct_from','usability (software quality)')])
for en,ja,desc,uid,subuid in [
('functionality','機能性','合目的性、相互運用性、正確性、準拠性、セキュリティ','u0404-008','u0404-007'),
('reliability (software quality)','信頼性','成熟性、障害許容性、回復性','u0404-010','u0404-009'),
('usability (software quality)','使用性','理解性、習得性、操作性','u0404-012','u0404-011'),
('efficiency','効率性','時間特性、資源特性','u0404-015','u0404-014'),
('maintainability','保守性','解析性、変更性、安定性、試験可能性','u0404-017','u0404-016'),
('portability','移植性','適応性、設置性、適合性、置換性','u0404-019','u0404-018')]:
 term(en,ja,'図15.6の品質特性の木における、一般情報システムに共通する観点の1つ。'+desc+'を含む。',[uid,subuid,'u0403-008'],[('grouped_under','quality feature')])
term('requirements document','要求文書','顧客と利用者の観点から、システムの目的と内容を定義する文書。CommonKADSではモデル体系全体が基本的に同等の役割を果たし、単一のモデルだけに対応するわけではない。',['u0406-007','u0408-053'],[('related_to','model suite')])
term('acceptance criteria','受入れ基準','計画されたサイクル出力を評価し、モデル構成要素の作業を完了とするために合意・設定する基準。妥当性確認済みと完了の区別に関わる。',['u0399-012','u0401-017','u0406-004'],[('related_to','model state'),('related_to','quality plan')])
(R/'standards/proposals/draft_033_034_terms.json').write_text(json.dumps(terms,ensure_ascii=False,indent=2)+'\n')
print('term proposals',len(terms))
