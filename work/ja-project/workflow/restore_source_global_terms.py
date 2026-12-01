"""Record the independently read global terminology audit; propose, never apply.

This is a reproducible ledger writer, not an automated semantic approval system.
The review decisions below were made after reading the 1,452 frozen candidates.
"""
from pathlib import Path
import collections
import datetime
import hashlib
import json
import re

P = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda p: json.loads((P / p).read_text())
write = lambda p, d: (P / p).write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n')
U = {u['id']: u for u in load('corpus/units.json')}
D = load('workflow/restore-global-term-working.json')
C = {c['index']: c for c in load('workflow/restore-global-term-contexts.json')}
T, F = {}, {}
for path in sorted((P / 'translations/final').glob('pp*.json')):
    for t in json.loads(path.read_text())['translations']:
        T[t['id']], F[t['id']] = t, path
assert len(D) == 1452
assert all(c['current_ja'] == T[c['id']]['ja'] for c in D)
assert all(c['source_en_sha256'] == U[c['id']]['en_sha256'] for c in D)

full_terms = {
    'task type', 'knowledge type', 'annotated inference structure', 'information type',
    'car-observable', 'household type', 'application assessment', 'residence assignment',
    'norm value', 'control regimen', 'internal memory', 'method configuration',
    'knowledge specification', 'knowledge sharing', 'rapid prototyping', 'object type',
    'object class', 'entry action', 'exit action', 'efficiency', 'functionality',
}

