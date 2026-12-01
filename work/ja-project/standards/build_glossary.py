#!/usr/bin/env python3
"""Book-specific editorial terminology; all page references are PDF physical pages."""
from pathlib import Path
import json
import re
import unicodedata
import fitz

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
DATA='''
CommonKADS|CommonKADS|本書で扱う知識工学の方法論。文脈・概念・成果物の三つの観点に属する六つのモデルを用いる。|proper_methodology|30,34,35,36
KADS|KADS|CommonKADSの先行する方法論・研究活動の名称。CommonKADSと同一表記に置き換えない。|proper_methodology|30,31
knowledge engineering|知識工学|知識を利用するシステムを、知識の分析とモデル構築を通して開発する工学的活動。単なる専門家からの知識抽出ではない。|discipline|30,32,33,34
knowledge management|知識管理|組織の知識資産を把握し、その開発・配分・利用を改善する管理活動。|discipline|86,87,88,89
methodology|方法論|世界観・理論・方法・ツール・適用経験を含む体系。個別のmethodとは区別する。|meta_concept|31,32
method|手法|ある目的やタスクを実現するための方法。方法論全体を意味するmethodologyとは区別する。|meta_concept|32,128,129
model|モデル|目的に必要な現実の側面に焦点を当てた、意図をもつ抽象的記述。|meta_concept|32
modelling|モデリング|目的に応じたモデルを構築する活動。動詞句では自然な日本語の「モデル化する」も用いる。|activity|32,184
aspect model|側面モデル|対象の限られた側面を記述するモデル。複数の側面モデルによって全体を捉える。|model|32,35
model suite|モデル体系|CommonKADSの六つの相互に関連するモデルの組。六つのモデルの型階層ではない。|model_group|34,35,36
context|文脈|モデル体系では、システムを取り巻く組織・タスク・エージェントの状況を扱う観点。一般文脈では「状況」も可。|model_group|34,35
concept|概念|領域スキーマでは情報・知識オブジェクトの型を定義する構成要素。モデル体系のConceptという観点名とは文脈を区別する。|domain_construct|35,107,109
artifact|成果物|モデル体系の観点名では設計・実装されるシステムという成果物を指す。設計課題の対象物では「人工物」と訳す。|model_group|35,144
organization model|組織モデル|組織の主要な特徴、知識システム導入の問題・機会・実現可能性・影響を分析するモデル。|model|35,42
task model|タスクモデル|業務プロセス内のタスクについて、入出力、前提条件、実績基準、必要資源・能力などを分析するモデル。|model|35,60,61
agent model|エージェントモデル|タスクの実行主体について、能力、権限、制約、他主体との通信を記述するモデル。|model|35,36,67
knowledge model|知識モデル|タスク遂行に使う知識の型・構造・問題解決上の役割を、実装から独立して記述するモデル。|model|36,105,106
communication model|通信モデル|エージェント間の情報交換を、概念レベルで実装から独立して記述するモデル。|model|36,232,233
design model|設計モデル|知識・通信モデル等の要求を、アーキテクチャ、実装基盤、ソフトウェアモジュール等の技術仕様へ変換するモデル。|model|36,288,289
agent|エージェント|タスクを実行できる主体。人間だけでなく、情報システムなども含む。|context_construct|35,36
task|タスク|文脈分析では業務プロセスの一部。知識モデルでは入出力により推論の目標を定める機能。|functional_construct|35,128,129
knowledge-intensive task|知識集約型タスク|遂行に相応の知識を必要とするタスク。知識モデルの対象として選ばれる。|task_type|105
knowledge-intensive system|知識集約型システム|知識に基づく情報処理が重要な役割を果たすシステム。|system_type|10,18,30
knowledge system|知識システム|知識を明示的に利用して問題解決を支援・実行するシステム。|system_type|30,31
knowledge-based system|知識ベースシステム|明示的な知識を利用するシステム。knowledge baseそのものとは区別する。|system_type|10,30
expert system|エキスパートシステム|専門知識を用いて特定領域の問題解決を行うシステム。|system_type|30,31
knowledge engineer|知識技術者|知識の分析・モデル構築・システム化を担う技術者。|person_role|18,30,184
knowledge analyst|知識分析者|問題解決に用いられる知識を分析し、そのモデルを作成する担当者。|person_role|18,184
domain expert|領域専門家|対象となる応用領域の知識と経験をもつ人。|person_role|32,184,204
expertise|専門知識|専門家の知識・判断能力・熟練を指す。モデル名の旧称を扱う場合は原語も残す。|knowledge_concept|32,33,34
knowledge level|知識レベル|実装の計算構造ではなく、目的・知識・行動等によって知識を捉える概念レベル。|analysis_level|33
knowledge-level principle|知識レベルの原則|知識をまず概念レベルでモデル化し、具体的なプログラミングや実装は後で扱う原則。|principle|33
structure-preserving design|構造保存型設計|分析した知識の概念構造に従い、その構造を保ってシステムを設計する方針。|principle|33,288
knowledge category|知識カテゴリ|知識モデルを構成する領域知識・推論知識・タスク知識の区分。これらは型の上下位関係ではない。|knowledge_group|106,107
domain knowledge|領域知識|応用領域の情報・知識の型と、その具体的な知識を記述する知識カテゴリ。|knowledge_category|106,108
inference knowledge|推論知識|領域知識を用いる基本推論と、その入出力ロール等を記述する知識カテゴリ。|knowledge_category|106,121,122
task knowledge|タスク知識|アプリケーションの目標、サブタスクや推論への分解、実行の制御を記述する知識カテゴリ。|knowledge_category|106,128,129
domain|領域|システムが対象とする問題世界・業務分野。数学的な定義域とは文脈を区別する。|knowledge_concept|106,108
application domain|応用領域|アプリケーションが対象とする具体的な問題領域。|knowledge_concept|108,346
domain schema|領域スキーマ|概念・関係・ルール型等の型定義によって領域の静的な知識構造を記述するスキーマ。|domain_construct|108,109,118
knowledge base|知識ベース|領域スキーマで定義した知識の型のインスタンスを収めたもの。スキーマそのものではない。|domain_construct|108,118,120
relation|関係|概念のインスタンス間に成り立つ関連を表す領域スキーマの構成要素。|domain_construct|111,112
attribute|属性|概念のインスタンスの特徴を表す値付きの項目。|domain_construct|109,110
value type|値型|属性値等の取りうる値の型。|domain_construct|109,110
rule type|ルール型|前件・後件と接続記号等によって領域内の知識上の依存関係の共通構造を定める型。実装上のルール形式を強制するものではない。|domain_construct|116,117,118
rule|ルール|領域における知識上の依存関係。分析段階のルールを実装言語のルールと同一視しない。|domain_construct|106,117,118
rule instance|ルールインスタンス|ルール型の構造に従う具体的なルール。|domain_instance|118,343,344
instance|インスタンス|ある型に属する具体的な要素。定義である型と区別する。|meta_concept|118,335
type|型|インスタンスを規定する種類・定義。文脈上の一般的な「種類」と使い分ける。|meta_concept|109,118
subtype|下位型|上位型の性質を継承する、より特殊化された型。部分要素という意味ではない。|type_relation|113,335
supertype|上位型|下位型を一般化した型。全体と部分の「全体」とは区別する。|type_relation|113,335
subtype relation|下位型関係|特殊化と一般化による型の関係。is-a関係であり、部分全体関係とは異なる。|type_relation|335,336
subtype hierarchy|下位型階層|上位型と下位型の関係によって構成される型の階層。|type_relation|113,335
inheritance|継承|下位型が上位型の性質を引き継ぐこと。|type_relation|113,337,338
multiple inheritance|多重継承|一つの型が複数の上位型に属し、それらの性質を継承すること。|type_relation|337,338
disjoint|排他的|上位型の各インスタンスが、対象の下位型群の高々一つに属するという性質。|type_constraint|335
overlapping|重複可能|一つのインスタンスが複数の下位型に属することを認める性質。|type_constraint|335
complete|網羅的|上位型の各インスタンスが少なくとも一つの下位型に属するという性質。一般形容詞としてのcompleteは「完全な」。|type_constraint|335
partial|部分的|下位型への所属が任意であり、上位型の全インスタンスを下位型群が網羅するとは限らない性質。|type_constraint|335
viewpoint|観点|下位型の分類軸など、対象を捉える特定の切り口。|domain_construct|337,338
aggregate|集約体|部分全体関係によって複数の部分から構成される対象。型の一般化とは異なる。|domain_construct|338,340
aggregation|集約|全体と部分の関係を表す構成。|domain_construct|338,340,381
part-whole relation|部分全体関係|ある対象が他の対象の部分をなす関係。is-a関係ではない。|domain_construct|338
cardinality|多重度|関係やルールの前件・後件等に参加できる要素数の最小値・最大値。|constraint|111,118
antecedent|前件|ルールの条件側に置かれる式。|rule_component|117,118
consequent|後件|ルールの帰結側に置かれる式。|rule_component|117,118
connection symbol|接続記号|ルールの前件と後件の関係を表す記号・名称。|rule_component|117,118
inference|推論|知識モデルの機能分解の末端にある基本機能。分析段階では入出力を宣言的に定義し、内部手順はブラックボックスとして扱う。|functional_construct|106,121,122
reasoning|推論過程|複数の推論機能等からなる問題解決の過程。一般動作を指す場合は自然な「推論」も可。|activity|106,122,126
reasoning trace|推論の追跡記録|システムがどのような推論を行ったかを説明できる形で辿る記録。|explanation|122
inference structure|推論構造|推論・伝達関数と知識ロールとの入出力依存関係を表す構造。実行順序そのものを表す図ではない。|inference_construct|126,127
knowledge role|知識ロール|領域オブジェクトが推論過程で果たす機能的な役割を表す抽象名。領域オブジェクトの型そのものではない。|inference_construct|122,123,124
dynamic role|動的ロール|推論の実行時の入出力を表す知識ロール。呼出しごとに対応する具体的な値が変わりうる。|knowledge_role_type|122,123
static role|静的ロール|推論に用いる比較的安定した領域知識の集合を表す知識ロール。|knowledge_role_type|122,123
input role|入力ロール|推論等の入力として用いる機能的なロール。|knowledge_role_type|122,123
output role|出力ロール|推論等が出力する情報の機能的なロール。|knowledge_role_type|122,123
task role|タスクロール|タスクの入出力や中間情報を表す機能的なロール。|task_construct|129,130
domain mapping|領域対応付け|知識ロールと、それを担える領域知識の型との対応関係。|mapping|123,124
inference-domain mapping|推論―領域対応付け|知識ロールを介して推論記述を領域知識の型へ結び付ける対応関係。|mapping|123,124
functional role|機能的ロール|データを具体的な領域型でなく、問題解決上の使われ方によって捉える役割。|role_concept|122
transfer function|伝達関数|知識モデルの外部との情報の取得・受信・提示・提供を表す機能。数理制御の伝達関数とは異なる。|functional_construct|125,126
obtain|取得|システムが主導し、外部が保持する情報を取り込む伝達関数。識別子obtainはコードでは保持する。|transfer_function_type|125,126
receive|受信|外部の主導で情報を受け取る伝達関数。識別子receiveはコードでは保持する。|transfer_function_type|125,126
present|提示|システムが主導して内部情報を外部へ伝える伝達関数。識別子presentはコードでは保持する。|transfer_function_type|125,126
provide|提供|外部からの要求・主導に応じて内部情報を提供する伝達関数。識別子provideはコードでは保持する。|transfer_function_type|125,126
task method|タスク手法|タスクをサブタスク・推論・伝達関数等へ分解し、それらの実行を制御する記述。タスクの目標定義とは別の構成要素。|task_construct|128,129,130
task decomposition|タスク分解|タスクをより小さなサブ機能へ分けること。実行順序の制御と区別する。|task_construct|128,129
control|制御|タスク内の推論等の起動順序、反復、条件分岐、終了条件などを定めること。|task_construct|128,129,130
control structure|制御構造|推論やサブタスクの実行順序と条件を定めた構造。|task_construct|129,130
subtask|サブタスク|上位のタスクを分解した下位のタスク。型の下位型ではなく機能の構成要素。|task_construct|106,128,129
leaf function|末端機能|機能分解において、さらに分解しない機能。知識モデルでは推論がこれに当たる。|functional_construct|122
declarative specification|宣言的仕様|内部の実行手順でなく、入出力やその成立条件を述べる仕様。|specification|122
procedural specification|手続き的仕様|機能の実行手順やアルゴリズムを記述する仕様。|specification|122
precondition|事前条件|機能やタスクの実行前に満たされるべき条件。|specification|35,122
postcondition|事後条件|機能やタスクの実行後に成立すべき条件。|specification|122
problem-solving method|問題解決手法|タスクの実現に必要な知識・推論・制御等を組み合わせた再利用可能な問題解決方法。|reusable_component|358,359,360
task template|タスクテンプレート|典型的な推論知識・タスク知識と、それに必要な領域スキーマを含む部分的な知識モデル。|reusable_component|141
template knowledge model|知識モデルテンプレート|知識モデルの再利用可能なひな型。具体的なアプリケーションの知識モデルと区別する。|reusable_component|140,141
task type|タスク型|分類・診断・設計等、目標と入出力の性質によって区別されるタスクの種類。|task_type|141,142,143,144
analytic task|分析型タスク|対象システムがすでに存在し、その特徴・状態等を明らかにするタスク。|task_type|141,143
synthetic task|合成型タスク|対象システムがまだ存在せず、その構造や記述を構成することを目的とするタスク。|task_type|141,144
classification|分類|対象の特徴に基づいて、あらかじめ定義したクラスを特定するタスク型。|analytic_task_type|143,146,147
diagnosis|診断|症状や不具合から、故障状態・部品・因果連鎖等を特定するタスク型。|analytic_task_type|143,156,157
assessment|評価|ケースを規準・基準に照らし、決定クラスに分類するタスク型。住宅事例では入居資格の判定となる。|analytic_task_type|143,152,153
monitoring|監視|変化するシステムを繰り返し観測し、正常な挙動からの逸脱を検出するタスク型。|analytic_task_type|143,161
prediction|予測|現在のシステムデータ等から将来の状態を記述するタスク型。|analytic_task_type|143,144
design|設計|要求から人工物の記述を構成するタスク型。|synthetic_task_type|144
configuration design|構成設計|あらかじめ定義された構成要素を組み合わせて人工物を設計するタスク型。designの下位型。|synthetic_task_type|144,170
assignment|割当て|二つの対象集合の間に、制約や選好を満たす対応付けを作るタスク型。一対一とは限らない。|synthetic_task_type|144,179
planning|計画立案|目標や要求から、時間的に一部または全体が順序付けられた行動計画を作るタスク型。|synthetic_task_type|144,165
scheduling|スケジューリング|活動を資源と時間枠へ割り当てるタスク型。時間を扱う点で一般のassignmentと区別する。|synthetic_task_type|144,175
constraint|制約|満たす必要のある条件。望ましさを表す選好とは区別する。|problem_solving_construct|144,170
preference|選好|候補間の望ましさを比較するための基準。必ず満たす制約とは区別する。|problem_solving_construct|144,170,354
requirement|要求|システムや問題解決に求められる条件。具体的に規定されたrequirementは「要求事項」も可。|problem_solving_construct|144,355
norm|規準|評価に際してデータが適合するかを判定する規範的な基準。|assessment_construct|143,353
criterion|基準|判断・選択・評価のための基準。規範としてのnormとの違いが重要な箇所では原語を併記する。|assessment_construct|143,353
hypothesis|仮説|候補解としての役割を担う領域オブジェクトの機能的な名称。|knowledge_role|122,123
finding|所見|観測や検査によって得られる、または予測される対象の特徴・情報。医学以外の診断例でもこの役割名を用いる。|knowledge_role|126,127
complaint|不具合情報|診断例では、システムの望ましくない挙動について報告された情報。一般顧客対応の苦情とは区別する。|knowledge_role|122,123,127
causal model|因果モデル|原因と結果の依存関係を表すモデル。|domain_model|122,123,127
causal network|因果ネットワーク|因果関係をネットワークとして表したモデル。|domain_model|352
state dependency|状態依存関係|状態同士の因果的・知識的な依存関係。|domain_construct|117,118
manifestation|徴候|内部状態が外部から観測できる挙動・値として現れたもの。|diagnostic_construct|117,119
manifestation model|徴候モデル|内部状態から外部で観測される徴候を予測するための知識。|domain_model|127
abstract|抽象化|データ集合から抽象的な情報を導出し、必要に応じて元データへ追加する推論。|inference_name|349,350
assign|割当て|資源を主体や単位へ割り当てる推論。ASSIGNMENTタスク全体とは区別する。|inference_name|350
classify|分類|対象記述を、その対象が属するクラスへ対応付ける基本推論。複雑な分類タスク全体とは区別する。|inference_name|351
compare|比較|二つの対象が等しいか、またはどの程度異なるかを求める推論。|inference_name|351,352
cover|被覆|観測された結果を説明できる原因となるシステム状態を導く推論。診断では不具合を説明する原因候補を求める。|inference_name|122,123,352
critique|問題点の指摘|提案された解について問題点を挙げ、改善の手掛かりを得る推論。|inference_name|352,353
evaluate|評価|データ集合が規準を満たすかを真理値として求める推論。assessmentタスク全体とは区別する。|inference_name|353
generate|生成|システムの特徴や要求等から、候補となる解を作り出す推論。|inference_name|353,354
group|グループ化|入力集合の複数の要素を含む集約体を作る推論。|inference_name|354
match|照合|複数の所見や結果が、組み合わせとして一つの結論を導くかを調べる推論。本書では特定の意味に限定される。|inference_name|354,355
modify|変更|入力されたシステム記述に変更を加え、変更後の記述を出力する推論。|inference_name|355
operationalize|操作化|抽象的な要求を、推論過程で扱える具体的なパラメータ等へ変換する推論。|inference_name|355,356
propose|提案|設計へ追加する新しい要素を生成する推論。解全体を生成するgenerateと区別する。|inference_name|356
predict|予測|システムの記述に基づき、ある時点の状態を予測する推論。predictionタスク全体とは区別する。|inference_name|356
select|選択|集合またはリストから一つの要素または部分集合・部分リストを選ぶ推論。|inference_name|357
sort|整列|入力集合と同じ要素を、指定した順序で並べたリストを作る推論。|inference_name|357
verify|検証|仮説等を確かめる推論の名称。validationというモデルの妥当性確認とは区別する。|inference_name|106,107
compute|計算|数式等によって値を求める機能・推論。単なる計算ならassignと名付けない。|inference_name|350
generate-and-test|生成検査法|候補を生成し、その候補が条件を満たすかを検査する問題解決方略。|method_name|130,131,354
propose-and-revise|提案修正法|設計要素を提案し、制約違反等に応じて修正する構成設計手法。|method_name|170,171,347
propose-critique-modify|提案・問題点指摘・変更法|候補の提案、問題点の指摘、変更を組み合わせる設計手法。|method_name|353
heuristic|ヒューリスティック|経験的で実用的な判断規則や探索上の手掛かり。厳密な論理的保証を意味しない。|knowledge_characteristic|118,352,355
abduction|アブダクション|観測結果を説明しうる原因・仮説を導く推論方式。|reasoning_method|352
forward reasoning|前向き推論|既知のデータ等から適用可能な規則を用いて結論を導く方式。|reasoning_method|350,355
backward reasoning|後向き推論|目標から、それを成立させる条件へ遡って調べる方式。|reasoning_method|353
constraint satisfaction|制約充足|与えられた制約を満たす値・組合せを求める問題解決方式。|reasoning_method|350,354
knowledge elicitation|知識獲得|専門家や資料等から、モデル構築に必要な知識を明らかにする活動。機械的な「吸い出し」を意味しない。|knowledge_engineering_activity|204,205
knowledge acquisition|知識獲得|知識を得て利用可能にする活動の総称。elicitationとの違いが論点の箇所では原語を併記する。|knowledge_engineering_activity|204,205
knowledge identification|知識の同定|知識モデル構築の初期に、対象領域・資料・再利用可能な知識等を把握する活動。|construction_stage|184,185,186
knowledge specification|知識の仕様化|知識モデルの内容を明確なモデル要素として記述する活動。|construction_stage|184,190
knowledge refinement|知識モデルの精緻化|作成した知識モデルを検査・検証し、改善する活動。|construction_stage|184,198,199
validation|妥当性確認|モデルやシステムが対象の問題・目的に照らして適切であるかを確かめること。|quality_activity|198,199
verification|検証|仕様・記述の整合性や定めた条件への適合を確かめること。validationと無条件に同義にしない。|quality_activity|198,199
protocol analysis|プロトコル分析|課題遂行中の発話や行動の記録を分析する知識獲得技法。通信プロトコルの分析とは異なる。|elicitation_technique|208,209
think-aloud protocol|発話思考プロトコル|課題を遂行しながら考えていることを声に出した記録。|elicitation_technique|208,209
repertory grid|レパートリー・グリッド|対象間の比較から得た構成概念を格子形式で整理する知識獲得技法。|elicitation_technique|218,219
laddering|ラダリング|問いを重ね、概念の階層や関係を明らかにする知識獲得技法。|elicitation_technique|215,216
card sorting|カード分類|概念等を記したカードをまとめさせ、分類構造を明らかにする知識獲得技法。|elicitation_technique|215,216
interview|面接|専門家への質問と応答によって情報・知識を得る活動。|elicitation_technique|205,206,207
transaction|トランザクション|通信モデルでは、エージェントのタスク間で行われる一まとまりの情報交換。DBの更新単位と混同しない。|communication_construct|233,234,235
communication plan|通信計画|エージェント間の対話・トランザクションの全体構成と制御を記述するもの。|communication_construct|234,235,236
dialogue|対話|複数のトランザクションから構成されるエージェント間のやり取り。|communication_construct|235
dialogue diagram|対話図|エージェントのタスクと、それらを結ぶトランザクションの情報流を示す図。|communication_construct|235
information exchange|情報交換|エージェント間で情報を伝えること。|communication_construct|232,233,234
communication act|通信行為|通信における意図を伴った個別の行為。|communication_construct|246,247
speech act|発話行為|発話の内容に加えて、要求・通知等の行為としての側面を捉える概念。|communication_construct|246,247
initiative|主導権|情報交換や処理をどちらの主体が開始するかという観点。|communication_construct|125,126
architecture|アーキテクチャ|ソフトウェアの主要構成要素とそれらの関係を定める構造。|design_construct|288,289,290
application architecture|アプリケーション・アーキテクチャ|個別アプリケーションの主要な機能・構成要素の設計構造。|design_construct|288,289
implementation platform|実装基盤|設計を実装するために使用する言語・ツール・環境等の基盤。|design_construct|36,294
controller|コントローラ|処理の制御を担うソフトウェア構成要素。|design_construct|290,291
application model|アプリケーションモデル|MVC等の設計ではアプリケーションのデータ・処理を担う構成要素。知識モデル全体と自動的に同一視しない。|design_construct|290,291
view|ビュー|MVC等で利用者向けの表示を担う構成要素。一般語のviewpointとは区別する。|design_construct|290,291
Model-View-Controller|Model-View-Controller（MVC）|モデル・ビュー・コントローラを区別するアーキテクチャ。|proper_architecture|290,291
framework|フレームワーク|再利用のためのソフトウェア構造と拡張点の枠組み。|implementation_construct|312,313,326
interface|インターフェース|外部主体との接点、またはソフトウェア要素間の契約・操作の定義。|implementation_construct|105,312,313
object-oriented|オブジェクト指向|データと操作をオブジェクトとして組織化する設計・実装上の考え方。|software_concept|36,107,364
class|クラス|オブジェクトの型を定義する構成要素。分類タスクの分類先という意味では「分類クラス」とする場合がある。|software_concept|107,365
object|オブジェクト|モデルやシステムで扱う対象。一般文脈のobjectは「対象」も可。|software_concept|107,365
operation|操作|UML等でクラスが提供する処理。推論カタログのOperation見出しでは「処理内容」。|software_concept|107,365,349
UML|UML|本書でCommonKADSの記法の一部に用いるUnified Modeling Language。|proper_notation|364,365
class diagram|クラス図|クラス・関係等の静的構造を表すUML図。|uml_notation|107,365
activity diagram|アクティビティ図|活動や制御の流れを表すUML図。|uml_notation|365,366
state diagram|状態図|状態と状態遷移を表す図。|uml_notation|243,373
sequence diagram|シーケンス図|主体間の相互作用を順序に従って示す図。|uml_notation|386,387
state transition|状態遷移|ある状態から別の状態へ変わること。|uml_notation|373,374
association|関連|UMLのクラス等の間の構造的関係。一般語のrelationと区別する。|uml_notation|365,381
generalization|一般化|複数の型の共通する性質を上位型等へ抽象化すること。|type_relation|335,345
specialization|特殊化|一般的な型に条件や性質を加えて、より具体的な型を定めること。|type_relation|335
domain-specific schema|領域固有スキーマ|特定の領域・人工物に固有で、その領域内の複数タスクに共通に用いうる領域スキーマ。|domain_schema_type|346
generic domain schema|汎用領域スキーマ|物理的・機能的・振る舞い上の実体、接続、部分全体等の上位カテゴリを記述する領域スキーマ。|domain_schema_type|346
method-specific domain schema|手法固有の領域スキーマ|あるタスク実現手法が必要とする概念化を記述した領域スキーマ。領域固有の用語を含む必要はない。|domain_schema_type|346
task-specific domain schema|タスク固有の領域スキーマ|あるタスク型を遂行するために最低限必要な、複数手法に共通の知識の型を記述するスキーマ。|domain_schema_type|346,347
application domain schema|アプリケーション領域スキーマ|具体的なアプリケーションに必要な領域固有・用途固有の知識の型を組み合わせた領域スキーマ。|domain_schema_type|347,348
ontology|オントロジー|一般化された領域スキーマであり、導入する型の意味を明示的に記述するもの。|reusable_component|348
knowledge sharing|知識共有|知識を複数の主体・アプリケーションで利用できるようにすること。|knowledge_activity|348
reuse|再利用|既存のモデル・知識・ソフトウェア要素を別の用途や構築活動に用いること。|knowledge_activity|140,141,348
project management|プロジェクト管理|目標・リスク・作業・成果物等を管理する活動。|management_activity|394,395
life-cycle model|ライフサイクルモデル|プロジェクトの活動やモデルの状態の推移を捉えるモデル。|management_construct|32,394
spiral model|スパイラルモデル|目標とリスクを確認しながら反復的に開発を進めるモデル。|management_construct|34,394,395
waterfall model|ウォーターフォールモデル|あらかじめ定めた段階を所定の順序で進める開発モデル。|management_construct|34
rapid prototyping|迅速なプロトタイピング|試作を短期間で繰り返し、経験を得て方針を修正する開発方法。|management_construct|34
baseline|ベースライン|管理対象として合意・確定した、成果物やモデルの状態。|management_construct|394,395,402
milestone|マイルストーン|進捗や成果を確認するための節目。|management_construct|394,395
feasibility study|実現可能性調査|技術・経済・プロジェクト等の観点から対象の実現可能性を検討する活動。|management_activity|35,42,105
risk|リスク|目標の達成を妨げうる不確実な要因。|management_construct|34,394,395
deliverable|成果物|プロジェクトが作成・提供するモデル文書、管理情報、ソフトウェア等。|management_construct|36
worksheet|ワークシート|モデル分析の情報を項目ごとに整理する所定の様式。|documentation|42,43
knowledge asset|知識資産|組織が保有・利用し、価値を生む知識。|management_construct|18,86
competence|能力|主体がタスクを遂行するために備える知識や技能等。|agent_characteristic|35,36
authority|権限|エージェントが行為を実行するために認められる権限。|agent_characteristic|36
responsibility|責任|エージェント等に割り当てられた責務。|agent_characteristic|235
business process|業務プロセス|組織の業務を実現する一連の活動。|context_construct|35,42
bottleneck|ボトルネック|業務や知識利用の改善を妨げる制約箇所。|context_construct|42,43
housing application|住宅割当てアプリケーション|第10章を中心とする、入居申請を評価して住宅を割り当てる事例アプリケーション。|case_concept|258,259
applicant|申請者|住宅割当て事例等で申請を行う人。|case_concept|258,259,260
residence|住宅|住宅割当て事例で割当ての対象となる住居。houseとapartmentを包含する。|case_concept|260,338,339
house|戸建て住宅|住宅事例でapartmentと区別される建物種別。一般語で建物種別が論点でない場合は「住宅」も可。|case_concept|338,339
apartment|集合住宅の住戸|residenceの建物種別の一つ。houseとの区別を保持する。|case_concept|338,339
rental agency|賃貸住宅管理機関|住宅事例で申請受付・評価・割当て等を担う機関。|case_concept|258,259,268
household|世帯|住宅事例の入居人数・属性等をもつ単位。|case_concept|260,261
eligibility|入居資格|住宅事例で、申請者に入居を認められるかという資格条件。|case_concept|260,261
rent|家賃|住宅事例で住居の利用に対して支払う金額。|case_concept|260,261
free sector residence|自由家賃部門の住宅|住宅事例の所有・賃貸区分の一つ。補助対象住宅と対置される。|case_concept|339,440
subsidizable residence|補助対象住宅|住宅事例で補助制度の対象となりうる住宅の区分。|case_concept|339
utility|電力事業者|Homebots事例で電力を供給する事業者。utility functionのutilityは効用と訳す。|case_concept|238,239,241
utility function|効用関数|資源を得ることによる主体の価値・選好を数値で表す関数。|case_concept|241
load management|負荷管理|電力消費の抑制・時間移動等を調整する活動。|case_concept|238,239,240,241
computational market|計算市場|市場やオークションの仕組みを計算処理として実現し、資源を配分する方式。|case_concept|240,241
market equilibrium|市場均衡|市場において需要と供給が一致する状態。|case_concept|241
bid|入札|オークションで価格・量等の条件を提示する行為またはその提示内容。|case_concept|240,241
resource allocation|資源配分|資源を複数の主体や用途へ配分すること。|case_concept|241,243
Homebots|Homebots|第9章の電力負荷管理に用いるエージェントシステムの固有名。|proper_system|238,243
Aion|Aion|実装事例で使用される開発環境・製品の固有名。|proper_product|320,321,326
KQML|KQML|エージェント通信言語の名称。展開形も原資料に従う。|proper_language|243
FIPA-ACL|FIPA-ACL|エージェント通信言語の名称。原表記を保持する。|proper_language|243
CORBA|CORBA|分散オブジェクトに関する技術・仕様の名称。原表記を保持する。|proper_technology|312,313
BNF|BNF|付録で言語構文を記述する表記法の名称。|proper_notation|344,420
NMF|NMF|本書の数学・モデル記述に関連する形式の名称。原資料に記載された名称を保持する。|proper_notation|343,344
'''

