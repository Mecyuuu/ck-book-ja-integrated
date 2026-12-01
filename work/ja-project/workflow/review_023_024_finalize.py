import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path('/workspace/scratch/9e35fba136f5/work/ja-project')
AGENT = '/root/review_023_024'
PACKETS = ['pp265-276', 'pp277-288']
EXPECTED = {
    'pp265-276': ('9e6ab01fbb27d04cbd36b735f75d6ab2cc83973cecd5abbce9f0e05c88e3f93c', 'f7b692a60ba068ab7388ebc91baba6539c3ebd4d40aded04e56677c3fb9158bc'),
    'pp277-288': ('0cffeab3b978e3479dd857038b9dfc8fac04200939ff43a1dcfc086776f402fa', '553ba7ac5966872a5b7c488dbcc0a7808ddffa76e5a82480eb568782b553cfbe'),
}

def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()

def read(path):
    return json.loads((ROOT / path).read_text())

def write(path, obj):
    (ROOT / path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')

data = {}
changes = {p: [] for p in PACKETS}
for packet in PACKETS:
    assert digest(f'corpus/packets/pages-{packet[2:]}-compact.json') == EXPECTED[packet][0]
    assert digest(f'translations/draft/{packet}.json') == EXPECTED[packet][1]
    data[packet] = read(f'translations/draft/{packet}.json')

def change(packet, unit_id, field, after, issue):
    unit = next(u for u in data[packet]['translations'] if u['id'] == unit_id)
    before = copy.deepcopy(unit.get(field))
    assert before != after, (unit_id, field)
    unit[field] = after
    changes[packet].append({'id': unit_id, 'field': field, 'issue': issue, 'before': before, 'after': copy.deepcopy(after)})

def replace(packet, unit_id, field, old, new, issue):
    unit = next(u for u in data[packet]['translations'] if u['id'] == unit_id)
    value = unit[field]
    if isinstance(value, list):
        assert any(old in x for x in value)
        after = [x.replace(old, new) for x in value]
    else:
        assert old in value
        after = value.replace(old, new)
    change(packet, unit_id, field, after, issue)

for unit_id in ['u0265-027', 'u0270-014']:
    replace('pp265-276', unit_id, 'ja', '緊急性に関するルール', '緊急案件のルール',
            'urgency rulesは緊急案件に適用する知識資産であり、直前の同章u0261-014・u0264-035と同じ採用語に統一した。緊急性の判定だけに関するルールと読まれないようにする。')
replace('pp265-276', 'u0274-005', 'ja', 'boolean（真理値）', 'boolean（真理値型）',
        'booleanは属性の値型を表すため、真理値そのものと区別して「真理値型」とした。同じ図式仕様のu0275-004と統一。原識別子は保持。')

requirement_issue = ('第6章の同一テンプレートの領域型requirement（図6.7、u0154-012）の確定訳「要求」と用語集requirement=要求に統一。'
                     '本文がresidence-requirementをその領域固有版と明記しているため、同じ概念を「要件」へ訳し分けない。形式仕様と識別子は変更しない。')
requirement_fields = {
    'u0277-004': 'notes', 'u0277-013': 'ja', 'u0279-007': 'ja', 'u0279-010': 'ja',
    'u0280-004': 'ja', 'u0280-020': 'ja', 'u0281-005': 'notes', 'u0281-009': 'ja',
    'u0282-005': 'ja', 'u0283-004': 'notes', 'u0284-004': 'notes', 'u0284-009': 'notes',
    'u0285-011': 'ja',
}
for unit_id, field in requirement_fields.items():
    replace('pp277-288', unit_id, field, '要件', '要求', requirement_issue)
replace('pp277-288', 'u0277-011', 'ja', 'case-datum（ケースデータ）', 'case-datum（ケースデータ項目）',
        'case-datumは汎用領域スキーマの個々のデータ項目を表す概念。参照先の図6.7（u0154-005・006）の確定訳「ケースデータ項目」に統一した。')
change('pp277-288', 'u0277-011', 'preserved_reason',
       '汎用スキーマの概念case-datum、領域概念residence・applicant、関係residence-applicationの識別子を保持し、日本語の意味を併記。',
       'この単位のcase-datumは知識ロールではなくスキーマの概念であるため、保持理由の対象カテゴリを明確にした。')
replace('pp277-288', 'u0282-004', 'ja', '新しい抽象化済みのケースデータを', '新しい抽象化済みのケースデータ項目を',
        '原文のa new abstracted case datumは一つの新しいデータ項目を指す。入力のcase dataと区別し、case-datumの採用語にも合わせた。')
replace('pp277-288', 'u0282-012', 'ja', '領域知識の構成概念', '領域知識の構成要素',
        'domain-knowledge constructsは、直後に例示される関係residence-applicationやルール型などを含む。概念という一構成要素に限定される印象を避けて「構成要素」とした。')

worksheet_labels = {
    'pp265-276': {
        'OM-4': ['u0265-004', 'u0265-034'],
        'OM-5': ['u0265-035', 'u0266-004', 'u0266-013'],
        'OM-1・OM-5': ['u0265-036'],
        'TM-1': ['u0266-016', 'u0266-017', 'u0267-004', 'u0267-025'],
        'TM-2': ['u0267-027', 'u0267-028', 'u0269-004', 'u0269-045'],
        'AM-1': ['u0270-004', 'u0270-019', 'u0270-021'],
        'OTA-1': ['u0270-023', 'u0271-004', 'u0271-013'],
    },
    'pp277-288': {'CM-1': ['u0286-004', 'u0286-017', 'u0286-019', 'u0286-032', 'u0286-038']},
}
for packet, labels in worksheet_labels.items():
    for label, unit_ids in labels.items():
        for unit_id in unit_ids:
            change(packet, unit_id, 'preserved_reason',
                   f'{label}はワークシートの識別子として原綴りを保持。',
                   '原綴りを保持したワークシート識別子の保持理由が未記録だったため、共通規則5に従って補った。訳文は変更していない。')
change('pp265-276', 'u0266-015', 'preserved_reason',
       'OM-1はワークシートの識別子、TMはタスクモデルの略称として原綴りを保持。',
       'ワークシート識別子とモデルの略称の保持理由が未記録だったため補った。訳文と既存notesは変更していない。')

VISUALS = {
    265: ('表10.5', '知識資産3行と保有者・使用タスク・形態・場所・時期・品質の各列を確認。電子化の矢印は評価基準の形態欄、品質問題は緊急案件のルールの行に属する。'),
    266: ('表10.6', '$150,000、年$10,000、3人未満、2人、正味1人の数値と、事業・技術・プロジェクトの実現可能性の区分を確認。is this domainなど原書表記の注記を維持。'),
    267: ('表10.7', 'タスク3の入出力、先行タスク1・2と後続タスク4、95%と数秒の条件を確認。本文末formal and/orはPDF269へ続き、PDF268の二図を本文の続きとして誤接続しない。'),
    268: ('図10.3・10.4', '評価と割当ての各処理、申請データ・有効な申請・空き住宅のフローを確認。状態図のincorrect／not eligibleは破棄へ、eligibleは後続処理へ向かう。'),
    269: ('表10.8', '形式的・厳密、専門性、変化の速さ、紙、形態制限のXの位置を確認。ボトルネックのXは変化の速さと形態制限にある。course-grainedの原記載も確認。'),
    270: ('表10.9', '割当て担当者のタスク3・4、データベース・優先順位計算プログラム・賃貸住宅管理機関との通信、三知識資産と責任欄を確認。主業務プロセスは入出力や型階層を意味しない。'),
    271: ('表10.10', '新ソフトウェアエージェントと新しい人間の職務ロールの二つの変更、作業配分と再訓練の計画を確認。though interviewsの原書表記を維持。'),
    273: ('図10.5', 'evaluateの出力norm valueがmatchの入力となり、matchがdecisionを出すことを確認。網掛けのケース固有規準はevaluateへの追加の入力である。NOMINALの仕様も確認。'),
    274: ('図10.6', 'residence／applicantとその関係residence application、関係の属性application-dateを確認。starter系の二つの列挙は別属性である。本文が言及する端点の多重度数字は原図で確認できず、既注記を維持。'),
    275: ('図10.7', 'residence criterionを上位型とする四つの下位型を確認。これは部分全体関係やタスク分解ではない。booleanはtruth-value属性の値型である。'),
    276: ('図10.8', 'タスク→タスク手法→二つのサブタスク→タスク手法→推論という機能分解を確認。原図のtroughの表記を維持。本文のdescribedの改頁接続と下線部の断片順を確認。'),
    277: ('図10.9', 'TASKとTASK-METHODの全仕様、asses-residence-applicationの原綴り、abstract-caseからmatch-caseへの順次制御を確認。下部本文の006→007→008→009の順を確認。'),
    278: ('図10.10', '前件から後件への矢印、前件1+・後件1、has-abstraction、図内の形式仕様を確認。末尾The statementは次頁の形式仕様を指す。'),
    279: ('本文・ルール例', '前件の式数1+、比較演算子6種、28000未満・545未満のルールを確認。incomeという属性パスは原書どおり。領域スキーマの文は次頁へ続く。'),
    280: ('図10.11', '住宅への申請→基準→決定のルール型と、抽象化の自己対応、3か所の1+を確認。図6.7の参照はこのページの本文に存在する。'),
    281: ('図10.12', '二知識ベースの全コードとサンプルコメントを確認。applicant-abstraction、multi-person、residence.description.rentは原書由来であり、そのまま保持する。'),
    282: ('推論知識本文', 'abstract／specify／select／evaluate／matchの5推論を確認。correct household typeは原書の表記である。全規準真の場合のみeligible、一つでも偽ならnot-eligibleという条件を確認。'),
    283: ('図10.13・下線部本文', '抽象化と評価の二推論の全形式仕様を確認。下部本文のmeasurement-systemは原書の表記であり、図10.14と不一致。下線を含む行の視覚的順序は010→008→009。'),
    284: ('図10.14', '動的ロール5件・静的ロール2件の対応付けを確認。normとnorm-valueは同一のresidence-criterionへ対応し、抽象化知識はsystem-descriptionを参照する。'),
    285: ('図10.15', '開始→申請評価→ケースデータ待ち→申請評価の往復と、評価終了後の決定報告を確認。通信計画と推論構造を区別する。'),
    286: ('表10.11・10.12', '命令型の申請評価と質問・回答型のデータ取得、担当エージェントと制約を確認。表の後の本文はPDF285末のapplying forへ接続する。'),
    288: ('第11章の要点・導入', '設計の四段階、構造保存型設計、知識・通信モデルが与える要求を確認。budget, software. and hardware constraintsの原ピリオドを確認。'),
}

BOUNDARIES = {
    'pp265-276': [
        {'from': 'u0264-042', 'to': 'u0265-034', 'finding': '前頁はOM-4の説明の完結段落。PDF265上部の表10.5がそのワークシートを提示し、その後10.3.4へ移る。本文の途切れを補う必要はない。', 'adjacent_translation_path': 'translations/draft/pp253-264.json', 'adjacent_translation_hash': digest('translations/draft/pp253-264.json')},
        {'from': 'u0267-028', 'to': 'u0269-046', 'finding': 'formal and/or＋rigorousが一つの述語を成す。PDF268の図10.3・10.4とPDF269の表10.8を挟む本文接続であり、訳文の「形式的であるか、」＋「厳密であるか、またはその両方であり、」により包括的なand/orを保持。'},
        {'from': 'u0272-009', 'to': 'u0273-023', 'finding': '以下の値型仕様という予告の対象は、次頁の図10.5の後に置かれるhousehold-type-valueのコード。図10.5のラベルへ誤接続しない。'},
        {'from': 'u0273-025', 'to': 'u0274-010', 'finding': '関係線の端点の数字が関係の多重度を定める、という一文を接続。申請者は高々2住宅、住宅への申請人数は任意という数量を保持。原図に数字がないことは注記で明示。'},
        {'from': 'u0275-014', 'to': 'u0276-020', 'finding': 'de-＋scribedをdescribedとして復元し、入力と出力も領域から独立した語彙で記述する、という文として接続。元ページへの訳文の帰属は移動していない。'},
        {'from': 'u0276-020', 'to': 'u0276-022', 'via': ['u0276-021'], 'finding': 'case-descriptionをresidence-applicationの代わりに用いるという対比と、タスク手法が推論過程を二段階に構造化するという次の文を、それぞれ正しく接続。'},
        {'from': 'u0276-024', 'to': 'u0277-003', 'finding': '二段階の説明は完結し、次頁の最上位タスク仕様へ進む。276のabstract／matchと277の二サブタスク、入力・中間ロール・決定が対応する。', 'adjacent_translation_path': 'translations/draft/pp277-288.json', 'adjacent_translation_hash': EXPECTED['pp277-288'][1]},
    ],
    'pp277-288': [
        {'from': 'u0276-024', 'to': 'u0277-003', 'finding': '前頁の抽象化・照合の二段階を、図10.9で二つのサブタスクとして形式化する。本文の途中で切れた文はない。', 'adjacent_translation_path': 'translations/draft/pp265-276.json', 'adjacent_translation_hash': EXPECTED['pp265-276'][1]},
        {'from': 'u0277-006', 'to': 'u0277-009', 'via': ['u0277-007', 'u0277-008'], 'finding': 'sub-＋tasksの復元と、下線付きabstracted-caseにより分かれた断片を006→007→008→009で読む。二サブタスクの順次実行と、中間ロールの導入という二文を維持。'},
        {'from': 'u0278-014', 'to': 'u0279-004', 'via': ['u0279-003'], 'finding': '追加の改頁接続を確認。末尾The statementは次頁冒頭のANTECEDENT／CARDINALITYコードを指し、続く本文がその意味を説明する。日本語の「次の記述は、」→仕様→「抽象化のルール型において…意味する」が接続。'},
        {'from': 'u0279-005', 'to': 'u0279-006', 'finding': '元のcontinuation metadataどおり、数値属性の場合の標準比較演算子6種へ接続。'},
        {'from': 'u0279-012', 'to': 'u0280-016', 'finding': 'default assessment domain＋schema shown in Figure 6.7を一文として接続。図6.7参照は原文どおりPDF280の訳に保持。'},
        {'from': 'u0282-012', 'to': 'u0282-013', 'finding': '下線付きcase-description周辺で分かれた文を接続し、そのロールの対応先が領域知識の関係residence-applicationであることを保持。'},
        {'from': 'u0282-013', 'to': 'u0283-006', 'finding': '静的ロールabstraction-knowledgeの領域対応付けがresidence-abstractionであるという一文を接続。格納知識ベースの原書内不一致は既注記で保持。'},
        {'from': 'u0283-007', 'to': 'u0283-011', 'via': ['u0283-010', 'u0283-008', 'u0283-009'], 'finding': 'Note-＋worthyを復元し、下線装飾の行を原画像の010→008→009で接続する。二ロールが同じ領域型へ対応する一文となる。表示用読順提案の独立承認は別レポートに記録。'},
        {'from': 'u0285-016', 'to': 'u0286-033', 'finding': 'the residence she is＋applying forを接続。申請者と申請対象住宅の情報が必要という目的を保持し、その取得が第2のトランザクションを生む。'},
        {'from': 'u0286-038', 'to': 'u0287-003', 'finding': '二つのCM-1ワークシートを参照する完結文の後に、章全体のまとめが続く。'},
        {'from': 'u0287-003', 'to': 'u0288-001', 'finding': '第10章のまとめは完結。PDF288から第11章の設計の説明へ移り、連続文として結合しない。'},
        {'from': 'u0288-009', 'to': 'u0289-025', 'finding': '導入段落は完結しており、次頁ではソフトウェアの世界へ視点を移す説明が始まる。設計への要求、ソフトウェアの内部構成、知識・通信モデルの位置付けが隣接訳と整合。', 'adjacent_translation_path': 'translations/draft/pp289-300.json', 'adjacent_translation_hash': digest('translations/draft/pp289-300.json')},
    ],
}

SOURCE_NOTES = {
    'pp265-276': [
        {'ids': ['u0266-010', 'u0266-015', 'u0269-046', 'u0271-010'], 'status': 'source_typography_confirmed', 'finding': 'is this domain、in the this task、course-grained、though interviewsは原書の表記。本文は文脈に即して訳し、既注記を維持した。'},
        {'id': 'u0274-010', 'status': 'source_discrepancy_preserved', 'finding': '原図10.6には本文で参照する端点の数字を確認できない。図へ数値を加えず、本文の数量と既注記を保持。'},
        {'id': 'u0276-005', 'status': 'source_typography_confirmed', 'finding': '原図のassess trough abstract & matchはこの綴り。意味はthroughの文脈で訳し、原綴りの注記を維持。'},
    ],
    'pp277-288': [
        {'id': 'u0277-003', 'status': 'source_variant_preserved', 'finding': 'DOMAIN-NAMEのasses-residence-applicationは原画像で確認。本文のASSESS-RESIDENCE-APPLICATIONに統一しない。'},
        {'id': 'u0279-009', 'status': 'source_variant_preserved', 'finding': 'incomeという属性名を原画像で確認。図10.6のgross-yearly-incomeへ変更しない。'},
        {'ids': ['u0281-003', 'u0281-004', 'u0281-006'], 'status': 'source_variant_preserved', 'finding': 'applicant-abstraction、multi-person、residence.description.rentは原画像で確認。residence-abstraction、multiple-persons、residence.rentへ正規化しない。'},
        {'id': 'u0282-005', 'status': 'source_variant_preserved', 'finding': 'correct household typeは原画像で確認。図10.7のcorrect household sizeと異なるという注記を維持。'},
        {'id': 'u0283-006', 'status': 'source_discrepancy_preserved', 'finding': '本文はmeasurement-systemと記載し、図10.12・10.14のsystem-descriptionと不一致。原文を補正せず、既注記を維持。'},
        {'id': 'u0288-009', 'status': 'source_typography_confirmed', 'finding': '列挙中のsoftware.のピリオドを原画像で確認。日本語では列挙として訳し、既注記を維持。'},
    ],
}

state = {'agent': AGENT, 'status': 'changes_ready_for_reread', 'packets': {}}
read_chunks = [(265, 268, '544789'), (269, 272, '68d81b'), (273, 276, '519621'),
               (277, 280, 'beda3e'), (281, 284, '8b7458'), (285, 288, '463dc5')]
for packet in PACKETS:
    source = read(f'corpus/packets/pages-{packet[2:]}-compact.json')
    targets = source['target_ids']
    output = data[packet]
    output['stage'] = 'revised'
    output['agent'] = AGENT
    output['self_check'] = {
        'all_target_ids': True, 'meaning_checked': True, 'numbers_checked': True,
        'terminology_checked': True, 'checked_by': AGENT,
        'method': '全対象の原文・draft・notesを個別に実読照合し、前後context、既存近隣訳、関連する第6章の確定訳、原図を確認。独立source reviewを反映した段階であり、最終再校正は別工程。',
    }
    assert [u['id'] for u in output['translations']] == targets
    assert len(targets) == len(set(targets))
    by_id = {u['id']: u for u in output['translations']}
    for src in source['units']:
        target = by_id[src['id']]
        assert target['ja'] or (src.get('protected') and not src['en'])
        if src.get('protected') or src['kind'] in ('code', 'code_comment') or src['id'] == 'u0278-009':
            assert target['ja'] == src['en'], src['id']
            assert target.get('preserved_reason'), src['id']
        if target['ja'] == src['en']:
            assert target.get('preserved_reason'), src['id']
    write(f'translations/revised/{packet}.json', output)
    receipt = {
        'packet_id': packet, 'stage': 'source_review', 'status': 'awaiting_changes_reread',
        'agent': AGENT, 'source_hash': EXPECTED[packet][0], 'draft_hash': EXPECTED[packet][1],
        'revised_hash': digest(f'translations/revised/{packet}.json'),
        'reviewed_ids': targets, 'reviewed_unit_count': len(targets),
        'read_evidence': [
            {'pdf_pages': [start, end], 'tool_chunk_id': chunk,
             'ids': [u['id'] for u in source['units'] if start <= u['page'] <= end],
             'method': '英語原文とdraftの日本語全文・保持理由・notesを同時に表示し、各単位を個別に実読対照した。'}
            for start, end, chunk in read_chunks if source['page_start'] <= start <= source['page_end']
        ],
        'changes': changes[packet], 'boundary_checks': BOUNDARIES[packet],
        'visual_source_checks': [
            {'pdf_page': page, 'figure': title, 'path': f'tmp/visual-verification/pdf/page-{page:04d}.png', 'finding': finding}
            for page, (title, finding) in VISUALS.items() if source['page_start'] <= page <= source['page_end']
        ],
        'confirmed_source_notes': SOURCE_NOTES[packet], 'unresolved': [],
        'context_checks': {
            'file': f'workflow/context/{packet}.json', 'hash': digest(f'workflow/context/{packet}.json'),
            'before_and_after_read': True,
            'prior_template_translation': 'translations/final/pp145-156.json',
            'prior_template_translation_hash': digest('translations/final/pp145-156.json'),
        },
        'checks': {
            'every_source_and_draft_unit_read': True,
            'meaning_conditions_negation_modality_checked': True,
            'numbers_units_references_checked': True,
            'type_hierarchy_and_functional_decomposition_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'figures_tables_and_code_notes_checked': True,
            'all_target_ids_once_no_empty_translation': True,
            'all_protected_and_code_source_exact': True,
            'changes_reread_against_source': False,
        },
        'verification_note': 'reviewed_idsは全対象の原文とdraftを実読した記録。ID、空訳、hash、保護コード一致の機械検査を意味の正しさの保証として扱わない。原書由来の不一致は補正せず、注記付きで保持。',
    }
    if packet == 'pp277-288':
        receipt['display_order_review'] = 'reviews/source/reading-order-p0283-flow-005.json'
    state['packets'][packet] = receipt

order = {
    'item_id': 'p0283-flow-005', 'stage': 'independent_source_reading_order_review',
    'status': 'approved', 'agent': AGENT,
    'proposal_file': 'workflow/reading-order-proposals.json',
    'proposal_hash': digest('workflow/reading-order-proposals.json'),
    'source_hash': EXPECTED['pp277-288'][0],
    'pdf_page': 283, 'image_path': '/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf/page-0283.png',
    'original_unit_order': ['u0283-008', 'u0283-009', 'u0283-010'],
    'approved_unit_order': ['u0283-010', 'u0283-008', 'u0283-009'],
    'full_sentence_order': ['u0283-007', 'u0283-010', 'u0283-008', 'u0283-009', 'u0283-011'],
    'source_sentence': 'Noteworthy is also that the roles norm and norm-value both map onto the same domain type residence-criterion.',
    'finding': '原画像の下部本文を独立に実読した。前行末Note-の次行は左からworthy is also that the roles norm、and norm-value、both map onto the same domain typeの順である。normとnorm-valueの下線による描画順がコーパスの順序に影響している。提案の010→008→009を承認する。',
    'japanese_join_check': 'また、ロールnormとnorm-valueがともに同じ領域型であるresidence-criterionに対応付けられる点も注目に値する。',
    'scope': '表示用の読順だけを承認する。凍結コーパス、原文文字列、元のID、ページ帰属、SVGの図形を変更しない。',
    'application_status': 'review_only_not_applied_to_frozen_corpus',
    'unresolved': [], 'completed_at': datetime.now(timezone.utc).isoformat(),
}
write('reviews/source/reading-order-p0283-flow-005.json', order)

terms = copy.deepcopy(read('standards/proposals/draft_023_024_terms.json'))
reasons = {
    'application assessment': '対象タスクが申請者の入居資格と住宅との適合性を判定し、後続の住宅割当てとは別に位置付くことを確認。',
    'urgency handler': '表10.10で新設する人間の職務ロールであり、知識ロールではない。本文で一貫して使う「緊急案件担当者」を採用語とし、定義で処理担当であることを明記。',
    'norm value': '図10.5、推論evaluateの仕様、norm-valueの領域対応付けを対照。照合推論の結果はdecisionであり、norm-valueは評価推論の結果なので、両者を混同する定義を修正。',
    'nominal': 'TYPEスロットが値の順序を仮定しない区分を表すことを、本文とhousehold-type-valueのコードで確認。',
    'ordinal': '本文がage-categoryの値に順序があると明記している。属性値型と、そのTYPE欄の区分を区別する定義として妥当。',
    'household type': '単身／複数人という抽象化された値を取る申請者の属性。世帯人数から得る抽象化であり、人数そのものとは区別する。',
    'household size': '申請者の人数属性であり、household-typeの抽象化元となる。図10.6の自然数型と本文の1人／複数人の区分に一致。',
    'age category': '年齢から抽象化される申請者の属性で、本文の順序型の例に一致する。',
    'starter': '図10.6のapplicant-typeでexisting-residentと区別する列挙値として妥当。新規の資格の細目や特定自治体の制度をこの列挙から補わない。',
    'existing resident': '図10.6でstarterと対になる申請者種別。特定住宅の現入居者に限定せず、原列挙値を残した訳として妥当。',
    'starter residence': '申請者のstarterと住宅のstarter-residenceは別属性の値。新規入居者向けという文脈上の訳を認め、資格条件を列挙から創作しない定義を維持。',
    'followup residence': 'starter-residenceと対になる住宅カテゴリとして「住み替え向け住宅」は文脈に適合。新規申請者を排除する条件などを本文へ追加しない。',
    'order application assessment': '新規申請の受理で起動し、システムを評価中へ移す命令型トランザクションとして、図10.15とCM-1に一致。',
}
for term in terms:
    term['review_reason'] = reasons[term['en']]
    term['translation_decision'] = 'retain_draft_ja'
    term['decision'] = 'accept'
    if term['en'] == 'norm value':
        term['original_definition_ja'] = term['definition_ja']
        term['definition_ja'] = ('規準の評価結果を表す動的ロール。住宅割当て事例では、真理値が設定されたresidence-criterionのインスタンスがこのロールを担い、'
                                 '評価（evaluate）推論の出力として照合（match）推論へ渡される。normも同じ領域型へ対応付けられるが、評価結果を含むかどうかで機能的意味が異なる。')
        term['relations'].append({'type': 'related_to', 'target_en': 'evaluate'})
        term['source_unit_ids'] += ['u0282-007', 'u0283-004', 'u0284-007']
        term['source_pdf_pages'] = [273, 282, 283, 284]
        term['decision'] = 'accept_with_definition_revision'
    elif term['en'] == 'urgency handler':
        term['original_ja'] = term['ja']
        term['ja'] = '緊急案件担当者'
        term['definition_ja'] = '住宅割当て事例で新設し、緊急案件の処理を担う人間の職務ロール。タスク知識・推論の入出力を記述する知識ロールとは別の概念である。'
        term['decision'] = 'accept_with_translation_alignment'
        term['translation_decision'] = 'align_proposal_with_existing_draft_ja'

term_report = {
    'agent': AGENT, 'status': 'independently_reviewed',
    'basis': 'PDF265–288の原文とdraft全464単位を実読対照。図10.3–10.15と表10.5–10.12を原画像で確認。13語の採用語・定義・関係を個別に検査。',
    'proposal_hash': digest('standards/proposals/draft_023_024_terms.json'),
    'source_hashes': {p: EXPECTED[p][0] for p in PACKETS},
    'terms': terms,
    'consistency_decisions': [
        {'en': 'requirement', 'ja': '要求', 'finding': '基準の要求、住宅の要求、静的ロールrequirements、case-specific-requirementsの説明を第6章と用語集に統一。型・ロール・具体的条件の違いは文脈で保ち、コード識別子は維持。', 'reference_ids': ['u0154-012', 'u0279-007', 'u0284-004', 'u0284-009']},
        {'en': 'case datum', 'ja': 'ケースデータ項目', 'finding': '汎用スキーマの概念と抽象化結果の単一項目を表す語として、第6章の既訳に統一。', 'reference_ids': ['u0154-005', 'u0154-006', 'u0277-011', 'u0282-004']},
        {'en': 'urgency rules', 'ja': '緊急案件のルール', 'finding': '同一章の知識資産名をPDF261・264の既訳と統一。', 'reference_ids': ['u0261-014', 'u0264-035', 'u0265-027', 'u0270-014']},
        {'en': 'primary business process', 'ja': '主業務プロセス', 'finding': '組織モデルの主たる業務プロセスを表す訳として両出現を維持。', 'reference_ids': ['u0267-008', 'u0270-008']},
    ],
    'unresolved': [],
}
write('standards/proposals/review_023_024_terms.json', term_report)
write('workflow/review_023_024_state.json', state)
for packet in PACKETS:
    print(packet, 'units', len(data[packet]['translations']), 'changed_fields', len(changes[packet]),
          'changed_units', len({x['id'] for x in changes[packet]}))
    for item in changes[packet]:
        print(item['id'], item['field'], json.dumps(item['after'], ensure_ascii=False))