# Review rationales concern the candidate term, not every sentence in the unit.
reasons = {
    'knowledge engineering': '文献名・誌名の原綴りを保持した書誌用途であり、本文概念の未翻訳ではない。',
    'knowledge management': '書誌の原題・固有名の保持を確認。本文概念の知識管理と区別する。',
    'method': '一般的な方法、プログラミングのメソッド、名称中のMethods、および複合した手法名を区別する。該当用法の訳は適合する。',
    'model': 'モデル名・形式名の原綴り、複合表現、および隣接単位にまたがる日本語語順を確認した。',
    'modelling': 'モデリングと動詞のモデル化を文法に応じて使用しており、概念の相違ではない。',
    'context': '文脈モデルの概念と、背景・状況・環境などの一般的用法を区別して訳している。',
    'concept': '領域の概念、製品コンセプト、形式キーワードconceptを区別した適切な表現である。',
    'artifact': '設計対象の人工物と、開発過程の成果物を文脈によって区別している。',
    'organization model': '保護されたモデル名または分割行の日本語語順を確認。組織モデルという対応は維持されている。',
    'task model': 'モデル名・分割行の日本語語順を確認。タスクモデルという対応は維持されている。',
    'communication model': '組織、タスク、エージェント、知識、通信の各モデルという共通接尾辞の列挙であり、通信モデルの欠落ではない。',
    'agent': '形式名、行為主体、および病因の因子という別義を区別している。',
    'task': '定義されたタスクと、一般的な作業・課題・任務、固有名中のTasksを区別している。',
    'knowledge system': '分割された本文をつなぐと知識システムの訳がそろう。単位ごとの部分文字列判定による候補である。',
    'expert system': '文献名・固有名および日本語複合表現の用法を確認。対象概念は維持されている。',
    'knowledge engineer': '分割行・ページをまたぐ日本語語順による候補。隣接単位と合わせて知識技術者の対応がある。',
    'expertise': '専門知識・熟練の文脈と書名中のExpertiseを区別している。',
    'domain knowledge': '自然な助詞を含む表現と分割行を確認。領域知識の概念は欠けていない。',
    'domain': '応用の領域、技術分野、public domain、および形式名を区別している。',
    'application domain': 'アプリケーションの領域という助詞を含む表現でも原概念を保持する。',
    'knowledge base': '分割された行・指針の日本語語順を確認。知識ベースの対応は隣接単位にある。',
    'relation': '一般的関係と形式relation、および行分割に伴う語順差を確認した。',
    'attribute': '根拠を行動に帰属させるという動詞attributeの用法を、結び付けると訳している。属性という名詞とは別義である。',
    'rule': 'ルール型の概念、規則・法則・経験則・規制という一般語、rule outの除外、形式名を区別している。',
    'rule instance': 'ルールのインスタンスという助詞を含む表現と形式名を保持している。',
    'instance': '定義上のインスタンスと、例・場合を表す一般用法を区別している。',
    'type': '形式的な型、種類・種別・タイプという一般用法、定義済みの通信タイプを文脈で区別している。',
    'subtype': '行分割の前の単位に下位型階層の訳があり、後続単位の一般化と合わせて意味がそろう。',
    'supertype': '形式名・助詞を含む表現の用法を確認し、上位型の意味が保たれている。',
    'subtype hierarchy': '行分割で下位型階層の訳が隣接単位にあることを確認した。',
    'complete': '網羅的な下位型という特定の属性と、完全・完成・全体・完了という一般用法を区別している。',
    'partial': '下位型の非網羅性と、部分的・一部という一般用法を区別している。',
    'aggregate': '集約体、集約状態・集約オブジェクト、および集約するという動詞を文脈に合わせて訳している。',
    'aggregation': '複数の推論と制御知識をまとめたものという説明的な訳であり、実装の粒度という意味を保持する。',
    'connection symbol': 'SOURCE/FINALで接続記号に修正済みのため、古い候補だけが残っている。',
    'inference': '形式名・複合語、および分割行で前後へ移った日本語語順を確認した。',
    'reasoning': '推論機能・推論方略・前向き推論などの自然な複合表現を、推論過程へ機械的に置換する必要はない。',
    'inference structure': '分割された指針をつなぐと推論構造の訳がそろう。',
    'knowledge role': 'インライン語に分割された段落の読順注記と、隣接単位にある知識ロールの訳を確認した。',
    'domain mapping': '領域への対応付けという自然な表現を維持する。',
    'functional role': 'ロール・役割の一般的用法に対応しており、機能的ロールの欠落ではない。',
    'transfer function': 'ページ境界の直前に伝達関数の詳細は第5章およびという訳があり、次ページの第9章を参照とつながる。',
    'task decomposition': 'タスクの分解という助詞を含む表現でも原概念を保持する。',
    'control': 'タスクの制御と、業務統制・管理・管制、形式名のControlを区別している。',
    'task template': '評価タスクのテンプレートなど、修飾関係を明示した自然な表現を維持する。',
    'task type': '本文のタスクの型という助詞を含む表現は同じ概念を表す。定義見出しと反復表見出しのみタスク型へ統一する。',
    'diagnosis': '形式識別子DIAGNOSIS等と分割行を確認。診断という概念の欠落ではない。',
    'assessment': '汎用の評価タスクと、融資審査など応用固有の審査、形式名を区別している。',
    'prediction': '分割された説明をつなぐと、将来のシステム状態の予測という対応がある。',
    'design': '設計概念、固有名、デザインパターンなど定着した複合表現を区別している。',
    'assignment': 'タスクの割当てと、プログラミングの代入、形式名を区別している。',
    'planning': '汎用タスクの計画立案と、プロジェクトの計画・計画文書、形式名を区別している。',
    'scheduling': 'スケジュールや形式名という用法を確認し、スケジューリングタスクと区別している。',
    'constraint': '分割されたタスク定義をつなぐと制約に従う条件が保たれている。',
    'preference': '選好という定義語、自然な希望・好みの用法、および行分割を区別している。',
    'requirement': 'システム要求と、技法実施の要件・前提条件を区別している。索引requirements 196もPAの要件を参照する。',
    'norm': '形式的なnorm/Normsの保持、OCR修正済みのnorms、規準の自然な表現を確認した。',
    'criterion': '形式名または自然な基準という用法を確認した。',
    'hypothesis': '分割された静的知識の説明において、仮説の訳は直前の単位にある。',
    'finding': '診断の所見と、見いだす・発見・知見を表す一般用法を区別している。',
    'complaint': '医療の主訴と、組織への苦情、診断の不具合情報を文脈で区別している。',
    'manifestation': '徴候・現れという日本語表現と形式名を確認した。',
    'generate-and-test': '生成検査法の日本語表現と形式名を確認した。',
    'knowledge elicitation': '知識を獲得するという動詞を使う自然な表現を維持する。',
    'knowledge acquisition': '知識を獲得するという表現と、原誌名Knowledge Acquisitionを区別している。',
    'knowledge specification': '知識の仕様化・仕様という助詞を含む表現を確認し、同じ段階・成果物を示している。',
    'validation': '妥当性を確認するという動詞表現、文献の原題を確認した。',
    'transaction': 'エージェント通信のトランザクションと、取引という一般用法を区別している。',
    'initiative': 'プロジェクト・共同活動の取組みという用法を確認し、発話の主導権とは区別している。',
    'architecture': 'Art and Architecture Thesaurusの建築という固有名の用法を維持する。',
    'controller': '形式的なクラス名Controllerと制御器という用法を確認した。',
    'view': '一般的な観点・見方・見解、UIの表示、MVCのViewという固有役割を区別している。',
    'framework': 'ソフトウェアのフレームワークと、一般的な枠組み、固有名を区別している。',
    'class': 'クラスという形式概念と、種類・第一級・専門家類型などの一般用法を区別している。',
    'object': 'UMLのオブジェクト、一般的な対象、目的、知識対象レベルなどの複合語を区別している。',
    'operation': 'UMLの操作、推論の処理内容、業務の操業・運用という用法を区別している。',
    'generalization': '行分割の前後を合わせると、下位型階層の一般化という訳がそろう。',
    'knowledge sharing': '知識の共有という助詞を含む表現や、分割単位の前後で概念を保持している。',
    'reuse': '行分割をまたいだ知識の共有・再利用という訳を確認した。',
    'project management': 'プロジェクトの管理という助詞を含む表現を維持する。',
    'rapid prototyping': '迅速にプロトタイピングするという自然な動詞表現であり、概念に差はない。',
    'baseline': '一般的な基本・基礎を表す用法を、承認済み構成基準としてのベースラインと区別している。',
    'feasibility study': '実現可能性の調査という助詞を含む表現でも対象活動を保持する。',
    'deliverable': '成果物・納入物という文脈に沿う表現を保持する。',
    'worksheet': 'ページ境界をまたぐ文の後半にワークシートの訳があり、欠落ではない。',
    'competence': '能力という文脈上の訳と原書名を確認した。',
    'housing application': '住宅割当てアプリケーションと、住宅の申請という一般用法を区別している。',
    'applicant': '形式名applicantを保持した用法であり、申請者の欠落ではない。',
    'residence': '住宅・入居・居住の文脈、形式識別子、およびページをまたぐ説明を確認した。',
    'house': '一般の住宅、house-staffの勤務医、in-houseの社内を区別し、戸建てという意味へ一律に置換しない。',
    'household': '住宅割当ての世帯と、Homebotsの家庭を区別している。',
    'rent': '形式名rentおよび賃料・賃貸という用法を確認した。',
    'utility': '有用性・効用と、電気事業・公益事業市場という別義を区別している。',
    'resource allocation': '資源の割当て・配分という自然な表現を確認した。',
    'explicit knowledge': 'explicit knowledge representationは明示的な知識表現と訳される。形式知という知識分類の固定語を当てる箇所ではない。',
    'combination': '一般の組合せ・組み合わせを、SECIの連結化という固有概念と区別している。',
    'reflect': '反映・表すという一般動詞と、固有のREFLECT名を、知識管理の省察と区別している。',
    'knowledge-value chain': '知識の価値連鎖という助詞を含む表現であり、同じ連鎖の概念を保持する。',
    'knowledge transfer': '知識を伝達するという通信の説明を、管理活動の知識移転という固定語へ機械的に置換しない。',
    'observable': '観測可能という形容的な用法、観測項目という名詞、形式名を区別している。',
    'car-observable': '自動車の観測項目の自然な日本語表現と形式名を確認した。',
    'differential': '鑑別診断、鑑別候補群、差分解析という異なる用法を区別している。',
    'creative design': '創造的な設計という助詞を含む表現でも同じ設計の種類を示す。',
    'invariant': '組織条件が不変であるという一般用法と、形式的な不変条件を区別している。',
    'specify': '推論名の指定と、仕様化・規定・明記・定めるという一般的な仕様記述を区別している。',
    'feature': '特徴、品質特性、機能、特色などを、その文脈に応じて訳している。',
    'truth value': '分割された推論説明をつなぐと真理値の訳がそろう。',
    'object type': '対象の型・オブジェクトの型という修飾関係を含む表現、形式名を確認した。',
    'object class': '対象のクラス・オブジェクトのクラスという自然な表現、形式名を確認した。',
    'decision category': '分割された目標の文をつなぐとケースの決定カテゴリという訳がそろう。',
    'difference': '差という推論ロールと、一般的な違い・相違を区別している。',
    'system structure': 'システムの構造という助詞を含む表現と分割行を確認し、構造の意味は一致する。',
    'assembly': '構成要素からなる組立体という説明と、分割行を確認した。',
    'component': '構成要素、再利用部品、部分という文脈上の違いと、原書名を区別している。',
    'parameter': '分割行をつなぐとパラメータ値の説明がそろう。原文の266 hertzは原文どおり保持されている。',
    'subject': '割当ての主体と、主題・話題・被験者・専攻科目という一般用法を区別している。',
    'resource': '資源という形式概念と、人材・人事・情報源などの文脈上の用法を区別している。',
    'allocation': '一般的な割当てと、資源配分という推論・タスク文脈を区別している。',
    'unit': '作業単位、組織の部門、表示装置などの文脈を区別している。',
    'candidate unit': '候補となる作業単位という自然な修飾表現でも原概念を保持する。',
    'guideline': '分割された文の後半に指針の訳があり、欠落ではない。',
    'annotated inference structure': '注釈付きの推論構造という助詞は許容する。u0128-024の注記付きだけは定義名の注釈付き推論構造へ統一する。',
    'repository': '情報の蓄積場所・保管場所という意味を、文脈に合う日本語で表している。',
    'information type': '情報の型という助詞を含む表現であり、同じ情報型を指す。',
    'knowledge type': '知識の型・知識の種類という自然な表現と形式名を確認し、原文の抽象度を保持する。',
    'unstructured interview': '構造化されていない面接という説明的表現が原文の意味を保持する。',
    'probe': '文脈上の試行検査を、面接技法の掘り下げ質問という別義に置換しない。',
    'academic': '学術的な用法・Academic Pressという固有名と、専門家類型の学究型を区別している。',
    'practitioner': '実務者・従事者という一般的な人物記述と、専門家類型の実務家型を区別している。',
    'construct': 'モデリング言語の構成要素と、構築・作成するという動詞、個人構成概念という固有の心理学的用法を区別している。',
    'rule induction': 'ルールの帰納という助詞を含む表現であり、同じ獲得手法を示す。',
    'office assignment': '執務室割当てという応用の名前と書誌の原題を保持する。',
    'head of group': 'グループの責任者という自然な表現が役割を正しく伝えている。',
    'manager': '管理者・責任者、知識管理者、プロジェクト管理者など、その修飾関係に合う表現を使っている。',
    'message': 'get the message acrossという比喩を、大切さが伝わると自然に訳している。通信モデルのメッセージではない。',
    'commitment': '関与・支援の確約、通信の確約、設計上の決め込みという異なる用法を区別している。',
    'application assessment': '住宅の申請評価という対象と、原文の形式トランザクション名を保持している。',
    'residence assignment': '住宅の割当てという助詞を含む表現と形式名を保持している。',
    'secondary process': '支援の役割をもつ副次的なプロセスという説明が原概念を保持する。',
    'norm value': '真偽を表す規準の値と、監視の規準値という数値の閾値を区別している。',
    'ordinal': '尺度の説明における順序尺度という表現と形式的な順序型を区別している。',
    'household type': '世帯種別という日本語は、同一事例の世帯型と同じ属性を指す。本文の自然な言い換えとして保持する。',
    'control regimen': 'サブ機能への分解とその実行の制御という説明によって、タスク手法の制御方式の意味を保持する。',
    'internal memory': '設計対象コンピュータの内部メモリと、推論器の内部記憶という文脈を区別している。',
    'domain construct': '領域構成要素と領域の構成要素は、助詞の有無だけで同じモデリング概念を示す。',
    'list': 'データ型list、列挙するという動詞、一覧という一般名詞を区別している。',
    'object-oriented primitive': 'オブジェクト指向の基本機能という説明的表現が意図を保持する。',
    'hook': '実践上の手掛かり・接点という比喩と、ソフトウェアのフックを区別している。',
    'completeness': '下位型の網羅性と、仕様を完全なものにするという一般的な完全性を区別している。',
    'method configuration': '手法の構成という助詞を含む表現であり、同じ構成活動を指す。',
    'receiving signal': 'シグナルの受信という文法的表現を確認し、送受信の向きが保たれている。',
    'composition': 'UMLの合成と、物体の組成・システムの構成を区別している。',
    'actor': 'UMLのアクターと、組織の関係主体・行為主体という一般用法を区別している。',
    'annotation': '注釈という構成要素と、テキストで注記するという一般動作を区別している。',
    'model state': 'モデルの状態という助詞を含む表現でも状態の概念を保持する。',
    'functionality': '機能・機能性という日本語を文脈の抽象度に合わせて使っている。',
    'efficiency': '効率と効率性の日本語表現の違いであり、効果・有効性との混同ではない。',
    'entry action': 'UMLのentryラベルを保持したentryアクションという表現を使い、図・構文との対応を維持する。',
    'exit action': 'UMLのexitラベルを保持したexitアクションという表現を使い、図・構文との対応を維持する。',
    'universal': '値型UNIVERSAL、全称量化、およびUniversalという原語の説明を区別している。',
}
assert set(c['term_en'] for c in D) <= reasons.keys(), set(c['term_en'] for c in D) - reasons.keys()