RELATIONS={
 'CommonKADS':[('has_component','model suite')],
 'model suite':[('has_component','context'),('has_component','concept'),('has_component','artifact')],
 'organization model':[('component_of','model suite'),('grouped_under','context')],
 'task model':[('component_of','model suite'),('grouped_under','context')],
 'agent model':[('component_of','model suite'),('grouped_under','context')],
 'knowledge model':[('component_of','model suite'),('grouped_under','concept')],
 'communication model':[('component_of','model suite'),('grouped_under','concept')],
 'design model':[('component_of','model suite'),('grouped_under','artifact')],
 'domain knowledge':[('component_of','knowledge model')],
 'inference knowledge':[('component_of','knowledge model')],
 'task knowledge':[('component_of','knowledge model')],
 'domain schema':[('component_of','domain knowledge'),('defines_types_used_by','knowledge base')],
 'knowledge base':[('component_of','domain knowledge'),('contains_instances_defined_by','domain schema')],
 'concept':[('construct_of','domain schema')],
 'relation':[('construct_of','domain schema')],
 'rule type':[('construct_of','domain schema')],
 'rule instance':[('instance_of','rule type')],
 'antecedent':[('component_of','rule type')],
 'consequent':[('component_of','rule type')],
 'connection symbol':[('component_of','rule type')],
 'inference':[('component_of','inference knowledge'),('uses','knowledge role')],
 'knowledge role':[('component_of','inference knowledge'),('maps_to','domain knowledge')],
 'dynamic role':[('subtype_of','knowledge role')],
 'static role':[('subtype_of','knowledge role')],
 'input role':[('subtype_of','dynamic role')],
 'output role':[('subtype_of','dynamic role')],
 'task':[('component_of','task knowledge')],
 'task method':[('component_of','task knowledge'),('realizes','task'),('defines','control structure')],
 'subtask':[('part_of','task')],
 'transfer function':[('component_of','inference knowledge')],
 'obtain':[('subtype_of','transfer function')],
 'receive':[('subtype_of','transfer function')],
 'present':[('subtype_of','transfer function')],
 'provide':[('subtype_of','transfer function')],
 'task template':[('partial_model_of','knowledge model')],
 'analytic task':[('subtype_of','task type')],
 'synthetic task':[('subtype_of','task type')],
 'classification':[('subtype_of','analytic task')],
 'diagnosis':[('subtype_of','analytic task')],
 'assessment':[('subtype_of','analytic task')],
 'monitoring':[('subtype_of','analytic task')],
 'prediction':[('subtype_of','analytic task')],
 'design':[('subtype_of','synthetic task')],
 'configuration design':[('subtype_of','design')],
 'assignment':[('subtype_of','synthetic task')],
 'planning':[('subtype_of','synthetic task')],
 'scheduling':[('subtype_of','synthetic task')],
 'cover':[('specialization_of','generate')],
 'assign':[('component_used_by','assignment')],
 'classify':[('distinct_from','classification')],
 'evaluate':[('component_used_by','assessment')],
 'predict':[('distinct_from','prediction')],
 'domain-specific schema':[('subtype_of','domain schema')],
 'generic domain schema':[('subtype_of','domain schema')],
 'method-specific domain schema':[('subtype_of','domain schema')],
 'task-specific domain schema':[('subtype_of','domain schema')],
 'application domain schema':[('subtype_of','domain schema'),('combines','domain-specific schema'),('combines','task-specific domain schema')],
 'ontology':[('generalization_of','domain schema')],
 'subtype relation':[('contrasts_with','part-whole relation')],
 'constraint':[('contrasts_with','preference')],
 'house':[('subtype_of','residence')],
 'apartment':[('subtype_of','residence')],
 'free sector residence':[('subtype_of','residence')],
 'subsidizable residence':[('subtype_of','residence')],
 'utility':[('distinct_from','utility function')],
}
INFERENCE_NAMES={'abstract','assign','classify','compare','cover','critique','evaluate','generate','group','match','modify','operationalize','propose','predict','select','sort','verify','compute'}
for term in INFERENCE_NAMES:
    RELATIONS.setdefault(term,[]).append(('catalog_kind_of','inference'))

