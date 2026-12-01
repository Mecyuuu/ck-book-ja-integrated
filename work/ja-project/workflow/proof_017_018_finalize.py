import copy
import datetime
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

PROJECT = Path('/workspace/scratch/9e35fba136f5/work/ja-project')
AGENT = '/root/proof_017_018'


def read_json(relative):
    return json.loads((PROJECT / relative).read_text())


def sha256(relative):
    return hashlib.sha256((PROJECT / relative).read_bytes()).hexdigest()


def write_json(relative, data):
    path = PROJECT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


checkpoint = read_json('workflow/proof_017_018_checkpoint.json')
for path, expected_hash in checkpoint['input_hashes'].items():
    assert sha256(path) == expected_hash, ('input changed after reading', path)

page_findings = {
    193: '全16単位を原文とrevisedで実読。192末の「推論は、」からブラックボックスの限定を接続。図7.2を原画像で見て、タスクと手法からの制御、上下から推論構造へ進むミドルイン、その逆のミドルアウト、領域スキーマと知識ベースの式を照合。指針7-13の一つの型と根拠中の二つ超は原文で別々の数量であり、改変しない。',
    194: '全17単位を実読。図7.3の原画像で、生成・検査の角丸箱と選択の楕円を区別し、タスクとして分解するか直接の推論とするか未決定であることを確認。鑑別候補群は候補集合、焦点は選択後のロール。空原文のprotected図形3件は空訳と保持理由を維持。解釈モデルはタスクテンプレートの別称であり、別種の側面モデルではない。',
    195: '全18単位を実読。前頁末の自己報告と冒頭のプロトコルを接続。制御構造が分解と実行制御の両方を含むこと、制御の細部を設計へ委ねること、静的知識ロールをタスク入出力に含めない否定を確認。指針7-18と196頁の根拠を接続。',
    196: '全13単位を実読。受信伝達関数による非同期制御の模倣と状態遷移表現を区別。固定集合の強制を避けつつ標準集合を勧める留保、単一対象と集合、入力なし・出力二つ超への疑念が厳格な禁止ではない点を確認。著者名、1995・1993、第13章を照合。',
    197: '全14単位を実読。鑑別候補群の仮説が削除・追加・再順序付けされる動的側面と推論構造の静的表現を区別。推論仕様欄の構想と設計段階の実現手法、領域知識の型と実装表現、指針7-27の「必要はない」を照合。下位型階層への参照を部分全体関係へ変えていない。',
    198: '全17単位を実読。領域知識が直接推論に使われる範囲より広いこと、通信モデルによる追加知識の必要性を確認。知識ベース完成は妥当性確認が少なくとも部分的に成功した場合だけという条件を保持。内部検証と要求に照らす妥当性確認、紙上記録とモックアップの二方法を確認。',
    199: '全38単位を実読。表7.1の原画像で領域・モデル・説明の三列と全行を照合。三候補中の一つ、燃料計のzeroとnormal、不一致による仮説排除、次のbattery.status == lowを確認。式の原綴りと日本語注記、二重等号と単独等号、表題全文を保持。数時間／数日と数週間の対比も照合。',
    200: '全13単位を実読。情報型と知識型はスキーマ内の型の区分であり、それらのインスタンスがケース／知識ベースの内容となることを確認。知識モデルに決して含まれないのは情報型のインスタンスであって情報型自体ではない。知識の保守、未完備性、型の表現力をインスタンスで検査するという論旨を保持。',
    201: '全13単位を実読。既存知識ベース再利用時の対応付け労力、モデル体系の並行開発と相互整合を確認。ルール型の共通構造による集合への分解を型継承と混同していない。第11章・第12章、活動3.2、翌頁の最小仕様四項目への導入を照合。',
    202: '全33単位を実読。表7.2の原画像で七つの文書項目と説明を全行照合し、採用／不採用の判断と根拠、タスク／領域指向の二種類、シナリオ・妥当性確認結果・獲得資料の全文を確認。最小仕様の四項目と追加資料五項目に欠落なし。本文の領域文書と表の知識モデル文書という原語の違いも保持。',
    203: '全6単位を実読。202末の追加資料から面接・プロトコルの付録へ接続。KM-1、MIKE、Angele et al. 1998、Fensel and van Harmelen 1994を照合。直接実装を勧めないという著者の見解と、実行可能性の要求が表現力を低下させるという理由を保持。',
    204: '全10単位を実読。章番号と要点の五技法、専門家との直接的やり取り、図2.6の知識提供者、第7章の活動との関係を確認。執務室割当ての例とPC-PACKを先行詞とする関係節が205冒頭へ続く。',
    205: '全11単位を実読。204末からPC-PACKによる支援とシナリオ／デモ版の記述を接続。データの構造化と形式表現の押付けを区別し、形式記述への変換は知識モデリングの役割と確認。専門家への依存と例外、二つの中心的問い、ヒューリスティックの経験的性質を照合。',
    206: '全10単位を実読。前頁から続く労力・専門家時間の最小化と知識成果の最大化を確認。専門家の三類型は一人に併存しうる。学究型は説明・教育を役割に含む場合があるという留保を保持し、必ず習熟しているという断定はない。実務家型の制約下の決定と理論の言語化の留保も確認。',
    207: '全11単位を実読し、原画像も確認。サムライ型のusually explicateは原PDFでも肯定形のため、否定を補わず既存notesを維持。プロトコル分析が必要かもしれないが十分ではないという論理、ルール内の二つの否定とAND、X、0.9・0.95・0.79を照合。保持理由のみ、Xを確率変数と呼ぶ数学的に余分な意味を除去。',
    208: '全9単位を実読。前頁末の医療と冒頭の診断を接続。事前確率の過小評価、尺度の両端と中央、初期推測への固定、後件否定のA→Bと非Bから非Aの条件を確認。自然な手法／人為的な手法の区分と、専門家の主観評価が成果の指標にならないという主張を照合。',
    209: '全14単位を実読。五技法のうち最初の二つと残り三つの区分を確認。非構造化面接の議題の自由度は目標の欠如を意味せず、三利点と複数の欠点を全文照合。構造化面接では知識技術者が計画し進行を主導するという主体を保持。',
    210: '全33単位を実読し、表8.1を原画像で全行照合。P1–P6と質問・効果の対応を確認。P5の条件否定、P6の既述話題の指定を分割ラベルを結合して検査。10分、a–cの三項目、段階2の反復と新情報が出ない終了条件、比較的小さいタスク範囲を照合。',
    211: '全11単位を実読。求める情報のすべて、かつその情報だけを得るという限定を確認。保護された対話原文と日本語注記を全文対照し、話者KE／EX、P1／P4、+の間、雷・ポート・キーの接点・パリティ・速度を確認。二つ超、二つ以下、約半数、全体という四数量を原文と照合。',
    212: '全10単位を実読。211末の回答から接続し、ティーチバックで中間表現を作り専門家が確認・必要なら修正することを確認。言語化できない二原因、経験による自動化、誤った正当化を区別。非構造化／構造化面接の使用時期と録音・書き起こしの推奨の強さを照合。',
    213: '全9単位を実読。オンライン／オフラインは解説が同時／回顧的かの区分。自己報告がオンラインに限られないこと、シャドーイングは別の専門家による逐次解説であることを確認。対象問題の代表性、知識技術者の領域理解、一回か二回の練習とその目的を照合。',
    214: '全9単位を実読。注意を向ける情報／暗黙情報、記憶からの情報／その場での推論、領域の特徴／問題解決行動を区別。PAの動的情報と対象範囲の限界を保持。符号化方式は行動および／または概念の集合で、タスクテンプレートはその役割を果たしうる。解釈モデルは推論だけでなくタスク開始と知識ロールの使用にも関わる。',
    215: '全11単位を実読。早期書き起こし、録音と録画の利点、二重タスクによる疲労、知識技術者の同席を確認。同じように見える行動の異なる根拠と事後的な誤帰属、言語化による遂行妨害を区別。運転の回転数・ギア・速度・視界・ハンドル位置を欠落なく照合。216冒頭への留保付き接続を確認。',
    216: '全12単位を実読。215末から観察の必要性をmayの留保付きで接続。u0216-004の注釈付き推論構造への既修正を再確認。ラダリングの木の階層は形式的下位型だけに限定されず、初期には概念とインスタンスを厳密に区別しなくてよいという留保を保持。217の最新revisedを読み、概念語のカード提示へ接続することを確認。',
}

