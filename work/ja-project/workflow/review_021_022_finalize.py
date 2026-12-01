import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_021_022'
PACKETS = ('pp241-252', 'pp253-264')


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, obj):
    (ROOT / path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


sources = {name: read('corpus/packets/pages-' + name[2:] + '-compact.json') for name in PACKETS}
drafts = {name: read('translations/draft/' + name + '.json') for name in PACKETS}
all_units = [u for p in sources.values() for u in p['units']]
source_by_id = {u['id']: u for u in all_units}
draft_by_id = {t['id']: t for d in drafts.values() for t in d['translations']}
work = read('workflow/review_021_022_work.json')

# These ranges were read individually in the source/draft comparison calls.
read_groups = [
    (241, 244, '全63単位を英日個別照合。市場均衡の成立条件、電力事業者と効用関数の語義、タスク分担・主導権・5トランザクション、状態図の肯否分岐、通信モデル第2層とトランザクションの構成要素を確認。修正なし。'),
    (245, 248, '全62単位を英日個別照合。CM-1とCM-2の全欄、事前条件と事後条件、単一トランザクション内の複数メッセージ、補助情報項目の全例、発語的内容と発語内の力、目的とコミットメントの2軸を確認。条件、否定、媒体、図表参照の欠落なし。'),
    (249, 252, '全128単位を英日個別照合。表9.4の12通信タイプと意図=目的×コミットメント、図9.9の排他的な分岐、Homebotsの複合トランザクション、4メッセージの送受信方向とタイプ、中核情報2種・補助項目なし・数値列の形式を確認。PROPOSEは基本推論proposeと区別。訳文の変更なし。'),
    (253, 256, '全44単位を英日個別照合。図9.10のコード全文と自然言語注記、収束までの反復と2つの条件分岐、ウォークスルー、オズの魔法使い法、Nielsenの10指針、モデル間の整合性調整と形式・媒体の境界、6構築手順を確認。u0255-003ではmay serveの利用可能性を明示する最小修正を実施。'),
    (257, 260, '全62単位を英日個別照合。文献著者・年と第9章から第10章への移行、住宅事例の4種の入居資格基準、2週間の周期、表10.1の全数値・通貨・年齢条件、OM-1の問題・文脈・解決策を確認。時間不足と職員不足を原文それぞれに従って訳し、自動化と研修の因果上の区別を保持。'),
    (261, 264, '全97単位を英日個別照合。OM-2の6欄、組織図4部門と職種、主・副次プロセス、4タスクの順序、OM-3の知識集約性と重要度3/2/5/5、3知識資産を確認。residence assignmentのタスクと部門を区別。図表の全ラベル、五段階尺度の跨頁、OM-4の完結文を確認。'),
]
work['read_evidence'] = [
    {'pdf_pages': [start, end], 'ids': [u['id'] for u in all_units if start <= u['page'] <= end], 'finding': finding}
    for start, end, finding in read_groups
]

visual_checks = [
    (242, '図9.6', '電力事業者側の告知・評価・配分確定・スケジューリング・監視と、顧客側の選好・入札・実施・監視を結ぶ矢印を確認。'),
    (243, '図9.7', '不参加分岐、入札→評価→配分計算後の収束有無、次ラウンドまたは配分確定・提示の状態遷移を確認。'),
    (244, '図9.8', 'トランザクションを規定する6要素の放射状の構成を確認。型の下位型関係とは扱っていない。'),
    (245, '表9.2', 'CM-1の識別子／名称、情報オブジェクト、関与するエージェント、通信計画、制約、情報交換仕様の各欄と本文の跨頁接続を確認。'),
    (247, '表9.3', 'CM-2の送信者・受信者、情報項目のロール／形式／媒体、メッセージの通信タイプ／内容／参照、メッセージの制御の全項目を確認。'),
    (249, '表9.4', 'タスクの委任4種類、引受け4種類、純粋な情報交換4種類という表の分類と本文の7定義群を確認。意図・内容・コミットメントの区別を保持。'),
    (250, '図9.9', 'INFORM単独、ASK→REPLY、ORDER/AGREE→REPORT、REQUIRE/OFFERの2分岐、REQUEST/PROPOSEの3分岐の8パターンと排他的選択肢を確認。'),
    (251, '表9.5', '入札と途中の市場計算結果の双方向通信、基本版のオークション主催者＝電力事業者、通信障害の可能性、全入札価格一致という事後条件の例を確認。'),
    (252, '表9.6', 'BID-MESSAGE=PROPOSE、OPT-OUT-MESSAGE=REJECT-ta、AUCTION-DATA-MESSAGE=INFORM、NEXT-ROUND-MESSAGE=REQUEST、および4メッセージの送受信方向を確認。'),
    (253, '図9.10', 'WHILEの市場未収束条件、負荷管理への関心によるIF/ELSE、入札受信によるIF/ELSE、2つのSEND間の&、反復後のaward-taskを原画像で確認。コード本体を保持し自然言語部分の注記を確認。'),
    (254, '表9.7', 'Nielsenのヒューリスティック評価の10指針を順に確認。エラー予防は良好なエラーメッセージよりさらに望ましいという強調を保持。'),
    (256, '表9.8', '通信モデル構築の6手順の順序と条件付きの制御・内部構造仕様化を確認。本文でのモデル3層とトランザクション／メッセージの部分全体関係に一致。'),
    (259, '表10.1', '単身世帯の3年齢区分、各収入区間、家賃の未満／以上、通貨の大文字小文字を確認。22歳以下列の32,000–35,999と35,000–44,999は原表で重複している。'),
    (260, '表10.2', '問題2件、使命2件、外部要因4件、戦略3件、解決策の自動化と研修を原表で確認。'),
    (261, '表10.3', 'OM-2の6欄、既存の2資源と3種類の知識、文化と権力の3項目を確認。知識資産を知識モデルの3知識カテゴリに取り違えていない。'),
    (262, '図10.1', '組織階層の4部門と各職種を確認。policy department内のstatistical analystとstaff memberは別行、residence assignment内のdata entryとassignerも別行である。'),
    (263, '図10.2', '主プロセスの情報誌制作→データ入力→申請評価→住宅割当て、結果オブジェクトから情報誌制作と副次プロセスへの破線を確認。組織部門名とタスク名を区別。'),
    (264, '表10.4', '4タスクの実行者／場所／知識資産／集約性／重要度を全行照合。重要度は3・2・5・5。Data typist / automated telephone numberは原表どおりであり、電話番号を別の主体に置換していない。'),
]
work['visual_source_checks'] = [
    {'pdf_page': page, 'figure': figure, 'path': f'tmp/visual-verification/pdf/page-{page:04d}.png', 'finding': finding}
    for page, figure, finding in visual_checks
]

boundaries = [
    ('u0240-015', 'u0241-003', 'PDF240末はピーク負荷低減の分散的方法についての完結文。PDF241はエージェント間の具体的タスク分担の説明へ移る。最終版の電力事業者、顧客の選好、計算市場、Homebotsと接続。'),
    ('u0242-021', 'u0243-017', 'トランザクション4のスケジュール提示から5の実施結果データ受信へ、図9.7を挟んだ列挙が続く。番号4/5と送受信の方向を確認。'),
    ('u0244-016', 'u0245-018', '「中核ではない補助的な」＋「情報項目が、やり取りを容易にする役割を果たす場合もある）」と接続。括弧と中核／補助の区別を保持。'),
    ('u0245-020', 'u0246-003', '「データ文字列だけが」＋「2つのシステム間で交換される場合には」と接続。単純なケースに限る条件と、複合トランザクションへの対比を保持。'),
    ('u0246-008', 'u0247-022', '補助情報項目として規定する際に含める情報が、次頁の構文形式と媒体で完結する。CM-2表を挟む本文のつながりを確認。'),
    ('u0247-025', 'u0248-003', '窓を閉める依頼の例を「この文を」＋「考察してみると」と接続。複数メッセージへの分解を確認。'),
    ('u0248-009', 'u0249-021', '「ある」＋「メッセージの意図をタイプ付けするには」と接続し、意図=目的×コミットメントと3×4=12を保持。'),
    ('u0249-029', 'u0250-034', '原文のsep-/arateを個々のメッセージとして復元。「個々の」＋「メッセージを特徴付けるのに適しているだけではない」と自然に接続。'),
    ('u0251-019/u0252-041/u0252-042', 'u0253-003/u0253-004/u0253-005', '表9.6の制御欄が参照する図9.10の擬似コードへ接続。packet境界は文中分割ではない。4メッセージの識別子と原画像のコードが対応。'),
    ('u0253-014', 'u0254-005', '準備した会議における「まず」＋「知識技術者が発表し」と接続し、コメント・討議・議事録までを保つ。'),
    ('u0254-011', 'u0255-003', '「ここでは」＋「これらの問題は扱わず」と否定を跨頁で接続。続く文献への参照とNielsenの指針の例示を保持。'),
    ('u0255-005', 'u0255-006', '同頁の連続断片。通信モデルと他モデルの境界とつながりを扱う規則・指針という一文として接続。'),
    ('u0255-011', 'u0256-005', 'モデル間整合性の指針が、形式・媒体の所属基準から補助情報項目の導入判断へ続く。表9.8を本文リストに混ぜない。'),
    ('u0257-005', 'u0258-002/u0258-009', '第9章の文献注記は完結し、第10章の住宅割当て事例へ移る。通信モデルの本文を次章へ接続する未完文はない。'),
    ('u0258-011', 'u0259-026', '「この情報は、」＋「申請者が申請の方針を調整するために利用できる」と接続。指示対象は次号に載る主要数値の概要。'),
    ('u0259-032', 'u0260-012', '一方の問題を解決すれば他方も解決すると考えるのは自然、という推測を接続し、その想定が危険な理由を続ける。因果関係を無条件の事実として断定していない。'),
    ('u0261-021', 'u0262-014', '主プロセス第1手順の情報誌を制作・配布し、その周期の利用可能住宅と前周期結果を掲載する説明を接続。残り3手順の順序も保持。'),
    ('u0262-015/u0262-016', 'u0262-017', '指針10-1の2断片と独立した根拠文を確認。少なくとも2サブプロセスという条件を保持。'),
    ('u0262-018', 'u0263-013', '「UMLの」＋「アクティビティ図の記法」と接続。CommonKADSが固定記法を強制しないことと推奨標準の留保を保持。'),
    ('u0263-016', 'u0264-039', '原文five-/point scaleを「5」＋「段階の尺度」と復元。重要度の定性的な見積りであり、知識集約度そのものの尺度とは取り違えていない。'),
    ('u0264-042', 'u0265-003/u0265-004/u0265-034/u0265-035/u0265-036', 'PDF264末は知識管理活動と第4章参照の完結文。次頁のOM-4表とOM-5実現可能性の見出し・本文を隣接draftで確認。申請評価の自動化と職員研修という解決策の内容が接続し、文中の続きはない。'),
]
work['boundary_checks'] = [{'from': first, 'to': last, 'finding': finding} for first, last, finding in boundaries]
work['boundary_checks'][0].update({
    'adjacent_translation_path': 'translations/final/pp229-240.json',
    'adjacent_translation_hash': sha('translations/final/pp229-240.json'),
})
work['boundary_checks'][-1].update({
    'adjacent_translation_path': 'translations/draft/pp265-276.json',
    'adjacent_translation_hash': sha('translations/draft/pp265-276.json'),
})

before = draft_by_id['u0255-003']['ja']
after = before.replace('検査セッションで用いる、一連の評価基準として役立つ。', '検査セッションで、一連の評価基準として用いることができる。')
assert before != after
work['changes'] = [{
    'id': 'u0255-003',
    'field': 'ja',
    'issue': 'They may ... serve as a set of evaluation criteriaの利用可能性を明示するため、「役立つ」を「用いることができる」に修正し、前の「用いる」との重複を整理。評価基準として利用できるという原文の留保を保持。',
    'before': before,
    'after': after,
}]
work['confirmed_source_notes'] = [
    {'id': 'u0259-020', 'status': 'source_confirmed_and_noted', 'finding': '原表の35,000–44,999を独立に視認。直前の32,000–35,999との重複は原資料にあり、既存の注記と数値を維持。'},
    {'id': 'u0262-004', 'status': 'source_layout_confirmed', 'finding': 'statistical analystとstaff memberは別々の行の職種として確認。既存訳の改行と注記を維持。'},
    {'id': 'u0264-020', 'status': 'source_confirmed_and_noted', 'finding': '原表の実行者欄にData typist / automated telephone numberとあることを独立に視認。既存の電話受付番号という訳と注記を維持し、software等に改変しない。'},
]
work['status'] = 'complete'
work['unresolved'] = []
write('workflow/review_021_022_work.json', work)

reviewed_ids = [unit_id for group in work['read_evidence'] for unit_id in group['ids']]
assert len(reviewed_ids) == len(set(reviewed_ids)) == 456
assert set(reviewed_ids) == set(source_by_id)

for name in PACKETS:
    source = sources[name]
    target_ids = source['target_ids']
    target_set = set(target_ids)
    revised = copy.deepcopy(drafts[name])
    revised['stage'] = 'revised'
    revised['agent'] = AGENT
    rows = {t['id']: t for t in revised['translations']}
    changes = [change for change in work['changes'] if change['id'] in target_set]
    for change in changes:
        assert rows[change['id']][change['field']] == change['before']
        rows[change['id']][change['field']] = change['after']
    assert len(rows) == len(revised['translations']) == len(target_ids)
    assert list(rows) == target_ids
    assert all(rows[u]['ja'] for u in target_ids)
    protected = [u for u in source['units'] if u.get('protected')]
    assert all(rows[u['id']]['ja'] == u['en'] and rows[u['id']].get('preserved_reason') for u in protected)
    pages = [v['pdf_page'] for v in work['visual_source_checks'] if source['page_start'] <= v['pdf_page'] <= source['page_end']]
    revised['self_check'].update({
        'all_target_ids': True,
        'meaning_checked': True,
        'numbers_checked': True,
        'terminology_checked': True,
        'all_units_read_in_english_and_japanese': True,
        'source_review_unit_count': len(target_ids),
        'source_images_checked_pdf_pages': pages,
        'page_boundaries_checked': True,
        'protected_source_units_preserved_exactly': True,
        'protected_unit_count': len(protected),
        'scope': '独立担当が全対象を原文とdraftで個別対照し、修正後の変更箇所を原文と再照合。次段階の独立最終再校正は未実施。',
    })
    revised_path = 'translations/revised/' + name + '.json'
    write(revised_path, revised)
    def relevant_boundary(boundary):
        refs = boundary['from'] + '/' + boundary['to']
        return any(unit_id in refs for unit_id in target_set)
    packet_boundaries = [b for b in work['boundary_checks'] if relevant_boundary(b)]
    receipt = {
        'packet_id': name,
        'stage': 'source_review',
        'status': 'complete',
        'agent': AGENT,
        'source_hash': sha('corpus/packets/pages-' + name[2:] + '-compact.json'),
        'draft_hash': sha('translations/draft/' + name + '.json'),
        'revised_hash': sha(revised_path),
        'reviewed_ids': target_ids,
        'reviewed_unit_count': len(target_ids),
        'read_evidence': [g for g in work['read_evidence'] if any(unit_id in target_set for unit_id in g['ids'])],
        'changes': changes,
        'visual_source_checks': [v for v in work['visual_source_checks'] if source['page_start'] <= v['pdf_page'] <= source['page_end']],
        'boundary_checks': packet_boundaries,
        'boundaries': packet_boundaries,
        'confirmed_source_notes': [note for note in work['confirmed_source_notes'] if note['id'] in target_set],
        'unresolved': [],
        'checks': {
            'every_source_and_draft_unit_read': True,
            'meaning_conditions_negation_modality_checked': True,
            'numbers_units_references_checked': True,
            'type_hierarchy_and_functional_decomposition_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'figures_tables_and_code_notes_checked': True,
            'all_target_ids_once_no_empty_translation': True,
            'protected_units_preserved_exactly': True,
            'changes_reread_against_source': True,
        },
        'verification_note': '全対象IDを原文とdraftで実読・個別照合した。機械確認はID被覆、重複、空訳、保護対象の原文一致・保持理由、hashに限定。図表の原画像と前後の本文・隣接訳も確認した。原表固有の数値重複・行区切り・電話番号表記は原文どおり保持した。必要な修正以外はdraftの訳文・注記を変更していない。',
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    write('reviews/source/' + name + '.json', receipt)
    print(name, 'reviewed', len(target_ids), 'changes', len(changes), 'protected', len(protected), 'images', len(pages))
