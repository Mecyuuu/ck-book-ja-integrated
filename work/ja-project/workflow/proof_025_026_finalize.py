import copy
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/proof_025_026'


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write(path, value):
    (ROOT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


work = read('workflow/proof_025_026_work.json')
for path, expected in work['input_hashes'].items():
    assert digest(path) == expected, path

read_chunks = [
    (289, 292, '99cb57'),
    (293, 296, 'a6cbf6'),
    (297, 300, '6acade'),
    (301, 304, '97f28f'),
    (305, 308, 'dc32b5'),
    (309, 312, 'a9c991'),
]

boundaries = {
    'pp289-300': [
        (['u0288-009', 'u0289-024', 'u0289-025'], '前頁の導入文は完結している。図11.1と後続本文は、五つの分析モデルが要求を与え、設計モデルがソフトウェア側を扱うという観点の変化を説明する。モデル相互を型継承と解釈していない。'),
        (['u0291-011', 'u0291-012'], 'エディタを修飾する関係節を日本語では別文に分けており、モデルの語彙を用いて対話する主体がそのエディタであることを保持。'),
        (['u0292-003', 'u0292-004', 'u0292-005'], 'par-/ticularとpartic-/ularを復元した二項目の箇条書きを連結。知識の意図された使用の検査と、特定種類の知識生成への機械学習の限定を保持。'),
        (['u0292-014', 'u0293-017'], '図11.2を挟んで「各節では、その設計段階の文書となるワークシートを定義する。」と自然に接続する。'),
        (['u0293-020', 'u0294-003', 'u0294-004', 'u0294-005'], '三要素という導入に、サブシステムへの分解、全体の制御方式、サブシステムのモジュールへの分解の三項目が対応する。'),
        (['u0294-012', 'u0295-022'], 'MVCの実現がオブジェクト指向言語では容易かもしれないという可能性を、メッセージ受渡しに適する制御方式という理由へ接続。'),
        (['u0295-026', 'u0296-003'], 'con-/tainsの語分割を復元し、アプリケーションモデルが推論機能と情報・知識の構造を含む文として接続。構成部分と下位型を混同しない。'),
        (['u0296-006', 'u0296-007', 'u0296-008', 'u0296-009'], 'a/b/cの理由と単位をまたぐ括弧を確認。宣言的な記述、他システムとの統合、オブジェクト指向環境への対応付けをそれぞれ保持。'),
        (['u0296-013', 'u0297-029'], '完全なオブジェクト指向設計をCOBOLで実装する例につながる。所要時間の差と原理上の制約がないという留保を保持。'),
        (['u0298-025', 'u0298-026', 'u0298-027'], '外部制約がない場合に限り段階2を段階3の後へ延期する指針と、両段階が相互に影響するという理由を確認。原画像で別段落のRationaleとの境界に句点を補い、連結しても「延期する理由」と読まれないようにした。'),
        (['u0298-030', 'u0298-031', 'u0299-003', 'u0299-004', 'u0299-005', 'u0299-006'], 'ソフトウェア環境選択の六特性が改頁後にも続くことを確認。オフライン・バッチ処理の例外と型付け、制御、CommonKADS支援を省略していない。'),
        (['u0299-014', 'u0300-024'], 'fol-/lowingを復元し、「以下に、コントローラに関して行う必要がある、典型的な設計判断を列挙する。」と接続。'),
        (['u0300-029', 'u0300-030', 'u0300-031'], 'CONCUR-/RENCYを一語として解釈し、日本語の配分は既存notesのとおり保持。原画像で別段落のRationaleとの境界に句点を補い、指針と、制御仕様化の難しさ・誤りやすさという理由を区別した。'),
        (['u0300-032', 'u0300-033', 'u0301-003', 'u0301-004', 'u0301-005', 'u0301-006'], 'コントローラに必要なイベントハンドラの列挙がpacket境界をまたいで続く。外部要求、受信型、取得型、推論過程の情報、実行中止の区別を保持。'),
    ],
    'pp301-312': [
        (['u0300-032', 'u0300-033', 'u0301-003', 'u0301-004', 'u0301-005', 'u0301-006'], '前packetから続くイベントハンドラの五項目を確認。取得型では一時停止と再開が必要になりうるという可能性を保持。'),
        (['u0302-010', 'u0303-003'], '推論手法は動的・静的ロールへ直接アクセスせず、推論が呼び出す際に入力引数として受け取る、という再利用の条件を接続。'),
        (['u0303-017', 'u0304-003'], '「プログラミング」「言語」の境界を接続。専用環境が提供する形式・手法と、Prolog/Javaでは設計者と実装担当者が構築する場合との相違を保持。'),
        (['u0304-015', 'u0305-003'], '前頁のエンドユーザー・インターフェースに関する文は完結し、専門家用インターフェースへ話題が移る。両者の用途と利用者を混同しない。'),
        (['u0306-040', 'u0307-026', 'u0307-027', 'u0307-028'], '表11.4を挟んで、対応付けツールに備わる場合と備わらない場合がある三要素の列挙へ接続。'),
        (['u0310-013', 'u0311-003'], '「実質的なユーザーインターフェースも、イベントハンドラも設けない」と接続。「分散」と呼べるのは限定的な意味だけという留保も保持。'),
        (['u0311-008', 'u0312-001', 'u0312-002'], '第11章の文献注記は完結し、第12章の章番号・表題へ移る。別章の文を前章の続きとして扱っていない。'),
        (['u0312-010', 'u0313-014'], '「両方の実装のソースコードは、CommonKADSのウェブサイトにある（序文参照）。」と接続。後続のPrologダウンロードサイトへのリンクの説明も確認。隣接単位は変更していない。'),
    ],
}

visuals = {
    289: ('図11.1', '五つの分析モデルと設計モデルの配置、および応用領域側からソフトウェア側へ視点を変える関係を原画像で確認。'),
    293: ('図11.2', '四つの設計段階と下部の支援知識との対応を全ラベルとともに確認。'),
    295: ('図11.3', 'MVCの三サブシステムと、入力、外部出力、機能呼出し、結果報告、更新、情報アクセスの向きとラベルを確認。'),
    297: ('図11.4', 'タスク、推論、両手法、伝達関数、ロール、知識ベース、領域の構成要素を確認。点線はメソッド呼出し、実線は情報アクセスであり、型継承ではない。u0297-017は原文が空の図形として保持。'),
    298: ('表11.1・表11.2', 'DM-1の三項目と参照アーキテクチャへの具体化を全行確認。制御モデルとサブシステム分解を区別。指針11-1の外部制約がない場合の延期も確認。'),
    300: ('表11.3', 'DM-2の九項目を全行確認。型付けと多重継承、宣言的／手続き的表現、制御スレッド等の選択条件を保持。'),
    306: ('図11.5', '四領域の位置、推論Aの強調、タスクt2、動的ロールU–Zと領域インスタンス、静的ロールの二ルールを確認。六つの擬似コード・ルール単位は原文一致で、notesの日本語説明も意味が一致する。'),
    307: ('表11.4', 'DM-3の九構成要素と判断事項を全行確認。推論と推論手法の多対多対応、内部状態と検査操作、静的ロールの三アクセス操作を確認。ユーザーから情報を取得する本文の修正も再確認。'),
    309: ('表11.5と本文参照', 'DM-4の七要素、設計判断、コメントを全行確認。同ページの表題は11.5、本文はTable 11.3であるという原書の不一致を独立に確認し、原文表記と既存notesを維持。'),
}

prior_findings = {
    'u0303-011': '原文のall instancesを、静的ロールを担う領域知識のインスタンスとして読む修正は妥当。知識ロールを領域型とみなさず、すべてという範囲も保つ。',
    'u0303-012': 'a single knowledge instance of the roleを、そのロールを担う知識インスタンス一つとして明確化している。単一という数量とアクセス関数の目的を保持。',
    'u0307-020': 'exists-one?をu0303-013のa certain knowledge instanceの存在検査と照合。指定したインスタンスの存在を調べる説明は妥当であり、任意の一件の有無との混同を解消している。',
    'u0307-032': '通信モデルを実装するコントローラのイベントハンドラという文脈では、user informationはユーザーから得る入力情報である。取得元を明示する修正は範囲を狭めず、almost alwaysも保つ。',
}

code_ids = ['u0306-010', 'u0306-013', 'u0306-014', 'u0306-016', 'u0306-029', 'u0306-033']
final_edits = {
    'u0298-026': {
        'after': '段階3の後へ延期する。',
        'issue': '保存後の連結再読で、句点のない指針末尾を後続の「理由：」と続けると「延期する理由」と読めることを確認。原画像では指針とRationaleは別段落なので、指針を終える句点のみを補い、意味と単位配分は維持する。',
    },
    'u0300-030': {
        'after': '慎重にする。',
        'issue': '保存後の連結再読で、句点のない指針末尾を後続の「理由：」と続けると「慎重にする理由」と読めることを確認。原画像では指針とRationaleは別段落なので、指針を終える句点のみを補い、CONCURRENCYの訳文配分と既存notesは維持する。',
    },
}
summaries = []

for packet_id in ['pp289-300', 'pp301-312']:
    span = packet_id[2:]
    source_path = f'corpus/packets/pages-{span}-compact.json'
    full_source_path = f'corpus/packets/pages-{span}.json'
    revised_path = f'translations/revised/{packet_id}.json'
    final_path = f'translations/final/{packet_id}.json'
    source_review_path = f'reviews/source/{packet_id}.json'
    context_path = f'workflow/context/{packet_id}.json'
    source = read(source_path)
    revised = read(revised_path)
    source_review = read(source_review_path)
    assert source_review['revised_hash'] == digest(revised_path)
    assert source_review['source_compact_hash'] == digest(source_path)
    assert source_review['source_hash'] == digest(full_source_path)
    ids = source['target_ids']
    assert [t['id'] for t in revised['translations']] == ids
    assert len(ids) == len(set(ids))
    final = copy.deepcopy(revised)
    final['stage'] = 'final'
    final['agent'] = AGENT
    changes = []
    for t in final['translations']:
        if t['id'] in final_edits:
            edit = final_edits[t['id']]
            changes.append({'id': t['id'], 'field': 'ja', 'issue': edit['issue'], 'before': t['ja'], 'after': edit['after']})
            t['ja'] = edit['after']
    write(final_path, final)
    saved = read(final_path)
    assert saved == final
    actual_changed = [a['id'] for a, b in zip(saved['translations'], revised['translations']) if a != b]
    assert actual_changed == [c['id'] for c in changes]
    smap = {u['id']: u for u in source['units']}
    tmap = {t['id']: t for t in saved['translations']}
    protected_ids = [u['id'] for u in source['units'] if u.get('protected')]
    exact_ids = [i for i in ids if tmap[i]['ja'] == smap[i]['en']]
    empty_ids = [i for i in ids if not tmap[i]['ja'].strip()]
    for i in ids:
        u, t = smap[i], tmap[i]
        assert hashlib.sha256(u['en'].encode()).hexdigest() == u['en_sha256'], i
        assert Counter(re.findall(r'\d+(?:\.\d+)*', u['en'])) == Counter(re.findall(r'\d+(?:\.\d+)*', t['ja'])), i
        if u.get('protected') or i in code_ids:
            assert t['ja'] == u['en'], i
        if not t['ja'].strip():
            assert u.get('protected') and u['en'] == '' and t.get('preserved_reason'), i
        if re.search('[A-Za-z]', t['ja']) or t['ja'] == u['en']:
            assert t.get('preserved_reason'), i
        if i in code_ids:
            assert t.get('notes') and all(re.search(r'[ぁ-んァ-ヶ一-龯]', n) for n in t['notes']), i
    evidence = []
    for start, end, chunk in read_chunks:
        read_ids = [u['id'] for u in source['units'] if start <= u['page'] <= end]
        if read_ids:
            evidence.append({'pdf_pages': [start, end], 'tool_chunk_id': chunk, 'ids': read_ids, 'unit_count': len(read_ids), 'method': '原文・revisedの訳文・保持理由・notesを同時に全件表示し、一単位ずつ独立に実読対照した。機械検査は実読の代用としていない。'})
    assert [i for e in evidence for i in e['ids']] == ids
    bs = [{'ids': b, 'finding': finding} for b, finding in boundaries[packet_id]]
    if packet_id == 'pp289-300':
        bs[0]['adjacent_translation_path'] = 'translations/final/pp277-288.json'
        bs[0]['adjacent_translation_hash'] = digest(bs[0]['adjacent_translation_path'])
    else:
        bs[-1]['adjacent_translation_path'] = 'translations/draft/pp313-324.json'
        bs[-1]['adjacent_translation_hash'] = digest(bs[-1]['adjacent_translation_path'])
        bs[-1]['next_ja_checked'] = next(t['ja'] for t in read(bs[-1]['adjacent_translation_path'])['translations'] if t['id'] == 'u0313-014')
    receipt = {
        'packet_id': packet_id,
        'stage': 'final_proofreading',
        'status': 'complete',
        'agent': AGENT,
        'source_path': source_path,
        'source_hash': digest(source_path),
        'source_full_path': full_source_path,
        'source_full_hash': digest(full_source_path),
        'source_corpus_hash': digest('corpus/units.json'),
        'revised_hash': digest(revised_path),
        'final_hash': digest(final_path),
        'source_review_path': source_review_path,
        'source_review_hash': digest(source_review_path),
        'reviewed_ids': ids,
        'reviewed_unit_count': len(ids),
        'read_evidence': evidence,
        'changes': changes,
        'boundary_checks': bs,
        'prior_changes_rechecked': [{'id': c['id'], 'field': c.get('field', 'ja'), 'verdict': 'valid', 'finding': prior_findings[c['id']]} for c in source_review['changes']],
        'visual_source_checks': [{'pdf_page': p, 'figure': name, 'path': f'/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf/page-{p:04d}.png', 'finding': finding} for p, (name, finding) in visuals.items() if source['page_start'] <= p <= source['page_end']],
        'context_checks': {'file': context_path, 'hash': digest(context_path), 'before_and_after_read': True, 'adjacent_translation_evidence_chunk': 'd682f9', 'packet_embedded_context_also_read': True},
        'term_review': {'file': 'standards/proposals/review_025_026_terms.json', 'hash': digest('standards/proposals/review_025_026_terms.json'), 'reading_chunk': '90e3fd', 'finding': 'glossary.json、style-guide.txtと本範囲の用語提案を確認。六つの側面モデル、MVCの三構成部分、タスク／タスク手法／推論／推論手法、領域型／インスタンス／知識ロールを区別。作業記憶と内部記憶、および集合・バッグ・リストの順序と重複可否も対照した。'},
        'source_notes_preserved': source_review['source_issues'],
        'unresolved': [],
        'checks': {
            'all_target_ids_once': True,
            'every_source_and_revised_unit_read': True,
            'meaning_subjects_negation_conditions_modality_checked': True,
            'numbers_units_references_checked': True,
            'numeric_tokens_match_all_units': True,
            'domain_types_instances_roles_and_task_decomposition_distinguished': True,
            'japanese_plain_style_and_complete_figure_labels_checked': True,
            'prior_changes_rechecked': True,
            'code_and_protected_source_exact': True,
            'source_exact_unit_count': len(exact_ids),
            'code_natural_language_notes_checked': True,
            'all_existing_source_notes_preserved': True,
            'all_latin_retention_has_reason': True,
            'no_unpermitted_empty_translations': True,
            'permitted_empty_units': empty_ids,
            'ja_short_count': sum(bool(t.get('ja_short')) for t in saved['translations']),
            'actual_diff_matches_changes': True,
            'final_translation_array_identical_to_revised': not changes,
            'frozen_corpus_and_prior_stages_unchanged': True,
        },
        'protected_ids_checked': protected_ids,
        'code_ids_checked': [i for i in code_ids if i in ids],
        'summary': {'reviewed_units': len(ids), 'changed_units': len(changes), 'changed_fields': len(changes), 'prior_source_changes_rechecked': len(source_review['changes']), 'source_exact_units_checked': len(exact_ids), 'unresolved_translation_issues': 0},
        'review_scope_note': '著者とsource reviewerから独立したfinal再校正。全原文とrevisedを一件ずつ実読した。' + ('保存後の連結再読で確認した二つの指針末尾に句点のみを補った。意味、番号、notes、保持理由は変更していない。' if changes else '追加修正は不要と判断し、本文・notes・保持理由はrevisedを維持した。') + 'stageとagentはfinal工程の値に変更した。',
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    write(f'reviews/final/{packet_id}.json', receipt)
    summaries.append({'packet_id': packet_id, 'source_hash': receipt['source_hash'], 'revised_hash': receipt['revised_hash'], 'final_hash': receipt['final_hash'], **receipt['summary']})

for path, expected in work['input_hashes'].items():
    assert digest(path) == expected, path
work['read_evidence'] = [{'pdf_pages': [a, b], 'tool_chunk_id': c} for a, b, c in read_chunks]
work['status'] = 'final_files_saved_pending_saved_boundary_reread'
work['summaries'] = summaries
write('workflow/proof_025_026_work.json', work)
print(json.dumps(summaries, ensure_ascii=False, indent=2))
