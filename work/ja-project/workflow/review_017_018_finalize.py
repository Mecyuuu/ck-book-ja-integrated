import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_017_018'
PACKETS = ['pp193-204', 'pp205-216']
EXPECTED_SOURCE = {
    'pp193-204': '795fcfbca5df760bd30e9a48acae5479ef2219b0739da00108427840090cb819',
    'pp205-216': 'a971cd0cf2ac7fb0fd30c6c59463a1633bd2718ddc16fdde0c10f1ef59bcae13',
}
EXPECTED_DRAFT = {
    'pp193-204': 'fdbfccece5918b790dfc7cfe35cecc52c1cc1b23dd7a7ca34c49548a340f8977',
    'pp205-216': '426ed2423253d195d68361fab5a28f327d43fcdf34892779bc769a0616735a77',
}


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def read(path):
    return json.loads((ROOT / path).read_text())


def save(path, data):
    dest = ROOT / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


REASONS = {
    'u0196-008': '方法論名KADSと引用文献の著者名Aben・Benjaminsを原綴りで保持',
    'u0196-012': '方法論の固有名CommonKADSを原綴りで保持',
    'u0197-003': '引用文献の著者名Clanceyを原綴りで保持',
    'u0201-007': '方法論の固有名CommonKADSを原綴りで保持',
    'u0202-004': 'ワークシートの識別子KM-1を保持',
    'u0202-021': 'ワークシートの識別子KM-1を保持',
    'u0203-003': 'ワークシートの識別子KM-1を保持',
    'u0203-005': 'アプローチの固有名MIKEと引用文献の著者表記Angele et al.を保持',
    'u0203-006': '方法論名CommonKADSと引用文献の著者表記Fensel and van Harmelenを保持',
    'u0204-010': '知識獲得ツールセットの製品名PC-PACKを原綴りで保持',
    'u0205-003': '製品名PC-PACKと方法論名CommonKADSを原綴りで保持',
    'u0205-004': '方法論の固有名CommonKADSを原綴りで保持',
    'u0207-011': '直前のルールに用いられた確率変数Xの表記を保持',
    'u0208-004': '引用文献の著者表記Kahneman et al.・Cleavesを保持',
    'u0208-005': '後件否定の説明で用いる命題記号A・Bを保持',
    'u0208-006': '引用文献の著者表記Meyer and Bookerを保持',
    'u0208-009': '引用文献の著者表記Schweikert et al.・Shadbolt and Burtonを保持',
    'u0210-029': '原文の列挙項目を識別する記号aを保持',
    'u0210-030': '原文の列挙項目を識別する記号b・cを保持',
    'u0211-004': '対話の話者コードKE・EXと装置の略称VDUを保持し、それぞれの意味は本文で訳出',
    'u0212-003': '引用文献の著者表記Johnson & Johnsonを保持',
    'u0212-010': '知識分析ツールの製品名PC-PACKを原綴りで保持',
    'u0213-004': '原文で導入されるprotocol analysisの略称PAを保持',
    'u0213-005': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0213-006': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0213-007': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0213-008': 'プロトコル分析の略称PAと引用文献の著者表記Shadbolt and Burton・Chi et al.を保持',
    'u0213-009': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0214-005': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0214-006': 'プロトコル分析の略称PAと引用文献の著者表記Ericsson & Simonを保持',
    'u0214-008': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0215-006': '本文で定義済みのプロトコル分析の略称PAを保持',
    'u0216-004': '本文で定義済みのプロトコル分析の略称PAを保持',
}

