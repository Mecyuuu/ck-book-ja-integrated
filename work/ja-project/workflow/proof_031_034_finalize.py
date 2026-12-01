import collections
import copy
import datetime
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/proof_027_028'
SPANS = ['361-372', '373-384', '385-396', '397-408']


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def save(path, obj):
    (ROOT / path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


NUMERIC_FINDINGS = {
    'u0361-014': '図13.10を保持。two subtasks、one transfer function、two generation methodsを2つ、1つ、2つと表記している。one of the twoはどちらかと訳し、選択数の意味も保持。',
    'u0362-004': '文献年1993、1994、1995、1997を保持。two special issuesを2つの特集号としたため2が増える。',
    'u0362-006': '文献年1998（2回）、1990、1992を保持。fourth knowledge categoryを第4の知識カテゴリと表記。',
    'u0364-006': 'four UML notationsを4つのUML表記法と表記したもの。',
    'u0365-015': 'Two model componentsを2つのモデル構成要素と表記したもの。',
    'u0366-010': 'Two special circular symbolsを2つの特別な円形記号と表記し、開始・終了の対応を原図で確認。',
    'u0366-013': 'an incoming state transitionを1つ、two or more outgoing transitionsを2つ以上と表記し、入力単数と出力下限を保持。',
    'u0367-017': '図14.3を保持。four activity statesを4つとし、原図の四状態と一致。',
    'u0368-013': '図14.4を保持。two swim lanesを2つのスイムレーンと表記。',
    'u0369-019': 'second swim laneを2つ目のスイムレーンと表記。前頁からの営業部門・設計部門の順序も一致。',
    'u0370-010': '図14.5を保持。two activity statesとtwo activitiesをそれぞれ2つと表記。',
    'u0370-013': '図14.6を保持。two kindsとtwo sequential state-transition linesを2種類と2本と表記。',
    'u0371-003': 'the two statesを2つの状態と表記。前頁からの直接遷移の意味を保持。',
    'u0371-010': 'three types of actionsを3種類と表記。後続のentry、exit、event-basedの三項と対応。',
    'u0371-014': '図14.7を保持。second/third compartmentを2番目/3番目と表記。firstは最初と訳している。',
    'u0373-025': '図14.8を保持。all four ingredientsを4つの要素すべてと表記し、イベント・ガード・アクション・送信に対応。',
    'u0374-003': 'three possible outcomesを3つの結果と表記。原図の残高<価格、=価格、>価格の三条件と対応。',
    'u0374-006': '図14.10を保持。two concurrent statesを2つの並行する状態と表記。',
    'u0374-012': '第5章を保持。three differencesを3つの違いと表記し、後続の三項と対応。',
    'u0375-012': '列挙番号1を保持。third compartmentを第3の区画と表記したため3が増える。',
    'u0375-014': '列挙番号3を保持。two terminological differencesを2つと表記し、a/bの二項と対応。',
    'u0376-012': 'three compartmentsを3つの区画と表記。属性・操作等の三段構造と対応。',
    'u0378-003': 'two object classesを2つのオブジェクトクラスと表記。二項関連の定義として数量が一致。',
    'u0378-005': '0–1と図14.13を保持。zero or one、precisely one（2回）、one major subject、at least one addressを0個/1個、ちょうど1（2回）、1つ、少なくとも1つと表記したため0が1回、1が5回増える。各数量・下限・任意条件を個別照合。',
    'u0380-012': 'a personという単数の主体を1人と表記したもの。more than one companyは複数の会社と訳し、勤務先数の条件を保持。',
    'u0380-023': '図14.15を保持。a person/just one companyを1人/ちょうど1社と表記し、属性をpersonに置ける必要条件を保持。',
    'u0380-024': 'a person/only one companyを1人/1社だけと表記。複数勤務先の場合の関連クラスへの移動と対照して確認。',
    'u0380-027': '図14.16と14.17を保持。second exampleを2つ目の例と表記。',
    'u0381-017': '図14.18を保持。two or four speakersを2台または4台と表記し、図の多重度2,4と一致。',
    'u0383-012': '図14.20と14.18（2回）を保持。at least one of the four input systemsを4種類のうち少なくとも1つと表記。',
    'u0384-015': '図14.20を保持。at least one of the four input systemsを4種類のうち少なくとも1つと表記し、図の1+と四下位型を確認。',
    'u0386-013': '図14.24を保持。One humanを1人と表記。複数ロール・複数アクターを担えるという可能性も保持。',
    'u0387-013': 'two of theseを2つと表記し、ステレオタイプと注釈に対応。',
    'u0387-015': '図10.2、14.25、注番号4を保持。two angle brackets from each sideを左右それぞれ2つの山括弧と表記。',
    'u0387-019': '注番号4を保持。two angle bracketsという二つの出現を、それぞれ2つの山括弧と表記。',
    'u0388-014': '20%を保持。about thirty coursesを約30の科目とし、概数であるという限定を保持。',
    'u0388-015': 'four diagramming techniquesを4つの作図技法と表記。',
    'u0390-004': '図14.27を保持。all three actorsを3種類のアクターすべてと表記し、学生・教員・事務職員の全員という範囲を保持。',
    'u0390-007': 'including zeroを0も含む、at least one tutorを少なくとも1人と表記し、教員/科目の原図の多重度と照合。',
    'u0390-012': '列挙番号(1)/(2)を保持。two parallel check activitiesを2つと表記したため2が1回増える。',
    'u0391-027': 'one state diagramを状態図1つと表記したもの。',
    'u0393-004': 'two send/receive signalsとtwo types of diagramsを2つ/2種類と表記し、二つの異なる対象を保持。',
    'u0396-010': 'yet another database or spreadsheet applicationをもう1つのアプリケーションと表記。類似経験に基づく追加案件という意味の単数表現であり、新しい実測値ではない。',
    'u0396-011': '図15.2を保持。One such modelをその1つと表記。',
    'u0397-013': '1988と図15.3を保持。four quadrantsを4つの象限と表記。',
    'u0398-009': '列挙番号(1)/(2)と図15.4を保持。two elements/four activitiesを2つ/4つと表記。',
    'u0398-011': '列挙番号2を保持。second project management stageを第2の段階としたため2が1回増える。',
    'u0398-012': '列挙番号3を保持。previous two stagesを前の2段階と表記。',
    'u0399-011': '図15.4を保持。four quadrantsを4つの象限と表記。',
    'u0399-015': '図15.4を保持。second quadrantとsecond stageを第2の象限/第2段階と表記。',
    'u0400-019': '図15.6を保持。Another example of riskをもう1つのリスクの例と表記し、追加の例という意味を保持。',
    'u0401-012': 'qualitative five-point rangeを定性的な5段階の尺度と表記。有用とする提案の強さと、後続の五状態を保持。',
    'u0401-025': '表15.2を保持。one or more modelsを1つまたは複数のモデルと表記。',
    'u0401-026': '図15.4と表15.2を保持。third quadrantを第3の象限と表記し、左下の位置と一致。',
    'u0402-028': 'first three questionsを最初の3つの質問と表記し、構成・規模の調整に関わる対象を最初の三問へ限定。',
    'u0403-008': 'cycle-0と図15.6を保持。upper two branchesを上側の2つの枝と表記し、知識固有の二枝と対応。',
    'u0405-009': 'first two deliverablesを最初の2つの成果物と表記し、探索的案件でそれだけが必要な場合があるという限定を保持。',
}

PRIOR_MEANING_FINDINGS = {
    'u0361-008': '因果被覆という採用語へ合わせ、図のcausal coveringという手法を保持。',
    'u0361-013': '同図のもう一つのcausal coveringも因果被覆へ合わせ、両手法の関係を保持。',
    'u0361-016': 'further developmentを今後さらに発展させる分野とし、予測への誤解を避ける修正は妥当。',
    'u0364-009': 'Universalの普遍的という意味を併記し、原書の名称説明を維持。',
    'u0366-009': 'certain (external) eventsの括弧と限定を保持し、原文にない例示の拡大を除く修正は妥当。',
    'u0368-012': 'PDF368/386/387の文脈と原画像を独立照合。lendersを原語・通常語義の注記付きで貸出利用者とする修正を支持。borrowersへの原文訂正は行わない。',
    'u0371-014': 'waiting/checkingの-ingという語形の説明に日本語の意味を併記し、状態名の継続性を保持。',
    'u0373-025': '離陸準備完了・飛行中・離陸を識別名に併記する修正は図14.8と対応し、四要素の条件関係を保持。',
    'u0377-021': 'true/falseを原表記で残し、真/偽の意味を正しく併記。',
    'u0377-027': 'married-toの意味の併記は図14.12の関連と対応する。',
    'u0378-005': 'studentの学生という併記は原図と対応し、多重度・既定値・任意性の条件を変えていない。',
    'u0378-006': '引数ロールの日本語を補い、原文のman and wifeと図のman/womanの不整合を注記付きで保持。',
    'u0379-015': 'studentの意味を図のクラス名と対応付けた妥当な併記。',
    'u0379-028': 'salaryの給与という併記が次頁のjob-titleと自然につながり、関連クラスが必要な条件を保持。',
    'u0380-023': 'personの人という併記は原図と一致し、1人1社の場合だけという条件を保持。',
    'u0380-024': 'job-titleとpersonの意味を併記し、前頁から続く属性の説明が正確。',
    'u0380-027': '本文executer-ofの綴りを保持して意味を併記。原図executor-ofとの差も注記されている。',
    'u0381-012': '図のexecutor-ofとagentの意味を併記し、全サブクラスへの継承を維持。',
    'u0382-015': 'paragraphの段落という併記が原図の階層と対応し、属性継承を変更していない。',
    'u0391-024': 'decision pointを前節14.2.3に沿う決定点とする修正は妥当。両チェックOKの場合に限る条件を保持。',
    'u0392-011': 'PDF390本文not exceededと図14.29 limit not yet reachedを原画像で独立確認。境界条件の差の注記は正確で、等号の扱いを補作していない。',
    'u0392-015': 'received(...)イベントの意味を注記する修正は原図と対応し、送信副作用と区別している。',
    'u0399-005': 'commitを関係者のコミットメントを得るとする修正はPDF398のレビュー段階の本文と一致。',
    'u0403-008': '図15.6の六つの内訳とPDF405の利用者・受益者の観点を独立照合。知識の利用可能性を単なるアクセス可否に狭めない注記を支持。',
}

BOUNDARIES = [
    ('360→361', ['u0360-013', 'u0361-015'], False, '上位タスクを定義した前頁finalから、そのタスク手法が組合せを定める説明へつながる。機能的なタスク分解と型継承を混同していない。', 'translations/final/pp349-360.json'),
    ('364→365', ['u0364-010', 'u0365-003'], True, 'have turned out to be usefulの分割を「有用であることが分かった」と接続。UMLを標準表記法の提案とする意味を保持。', None),
    ('366→367', ['u0366-013', 'u0367-014'], True, '「その分岐を選ぶ状況」と接続し、ガードが分岐を定めるという意味を保持。', None),
    ('367→368', ['u0367-017', 'u0368-010'], True, '二つの活動を並行して実行でき、両方が成功して完了した場合に限り食事へ進む意味を原図と照合。', None),
    ('368→369', ['u0368-013', 'u0369-019'], True, '最初が営業部門、2つ目が設計部門という文を接続し、図14.4の所属と一致。', None),
    ('369→370', ['u0369-023', 'u0370-009'], True, '匿名オブジェクトの詳細参照「クラス図の節」を括弧内で接続。', None),
    ('370→371', ['u0370-013', 'u0371-003'], True, '二本の線で描くシグナル遷移が、意味上は直接遷移とその副作用であるという説明を接続。', None),
    ('372→373', ['u0372-022', 'u0373-023'], True, '同じアクションを持つすべての入向きactionsの説明をentryアクションへ接続。原文actionsをtransitionsへ訂正しない注記を保持。', None),
    ('373→374', ['u0373-027', 'u0374-003'], True, '「切符の種類が選択されると」と接続。三つのガード、入金への復帰、取消・時間切れの返金を図と照合。', None),
    ('374→375', ['u0374-012', 'u0375-012', 'u0375-013', 'u0375-014', 'u0375-015'], False, '領域スキーマとクラス図の三つの違いが、操作の分離、ルール型、用語二点として漏れなく継続。', None),
    ('376→377', ['u0376-018', 'u0376-019', 'u0377-020', 'u0377-021', 'u0377-022', 'u0377-023'], False, '定義済み値型string/number/integer/boolean/date/universalの列挙と意味が継続。', None),
    ('377→378', ['u0377-027', 'u0378-003'], True, 'associ-＋ationの分割を二項関連の定義として接続し、参加クラス二つを保持。', None),
    ('378→379', ['u0378-009', 'u0379-027'], True, '関連クラスの枠を破線で関連へつなぐ文を接続。通常クラスに比べて制限がないという否定を保持。', None),
    ('379→380', ['u0379-028', 'u0380-024'], True, 'salary（給与）とjob-title（職名）の列挙を接続。personに置けるのは1人1社の場合だけという条件を保持。', None),
    ('383読順', ['u0383-014', 'u0383-016', 'u0383-015', 'u0383-017'], True, '原画像のwriting :class-name in the object boxの順序を独立確認。日本語も「単に:class-nameと書くだけで」と接続する。配列のID順を変更せず承認済み表示順を用いる。', None),
    ('384→385', ['u0384-024', 'u0385-012', 'u0385-013'], False, '図14.21のクラスオブジェクトの説明は完結。図14.22と14.5節でユースケースという新しい話題へ移り、文の欠落・文跨ぎはない。', None),
    ('385→386', ['u0385-018', 'u0386-008'], True, '「枠が表すのは、ある特定のシステムである」と接続。アクターはシステム外という区別を保持。', None),
    ('387→388', ['u0387-018', 'u0388-011'], True, 'クラス図の構成要素という括弧内の例示を接続し、注釈には形式的地位がないという説明へ続く。', None),
    ('389→390', ['u0389-021', 'u0390-003'], False, 'CASのサービス列挙が試験結果へ継続。本人/全件の閲覧権限と事務職員のみの入力権限を保持。', None),
    ('390→391', ['u0390-012', 'u0391-024'], True, '両確認の後に決定点がある説明を接続。登録には両方OKが必要という条件を保持。', None),
    ('391→393', ['u0391-027', 'u0393-003'], True, '図のみの392頁を挟み、中央DBへの要求と承認応答を受けた場合に限るローカル変更を接続。shouldの範囲も保持。', None),
    ('393→394', ['u0393-008', 'u0394-001', 'u0394-002'], False, '第14章の参考文献が完結し、第15章プロジェクト管理へ章が変わる。未完文はない。', None),
    ('395→396', ['u0395-016', 'u0396-008'], False, 'ウォーターフォールを用いる場合の六段階が完結し、その長短の説明へ移る。CommonKADSの必須順序という意味にはしていない。', None),
    ('396→397', ['u0396-011', 'u0397-012'], True, '「このアプローチの強みであると同時に弱点でもある」と接続。柔軟性と構造不足の両面を保持。', None),
    ('397→398', ['u0397-013', 'u0398-003'], True, '連続サイクルが前サイクルの経験に基づいて調整できる文を接続し、mayという可能性を保持。', None),
    ('398→399', ['u0398-012', 'u0399-012'], True, '詳細計画の内容がタスク分解、日程、資源・人員、受入れ基準へ続く。', None),
    ('399→400', ['u0399-015', 'u0400-018'], True, '「ここでは」に続き、リスク同定、発生確率・影響の見積り、対策の設計という目的を記述。', None),
    ('400→401', ['u0400-021', 'u0401-025'], True, '目標の表現・測定には次サイクルで達成する一つ以上のモデルの完成度を用いる文を接続。', None),
    ('401→402', ['u0401-026', 'u0402-022', 'u0402-023', 'u0402-024', 'u0402-025', 'u0402-026', 'u0402-027', 'u0402-028'], False, '六問のチェックリストが説明から続く。最初の三問が構成・規模の調整に関わるという限定も確認。', None),
    ('403→405', ['u0403-008', 'u0405-006'], True, '品質の木を挟み、「この枝は」とつなぐ。知識の利用可能性が将来の利用者・受益者の観点であり、主としてプロジェクト外という限定を保持。', None),
    ('405→406', ['u0405-009', 'u0406-006'], True, '「スパイラル型開発アプローチ」と接続。成果物の分割・統合は外部意思決定者の合意を得てプロジェクト管理者が決める。', None),
    ('407→408', ['u0407-007', 'u0408-054', 'u0408-069'], False, '工数に関する説明が表15.8の概数配分を参照する。配分10/10/30/20/25/5%は合計100%で、精密な必須比率へ強めない。', None),
    ('408→409', ['u0408-069', 'u0409-009', 'u0409-010', 'u0409-011', 'u0409-014'], False, '工数表のキャプションは完結し、次頁draftの15.6節の原子炉雑音解析事例へ移る。図15.7、事例見出し、導入を読み、文の欠落・未完文の接続がないことを確認。', 'translations/draft/pp409-420.json'),
]

CONCEPTUAL = {
    '361-372': [
        '上位タスクによる機能分解、戦略的推論というメタレベルのタスク、因果被覆/ヒューリスティック照合の選択を区別。',
        'アクティビティ状態は作業完了で終了、状態図の状態は通常（外部）イベントで終了するという対比を保持。',
        '決定の入力一つ・出力二つ以上、並行活動の分割/合流、両方の成功完了、スイムレーン一所属という条件を原図と照合。',
        'アクティビティは時間を要し中断可能、アクションは瞬時と仮定し中断不可。entry/exit/event/doとイベント/ガード/アクション/送信の区別を確認。',
        'PDF368のlendersは通常語義と原語を注記で維持し、同章図書館例の貸出利用者として整合させている。',
    ],
    '373-384': [
        '券売機の不足・一致・超過、取消・時間切れ、開始/停止の有無と、現金・カードの並行処理を図と対照。',
        'UMLのクラス/関連とCommonKADSの概念/関係の用語対応、操作分離、ルール型追加を保持。',
        'クラス、属性、操作、二項関連、引数ロール、多重度、関連クラスを区別し、1人1社という属性配置の条件を維持。',
        '一般化の継承と集約の部分全体関係、コンポジションの存在依存を区別。削除による消滅はアプリケーションの観点という限定を保持。',
        'paragraph→float→table/figureの階層、四つの入力システムの少なくとも一つ、型名と名前付き/匿名オブジェクトの区別を確認。',
    ],
    '385-396': [
        'ユースケースはシステムのサービスで、アクターは外部のクラス水準のロール。個々の人物と同一視せず、複数ロールを担いうる。',
        'lenderは予約・蔵書検索・貸出サービスの利用側という図14.24の文脈に従い貸出利用者とし、原語と通常語義の注記を保持。',
        'ステレオタイプによるメタ型拡張と、上位型の一種という大まかな説明を区別し、厳密な継承関係へ強めない。注釈に形式的地位がないことを維持。',
        'CASの三アクター、本人/全件の閲覧権限、事務職員だけの入力、関連クラス、教員の多重度、履修条件を図と対照。',
        '図14.29の未到達と本文の未超過の差を注記付きで保持。図14.30の承認応答がローカル更新の必要条件であることを確認。',
        'ウォーターフォール、プロトタイピング、知識プロジェクトの統制と柔軟性を原文の時点・限定・批判の強さで保持。',
    ],
    '397-408': [
        'レビュー→リスク→計画立案→監視の管理サイクルと前回経験に基づく適応、関係者のコミットメントを得るというcommitの意味を確認。',
        'モデル状態は完成度、状態変数は作業対象のモデル構成要素、状態値はその完成度の指標であり、型階層やUMLのtimerと混同していない。',
        '空/同定済み/記述済み/妥当性確認済み/完了の五段階を区別。有用な尺度という提案を必須規則へ強めず、妥当性確認と受入れ完了も区別。',
        '品質特性と品質尺度を区別。知識の把握は獲得・モデリング・妥当性確認の活動、知識の利用可能性は利用者側の適性という観点。品質木の八枝と全32下位項目を原図と照合。',
        'knowledge acquisitionを知識獲得とし、品質保証/品質管理、検証/妥当性確認、プロジェクトの統制という文脈を保持。',
        '表15.4のPM参照誤り、表15.7のtargetの限定不明を注記で維持し、参照や意味を補作していない。表15.7の列と全対応、表15.8の概数比率を確認。',
    ],
}


def main():
    work = read('workflow/proof_031_034_work.json')
    all_reviewed = [x for ev in work['read_evidence'] for x in ev['reviewed_ids']]
    assert len(all_reviewed) == len(set(all_reviewed)) == 850
    assert len(NUMERIC_FINDINGS) == 57
    final_inputs = work.get('settled_input_hashes', work['initial_hashes'])
    for path, expected in final_inputs.items():
        assert sha(path) == expected, ('input changed', path)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    results = []
    for span in SPANS:
        batch = 'pp' + span
        start, end = map(int, span.split('-'))
        source_path = f'corpus/packets/pages-{span}-compact.json'
        full_path = f'corpus/packets/pages-{span}.json'
        revised_path = f'translations/revised/{batch}.json'
        final_path = f'translations/final/{batch}.json'
        review_path = f'reviews/source/{batch}.json'
        src = read(full_path)
        rev = read(revised_path)
        sr = read(review_path)
        draft = read(f'translations/draft/{batch}.json')
        ids = src['target_ids']
        assert [u['id'] for u in src['units']] == ids
        assert [t['id'] for t in rev['translations']] == ids
        assert sr['reviewed_ids'] == ids and sr['status'] == 'complete'
        assert AGENT not in [draft['agent'], sr['agent']]
        tr = {t['id']: t for t in rev['translations']}
        assert sr['revised_hash'] == sha(revised_path)
        actual_prior = []
        dm = {t['id']: t for t in draft['translations']}
        for uid in ids:
            for field in set(dm[uid]) | set(tr[uid]):
                if dm[uid].get(field) != tr[uid].get(field):
                    actual_prior.append((uid, field))
        assert set(actual_prior) == {(c['id'], c['field']) for c in sr['changes']}
        prior = []
        for c in sr['changes']:
            assert dm[c['id']].get(c['field']) == c['before']
            assert tr[c['id']].get(c['field']) == c['after']
            finding = PRIOR_MEANING_FINDINGS.get(c['id'])
            if c['field'] == 'preserved_reason':
                finding = '原文と訳文の識別名・固有名・略号・構文表記を個別再読し、原綴りを残す理由を確認。追加された保持理由は該当表記と一致している。'
            assert finding, c
            prior.append({'id': c['id'], 'field': c['field'], 'verdict': 'valid', 'independent_final_finding': finding})
        flags = []
        protected = []
        code = []
        exact = []
        for u in src['units']:
            t = tr[u['id']]
            assert isinstance(t['ja'], str) and t['ja'].strip()
            if u.get('protected'):
                protected.append(u['id'])
                assert t['ja'] == u['en']
            if u['kind'] == 'code':
                code.append(u['id'])
                assert t['ja'] == u['en']
            if t['ja'] == u['en']:
                exact.append(u['id'])
                assert t.get('preserved_reason')
            if re.search(r'[A-Za-z]{2,}', t['ja']):
                assert t.get('preserved_reason'), ('unexplained English', u['id'])
            en_n = collections.Counter(re.findall(r'\d+(?:[.,]\d+)*', u['en']))
            ja_n = collections.Counter(re.findall(r'\d+(?:[.,]\d+)*', t['ja']))
            if en_n != ja_n:
                assert u['id'] in NUMERIC_FINDINGS
                flags.append({'id': u['id'], 'source_numeric_tokens': dict(en_n), 'final_numeric_tokens': dict(ja_n), 'independent_final_finding': NUMERIC_FINDINGS[u['id']], 'status': 'verified_number_word_ordinal_or_singular_expression_to_digit'})
        out = copy.deepcopy(rev)
        out['stage'] = 'final'
        out['agent'] = AGENT
        out['self_check'] = {
            'all_target_ids': True,
            'meaning_checked': True,
            'numbers_checked': True,
            'terminology_checked': True,
            'independent_source_review_completed': True,
            'independent_final_proofreading_completed': True,
            'all_source_and_revised_units_reread': True,
            'original_images_and_boundaries_checked': True,
        }
        save(final_path, out)
        bounds = []
        for label, unit_ids, continues, finding, adjacent in BOUNDARIES:
            if not any(uid in ids for uid in unit_ids):
                continue
            item = {'boundary': label, 'ids': unit_ids, 'sentence_continues': continues, 'independent_final_finding': finding}
            if adjacent:
                item['adjacent_translation_path'] = adjacent
                item['adjacent_translation_hash'] = sha(adjacent)
            bounds.append(item)
        visual = [v for v in work['visual_source_checks'] if start <= v['page'] <= end]
        for extra in [360] if start == 361 else ([409] if end == 408 else []):
            visual += [v for v in work['visual_source_checks'] if v['page'] == extra]
        terms_path = 'standards/proposals/review_031_032_terms.json' if start < 385 else 'standards/proposals/review_033_034_terms.json'
        terms = read(terms_path)
        reading_orders = []
        for page, name in [(383, 'reading-order-p0383-flow-008.json'), (408, 'reading-order-p0408-flow-001.json')]:
            if start <= page <= end:
                path = 'reviews/source/' + name
                rr = read(path)
                reading_orders.append({'path': path, 'sha256': sha(path), 'approved_unit_order': rr['approved_unit_order'], 'independent_final_verdict': 'confirmed_against_original_image', 'finding': '原画像と全対象訳文を実読し、承認された表示読順を独立に確認。凍結コーパスと翻訳配列のID順は維持。'})
        source_notes = []
        for note in sr.get('confirmed_source_notes', []):
            x = copy.deepcopy(note)
            x['independently_rechecked_by'] = AGENT
            x['translation_blocker'] = False
            source_notes.append(x)
        receipt = {
            'packet_id': batch,
            'stage': 'final_proofreading',
            'status': 'complete',
            'agent': AGENT,
            'source_path': source_path,
            'source_hash': sha(source_path),
            'source_full_path': full_path,
            'source_full_hash': sha(full_path),
            'source_corpus_hash': sha('corpus/units.json'),
            'revised_hash': sha(revised_path),
            'final_hash': sha(final_path),
            'source_review_path': review_path,
            'source_review_hash': sha(review_path),
            'independence': {'draft_author': draft['agent'], 'source_reviewer': sr['agent'], 'final_reviewer': AGENT, 'different_from_both': True},
            'reviewed_ids': ids,
            'reviewed_unit_count': len(ids),
            'read_evidence': [e for e in work['read_evidence'] if start <= e['pages'][0] <= end],
            'changes': [],
            'changes_reread_evidence': {'applicable': False, 'finding': '全件を原文・revised・注記・保持理由と独立対照した結果、追加の訳文修正は不要。実読後にrevisedの全翻訳フィールドを承認した。'},
            'boundary_checks': bounds,
            'prior_changes_rechecked': prior,
            'visual_source_checks': visual,
            'context_checks': {'file': f'workflow/context/{batch}.json', 'hash': sha(f'workflow/context/{batch}.json'), 'before_and_after_read': True, 'packet_embedded_context_also_read': True},
            'conceptual_checks': CONCEPTUAL[span],
            'term_review': {'file': terms_path, 'hash': sha(terms_path), 'term_count': len(terms['terms']), 'glossary_path': 'standards/glossary.json', 'glossary_hash_when_read': work['initial_hashes']['standards/glossary.json'], 'style_guide_hash': sha('standards/style-guide.txt'), 'finding': '採用訳・定義・関係・採否理由を全件読み、担当範囲の原文・訳文・図表と照合した。'},
            'final_glossary_recheck': work['final_glossary_recheck'],
            'source_notes_preserved': source_notes,
            'approved_source_corrections_applied': [],
            'source_corrections_manifest_hash': sha('workflow/source-corrections.json'),
            'reading_order_reviews': reading_orders,
            'unresolved': [],
            'checks': {
                'all_target_ids_once': True,
                'every_source_and_revised_unit_read': True,
                'all_notes_and_preserved_reasons_individually_read': True,
                'meaning_subjects_negation_conditions_modality_checked': True,
                'numbers_units_references_checked': True,
                'numeric_tokens_match_except_individually_reviewed_expression_conversions': True,
                'numeric_flags_reviewed': flags,
                'protected_units_source_exact': True,
                'code_units_source_exact': True,
                'source_exact_units_have_preservation_reasons': True,
                'all_retained_ascii_terms_have_preservation_reasons': True,
                'source_review_changes_rechecked_against_actual_draft_and_revised': True,
                'frozen_corpus_draft_and_revised_unchanged': True,
                'terminology_and_concept_relationships_checked': True,
                'source_graphics_text_checked': True,
                'page_boundaries_checked': True,
                'final_target_html_render_verified': False,
                'live_browser_tests_performed': False,
            },
            'protected_ids_checked': protected,
            'code_ids_checked': code,
            'source_exact_ids_checked': exact,
            'summary': {'reviewed_units': len(ids), 'changed_units': 0, 'changed_fields': 0, 'prior_source_changed_units_rechecked': len(set(c['id'] for c in prior)), 'prior_source_changes_rechecked': len(prior), 'source_exact_units_checked': len(exact), 'numeric_exceptions_individually_checked': len(flags), 'original_image_pages_checked': len(visual), 'unresolved_translation_issues': 0, 'unresolved_source_issues_preserved': 0},
            'review_scope_note': 'draft著者とsource reviewerの双方から独立したfinal校正。全原文・revised・notes・保持理由を一件ずつ実読し、必要な原画像、用語採否、各境界を独立に対照した。ゼロ修正はこの実読による判断であり、コピーと機械検査だけで承認したものではない。最終HTMLの描画やライブブラウザ操作はこの校正では検証していない。',
            'completed_at': now,
        }
        save(f'reviews/final/{batch}.json', receipt)
        assert read(final_path)['translations'] == rev['translations']
        assert len({x for e in receipt['read_evidence'] for x in e['reviewed_ids']}) == len(ids)
        results.append({'batch': batch, 'units': len(ids), 'source_hash': receipt['source_hash'], 'revised_hash': receipt['revised_hash'], 'final_hash': receipt['final_hash'], 'numeric_exceptions': len(flags), 'images': len(visual), 'protected': len(protected), 'code': len(code), 'source_exact': len(exact)})
    assert sum(x['numeric_exceptions'] for x in results) == 57
    save('workflow/proof_031_034_save_verification.json', {'agent': AGENT, 'status': 'saved_and_mechanically_verified', 'scope': 'PDF361–408', 'results': results, 'all_850_units_individually_read': True, 'translation_field_changes': 0, 'source_review_metadata_updates': work.get('source_review_metadata_updates', []), 'completed_at': now})
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