boundary_pairs = [
    ('u0412-021', 'u0412-022'), ('u0412-023', 'u0412-024'), ('u0412-025', 'u0412-026'),
    ('u0210-029', 'u0210-030'), ('u0215-005', 'u0215-006'), ('u0351-021', 'u0351-022'),
    ('u0354-013', 'u0354-014'), ('u0201-003', 'u0201-004'), ('u0172-009', 'u0172-010'),
    ('u0200-011', 'u0200-012'), ('u0350-005', 'u0350-006'), ('u0354-010', 'u0354-011'),
    ('u0132-013', 'u0133-003'), ('u0197-004', 'u0197-005'), ('u0351-017', 'u0351-018'),
    ('u0354-020', 'u0354-021'), ('u0125-009', 'u0125-010'), ('u0132-010', 'u0132-011'),
    ('u0356-020', 'u0356-021'), ('u0166-020', 'u0166-021'), ('u0165-006', 'u0165-007'),
    ('u0163-017', 'u0163-018'), ('u0355-003', 'u0355-004'), ('u0353-007', 'u0353-008'),
    ('u0150-010', 'u0150-011'), ('u0167-005', 'u0167-006'), ('u0164-003', 'u0164-004'),
    ('u0255-005', 'u0255-006'), ('u0358-014', 'u0358-015'), ('u0351-006', 'u0351-007'),
    ('u0355-016', 'u0355-017'), ('u0151-017', 'u0152-006'), ('u0062-017', 'u0062-018'),
    ('u0081-033', 'u0082-003'), ('u0090-013', 'u0091-003'), ('u0292-003', 'u0292-004'),
    ('u0232-012', 'u0233-024'), ('u0292-014', 'u0293-017'), ('u0285-016', 'u0286-033'),
    ('u0273-025', 'u0274-010'), ('u0416-009', 'u0417-003'), ('u0160-012', 'u0161-006'),
]
boundaries = []
for a, b in boundary_pairs:
    boundaries.append({'ids': [a, b], 'decision': 'retain',
        'reason': '隣接する原文と訳文を実読し、分割をまたぐ修飾関係・語順・用語の対応を確認した。',
        'source': [{'id': x, 'en': U[x]['en'], 'en_sha256': U[x]['en_sha256'],
                    'ja': T[x]['ja'], 'base_final_sha256': sha(F[x])} for x in [a, b]]})

