import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_015_016'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def commit_packet(packet, edits, boundaries, visuals, anomalies):
    source_path = ROOT / 'corpus/packets' / ('pages-' + packet[2:] + '-compact.json')
    draft_path = ROOT / 'translations/draft' / (packet + '.json')
    revised_path = ROOT / 'translations/revised' / (packet + '.json')
    review_path = ROOT / 'reviews/source' / (packet + '.json')
    source, draft = read(source_path), read(draft_path)
    revised = copy.deepcopy(draft)
    revised['stage'] = 'revised'
    revised['agent'] = AGENT
    translations = {x['id']: x for x in revised['translations']}
    changes = []
    for unit_id, field, old, new, issue in edits:
        entry = translations[unit_id]
        before = copy.deepcopy(entry.get(field))
        if field == 'ja':
            assert old in entry[field], (unit_id, old)
            entry[field] = entry[field].replace(old, new, 1)
        else:
            entry[field] = new
        changes.append({'id': unit_id, 'field': field, 'issue': issue,
                        'before': before, 'after': copy.deepcopy(entry[field])})
    ids = [x['id'] for x in revised['translations']]
    assert ids == source['target_ids']
    assert len(ids) == len(set(ids))
    for unit in source['units']:
        item = translations[unit['id']]
        assert item['ja'] or (unit['en'] == '' and unit.get('protected'))
        if unit['kind'] == 'code' or unit.get('protected'):
            assert item['ja'] == unit['en'], unit['id']
            assert item.get('preserved_reason'), unit['id']
    revised['self_check'] = {
        'all_target_ids': True, 'meaning_checked': True,
        'numbers_checked': True, 'terminology_checked': True,
    }
    save(revised_path, revised)
    review = {
        'packet_id': packet, 'stage': 'source_review', 'status': 'complete',
        'agent': AGENT, 'source_hash': sha(source_path),
        'draft_hash': sha(draft_path), 'revised_hash': sha(revised_path),
        'reviewed_ids': ids, 'reviewed_unit_count': len(ids),
        'changes': changes, 'unresolved': [],
        'boundary_checks': boundaries, 'visual_source_checks': visuals,
        'confirmed_source_notes': anomalies,
        'checks': {
            'every_source_and_draft_unit_read': True,
            'meaning_conditions_negation_modality_checked': True,
            'numbers_units_references_checked': True,
            'type_hierarchy_and_functional_decomposition_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'figures_tables_and_code_notes_checked': True,
            'all_target_ids_once_no_empty_translation': True,
            'changes_reread_against_source': True,
        },
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    save(review_path, review)
    print(packet, 'reviewed', len(ids), 'changes', len(changes), 'unresolved', 0)


def packet_015():
    edits = [
        ('u0178-007', 'ja', '実体を二つの群に分け、それぞれの群の要素間に対応付けを作る。',
         '二つの実体群を考え、それぞれの群の要素間に対応付けを作る。',
         'two parties of entities are consideredは二群を考えることを述べる。単一集合を分割するという原文にない操作を除いた。'),
        ('u0178-011', 'ja', '納期のできるだけ近くでジョブを完了するために',
         'できるだけ納期に近い時点でジョブを完了するために',
         'as closely as possible to due datesが時間上の近さを指すことを明確にし、日本語を自然にした。'),
        ('u0179-006', 'ja', '作業単位が指定する資源型と型が等しくない資源を除外する。',
         '作業単位が指定する資源型と同等でない型の資源を除外する。',
         'equivalentの意味を「等しい」から「同等」に明確化し、資源型の同一性との混同を避けた。'),
    ]
    boundaries = [
        {'from': 'u0167-016', 'to': 'u0169-003', 'finding': 'pp157–168の隣接訳「最大化の対象を」と「構成要素『プロセッサ』のパラメータ『速度』とする選好」が接続し、最大化対象が速度であることを確認。間のPDF168は図6.16。'},
        {'from': 'u0171-031', 'to': 'u0172-003', 'finding': '一つ以上の論理式が制約ルールの前件をなす記述として接続。constructとexceededは原表記を示す既存注記を保持。'},
        {'from': 'u0172-009', 'to': 'u0172-013', 'finding': '表形式の分割単位を通読し、目標・典型例・用語・入力・出力の対応と主体／資源の区別を確認。'},
        {'from': 'u0176-014', 'to': 'u0177-019', 'finding': '基本行動集合が固定されない場合に、現在の技法では自動化が実現不可能である可能性が高いという条件・可能性を確認。'},
        {'from': 'u0178-012', 'to': 'u0179-006', 'finding': '資源型に関する制約、型の非同等性による除外、最小負荷の資源選択による均衡が接続。'},
        {'from': 'u0180-018', 'to': 'u0181-018', 'finding': '構築手法を実現し、主要反復ループ末尾に修復手法を組み込む記述として、pp181–192の隣接訳と接続。'},
    ]
    visuals = [
        {'pdf_page': 170, 'figure': '6.17', 'finding': '要求からハード／ソフト要求への操作化、設計の拡張・検証・問題点指摘・修正の入出力と全ラベルを確認。'},
        {'pdf_page': 171, 'figure': '6.18', 'finding': '設計要素の下位型が構成要素とパラメータであること、構成要素の集約、修正行動の関係クラス、三ルール型、多重度、属性の値型を確認。'},
        {'pdf_page': 172, 'finding': 'construct、exceeded、allocationsの重複と、割当ての一般的特徴の表形式での対応を確認。'},
        {'pdf_page': 174, 'figure': '6.19', 'finding': 'select-sub-set／select-subsetの不一致を原画像で確認。コード本文は変更せず、説明文字列の訳と既存注記を保持。'},
        {'pdf_page': 175, 'figure': '6.20', 'finding': '主体の部分集合選択、グループ化、資源選択における現在の配分の入力を確認。'},
        {'pdf_page': 177, 'figure': '6.21', 'finding': '計画の目標・構成知識による生成、制約による部分集合選択、選好による整列を全ラベルと照合。'},
        {'pdf_page': 179, 'figure': '6.22', 'finding': 'スケジューリングのコード、HAS-SOLUTION、false分岐、各自然言語文字列の別欄訳を確認。'},
        {'pdf_page': 180, 'figure': '6.23', 'finding': '候補作業単位・割当て先資源の二つの選択、割当て、検証、変更のデータ流と全ラベルを確認。'},
    ]
    for entry in visuals:
        entry['path'] = f"tmp/visual-verification/pdf/page-{entry['pdf_page']:04d}.png"
    anomalies = [
        {'id': 'u0171-030', 'status': 'source_confirmed_and_noted', 'finding': 'as a kind as a kindの重複は原PDFにも存在。意味を一度だけ訳し、既存注記を保持。'},
        {'id': 'u0172-003', 'status': 'source_confirmed_and_noted', 'finding': 'constructとexceededは原PDFどおり。constraintや不足への補正を行わず、既存注記と原語を保持。'},
        {'id': 'u0172-013', 'status': 'source_confirmed_and_noted', 'finding': 'allocationsの重複は原PDFにも存在。配分の集合という意味と既存注記を保持。'},
        {'id': 'u0174-004', 'status': 'source_confirmed_and_noted', 'finding': 'INFERENCES中のselect-sub-setと呼出し中のselect-subsetの綴り不一致は原PDFにも存在。コードと既存注記を保持。'},
    ]
    commit_packet('pp169-180', edits, boundaries, visuals, anomalies)


def packet_016():
    edits = [
        ('u0188-006', 'ja', '今まさに取り組もうとしている過程',
         '今まさに取り組んでいる過程',
         'you are now undertakingは現在進行中の活動を指すため、着手前の予定を表す訳を修正した。'),
        ('u0188-013', 'ja', '目に見える成果としては、次のものが得られるはずである。',
         '目に見える成果としては、次のものを得るべきである。',
         'The tangible results should beは活動で得るべき成果を指示するため、単なる予測を表す「はず」を修正した。'),
    ]
    boundaries = [
        {'from': 'u0180-018', 'to': 'u0181-018', 'finding': 'pp169–180の最新revisedと接続し、構築手法の実現と主ループ末尾の修復手法の組込みを確認。'},
        {'from': 'u0181-020', 'to': 'u0182-018', 'finding': 'スケジュールという実体がselect・modifyの各推論で使われる一文として接続。資源／作業単位の動的関連とジョブ／作業単位の集約関係を混同していない。'},
        {'from': 'u0184-009', 'to': 'u0185-003', 'finding': 'プロセスモデルの規定と必要に応じた代替案、90%のアプリケーションの90%の作業という目標を確認。'},
        {'from': 'u0185-010', 'to': 'u0186-012', 'finding': 'more or less completeがほぼ完全な知識インスタンス集合を指すよう接続。妥当性確認が肯定的な場合に限って知識ベース完成に時間をかけるというonly if条件を確認。'},
        {'from': 'u0186-013', 'to': 'u0187-003', 'finding': '三段階が相互に絡み合いうることを保ち、We now lookの頁跨ぎを自然に接続。'},
        {'from': 'u0187-014', 'to': 'u0188-003', 'finding': '理解が十分でない分野の潜在リスクを理由に詳細調査が必要となりうる記述として接続。'},
        {'from': 'u0191-015', 'to': 'u0192-003', 'finding': '領域固有の初期スキーマで概念・下位型・関係に言語要素を限定する指針と理由を確認。知識カテゴリの上下位型化はしていない。'},
        {'from': 'u0192-012', 'to': 'u0193-013', 'finding': '隣接最新draftの「知識モデルの仕様という点では、ブラックボックスである。」と接続。推論の入出力による仕様と内部手順の非記述を確認し、u0193-013維持の連絡も受領。'},
    ]
    visuals = [
        {'pdf_page': 181, 'figure': '6.24', 'finding': 'スケジュールによるジョブ／資源の保持、ジョブと作業単位の集約、資源と作業単位の動的関連を確認。図ラベルのpreferenceと本文のprecedenceの不一致を確認。'},
        {'pdf_page': 182, 'table': '6.3', 'finding': '六つのタスク型の組合せと説明の行対応、否定条件、入力／出力の接続を確認。'},
        {'pdf_page': 186, 'figure': '7.1', 'finding': '同定・仕様化・精緻化の各段階に属する活動、時間依存が典型的で絶対ではないというキャプション、型とインスタンスの区別を確認。'},
        {'pdf_page': 191, 'finding': 'domain domainの重複を原画像で確認。領域固有／手法固有の概念化を、型の階層ではなく領域スキーマの二部分として扱う本文を確認。'},
        {'pdf_page': 192, 'finding': 'ミドルアウト／ミドルインの定義、機能分解の最下位レベルとしての推論、指針7-12の必要十分条件、blackの頁末を確認。'},
        {'pdf_page': 193, 'figure': '7.2', 'context_only': True, 'finding': '前頁のblackに続くboxとその限定、入出力（静的・動的）だけによる推論結果の理解という説明を確認。図のタスク・推論構造・領域対応の方向も文脈として確認。'},
    ]
    for entry in visuals:
        entry['path'] = f"tmp/visual-verification/pdf/page-{entry['pdf_page']:04d}.png"
    anomalies = [
        {'id': 'u0181-009', 'status': 'source_confirmed_and_noted', 'finding': '図6.24のpreference constraintは原PDFにも存在し、同頁本文はunit precedence constraint。図は選好制約、本文は作業単位の先行制約として訳し、既存の不一致注記を保持。'},
        {'id': 'u0191-010', 'status': 'source_confirmed_and_noted', 'finding': 'domain domainの重複は原PDFにも存在。意味を一度だけ訳し、既存注記を保持。'},
    ]
    commit_packet('pp181-192', edits, boundaries, visuals, anomalies)


def update_boundary_references():
    for packet, checks in {
        'pp169-180': [('u0167-016', 'pp157-168'), ('u0180-018', 'pp181-192')],
        'pp181-192': [('u0180-018', 'pp169-180'), ('u0192-012', 'pp193-204')],
    }.items():
        path = ROOT / 'reviews/source' / (packet + '.json')
        review = read(path)
        for unit_id, neighbor in checks:
            boundary = next(b for b in review['boundary_checks'] if b['from'] == unit_id)
            for stage in ['final', 'revised', 'draft']:
                adjacent = ROOT / 'translations' / stage / (neighbor + '.json')
                if adjacent.exists():
                    boundary['adjacent_translation_path'] = str(adjacent.relative_to(ROOT))
                    boundary['adjacent_translation_hash'] = sha(adjacent)
                    break
        save(path, review)


def review_terms():
    proposal_path = ROOT / 'standards/proposals/draft_015_016_terms.json'
    proposals = read(proposal_path)
    # Each entry was checked against the complete source/draft reading, not inferred
    # solely from a term search. IDs below identify the defining evidence.
    judgments = [
        ('fix', 'domain_relation', ['u0169-010', 'u0170-024', 'u0171-005', 'u0172-004', 'u0172-006'],
         '本文では制約違反に対する設計変更の知識として用い、スキーマでは制約と修正行動集合を結ぶ複合関係として定義する。修正行動そのものとの区別を明確にした。',
         '構成設計で、制約違反が解消されるように設計をどのように変更するかを示す知識。領域スキーマでは、制約と適用可能な修正行動の集合を結ぶ複合関係として表す。'),
        ('fix action', 'domain_relation_class', ['u0169-012', 'u0171-007', 'u0172-004', 'u0172-006'],
         '行動と適用先の設計要素を結ぶ関係クラスという本文の定義と図6.18に一致する。制約と行動集合を結ぶfixとは区別する。', None),
        ('design element', 'domain_supertype', ['u0169-010', 'u0170-023', 'u0171-015', 'u0171-030', 'u0172-004'],
         '図6.18の三角矢印と本文がcomponent・parameterの上位型であることを明示する。下位型関係と構成要素の集約関係を混同していない。', None),
        ('calculation expression', 'rule_type', ['u0171-019', 'u0171-031'],
         '設計要素間の計算上の依存関係を表すルール型であり、図中の名称と本文中の識別子の保持方針が一致する。', None),
        ('constraint expression', 'rule_type', ['u0171-010', 'u0171-031', 'u0172-003'],
         '前件の一つ以上という数の条件を補い、ルールの結論を共通用語の後件で表した。原文constructとexceededの疑義は定義で訂正・補完せず、翻訳注記に保持する。',
         '設計要素に対する制約を記述するルール型。前件は設計要素に関する一つ以上の論理式からなり、後件は制約ラベルに関する式である。識別子constraint-expressionはコード等では保持する。'),
        ('preference expression', 'rule_type', ['u0171-014', 'u0171-020', 'u0172-003'],
         '本文のdesign elementとpreferenceの依存関係、Intel insideの前件例、および図6.18のdefines preferenceに一致する。', None),
        ('preference rating', 'domain_attribute', ['u0171-009', 'u0172-003'],
         '相対的重要性とアプリケーション固有の表現という本文の定義を採用。図6.18の値型はuniversalであり、数値尺度や段階数を固定する定義は加えない。',
         '選好の相対的な重要性を示す評点。具体的な表現はアプリケーションに固有であり、図6.18では値型がuniversalとされる。'),
        ('chronological backtracking', 'search_technique', ['u0170-024'],
         '修正策の知識が欠ける場合の代替技法という本文での用法に一致する。本文は具体的な探索手順を定義していないため、その手順は補足しない。', None),
        ('subject', 'assignment_domain_concept', ['u0172-009', 'u0172-011', 'u0172-012', 'u0173-006', 'u0174-003', 'u0175-003'],
         '資源を得る必要があるobjectという明示的定義に一致し、従業員と飛行機の両方を含める。行為主体としてのagentや文法の主語に限定していない。', None),
        ('resource', 'task_domain_concept', ['u0172-012', 'u0173-011', 'u0174-003', 'u0175-009', 'u0178-005', 'u0178-007', 'u0179-006', 'u0180-012', 'u0181-011'],
         '割当て節のobjectとスケジューリング節のagentの二つの文脈を明示しており、利用可能な時間範囲という特徴にも本文の根拠がある。', None),
        ('subject group', 'assignment_group', ['u0172-012', 'u0173-007', 'u0174-004', 'u0175-006'],
         '共同割当てを目的として作られることは原文ではusuallyであるため、通常という限定を復元。グループ化不要時に単一要素となる点も保持する。',
         '通常、まとめて一つの資源に割り当てるために作られる主体のグループ。グループ化が不要な場合などには、単一の主体からなることもある。'),
        ('allocation', 'assignment_relation', ['u0172-012', 'u0172-013', 'u0173-011', 'u0174-004', 'u0175-011', 'u0176-009', 'u0178-007', 'u0182-011'],
         '主体と資源の間の関係という定義を採用。ただしassignmentはタスク型名だけでなく個々の割当てにも用いられるため、常にタスク全体を表すという元提案の限定を修正した。',
         '割当てタスクでは、主体と資源の間に作られる関係を指す。タスク型名assignment（割当て）との対比では、その結果や現在の対応関係を「配分」とする。assignmentが個々の割当てを指す用法もある。'),
        ('job', 'scheduling_domain_concept', ['u0177-022', 'u0177-023', 'u0178-004', 'u0179-003', 'u0180-003', 'u0181-020'],
         '作業単位の時間的系列という用語定義に一致する。定義本文は要素数の下限を定めていないため、必ず複数であるとの限定を除いた。',
         'スケジューリングにおいて、作業単位をあらかじめ定められた時間的順序でまとめたもの。'),
        ('unit', 'scheduling_domain_concept', ['u0177-022', 'u0177-023', 'u0178-005', 'u0178-006', 'u0179-007', 'u0180-015', 'u0181-020'],
         'ある資源で実行する活動という定義、開始・終了時刻を定める出力、ジョブの集約対象であることのすべてが本文に明示される。', None),
        ('candidate unit', 'dynamic_role', ['u0178-011', 'u0179-004', 'u0180-009'],
         '次の割当てのために選択した活動というコード内の定義、および本文の単一作業単位選択に一致する。', None),
        ('target resource', 'dynamic_role', ['u0178-012', 'u0179-004', 'u0179-007', 'u0180-012'],
         '選択した作業単位の割当て先という本文とコードの定義に一致し、資源全体の集合とは区別される。', None),
        ('resource capacity constraint', 'scheduling_constraint', ['u0179-007', 'u0181-016', 'u0181-020'],
         '同時に処理できる作業単位数の上限を守る条件として本文が定義する。図6.24では資源と作業単位の動的関連に課す制約である。', None),
        ('unit precedence constraint', 'scheduling_constraint', ['u0179-007', 'u0181-020'],
         'あらかじめ定めた時間順を守る制約という両頁本文に一致する。PDF181の原図ラベルpreference constraintは不一致のまま注記しており、この用語の根拠は同頁本文である。', None),
        ('constructive method', 'scheduling_method_type', ['u0180-017', 'u0180-018', 'u0181-018', 'u0181-019'],
         '有効な部分スケジュールを増分的に拡張し、完成またはバックトラッキングまで進めるという原文に一致する。知識モデル構築一般の活動名とは区別する。', None),
        ('repair method', 'scheduling_method_type', ['u0180-017', 'u0181-018', 'u0181-019'],
         '完全だが欠陥を含みうる割当て集合の反復変更という定義、および不安定な環境での局所修復という説明に一致する。', None),
        ('release-date', 'scheduling_attribute', ['u0181-005'],
         '図6.24のjob属性と値型timeを原画像で確認。本文はこの属性の詳細な時刻意味を定義していないため、最早時刻などの追加条件は設けない。', None),
        ('due-date', 'scheduling_attribute', ['u0178-011', 'u0181-005'],
         '納期にできるだけ近くジョブを完了するという選択例と、図6.24のjob属性に一致する。原文が定めていない絶対的な締切制約には限定しない。', None),
        ('interpretation model', 'task_template_alias', ['u0183-010'],
         '専門家の言語データの解釈を導くことに由来するタスクテンプレートの別称という説明に一致する。別のモデルカテゴリとして追加しない。', None),
        ('guideline', 'modelling_guidance', ['u0184-004', 'u0184-006', 'u0184-008', 'u0185-003', 'u0187-003', 'u0188-004', 'u0189-007', 'u0190-016', 'u0191-006', 'u0192-009'],
         '実務で有効性の示された進め方を導くものであり、唯一の解や経路を保証しないという第7章冒頭の説明に一致する。', None),
        ('domain familiarization', 'knowledge_identification_activity', ['u0186-005', 'u0187-010', 'u0187-014', 'u0188-003', 'u0188-014', 'u0188-016', 'u0188-017'],
         '資料・用語・シナリオを調べて全体的理解を得る活動という説明に一致する。本格的な領域専門家になることとの区別を保持している。', None),
        ('knowledge item', 'knowledge_identification_construct', ['u0185-008', 'u0187-006', 'u0187-007', 'u0187-008', 'u0187-011'],
         '知識項目の一覧から情報源を調べるのであり、情報源の一覧で知識項目を特定するという元提案の関係を修正した。組織モデルとTM-2という本文の出発点を明示した。',
         '組織モデルやワークシートTM-2などで記述される、対象タスクに関わる知識の項目。知識の同定では、知識モデルの仕様化に利用できるよう、その内容と情報源を調査・整理する。'),
        ('domain-specific conceptualization', 'domain_schema_part', ['u0191-008', 'u0191-009', 'u0191-011', 'u0192-003', 'u0192-004'],
         '領域で直接認識でき、特定のタスク手法に独立な構造を記述するという説明に一致する。手法固有の概念化との関係はスキーマの部分の区別であり、上下位型関係ではない。', None),
        ('method-specific conceptualization', 'domain_schema_part', ['u0191-008', 'u0191-010'],
         '特定問題を特定方法で解くため導入する領域構成要素という説明に一致する。因果ネットワークのルール型が例であり、一般の領域型定義と役割を混同していない。', None),
        ('annotated inference structure', 'inference_structure_representation', ['u0190-018', 'u0190-019', 'u0190-020'],
         '汎用図に領域の例を追加してテンプレートとの適合を検討するという定義に一致する。単なる注釈文書一般として扱わない。', None),
        ('middle-out', 'knowledge_specification_approach', ['u0192-007', 'u0192-009'],
         '推論知識からタスク／領域知識を完成させる方向と、必要な詳細さの推論構造を既存テンプレートが備えるという適用条件を保持している。', None),
        ('middle-in', 'knowledge_specification_approach', ['u0192-008', 'u0192-009'],
         '並行する分解と精緻化の目的をより明確にし、手法の連続適用と領域知識に関する前提への対応を明記した。推論は機能分解の末端であり、知識型の下位型ではない。',
         'タスク手法を順次適用してタスクを分解し、それと並行して、手法が置く領域知識上の前提に対応するよう領域知識を精緻化するアプローチ。両者が推論―領域対応付けを介して合流すると、機能分解の末端である推論が同定される。テンプレートの粒度が粗すぎる場合に必要となる。'),
        ('repository', 'reuse_resource_collection', ['u0190-010'],
         '第6章から参照されるタスクテンプレートの所在を意味する。ソースコードの版管理システムに限定する根拠はなく、元提案の用法説明は適切である。', None),
    ]
    assert [j[0] for j in judgments] == [p['en'] for p in proposals]
    units = {}
    source_hashes = {}
    for packet in ['pp169-180', 'pp181-192']:
        path = ROOT / 'corpus/packets' / ('pages-' + packet[2:] + '-compact.json')
        data = read(path)
        units.update({u['id']: u for u in data['units']})
        source_hashes[packet] = sha(path)
    terms = []
    for proposal, judgment in zip(proposals, judgments):
        name, category, source_ids, reason, revised_definition = judgment
        assert all(unit_id in units for unit_id in source_ids), name
        item = copy.deepcopy(proposal)
        item['conceptual_category'] = category
        item['source_unit_ids'] = source_ids
        item['review_reason'] = reason
        item['translation_decision'] = 'retain_draft_ja'
        item['decision'] = 'accept_with_definition_revision' if revised_definition else 'accept'
        if revised_definition:
            item['original_definition_ja'] = item['definition_ja']
            item['definition_ja'] = revised_definition
        if name == 'preference rating':
            item['source_pdf_pages'] = [171, 172]
        if name == 'unit precedence constraint':
            item['source_note'] = 'PDF181の根拠は本文u0181-020。図のu0181-009はpreference constraintという異なる原表記を保持。'
        terms.append(item)
    result = {
        'agent': AGENT, 'status': 'independently_reviewed',
        'basis': '凍結されたPDF169–192のcompact原文と全360翻訳単位を全件実読照合。図6.17–6.24、表6.3、図7.1、疑義のある本文と前後contextを原PDF画像でも確認した。',
        'proposal_hash': sha(proposal_path), 'source_hashes': source_hashes,
        'terms': terms,
        'summary': {
            'proposed_terms': len(proposals), 'accepted_terms': len(terms),
            'rejected_terms': 0, 'ja_changes': 0,
            'definition_revisions': sum(t['decision'] != 'accept' for t in terms),
            'existing_glossary_changed': False,
        },
        'contextual_decisions': [
            'design elementはcomponent・parameterの上位型である一方、ジョブと作業単位、構成要素と部分構成要素は集約関係である。',
            'allocationは結果の関係を表すが、assignmentも個々の割当てに使われるため、語の違いだけでタスク全体／結果を絶対区分しない。',
            'unit precedence constraintは先行制約。図6.24のpreference constraintは原書の不一致として注記し、語彙統一のために原文やラベルを書き換えない。',
            '領域固有／手法固有の概念化は領域スキーマの部分の区別。middle-in／middle-outは知識仕様化の進め方であり、知識カテゴリの型階層ではない。',
        ],
        'source_anomaly_policy': 'as a kind as a kind、construct、exceeded、allocationsの重複、select-sub-set／select-subset、preference／precedence、domain domainを原画像で確認。原資料とコードは変更せず、既存の疑義注記を保持した。',
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    save(ROOT / 'standards/proposals/review_015_016_terms.json', result)
    print('terms', result['summary'])


if __name__ == '__main__':
    import sys
    if sys.argv[1] == '015':
        packet_015()
    if sys.argv[1] == '016':
        packet_016()
        update_boundary_references()
    if sys.argv[1] == 'terms':
        review_terms()