visual_findings = {
    193: ('figure', '7.2', '上下から中央へ向かうミドルインと中央から上下へ向かうミドルアウト、制御・ロール対応付け・領域スキーマ／知識ベースの位置関係、全ラベルとキャプションを独立確認。'),
    194: ('figure', '7.3', '生成・検査の未確定機能を示す角丸箱と選択推論の楕円を区別。初期不具合、鑑別候補群、焦点、所見、確定結果の関係と、無文字の図形を確認。'),
    199: ('table', '7.1', '三列の対応と全行を確認。zero／normalの不一致、三候補、二番目の候補、battery.status == low、記号と自然言語注記を原画像へ照合。'),
    202: ('table', '7.2', '七つの文書項目と各説明、KM-1、本文の最小仕様四項目と追加資料五項目を確認。全文ラベルからの情報脱落なし。'),
    207: (None, None, 'サムライ型の肯定文、二否定をANDで結ぶIFルール、確率値Xと0.9・0.95・0.79を独立確認。'),
    210: ('table', '8.1', 'P1–P6の質問テンプレートと効果を全行確認。P5の現在の条件の否定、P6のすでに述べた話題、10分とa–cの列挙を確認。'),
}

boundaries = {
    'pp193-204': [
        {'from': 'u0192-012', 'to': 'u0193-013', 'finding': '最新finalの「推論は、」と本packetの「知識モデルの仕様という点では、ブラックボックスである。」を連結して読んだ。主語と仕様上の限定を保持。', 'adjacent_translation_path': 'translations/final/pp181-192.json'},
        {'from': 'u0194-017', 'to': 'u0195-003', 'finding': '自己報告／プロトコルを連結し、推論構造の詳細度を判断する主な技法という述語まで読んだ。'},
        {'from': 'u0195-018', 'to': 'u0196-003', 'finding': '擬似コード以外の制御構造という指針と、非同期制御・受信・状態遷移の根拠を続けて読んだ。'},
        {'from': 'u0198-017', 'to': 'u0199-033', 'finding': '表7.1を挟み、左列・中央列・右列の三列の説明が対応することを続けて確認。'},
        {'from': 'u0201-013', 'to': 'u0202-022', 'finding': '最小仕様の導入から、表7.2の後の四つの箇条書きまで続けて読んだ。'},
        {'from': 'u0202-033', 'to': 'u0203-003', 'finding': '追加資料の列挙に続く面接とプロトコルの書き起こしの付録化を確認。'},
        {'from': 'u0204-010', 'to': 'u0205-003', 'finding': '「PC-PACKという知識獲得ツールセットを用いるが、これは」から「これらの技法の利用を支援する。」へ接続。whichの先行詞を保持。', 'adjacent_translation_path': 'translations/final/pp205-216.json'},
    ],
    'pp205-216': [
        {'from': 'u0204-010', 'to': 'u0205-003', 'finding': 'PC-PACKを先行詞とする関係節、シナリオとデモ版の原書刊行時の記述を続けて確認。', 'adjacent_translation_path': 'translations/final/pp193-204.json'},
        {'from': 'u0205-011', 'to': 'u0206-003', 'finding': '収集・書き起こし・分析の労力に続く、専門家時間の最小化と利用可能な知識の最大化を確認。'},
        {'from': 'u0207-011', 'to': 'u0208-003', 'finding': '「医療」／「診断」を連結して読み、確率的ルールが多い領域の例であることを確認。'},
        {'from': 'u0211-011', 'to': 'u0212-003', 'finding': '「よく構造化された回答が」／「専門家から得られたことが分かる。」を接続し、ティーチバックへの展開まで確認。'},
        {'from': 'u0215-011', 'to': 'u0216-003', 'finding': '「不可欠かもしれないのは、」から観察の目的語・述語へ接続。mayを必須の断定に強めていない。'},
        {'from': 'u0216-012', 'to': 'u0217-003', 'finding': '「最も単純な形式では、専門家に」から最新revisedの「それぞれに概念語が印刷されたカードを何枚か渡す。」へ接続。固定／任意の山数と反復、階層的分類まで文脈を読んだ。', 'adjacent_translation_path': 'translations/revised/pp217-228.json'},
    ],
}