ALIASES={
 'knowledge management':['ナレッジマネジメント（初出説明のみ可）'],
 'knowledge engineer':['ナレッジエンジニア（原則使用しない）'],
 'knowledge-intensive task':['知識集約的タスク（用語統一のため避ける）'],
 'knowledge role':['知識の役割（説明文では可、構成要素名には使わない）'],
 'task method':['タスク実現手法（説明文では可）'],
 'transfer function':['情報伝達関数（数理制御の意味との混同回避が必要な説明文では可）'],
 'assessment':['入居資格の判定（住宅事例の目的説明で使用）'],
 'cover':['原因候補の導出（初出の説明に併記可）'],
 'reasoning':['推論（一般的な動作を表す場合）'],
 'artifact':['人工物（設計課題の対象物を指す場合）'],
 'methodology':['メソドロジー（原則使用しない）'],
}
REJECTED={
 'task method':['タスク方式とタスクメソッドの混在','タスクそのものとの同一視'],
 'inference':['すべての箇所で推論過程全体と解釈すること'],
 'knowledge role':['領域型そのものと同一視すること'],
 'domain schema':['知識ベースそのものと同一視すること'],
 'subtype':['部分要素','部品'],
 'aggregate':['下位型'],
 'knowledge elicitation':['専門家の頭からの機械的な知識抽出と決めつける訳'],
 'transfer function':['伝達関数を制御工学のラプラス変換と説明すること'],
 'operationalize':['運用する（推論名の場合）'],
 'critique':['批判する（評価の意味に偏るため推論名では避ける）'],
 'utility':['効用（電力事業者を指す場合）'],
 'utility function':['公益関数','電力事業者関数'],
 'complete':['完全な（下位型関係の網羅性を表す場合）'],
 'disjoint':['無関係な'],
}