PAGE_CHECKS = {
    193: '図7.2のミドルイン／ミドルアウトの方向、タスク手法による制御、推論構造と領域スキーマの対応を確認。指針7-13の各推論に一つの静的知識型という目安と、理由中の二つを超える静的ロールという別の数条件を原文どおり保持。',
    194: '図7.3の生成・検査は未確定の機能、選択は推論であり、タスクとみなすときに手法で分解する関係を確認。鑑別候補群と焦点、確定結果のロールを原図で確認。空のprotected図形3単位の空訳を保持。解釈モデルはタスクテンプレートの別称。',
    195: '自己報告プロトコルの前頁からの接続を確認。制御構造には分解と実行制御が含まれ、静的ロールはタスク入出力に含めないという否定を確認。ロール名、作業記憶、リアルタイム制御の指針を全文対照。',
    196: '非同期制御と受信伝達関数の関係を確認。標準的推論集合は推奨であり固定集合を強制しない。単一オブジェクトと集合、入力なし／出力二つ超の異常の限定、領域に依存しない命名を確認。引用著者と1995・1993を照合。',
    197: '静的な推論構造と動的な鑑別候補群の区別、仮説の削除・追加・順序変更を確認。推論の仕様欄と設計時の実現手法、領域知識の型と実装表現の違い、指針7-27の否定を確認。',
    198: '領域知識が推論に直接使われる範囲より広いこと、通信モデルが追加知識を必要としうることを確認。妥当性確認が少なくとも部分的に成功した場合に限り知識ベースを埋める条件、内部／外部確認、三列の紙上シミュレーションを確認。',
    199: '表7.1の領域・モデル・説明の三列と各行の対応を原画像で確認。空の燃料タンク仮説、燃料計normalとzeroの不一致、次のバッテリー仮説という手順、三つの原因の数量を照合。属性パス・列挙値・=と==を保持し注記の訳も対照。モックアップの数時間／数日対数週間を確認。',
    200: '情報型／知識型は領域スキーマで扱う型の区分であり、ケースデータと知識ベースのインスタンスを区別。情報型のインスタンスが知識モデルの一部とならないというneverを確認。知識ベースの生涯の保守、未完備性、型の表現力の検査を確認。',
    201: '既存知識ベース再利用の労力と利点、モデル体系の並行開発と相互整合、保守と開発の関係を確認。ルール型による構造の共有は知識要素集合への分解であり継承関係ではない。最小限の仕様の導入と翌頁の四項目を接続。',
    202: '表7.2の七文書項目と説明を原画像で全件確認。情報源・用語集・再利用判断の理由・シナリオ・妥当性確認・獲得資料に欠落なし。本文の四つの最小仕様と追加資料の列挙を照合。本文のdomain documentation documentは原語の違いを保って領域文書と訳している。',
    203: '前頁から続く文書付録とKM-1参照を確認。MIKE等の文献表記と引用年を照合。実行可能性の要求が表現力を制限するという因果、および著者らが直接実装を勧めないという判断を確認。',
    204: '章番号8と知識獲得の要点を全件確認。五つの技法を省略せず列挙。専門家との直接的なやり取り、図2.6の知識提供者、第7章の活動と執務室割当ての例、翌頁へ続くPC-PACKの関係節を確認。',
    205: '前頁のPC-PACKの関係節を接続。獲得データの構造化と形式表現の強制を区別し、形式記述への変換は知識モデリングの役割であることを確認。専門家への依存、ヒューリスティックの定義、二つの中心的問いを照合。',
    206: '前頁から続く専門家の時間・知識成果の最大化を確認。安定性と知識技術者間の信頼性を区別。三つの専門家類型は実際には併存しうること、学究型の理論志向、実務家型の制約下での決定を確認。',
    207: 'サムライ型の説明の肯定文を原PDFで独立に確認し、否定を補わない既存訳と注記を保持。三類型の振る舞い、通常環境での観察、PAの必要性と不十分性を確認。IF/AND/THENの否定条件、Xと0.9・0.95・0.79を照合。',
    208: '医療／診断の頁境界を接続。事前確率・両端と中央・初期推測への偏り、後件否定のA→Bかつ非Bから非Aという条件を確認。自然な手法と人為的な手法は獲得方法の区分であり、専門家の主観評価と実際の獲得成果が一致するとは限らない。',
    209: '五技法の列挙と最初の二つ／残り三つの分類を確認。非構造化面接の自由度・利点・欠点、複数専門家の情報統合、構造化面接の計画と主導を全文対照。',
    210: '表8.1のP1–P6、質問テンプレート、効果の行対応を原画像で確認。P5の条件否定とP6の話題指定は分割単位を結合して全文を確認。10分の概要説明、a–cの列挙、段階2の反復と終了条件を照合。',
    211: '固定した掘り下げ質問の目的が必要な情報をすべて、かつその情報だけ得ることだと確認。対話原文は保護し、注記の全文訳も逐次照合。キー数の二つ超／二つ以下／約半数／全体と、雷・ポート・接点・パリティ・速度の四ルールを確認。',
    212: '前頁の回答が得られたという節を接続。ティーチバックの中間表現・専門家の確認／修正、言語化できない二つの原因、コンパイルという比喩、誤った正当化を確認。面接の使用時期と録音・書き起こしの推奨の強さを確認。',
    213: 'オンライン／オフラインは同時進行／回顧によるプロトコル分析の区分。オンラインの自己報告と別の専門家によるシャドーイング、回顧的自己報告等の複数形式を確認。問題の代表性、知識技術者の領域理解、一回か二回の練習を照合。',
    214: '知識のまとまり、注意対象／暗黙の情報、記憶／その場の推論の区別を確認。PAが動的な方略や分解の手続きを明らかにする利点と、対象問題が少数になる限界を保持。符号化方式とタスクテンプレート／解釈モデルの関係を確認。',
    215: '早期の書き起こし、録音と録画、長時間の自己報告回避、知識技術者の同席を確認。異なる考慮事項を同一行動と解釈する問題と事後的誤帰属を区別。言語化による遂行妨害、運転例の全パラメータ、文脈の重要性を照合。',
    216: '前頁の不可欠かもしれない行為がタスク遂行の観察であるよう接続。PAによるタスク／推論知識の仕様化・テンプレート選択・妥当性確認を確認。注釈付き推論構造の訳語をPDF190の最新revisedに統一。ラダリングの木構造を形式的な下位型階層に限定せず、初期には概念／インスタンスを厳密に区別しないという留保を保持。概念分類の末尾は翌頁のカード提示へ接続。',
}