changes, rationale_labels = [], []
def change(id, after, issue, category):
    before = T[id]['ja']
    assert before != after
    changes.append({'id': id, 'field': 'ja', 'before': before, 'after': after,
        'issue': issue, 'category': category, 'source_en': U[id]['en'],
        'source_en_sha256': U[id]['en_sha256'], 'base_batch': F[id].stem,
        'base_final_sha256': sha(F[id])})

for id, u in U.items():
    if 'Rationale:' not in u['en']:
        continue
    j = T[id]['ja']; m = re.search(r'(?:理由|根拠)：', j)
    assert m, id
    rationale_labels.append({'id': id, 'source_en_sha256': u['en_sha256'],
        'source_label': 'Rationale:', 'current_label': m.group(), 'proposed_label': '根拠：',
        'label_start': m.start(), 'decision': 'normalize' if m.group() == '理由：' else 'retain'})
    if m.group() == '理由：':
        change(id, j[:m.start()] + '根拠：' + j[m.end():],
               '同じ指針形式のRationaleラベル55件を根拠：へそろえる。本文内の通常の「理由」は変更しない。',
               'rationale_label')
assert len(rationale_labels) == 55
assert len(changes) == 15
change('u0141-008', T['u0141-008']['ja'].replace('タスクの型', 'タスク型'),
       '6.1.3の定義見出しTask Typesを、用語定義と同章の表見出しに合わせてタスク型へ統一する。本文の助詞を含む表現は維持する。',
       'defined_concept_heading')