def main():
    document=fitz.open(ROOT/'upload/ck-book.pdf')
    pages=[]
    for page in document:
        text=unicodedata.normalize('NFKC',page.get_text())
        text=re.sub(r'(?<=\w)-\n(?=\w)','',text)
        pages.append(re.sub(r'\s+',' ',text).lower())
    entries=[]
    for line in DATA.splitlines():
        if not line.strip():continue
        en,ja,definition,category,page_numbers=line.split('|')
        source_pages=[int(n) for n in page_numbers.split(',')]
        protected=category.startswith('proper_') or en in INFERENCE_NAMES or category=='transfer_function_type'
        match_pages=[i+1 for i,t in enumerate(pages) if en.lower() in t]
        entries.append({'id':re.sub('[^a-z0-9]+','_',en.lower()).strip('_'),
                        'en':en,'ja':ja,'definition_ja':definition,'conceptual_category':category,
                        'relations':[{'type':kind,'target_en':target} for kind,target in RELATIONS.get(en,[])],
                        'alternatives':ALIASES.get(en,[]),'rejected':REJECTED.get(en,[]),
                        'protected_identifier':protected,
                        'identifier_policy':'コード・構文・製品等の固有表記では原綴りを保持。自然言語の説明ではjaを用いる。' if protected else '自然言語の本文・見出し・図表ラベルではjaを基本とする。コード中の識別子は別途保護する。',
                        'source_pdf_pages':source_pages,'literal_term_found_pdf_pages':match_pages})
    assert len({e['en'] for e in entries})==len(entries)
    terms={e['en'] for e in entries}
    for e in entries:
        for r in e['relations']:assert r['target_en'] in terms,(e['en'],r)
    output={'schema':'commonkads-ja-glossary-v1','version':1,'source_name':'ck-book.pdf',
            'page_numbering':'先頭から数えたPDF物理ページ。PDF18=本文1。',
            'editorial_status':'source-grounded working standard; ready for translation',
            'relationship_types':{
                'component_of':'モデルや知識カテゴリ等の構成要素。is-aではない。',
                'part_of':'機能等の部分。型の継承ではない。','grouped_under':'観点・分類グループへの所属。型の継承を主張しない。',
                'subtype_of':'型・タスク型等の上位下位関係。','instance_of':'型と具体例の関係。',
                'catalog_kind_of':'推論カタログ上の種類。形式的なクラス継承ではない。',
                'specialization_of':'本文で明示された機能的な特殊化関係。',
                'distinct_from':'混同を避けるべき別概念。','contrasts_with':'対照して区別すべき概念。'},
            'entries':entries}
    (OUT/'glossary.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
    (OUT/'glossary-compact.tsv').write_text('en\tja\tcategory\tnote\n'+'\n'.join('\t'.join([e['en'],e['ja'],e['conceptual_category'],e['definition_ja']]) for e in entries)+'\n')
    print(json.dumps({'entries':len(entries),'relations':sum(len(e['relations']) for e in entries),'output':str(OUT/'glossary.json')}))

if __name__=='__main__':main()