all_changes = {
    'pp193-204': [],
    'pp205-216': [{
        'id': 'u0207-011',
        'field': 'preserved_reason',
        'category': 'metadata_concept_precision',
        'issue': '原文のXは設定する確率の値を表している。「確率変数」は確率論の別の概念を含意するため、保持理由のこの名称だけを修正する。本文とコードと数値は変更しない。',
        'before': '直前のルールに用いられた確率変数Xの表記を保持',
        'after': '直前のルールで確率の値を表すXの表記を保持',
        'source_evidence': ['u0207-010', 'u0207-011'],
        'recheck': '原文のwith probability Xとwhat is the value of X、およびPDF207の原画像を再確認。Xの0.9・0.95・0.79という候補値を保持。',
    }],
}

packets = {}
for batch in ['pp193-204', 'pp205-216']:
    source_path = f'corpus/packets/pages-{batch[2:]}-compact.json'
    revised_path = f'translations/revised/{batch}.json'
    final_path = f'translations/final/{batch}.json'
    source = read_json(source_path)
    revised = read_json(revised_path)
    result = copy.deepcopy(revised)
    result['stage'] = 'final'
    result['agent'] = AGENT
    result['self_check'] = {
        'all_target_ids': True,
        'meaning_checked': True,
        'numbers_checked': True,
        'terminology_checked': True,
        'every_source_and_revised_unit_read': True,
        'page_boundaries_checked': True,
        'figure_table_full_labels_checked': True,
        'code_natural_language_notes_checked': True,
    }
    translation_map = {item['id']: item for item in result['translations']}
    for change in all_changes[batch]:
        assert translation_map[change['id']].get(change['field']) == change['before']
        translation_map[change['id']][change['field']] = change['after']
    assert [item['id'] for item in result['translations']] == source['target_ids']
    assert len(translation_map) == len(source['target_ids'])
    assert set(translation_map) == {item['id'] for item in source['units']}
    for item in source['units']:
        if item.get('protected'):
            assert translation_map[item['id']]['ja'] == item['en'], item['id']
        if not translation_map[item['id']]['ja']:
            assert item.get('protected') and item['en'] == '', item['id']
            assert translation_map[item['id']].get('preserved_reason') == '原図形保持'
    write_json(final_path, result)
    packets[batch] = (source_path, revised_path, final_path, source, revised, result)