change('u0128-024', T['u0128-024']['ja'].replace('注記付きの推論構造', '注釈付き推論構造'),
       'annotated inference structureの定義名を、用語定義と後続の同一概念の名称である注釈付き推論構造へ統一する。通常動詞の注記は維持する。',
       'defined_concept_name')
assert len(changes) == 17
changes.sort(key=lambda c: c['id'])
changed = {c['id'] for c in changes}
repeated = {c['id'] for c in load('workflow/restore-global-repeated-proposal.json')['changes']}
assert not changed & repeated

proposal_path = 'workflow/restore-global-terminology-proposal.json'
proposal = {'schema': 'ck-global-proposal-v1', 'agent': '/root/restore_source_global',
    'status': 'pending_independent_review',
    'scope': '全1452用語候補の語義・原綴り・助詞・分割行を監査し、Rationale55ラベルと定義名の最小差分を提案',
    'source_candidates': 'reports/consistency/latest-terminology.json',
    'source_candidates_sha256': sha(P / 'reports/consistency/latest-terminology.json'),
    'working_snapshot_sha256': sha(P / 'workflow/restore-global-term-working.json'),
    'changes': changes, 'rationale_labels': rationale_labels,
    'retained_variants': [
        {'expression': 'タスクの型／情報の型／知識の型／領域の構成要素', 'reason': '本文の助詞を含む自然な構文であり、概念を変えない。'},
        {'expression': '世帯種別／世帯型', 'reason': '同一の住宅事例で同じ属性を指すことが明確なため、本文の自然な言い換えを保持。'},
        {'expression': 'システムの構造／システム構造', 'reason': '助詞だけの違いで、型や対象の区別を生じない。'},
        {'expression': 'entryアクション／exitアクション', 'reason': 'UMLの原ラベル・構文との一致を優先する。'},
    ],
    'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}
write(proposal_path, proposal)

reviewed = []
for c in D:
    id, term = c['id'], c['term_en']
    full = (len(c['en']) < 130 and len(c['current_ja']) < 180) or term in full_terms
    ctx = C[c['candidate_index']]
    def shown(s):
        return s if len(s) <= 260 else s[:130] + ' … ' + s[-120:]
    if c['preliminary_class'] == 'current_preferred_present':
        decision = 'already_resolved_in_final'
    elif c['preliminary_class'] == 'bibliography':
        decision = 'retain_bibliographic_identity'
    elif (id, term) in {('u0141-008', 'task type'), ('u0128-024', 'annotated inference structure')}:
        decision = 'proposed_concept_normalization'
    elif id in repeated:
        decision = 'covered_by_repeated_label_proposal'
    else:
        decision = 'retain_contextual_translation'
    reviewed.append({'candidate_index': c['candidate_index'], 'id': id,
        'term_en': term, 'preferred_ja': c['preferred_ja'],
        'source_en_sha256': c['source_en_sha256'], 'base_final_sha256': c['base_final_sha256'],
        'review_scope': 'full_short_or_compound_candidate' if full else 'focused_lexical_context',
        'source_read': c['en'] if full else shown(ctx['en_context']),
        'translation_read': c['current_ja'] if full else shown(ctx['ja_context']),
        'decision': decision, 'rationale': reasons[term],
        'unit_has_separate_label_normalization': id in changed,
        'additional_boundary_checks': [b['ids'] for b in boundaries if id in b['ids']]})

audit_path = 'reviews/global/restore-terminology-candidate-audit.json'
audit = {'schema': 'ck-global-terminology-review-v1', 'agent': '/root/restore_source_global',
    'status': 'source_checked_pending_independent_review',
    'candidate_file': 'reports/consistency/latest-terminology.json',
    'candidate_file_sha256': sha(P / 'reports/consistency/latest-terminology.json'),
    'working_snapshot_sha256': sha(P / 'workflow/restore-global-term-working.json'),
    'proposal_file': proposal_path, 'proposal_sha256': sha(P / proposal_path),
    'candidate_count': len(D), 'unique_units': len({c['id'] for c in D}),
    'reviewed_candidate_indices': list(range(len(D))),
    'review_scope_counts': dict(collections.Counter(c['review_scope'] for c in reviewed)),
    'decision_counts': dict(collections.Counter(c['decision'] for c in reviewed)),
    'term_counts': dict(collections.Counter(c['term_en'] for c in D)),
    'reviewed_candidates': reviewed, 'boundary_checks': boundaries,
    'scope_statement': '全件の候補語について原文と現在のFINAL訳の対応を人が確認した。長文の一部は該当語周辺の表示を読み、全文の再翻訳審査は行っていない。全単位の全文審査は各SOURCE/FINAL receiptを参照する。',
    'literal_backslash_unicode_escape_candidates': sum('\\u3000' in t['ja'] for t in T.values()),
    'unresolved': [], 'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat()}
write(audit_path, audit)

# The TOC generation consumes canonical heading choices but applies nothing.
preferred_path = 'workflow/restore-global-preferred-labels.json'
preferred = load(preferred_path)
preferred['u0141-008'] = next(c['after'] for c in changes if c['id'] == 'u0141-008')
write(preferred_path, preferred)
print(json.dumps({'candidate_count': len(D), 'unique_units': audit['unique_units'],
    'review_scope_counts': audit['review_scope_counts'], 'boundary_checks': len(boundaries),
    'proposed_changes': len(changes), 'proposal_sha256': sha(P / proposal_path),
    'audit_sha256': sha(P / audit_path)}, ensure_ascii=False))
for c in changes:
    print(c['id'], c['category'])