def boundary(start, end, finding, adjacent_path=None):
    item = {'from': start, 'to': end, 'finding': finding}
    if adjacent_path:
        item['adjacent_translation_path'] = adjacent_path
        item['adjacent_translation_hash'] = digest(adjacent_path)
    return item


progress = read('workflow/review_017_018-progress.json')
sources = {}
drafts = {}
all_changes = {}
for packet in PACKETS:
    source_path = f'corpus/packets/pages-{packet[2:]}-compact.json'
    draft_path = f'translations/draft/{packet}.json'
    assert digest(source_path) == EXPECTED_SOURCE[packet]
    assert digest(draft_path) == EXPECTED_DRAFT[packet]
    source = read(source_path)
    draft = read(draft_path)
    assert progress['packets'][packet]['reviewed_ids'] == source['target_ids']
    revised = copy.deepcopy(draft)
    revised['stage'] = 'revised'
    revised['agent'] = AGENT
    revised['self_check'] = {
        'all_target_ids': True, 'meaning_checked': True,
        'numbers_checked': True, 'terminology_checked': True,
        'protected_empty_source_shapes_preserved': True,
    }
    changes = []
    for entry in revised['translations']:
        uid = entry['id']
        if uid == 'u0216-004':
            before = entry['ja']
            assert '注記付きの推論構造' in before
            entry['ja'] = before.replace('注記付きの推論構造', '注釈付きの推論構造')
            changes.append({
                'id': uid, 'field': 'ja', 'category': 'terminology_consistency',
                'issue': 'annotated inference structureはPDF190 u0190-019/020の最新revisedで「注釈付き推論構造」と定義される同一概念であるため、訳語を統一した。',
                'before': before, 'after': entry['ja'],
                'evidence': ['u0190-019', 'u0190-020', 'u0216-004'],
            })
        if uid in REASONS:
            assert not entry.get('preserved_reason')
            changes.append({
                'id': uid, 'field': 'preserved_reason', 'category': 'preservation_metadata',
                'issue': '原綴りを残した理由が未記録であったため、worker-instructions第5項に従い追記した。訳文はこの追記では変更していない。',
                'before': entry.get('preserved_reason'), 'after': REASONS[uid],
            })
            entry['preserved_reason'] = REASONS[uid]
    ids = [t['id'] for t in revised['translations']]
    assert ids == source['target_ids']
    assert len(ids) == len(set(ids))
    by_id = {t['id']: t for t in revised['translations']}
    for unit in source['units']:
        text = by_id[unit['id']]['ja']
        if unit['protected']:
            assert text == unit['en'], unit['id']
            assert by_id[unit['id']].get('preserved_reason'), unit['id']
        if not text:
            assert unit['protected'] and unit['en'] == '', unit['id']
    save(f'translations/revised/{packet}.json', revised)
    sources[packet], drafts[packet], all_changes[packet] = source, draft, changes