all_reviewed_ids = []
for batch, (source_path, revised_path, final_path, source, revised, result) in packets.items():
    review_source_path = f'reviews/source/{batch}.json'
    source_review = read_json(review_source_path)
    reviewed_ids = [item['id'] for item in source['units']]
    assert source_review['reviewed_ids'] == reviewed_ids
    assert source_review['source_hash'] == sha256(source_path)
    assert source_review['revised_hash'] == sha256(revised_path)
    all_reviewed_ids.extend(reviewed_ids)
    final_map = {item['id']: item for item in result['translations']}
    revised_map = {item['id']: item for item in revised['translations']}
    observed_changes = []
    for unit_id in reviewed_ids:
        fields = set(revised_map[unit_id]) | set(final_map[unit_id])
        for field in fields:
            if revised_map[unit_id].get(field) != final_map[unit_id].get(field):
                observed_changes.append((unit_id, field))
    assert sorted(observed_changes) == sorted((c['id'], c['field']) for c in all_changes[batch])
    missing_numbers = []
    for unit in source['units']:
        japanese = final_map[unit['id']]['ja'] + '\n' + '\n'.join(final_map[unit['id']].get('notes', []))
        missing = [number for number in re.findall(r'\d+(?:\.\d+)?', unit['en']) if number not in japanese]
        if missing:
            missing_numbers.append({'id': unit['id'], 'numbers': missing})
    assert not missing_numbers, missing_numbers
    prior_changes_rechecked = []
    for change in source_review['changes']:
        finding = '原文・最新revised・保持理由を対照し、固有名、識別子、略称または列挙記号を残す理由として適切なことを確認。'
        decision = 'retained'
        if change['id'] == 'u0207-011' and change['field'] == 'preserved_reason':
            finding = 'Xを残す判断は維持し、確率変数という名称だけを確率の値を表すXへ修正。詳細はchanges参照。'
            decision = 'refined_in_final'
        if change['id'] == 'u0216-004' and change['field'] == 'ja':
            finding = 'annotated inference structureは既定用語「注釈付き推論構造」と同一概念であり、注記付きから注釈付きへの修正を保持。推論知識だけでなくタスク知識の仕様化にも役立つという周辺の論旨を再照合。'
        prior_changes_rechecked.append({'id': change['id'], 'field': change['field'], 'decision': decision, 'finding': finding})
    boundary_checks = copy.deepcopy(boundaries[batch])
    for check in boundary_checks:
        if check.get('adjacent_translation_path'):
            check['adjacent_translation_hash'] = sha256(check['adjacent_translation_path'])
    visual_checks = []
    for page, (kind, number, finding) in visual_findings.items():
        if source['page_start'] <= page <= source['page_end']:
            image_path = Path('/workspace/scratch/9e35fba136f5') / f'tmp/visual-verification/pdf/page-{page:04d}.png'
            assert image_path.exists()
            entry = {'pdf_page': page, 'path': f'tmp/visual-verification/pdf/page-{page:04d}.png', 'image_hash': hashlib.sha256(image_path.read_bytes()).hexdigest(), 'finding': finding}
            if kind:
                entry[kind] = number
            visual_checks.append(entry)
    confirmed_source_notes = []
    for unit in source['units']:
        if unit.get('protected') and unit['en'] == '':
            confirmed_source_notes.append({'id': unit['id'], 'status': 'source_confirmed_and_preserved', 'finding': 'PDF194の原図で無文字の図形として確認し、空訳と原図形保持の理由を維持。訳抜けではない。'})
    if batch == 'pp205-216':
        confirmed_source_notes.append({'id': 'u0207-003', 'status': 'source_confirmed_and_noted', 'finding': '原PDFにもSamurai usually explicate their knowledge verbally.という肯定文が存在することを独立確認。周辺の説明と整合させるための否定を補わず、本文の肯定形と既存notesを保持。'})
    page_checks = []
    for page in range(source['page_start'], source['page_end'] + 1):
        page_ids = [u['id'] for u in source['units'] if u['page'] == page]
        page_checks.append({'pdf_page': page, 'reviewed_ids': page_ids, 'reviewed_count': len(page_ids), 'finding': page_findings[page]})
    protected_ids = [u['id'] for u in source['units'] if u.get('protected')]
    protected_empty_ids = [u['id'] for u in source['units'] if u.get('protected') and u['en'] == '']
    report = {
        'packet_id': batch,
        'stage': 'final_proofreading',
        'status': 'complete',
        'agent': AGENT,
        'source_path': source_path,
        'revised_path': revised_path,
        'final_path': final_path,
        'source_hash': sha256(source_path),
        'revised_hash': sha256(revised_path),
        'final_hash': sha256(final_path),
        'source_review_path': review_source_path,
        'source_review_hash': sha256(review_source_path),
        'reviewed_ids': reviewed_ids,
        'reviewed_unit_count': len(reviewed_ids),
        'review_method': 'draft作者および原文校閲担当とは別の第三者が、対象全単位のcompact原文と最新revisedをID順に全文表示し、本文・柱・頁番号・図表ラベル・保護コード・自然言語注記をすべて実読した。両context、source review、用語集と用語提案18件、境界の最新訳も読み、六つの原PDF画像を再確認。機械検査だけで意味の合格を判断していない。',
        'changes': all_changes[batch],
        'unresolved': [],
        'prior_changes_rechecked': prior_changes_rechecked,
        'page_checks': page_checks,
        'boundary_checks': boundary_checks,
        'visual_source_checks': visual_checks,
        'confirmed_source_notes': confirmed_source_notes,
        'terminology_review': {
            'glossary_path': 'standards/glossary.json',
            'glossary_hash': sha256('standards/glossary.json'),
            'proposal_path': 'standards/proposals/review_017_018_terms.json',
            'proposal_hash': sha256('standards/proposals/review_017_018_terms.json'),
            'terms_read': 18,
            'definition_revisions_rechecked': 2,
            'additional_definition_changes': 0,
            'finding': '18件の訳語・定義・概念関係を原文と照合。解釈モデルはタスクテンプレートの別称であり推論だけに限定されず、学究型は説明や教育を役割に含みうるが必ず習熟しているとは主張しない、という二つの定義修正を確認。情報型／知識型とインスタンス、非排他的な専門家の類型、自然／人為的な手法、同時／回顧的自己報告とシャドーイング、概念分類と整列推論を区別。ラダリングの初期階層を形式的な下位型だけに狭めていない。',
        },
        'checks': {
            'every_source_and_revised_unit_read': True,
            'meaning_modifiers_conditions_negation_modality_checked': True,
            'numbers_units_references_and_citations_checked': True,
            'type_hierarchy_part_whole_and_instances_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'full_figure_table_labels_and_short_labels_checked': True,
            'protected_code_and_full_japanese_notes_checked': True,
            'adjacent_page_and_packet_connections_checked': True,
            'prior_source_review_changes_rechecked': True,
            'all_target_ids_once': True,
            'no_unjustified_empty_translations': True,
            'protected_empty_source_shapes_preserved': True,
            'changes_reread_against_source': True,
            'source_and_revised_files_unchanged': True,
        },
        'mechanical_verification': {
            'id_order_matches_target_ids': [u['id'] for u in result['translations']] == source['target_ids'],
            'duplicate_ids': [k for k, n in Counter(reviewed_ids).items() if n != 1],
            'missing_ids': sorted(set(source['target_ids']) - set(final_map)),
            'extra_ids': sorted(set(final_map) - set(source['target_ids'])),
            'protected_units_unchanged': len(protected_ids),
            'justified_empty_translations': protected_empty_ids,
            'unjustified_empty_translations': [],
            'numeric_tokens_missing_from_translation_or_notes': missing_numbers,
            'only_recorded_translation_changes': True,
            'source_revised_final_hashes_match': True,
            'scope': '全件実読と原画像確認を終えた後の補助検査。意味の確認はpage_checksに記録。',
        },
        'summary': {
            'reviewed_units': len(reviewed_ids),
            'translation_text_changes': sum(c['field'] == 'ja' for c in all_changes[batch]),
            'metadata_changes': sum(c['field'] != 'ja' for c in all_changes[batch]),
            'prior_source_review_changes_rechecked': len(source_review['changes']),
            'protected_empty_units': protected_empty_ids,
            'shortened_label_count': sum(bool(u.get('ja_short')) for u in result['translations']),
            'unresolved_count': 0,
        },
        'completed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    write_json(f'reviews/final/{batch}.json', report)
    print(batch, report['summary'], 'final_hash', report['final_hash'])

assert len(all_reviewed_ids) == 358
assert len(set(all_reviewed_ids)) == 358
for path, expected_hash in checkpoint['input_hashes'].items():
    assert sha256(path) == expected_hash, ('input changed while finalizing', path)
checkpoint.update({
    'stage': 'final_proofreading_complete',
    'reviewed_ids': all_reviewed_ids,
    'reviewed_unit_count': 358,
    'checked_pages': list(range(193, 217)),
    'actual_reading': '両packet全358単位の原文と最新revised、両context、source review、用語集、用語提案18件、192末finalと217冒頭revisedを実読。図7.2・7.3、表7.1・7.2・8.1、PDF207の肯定文を原画像で第三者再確認。',
    'changes': all_changes['pp205-216'],
    'final_outputs': [f'{directory}/{batch}.json' for batch in packets for directory in ['translations/final', 'reviews/final']],
    'unresolved': [],
    'updated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
})
write_json('workflow/proof_017_018_checkpoint.json', checkpoint)
