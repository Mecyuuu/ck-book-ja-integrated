import copy
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_027_028'


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, data):
    (ROOT / path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


state = read('workflow/review_027_028_state.json')
assert state['read_pages'] == list(range(313, 337))
assert state['agent'] == AGENT
now = datetime.now(timezone.utc).isoformat()

boundaries = {
    'pp313-324': [
        {'from': 'u0312-010', 'to': 'u0313-014', 'finding': '前packet revisedとcontextを実読。「両方の実装のソースコードは、CommonKADSのウェブサイトにある（序文参照）。」と接続する。'},
        {'from': 'u0313-019', 'to': 'u0314-003/u0314-004', 'finding': 'Prologの三層の列挙1→2→3がページをまたいで続く。'},
        {'from': 'u0317-012', 'to': 'u0318-003/u0318-004/u0318-005', 'finding': '三つの実装活動の導入から1〜3の列挙へつながる。直前のアプリケーション固有拡張の三つ/四つという原書の不整合とは区別。'},
        {'from': 'u0318-013', 'to': 'u0319-011', 'finding': '「例えば、図12.4の下部にあるコードを…比較されたい。」と接続し、図を挟む本文継続を保持。'},
        {'from': 'u0319-013', 'to': 'u0320-038', 'finding': '「それは三つのサブビューから成る。」と接続する。'},
        {'from': 'u0320-040', 'to': 'u0321-055', 'finding': '「システムは、新たな情報がいずれかのテキスト領域に書き込まれるたびに停止し…」と接続する。'},
        {'from': 'u0321-056', 'to': 'u0321-057', 'finding': '原文のabstraction/task分割に従い、「抽象化タスクは終了する。」と接続。原文に欠ける参照の閉じ括弧は訳で補ったことをnotesに保持。'},
        {'from': 'u0321-059/u0321-061/u0321-060', 'to': 'u0322-063', 'finding': '読順を原画像で独立承認。括弧内の参照後に「これにより、申請者には、その住宅への入居資格があると決定される。」と接続。表示順のみrootが適用。'},
        {'from': 'u0322-067', 'to': 'u0323-063', 'finding': '「図12.9は、アーキテクチャの概要を示している。」と接続する。'},
        {'from': 'u0323-066', 'to': 'u0324-015', 'finding': '汎用タスクの実装を特定アプリケーション向けにインスタンス化する必要がある、という主述と必要性を接続。'},
        {'from': 'u0324-017', 'to': 'u0325-039', 'finding': '「これによって、同じテンプレートを組み込むほかのアプリケーションで、『モデル』の一部を使いやすくなる。」と接続する。両packetの全単位を独立照合済み。'},
    ],
    'pp325-336': [
        {'from': 'u0324-017', 'to': 'u0325-039', 'finding': 'MVCのモデルを領域非依存のタスク固有部分とアプリケーション固有部分に分けることによる再利用のしやすさを正しく接続。'},
        {'from': 'u0325-042', 'to': 'u0326-003', 'finding': '二種類のフレームワークの列挙から、エージェント指向フレームワークの適用条件へ「後者は、ある行為主体の仕事やタスクを…」と接続。'},
        {'from': 'u0327-041', 'to': 'u0328-046', 'finding': '「CommonKADSトレーサは、Prologのトレーサと同様に…推論過程の記録を表示する。」と接続。'},
        {'from': 'u0328-049', 'to': 'u0329-067', 'finding': 'タスクの実装クラスに関する説明が、知識ロールと推論にも当てはまる、という同一の指示対象を保持。'},
        {'from': 'u0329-069', 'to': 'u0330-003/u0330-004', 'finding': 'アプリケーション開発者が記述するコードとして、領域知識の表現とテンプレートの拡張を列挙する。'},
        {'from': 'u0332-043', 'to': 'u0334-001/u0334-002', 'finding': '第12章最後の図12.15の説明は完結。PDF333は対象単位のない空白ページで、PDF334から第13章となる。'},
        {'from': 'u0334-013', 'to': 'u0335-003/u0335-004', 'finding': '高度な領域モデリング構成要素の列挙3→4→5がつながり、数理言語とスキーマのモジュール化を落とさない。'},
        {'from': 'u0336-011', 'to': 'u0337-018', 'finding': '次packetのrevisedとcontextを実読。「問題はしばしば、どちらの木も満足のいくものではないことである。」と接続する。対象外の単位は変更していない。', 'next_ja_checked': 'どちらの木も満足のいくものではないことである。例えば、左の木では急性肺炎を扱えず、右の木ではウイルス性肺炎について同じことがいえる。'},
    ],
}

source_issues = {
    'pp313-324': [
        {'id': 'u0315-010', 'pdf_page': 315, 'issue': 'キャプションはis-a、図12.2のコードはis_a。', 'action': '原文と既存の対照注記を保持。', 'status': 'source_inconsistency_noted_and_preserved', 'translation_blocker': False},
        {'id': 'u0317-010', 'pdf_page': 317, 'issue': 'three typesという本文に対し、直前の箇条書きは4項目で次頁もfour items。原画像で確認。', 'action': '三つという原文とdraftの疑義注記を保持。', 'status': 'source_inconsistency_noted_and_preserved', 'translation_blocker': False},
        {'id': 'u0318-009', 'pdf_page': 318, 'issue': '本文はappend節を指すが図12.4の実際のコードはunion。両原画像で確認。', 'action': '本文のappend、コードのunion、draftの疑義注記を保持。', 'status': 'source_inconsistency_noted_and_preserved', 'translation_blocker': False},
        {'id': 'u0318-011/u0318-012', 'pdf_page': 318, 'issue': '文章の末尾ピリオドが凍結corpusでは文章より先の単位にある。', 'action': '012→011の表示読順を原画像で独立承認。', 'status': 'display_reading_order_approved', 'review_file': 'reviews/source/reading-order-p0318-flow-009.json', 'translation_blocker': False},
        {'id': 'u0321-056', 'pdf_page': 321, 'issue': '原文は括弧内参照の閉じ括弧が欠けている。原画像で確認。', 'action': '日本語で閉じ括弧を補う既存方針とその明示注記を保持。', 'status': 'source_inconsistency_noted_and_preserved', 'translation_blocker': False},
        {'id': 'u0321-060/u0321-061', 'pdf_page': 321, 'issue': '原文の描画順により括弧内参照の対象より閉じ括弧後の文章が先行する。', 'action': '059→061→060→次頁063の読順を原画像で独立承認。', 'status': 'display_reading_order_approved', 'review_file': 'reviews/source/reading-order-p0321-flow-009.json', 'translation_blocker': False},
        {'id': 'u0322-052', 'pdf_page': 322, 'issue': '凍結原文のNew value for role "norm":に対し、原画像はNew value for role "norms":。原書の誤植ではなく原画面からの転記不一致。', 'action': 'revisedのjaは凍結原文normを保持し、原画像のnormsを注記。rootが独立確認済みで、承認済み転記訂正overlayと別担当finalによるnormsへの修正に引き継ぐ。', 'status': 'source_transcription_discrepancy_independently_confirmed', 'evidence_image': 'workflow/review_027_028_p0322_detail.png', 'independent_confirmation': '/root', 'translation_blocker': False},
    ],
    'pp325-336': [
        {'id': 'u0329-039', 'pdf_page': 329, 'issue': '原画面右端のpointer to _systemは欠けがあり、型名の完全な表記は確定できない。', 'action': '凍結原文の暫定転記、原画像への参照、uncertain_source注記を保持。見えない先を補完しない。', 'status': 'unresolved_source_uncertainty_preserved', 'translation_blocker': False},
        {'id': 'u0329-066', 'pdf_page': 329, 'issue': '原画面の下端には判読不能な文字領域がある。', 'action': '図キャプションの注記と原画像を保持し、推測による文字補完を行わない。', 'status': 'unresolved_source_uncertainty_preserved', 'translation_blocker': False},
        {'id': 'u0335-012/u0336-007', 'pdf_page': 335, 'issue': '本文はSUPERTYPE-OF、図13.1のコードはSUPER-TYPE-OFと綴る。両原画像で確認。', 'action': '双方の綴りと既存の対照注記を保持する。', 'status': 'source_inconsistency_noted_and_preserved', 'translation_blocker': False},
    ],
}

source_hashes = {}
validation = []
for packet in ['pp313-324', 'pp325-336']:
    source_path = f'corpus/packets/pages-{packet[2:]}-compact.json'
    draft_path = f'translations/draft/{packet}.json'
    revised_path = f'translations/revised/{packet}.json'
    p = read(source_path)
    draft = read(draft_path)
    source_hashes[packet] = sha(source_path)
    assert source_hashes[packet] == state['input_hashes'][packet]['source_compact_hash']
    assert sha(draft_path) == state['input_hashes'][packet]['draft_hash']
    assert [t['id'] for t in draft['translations']] == p['target_ids']
    revised = copy.deepcopy(draft)
    revised['stage'] = 'revised'
    revised['agent'] = AGENT
    changes = []
    for i, t in enumerate(revised['translations']):
        if t['id'] in state['changes']:
            item = state['changes'][t['id']]
            assert t == item['before']
            revised['translations'][i] = copy.deepcopy(item['after'])
            for field in ['ja', 'notes', 'preserved_reason', 'ja_short']:
                if t.get(field) != item['after'].get(field):
                    changes.append({'id': t['id'], 'field': field, 'issue': item['issue'], 'before': t.get(field), 'after': item['after'].get(field)})
    revised['self_check'] = {'all_target_ids': True, 'meaning_checked': True, 'numbers_checked': True, 'terminology_checked': True, 'independent_source_review_completed': True}
    write(revised_path, revised)
    rd = {t['id']: t for t in revised['translations']}
    assert [t['id'] for t in revised['translations']] == p['target_ids']
    assert len(rd) == len(p['target_ids'])
    assert all(t['ja'] or (not u['en'] and u.get('protected')) for u, t in zip(p['units'], revised['translations']))
    assert all(hashlib.sha256(u['en'].encode()).hexdigest() == u['en_sha256'] for u in p['units'])
    protected = [u['id'] for u in p['units'] if u.get('protected')]
    assert all(rd[u['id']]['ja'] == u['en'] for u in p['units'] if u.get('protected'))
    retained = [u['id'] for u in p['units'] if rd[u['id']]['ja'] == u['en']]
    assert all(rd[uid].get('preserved_reason') for uid in retained)
    # ASCII numeric mismatch flags are reviewed, not treated as semantic approval.
    numeric = []
    for u in p['units']:
        en_nums = Counter(re.findall(r'\d+(?:[.,]\d+)*', u['en']))
        ja_nums = Counter(re.findall(r'\d+(?:[.,]\d+)*', rd[u['id']]['ja']))
        if en_nums != ja_nums:
            numeric.append({'id': u['id'], 'en': dict(en_nums), 'ja': dict(ja_nums)})
    numeric_explanations = {
        'u0313-013': 'first/second/third layer→第1/第2/第3層。',
        'u0313-019': 'The first layer→第1層。列挙番号1も保持。',
        'u0314-003': 'The second layer→第2層。列挙番号2も保持。',
        'u0314-004': 'The third layer→第3層。列挙番号3も保持。',
        'u0315-010': 'second argumentが2回→第2引数が2回。',
        'u0318-004': 'four items→4項目。',
        'u0318-007': 'second step→第2ステップ。列挙番号(1)〜(4)も保持。',
        'u0318-010': 'first/second/third/fourth argument→第1/第2/第3/第4引数。列挙番号2も保持。',
        'u0321-054': 'last two lines→最後の2行。',
        'u0321-056': 'second/two times/last two lines→2番目/2回/最後の2行。',
    } if packet == 'pp313-324' else {}
    expected_numeric = set(numeric_explanations)
    assert {n['id'] for n in numeric} == expected_numeric, numeric
    for n in numeric:
        n['manual_review'] = numeric_explanations[n['id']]
    evidence = []
    for e in state['read_evidence']:
        ids = [u['id'] for u in p['units'] if e['pages'][0] <= u['page'] <= e['pages'][1]]
        if ids:
            evidence.append({'pdf_pages': e['pages'], 'ids': ids, 'count': len(ids), 'finding': e['finding']})
    reviewed_ids = [uid for e in evidence for uid in e['ids']]
    assert reviewed_ids == p['target_ids']
    check = {
        'packet_id': packet, 'target_count': len(p['target_ids']), 'reviewed_count': len(reviewed_ids), 'revised_count': len(rd),
        'exact_once_in_source_order': True, 'source_en_hashes_match': True, 'source_and_draft_unchanged_since_review_start': True,
        'protected_units_unchanged': protected, 'permitted_empty_units': [u['id'] for u in p['units'] if not u['en']],
        'unchanged_source_units_with_preservation_reason': retained,
        'code_and_comment_units_unchanged': [u['id'] for u in p['units'] if u['kind'] in ['code', 'code_comment']],
        'numeric_tokens_match_except_reviewed_word_to_digit_conversions': True,
        'numeric_flags_reviewed': numeric,
        'numeric_flag_explanation': '原文の英語綴り数詞を数字にした10単位を個別に照合した。各フラグのmanual_reviewに対応を記録。数量は一致し、参照番号や数値の欠落はない。' if numeric else 'ASCII数値トークンの多重集合は全単位で一致。',
        'changed_ids': sorted({c['id'] for c in changes}), 'final_proofreading_performed': False,
    }
    visual = [v for v in state['visual_source_checks'] if p['page_start'] <= v['pdf_page'] <= p['page_end']]
    for v in visual:
        v.setdefault('image_path', f"/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf/page-{v['pdf_page']:04d}.png")
    receipt = {
        'packet_id': packet, 'stage': 'source_review', 'status': 'complete', 'agent': AGENT,
        'source_hash': source_hashes[packet], 'source_compact_hash': source_hashes[packet], 'source_packet_file': source_path,
        'draft_hash': sha(draft_path), 'revised_hash': sha(revised_path), 'reviewed_ids': reviewed_ids, 'reviewed_unit_count': len(reviewed_ids),
        'read_evidence': evidence, 'changes': changes, 'visual_source_checks': sorted(visual, key=lambda v: v['pdf_page']),
        'boundaries': boundaries[packet], 'checks': check,
        'terminology_review': {'file': 'standards/proposals/review_027_028_terms.json', 'term_count': 17, 'status': 'independently_reviewed'},
        'source_issues': source_issues[packet],
        'unresolved': [x for x in source_issues[packet] if x['status'] == 'unresolved_source_uncertainty_preserved'],
        'review_scope_note': '全対象の原文・draft ja・notes・保持理由を1件ずつ独立に実読したsource review。ID・ハッシュ・数字・コード保護の機械検査は補助であり意味の正しさの代替ではない。必要な原画像を19頁で実見した。原書由来の不整合と判読不能を注記付きで保持し、最終の再校正は別担当の工程として残す。',
        'completed_at': now,
    }
    write(f'reviews/source/{packet}.json', receipt)
    validation.append(check)

proposal_path = 'standards/proposals/draft_027_028_terms.json'
terms = copy.deepcopy(read(proposal_path))
assert len(terms) == 17
decisions = {
    'baseline architecture': ('u0314-006/007/012で、小規模なO-O基本機能と表示更新の分離を行う基盤であることを確認。管理上のbaselineと区別する定義を採用。', 'Prolog実装アーキテクチャの構成層であり、CommonKADSのモデル体系や設計モデルの上位型ではない。', 'baselineはこの文脈の一般的なアーキテクチャ名であり、プロジェクト管理上の確定版とは別義。'),
    'object-oriented primitive': ('u0314-007〜011の三種類と図12.2のDEFINITIONS/ACTIONS/QUERIESを原画像でも照合。classesを三つの種類と解することを確認。', '基本アーキテクチャに属する機能群。定義/動作/問合せという分類とオブジェクトのクラス継承を区別する。', 'O-Oはobject-orientedの略記。コードの各述語名とは区別する一般概念。'),
    'framework': ('u0325-041はオブジェクト指向フレームワークの定義であり、制御方式にはtypically、既定実装にはwherever possibleの限定がある。既存の広い定義を保った上で、両限定と適用範囲を明示する。', 'サービスを提供するサブシステムであり、クラス群はその構成要素。領域指向/エージェント指向はフレームワークの種類。', 'AionやCommonKADSという固有名とは別の実装概念。'),
    'domain-oriented framework': ('u0325-042と次頁u0326-003の境界を接続し、領域の情報構造を対象とする第1の種類として確認。', 'frameworkの種類。domain schema自体の別名や、agent-oriented frameworkの構成要素ではない。', '特定製品名ではなく対象に基づく一般的分類名。'),
    'agent-oriented framework': ('u0325-042〜u0326-004で行為主体の仕事またはタスクを実装する用途、知識/通信モデルとの対応を確認。', 'frameworkの種類。エージェントモデル自体やエージェントという実行主体とは区別する。', 'agentは人に限らない。本章のAion実装はこの種類の具体例。'),
    'Hollywood principle': ('u0325-041のdon’t call us, we’ll call youと、フックにアプリケーションコードを提供するコールバックの向きを照合。', '制御の原則であり、frameworkやhookの上位型ではない。', '原文で命名された原則の名称。引用は日本語で対応させる。'),
    'hook': ('u0325-041/0326-009/0329-067で提供側のフレームワークと実装側のアプリケーション、精緻化/オーバーライドの機能を確認。', '拡張箇所であり、インターフェースはその実現手段。型そのものや知識ロールそのものと同一視しない。', '汎用的な拡張機構の呼称で、Aionの特定クラス名ではない。'),
    'framework layer': ('u0323-064と図12.10でframelibの役割を確認。u0326-006では小さなobserverライブラリもこの層に含むので、framelibだけで層が尽くされると読めない定義に補強。', 'Aionの四つのアーキテクチャ層の一部。層間関係は構成と利用であり、クラス継承ではない。', 'framelib/FrameLIBは実装ライブラリの識別子。FrameAgentはそこで定義されるクラス。'),
    'CommonKADS layer': ('u0323-065の現時点では知識モデルオブジェクトに限るという範囲、u0326-008のクラス/動的ロール、u0327-041の追跡機能を確認。', 'アーキテクチャの構成層。分析の知識モデルを実装することと、その上位型であることは異なる。', 'CommonKADSの固有名とcommonkadslibの識別子を保持する。'),
    'task-template layer': ('u0323-066→0324-015のインスタンス化、u0324-017のMVCモデル分割、u0328-045/048/049のtask type実装を照合。', 'タスク型/テンプレートの実装を提供する構成層。領域非依存の部分と応用領域固有部分を分ける。', 'assessmentlibは本事例の具体的ライブラリであり、層全体の同義語ではない。'),
    'application layer': ('u0324-016とu0329-069〜0330-007でライブラリの単位、領域知識、対応付け、推論手法、複数テンプレート時の戦略的知識の条件を確認。', '汎用層を利用するアーキテクチャの構成部分。アプリケーションが下位層のサブタイプであるという意味ではない。', 'housinglibは具体例の識別子であり、application layer一般とは区別する。'),
    'frame agent': ('u0325-019/020と図12.10、u0327-021/028と図12.11によりFrameAgent→TaskObject→Task、およびFrameAgent→Inferenceを確認。直接/間接の継承が分かる定義へ補強。', '実装クラスの継承。分析時のタスク分解と基本推論の関係を実装の型階層へ一般化しない。', 'FrameAgentという実装識別子を保持し、自然言語のframe agentはフレームエージェントとする。'),
    'interface': ('u0326-005のmay/need、Javaとの類似、single inheritanceの制約、008/009の動的ロールと特殊化フックを確認。既存用語集の一般的な接点/契約という意味を失わないよう、Aion文脈の説明を併記する定義に修正。', 'インターフェースは実装の契約を定める。IDynamicRoleで動的知識ロールを実装することと、全インターフェースが知識ロールであることは異なる。', '一般語とAion/Javaの技術用語を区別する。先頭Iは本実装の命名規約である。'),
    'observer pattern': ('u0326-006の汎用監視パターンとu0327-041のCommonKADSトレーサへの使用を確認。', '名前付きデザインパターンの一例。監視タスクmonitoringそのものや、トレーサの上位クラスではない。', 'observerというパターンの原名に対応する。ライブラリ識別子observer_libは原綴りを保持。'),
    'tracer': ('u0320-040/0321-055の追跡と停止、u0328-046/0330-010/011のデバッグ・専門家への実演、三画面の対象を確認。', '追跡する機能と出力のreasoning traceを区別する。推論知識/タスク知識そのものの構成要素として定義しない。', 'CommonKADS tracerやCK-viewerは文脈上の具体的実装であり、tracer一般と同義ではない。'),
    'disjointedness': ('u0335-010のat most oneとoverlapping、u0335-012と図13.1の複数所属/所属なしの許容を確認。', '下位型関係の意味的性質。網羅性とは独立であり、0個の下位型への所属の可否をこれだけでは決めない。', '一般語の分離ではなく型の意味に限る用語。DISJOINTの構文キーワードは原綴り保持。'),
    'completeness': ('u0335-011のat least oneとpartial、u0335-012と図13.1のCOMPLETE:NOを確認。', '下位型関係の網羅性。排他性とは独立であり、多重所属を網羅性だけでは排除しない。', '本箇所の網羅性を、実装/仕様の一般的完全性とは区別する。COMPLETEはコード内で保持。'),
}

new_definitions = {
    'framework': '再利用のためのソフトウェア構造と拡張点の枠組み。第12章のオブジェクト指向フレームワークは、関連するサービスの集合を提供する拡張可能なサブシステムであり、協調するまとまりのあるクラス群から成る。通常はハリウッドの原則に基づくコールバック型の制御方式を使い、フックへアプリケーション固有のコードを与えて拡張する。フックには、可能な場合に既定の実装を提供する。',
    'framework layer': 'Aion実装の四つの層のうち、タスク指向アプリケーションのフレームワークを実現する基本的なアーキテクチャ機能を提供する層。framelibでFrameAgentなどのクラスと関連インターフェースを定義し、状態変化を監視するオブザーバパターンの小さなライブラリも含む。各層の関係はアーキテクチャの構成関係であり、型の上下位関係ではない。',
    'frame agent': '第12章のAionフレームワークで、能動的な行為主体のようなオブジェクトを表す一般クラスの概念。図12.10と図12.11では、TaskObjectとInferenceがFrameAgentの下位クラスで、TaskはTaskObjectの下位クラスである。これは実装上のクラス継承関係であり、知識モデルの機能分解におけるタスクと推論の関係とは区別する。コード識別子FrameAgentは原綴りを保持する。',
    'interface': '外部主体との接点や、ソフトウェア要素間の契約・操作の定義を指す。第12章のAionでは、クラス内部の定義を含まないクラス定義として捉えられ、アプリケーションオブジェクトが担う必要のある、または担えるロールを指定する。Javaのインターフェースに類似し、既存クラスへクラスのパターンや振る舞いのパターンを加えて単一継承の制約に対処する。ここでいう実装の契約としての意味と、UIなどの接点一般という用法は文脈で区別する。',
}

for t in terms:
    en = t['en']
    reason, hierarchy, proper = decisions[en]
    t.update({'review_reason': reason, 'hierarchy_review': hierarchy, 'proper_term_review': proper,
              'decision': 'accept', 'translation_decision': 'retain_draft_ja', 'definition_decision': 'retain_draft_definition', 'relations_decision': 'retain_draft_relations'})
    if en in new_definitions:
        t['original_definition_ja'] = t['definition_ja']
        t['definition_ja'] = new_definitions[en]
        t['decision'] = 'accept_with_definition_revision'
        t['definition_decision'] = 'revise_scope_or_semantics'
    if en == 'framework layer':
        t['source_unit_ids'].append('u0326-006')
    if en == 'frame agent':
        t['source_unit_ids'].append('u0327-028')
        t['original_relations'] = copy.deepcopy(t['relations'])
        t['relations'].append({'type': 'supertype_of', 'target_en': 'task implementation class'})
        t['relations_decision'] = 'add_transitive_supertype_relation_to_task_implementation_class'
    t['independently_checked_source_ids'] = list(t['source_unit_ids'])

term_review = {
    'agent': AGENT, 'status': 'independently_reviewed',
    'basis': 'PDF313–336の凍結原文とdraft全705単位の原文・ja・notes・保持理由を独立に実読し、17語の全参照元を確認。図12.1–12.15および図13.1は原画像で照合。用語の採用訳、条件と範囲、構成/型継承/実装/ロールの関係、固有名と識別子の扱いを確認した。',
    'proposal_hash': sha(proposal_path), 'source_hashes': source_hashes, 'source_compact_hashes': source_hashes,
    'term_count': len(terms), 'decision_counts': dict(Counter(t['decision'] for t in terms)), 'terms': terms,
    'conceptual_audit': [
        'Prologの三層とAionの四層はアーキテクチャの構成であり、型継承ではない。',
        '実装クラスのFrameAgent/TaskObject/Task/Inferenceの型階層と、分析時のタスク分解を区別した。',
        'インターフェースは動的ロールや拡張フックを実装する機構であり、知識ロール一般と同一視しない。',
        'タスクテンプレートは領域非依存のタスク固有実装で、アプリケーション層の領域知識やインスタンスと分ける。',
        '排他性の高々一つと網羅性の少なくとも一つは独立の意味的性質。図13.1のNO/NOは複数所属と無所属の双方を許容する。',
    ],
    'unresolved': [], 'completed_at': now,
}
write('standards/proposals/review_027_028_terms.json', term_review)
for packet in source_hashes:
    path = f'reviews/source/{packet}.json'
    receipt = read(path)
    receipt['terminology_review']['sha256'] = sha('standards/proposals/review_027_028_terms.json')
    write(path, receipt)

write('workflow/review_027_028_selfcheck.json', {'agent': AGENT, 'status': 'complete', 'reviewed_unit_count': 705, 'checks': validation, 'changed_unit_count': len(state['changes']), 'term_count': 17, 'term_decision_counts': term_review['decision_counts'], 'display_reading_order_reviews': ['reviews/source/reading-order-p0318-flow-009.json', 'reviews/source/reading-order-p0321-flow-009.json'], 'final_proofreading_performed': False, 'completed_at': now})
state['status'] = 'complete_source_review'
state['completed_at'] = now
write('workflow/review_027_028_state.json', state)
print(json.dumps({'reviewed_units': 705, 'changed_units': len(state['changes']), 'validation': [{'packet': v['packet_id'], 'count': v['reviewed_count'], 'changes': len(v['changed_ids'])} for v in validation], 'terms': term_review['decision_counts']}, ensure_ascii=False))