previous = 'translations/final/pp181-192.json'
if not (ROOT / previous).exists():
    previous = 'translations/revised/pp181-192.json'

BOUNDARIES = {
    'pp193-204': [
        boundary('u0192-012', 'u0193-013', '前packetの「推論は、」と「知識モデルの仕様という点では、ブラックボックスである。」を連結し、black/boxで切れた原文の主語・限定を保持。', previous),
        boundary('u0194-017', 'u0195-003', '自己報告／プロトコルを連結し、推論構造の詳細度を判断する主な技法という述語につながることを確認。'),
        boundary('u0195-018', 'u0196-003', 'リアルタイムの制御表現に関する指針と、非同期制御・受信・状態遷移の理由を接続。'),
        boundary('u0198-017', 'u0199-033', '左列の領域記述、中央列の知識モデルの動作、右列の説明という三列の説明を、表7.1を挟んで接続。'),
        boundary('u0201-013', 'u0202-022', '最小限の仕様の導入を、表7.2の後に続く領域スキーマ・推論構造・知識ロール・タスクと手法の四項目に接続。'),
        boundary('u0202-033', 'u0203-003', '追加資料の列挙の後に、面接とプロトコルの書き起こしを付録に加える記述が続くことを確認。'),
        boundary('u0204-010', 'u0205-003', '「PC-PACKという知識獲得ツールセットを用いるが、これは」から「これらの技法の利用を支援する。」へ接続し、whichの先行詞を保持。', 'translations/revised/pp205-216.json'),
    ],
    'pp205-216': [
        boundary('u0204-010', 'u0205-003', '前packetからのPC-PACKの関係節と、シナリオおよびデモ版のダウンロードの記述を確認。原書刊行時の記述を現在の情報へ更新していない。', 'translations/revised/pp193-204.json'),
        boundary('u0205-011', 'u0206-003', '収集・書き起こし・分析の労力に続き、領域専門家の時間の最小化と有用知識の最大化を述べる列挙として接続。'),
        boundary('u0207-011', 'u0208-003', '頁末「医療」と次頁「診断」を接続し、確率値の評価が難しいという例の対象を保持。'),
        boundary('u0211-011', 'u0212-003', '「よく構造化された回答が」から「専門家から得られたことが分かる。」へ接続し、第二段階のルール確認へ続く。'),
        boundary('u0215-011', 'u0216-003', '「不可欠かもしれないのは、」から「専門家がタスクを遂行する様子を観察することである。」へ接続し、mayの留保を保持。'),
        boundary('u0216-012', 'u0217-003', '「最も単純な形式では、専門家に」から「それぞれに概念語が印刷されたカードを何枚か渡す。」へ接続。カードの固定／任意の山数と反復は隣接draftで確認した。', 'translations/draft/pp217-228.json'),
    ],
}

VISUALS = {
    'pp193-204': [
        {'pdf_page': 193, 'figure': '7.2', 'finding': '上下方向のミドルイン／ミドルアウト、制御とロール対応付け、スキーマの型と知識ベースの式の位置関係を確認。'},
        {'pdf_page': 194, 'figure': '7.3', 'finding': '未確定機能の角丸箱と選択推論の楕円を区別。鑑別候補群から焦点、検査、確定結果への関係、無文字のprotected図形3単位を確認。'},
        {'pdf_page': 199, 'table': '7.1', 'finding': '三列と全行の対応、数値・属性パス・列挙値、候補仮説の検査と排除、次候補への移行を確認。battery.status == lowの二重等号も原画像どおり保持。'},
        {'pdf_page': 202, 'table': '7.2', 'finding': '文書項目七つの名称と全説明、KM-1の番号、本文の最小仕様および追加資料との対応を確認。'},
    ],
    'pp205-216': [
        {'pdf_page': 207, 'finding': 'Samurai usually explicate their knowledge verbally.が原PDFでも肯定形であることを独立に確認。確率ルールの否定、X、0.9・0.95・0.79も照合。'},
        {'pdf_page': 210, 'table': '8.1', 'finding': 'P1–P6の質問と効果の対応を確認。P5の条件否定、P6の話題のプレースホルダ、10分とa–c・段階1–3の列挙を確認。'},
    ],
}

for packet in PACKETS:
    source = sources[packet]
    revised_path = f'translations/revised/{packet}.json'
    revised = read(revised_path)
    changes = all_changes[packet]
    visuals = copy.deepcopy(VISUALS[packet])
    for visual in visuals:
        visual['path'] = f"workflow/review_017_018-source/page-{visual['pdf_page']}.png"
        assert (ROOT / visual['path']).exists()
    review = {
        'packet_id': packet, 'stage': 'source_review', 'status': 'complete', 'agent': AGENT,
        'draft_agent': drafts[packet]['agent'],
        'source_path': f'corpus/packets/pages-{packet[2:]}-compact.json',
        'draft_path': f'translations/draft/{packet}.json', 'revised_path': revised_path,
        'source_hash': EXPECTED_SOURCE[packet], 'draft_hash': EXPECTED_DRAFT[packet],
        'revised_hash': digest(revised_path),
        'reviewed_ids': source['target_ids'], 'reviewed_unit_count': len(source['target_ids']),
        'review_method': 'draft作者とは別の担当者が、凍結compact原文とdraftの全単位をID順に一つずつ読み、本文・図表ラベル・保護されたコードの日本語注記まで対照した。未読の単位は合格に含めていない。',
        'changes': changes, 'unresolved': [],
        'page_checks': [
            {'pdf_page': page, 'reviewed_ids': [u['id'] for u in source['units'] if u['page'] == page], 'finding': PAGE_CHECKS[page]}
            for page in range(source['page_start'], source['page_end'] + 1)
        ],
        'boundary_checks': BOUNDARIES[packet], 'visual_source_checks': visuals,
        'confirmed_source_notes': (
            [{'id': uid, 'status': 'source_confirmed_and_preserved', 'finding': '原文が空のprotected図形であることを原画像で確認。jaは空文字のまま保持し、preserved_reasonの原図形保持を維持。'} for uid in ['u0194-008', 'u0194-012', 'u0194-013']]
            if packet == 'pp193-204' else
            [{'id': 'u0207-003', 'status': 'source_confirmed_and_noted', 'finding': 'Samurai usually explicate their knowledge verbally.という肯定文を原PDFで独立確認。周辺との緊張関係を理由に否定を補わず、既存の訳とnotesを保持した。'}]
        ),
        'checks': {
            'every_source_and_draft_unit_read': True,
            'meaning_modifiers_conditions_negation_modality_checked': True,
            'numbers_units_references_and_citations_checked': True,
            'type_hierarchy_part_whole_and_instances_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'figure_table_labels_full_text_checked': True,
            'protected_code_and_full_japanese_notes_checked': True,
            'adjacent_page_and_packet_connections_checked': True,
            'all_target_ids_once': True,
            'no_unjustified_empty_translations': True,
            'protected_empty_source_shapes_preserved': True,
            'changes_reread_against_source': True,
            'source_and_draft_files_unchanged': True,
        },
        'summary': {
            'reviewed_units': len(source['target_ids']),
            'translation_text_changes': sum(c['field'] == 'ja' for c in changes),
            'metadata_changes': sum(c['field'] != 'ja' for c in changes),
            'protected_empty_units': [u['id'] for u in source['units'] if u['protected'] and u['en'] == ''],
            'shortened_label_count': sum(bool(t.get('ja_short')) for t in revised['translations']),
            'unresolved_count': 0,
        },
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    save(f'reviews/source/{packet}.json', review)
    assert digest(review['source_path']) == EXPECTED_SOURCE[packet]
    assert digest(review['draft_path']) == EXPECTED_DRAFT[packet]
    print(packet, json.dumps(review['summary'], ensure_ascii=False), review['revised_hash'])

progress['status'] = 'source_review_complete_terms_review_pending'
progress['updated_at'] = datetime.now(timezone.utc).isoformat()
for packet in PACKETS:
    progress['packets'][packet]['changes'] = all_changes[packet]
    progress['packets'][packet]['revised_hash'] = digest(f'translations/revised/{packet}.json')
    progress['packets'][packet]['review_path'] = f'reviews/source/{packet}.json'
progress.pop('translation_change_pending', None)
save('workflow/review_017_018-progress.json', progress)
