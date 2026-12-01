import copy
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from source_corrections import load_corrections

AGENT = '/root/proof_027_028'


def read(path):
    return json.loads((PROJECT / path).read_text())


def sha(path):
    return hashlib.sha256((PROJECT / path).read_bytes()).hexdigest()


def write(path, value):
    (PROJECT / path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')


work = read('workflow/proof_027_028_work.json')
all_units = read('corpus/units.json')
if isinstance(all_units, dict):
    all_units = all_units['units']
units_by_id = {u['id']: u for u in all_units}
manifest, corrections = load_corrections(all_units)
assert work['all_target_units_read'] and work['read_units_to_date'] == 705

# The frozen inputs and the two completed earlier stages must stay unchanged.
immutable_paths = [p for p in work['initial_hashes'] if p.startswith(('corpus/', 'translations/', 'reviews/source/', 'workflow/context/'))]
for path in immutable_paths:
    assert sha(path) == work['initial_hashes'][path], path

numeric_findings = {
    'u0313-013': '図12.1を保持。first/second/third layerを第1/第2/第3層と表記したため1,2,3が各一つ増える。三層という総数も一致。',
    'u0313-019': '列挙番号1と図12.1を保持し、first layerを第1層としたため1が一つ増える。',
    'u0314-003': '列挙番号2と図12.1を保持し、second layerを第2層としたため2が一つ増える。',
    'u0314-004': '列挙番号3を保持し、third layerを第3層としたため3が一つ増える。',
    'u0315-010': '図12.2を保持。束縛済み/未束縛の両説明にあるsecond argumentをそれぞれ第2引数としたため2が二つ増える。',
    'u0318-004': '列挙番号2を保持し、four itemsを4項目としたため4が一つ増える。前頁の原書不整合とは分けて確認。',
    'u0318-007': '列挙番号(1)〜(4)と図12.4を保持。second stepを第2ステップとしたため2が一つ増える。',
    'u0318-010': '列挙番号2を保持。first/second/third/fourth argumentを第1/第2/第3/第4引数としたため1〜4が各一つ増える。引数とその役割の対応も一致。',
    'u0321-054': '図12.6を保持。last two linesを最後の2行としたため2が一つ増える。二つの新属性という数量も保持。',
    'u0321-056': '図12.6を保持。second figure/two times/last two linesを2番目/2回/最後の2行としたため2が三つ増える。二つの新属性という数量も保持。',
}

prior_findings = {
    'u0321-031': 'household_type=multi_personの識別子と値を保持し、注記を採用語の世帯型へ統一している。',
    'u0321-052': '抽象化後の同じ属性も世帯型と説明し、画面値multi_personと一致する。',
    'u0321-053': 'age_category=upto 22を年齢カテゴリ＝22歳以下と説明し、上限の包含を保持する。',
    'u0321-054': '二つの新しい属性と最後の2行の参照を維持し、年齢カテゴリ/世帯型へ統一する修正は妥当。',
    'u0321-056': '抽象化推論の2回の成功、二つの新属性、最後の2行、後続の終了条件を保ち、用語だけを統一している。閉じ括弧を補った注記も保持。',
    'u0322-045': '画面属性household_typeの注記を世帯型とし、値と識別子を変更していない。',
    'u0322-046': 'age_category=upto 22の注記は年齢カテゴリ＝22歳以下であり、包含条件も正しい。',
    'u0322-052': '転記不一致の指摘を原画像と拡大画像で独立に再確認。承認済みoverlayのnormsを最終訳へ適用し、修正待ち注記を訂正済み注記へ更新する。',
    'u0329-044': 'age_category属性を年齢カテゴリと説明する用語統一は妥当。',
    'u0329-046': 'AGE_CATEGORY_23_64は23歳から64歳であり、注記の年齢カテゴリへの統一は数量と画面省略の説明を保持。',
    'u0329-048': 'AGE_CATEGORY_65plusの65歳以上という包含条件を保って年齢カテゴリへ統一。',
    'u0329-050': 'AGE_CATEGORY_UPTO22の22歳以下という包含条件と末尾省略の注記を保って年齢カテゴリへ統一。',
    'u0329-058': 'EXISTING_RESIDENTを既存居住者とする採用語に合わせ、画面で切れたクラス名は補っていない。',
    'u0331-021': 'household_type=multi personの注記を世帯型へ統一し、複数人世帯という値を保持。',
    'u0331-023': 'age_category=upto22の注記を年齢カテゴリへ統一し、22歳以下という包含条件を保持。',
    'u0336-008': '図式表現を提供しない対象を排他性と網羅性の意味的性質に限定した修正は、前頁本文と実在する下位型の図に一致する。',
}

boundaries = {
    'pp313-324': [
        (['u0312-010', 'u0313-014'], '前packetのfinalと接続し、両実装のソースコードがCommonKADSのウェブサイトにあるという文が完結する。Prologのダウンロード先リンクの後続説明も保持。'),
        (['u0313-019', 'u0314-003', 'u0314-004'], '三層の列挙1→2→3がページをまたいでつながる。構成層の説明を型の継承と混同していない。'),
        (['u0317-012', 'u0318-003', 'u0318-004', 'u0318-005'], '三つの実装活動の導入から、対応付け・拡張のコード化・ビューのコード化の三項目へ接続する。前の三つ/四項目という原書不整合と区別。'),
        (['u0318-012', 'u0318-011'], '原画像で末尾句点がnorm-valueの直後にあることを確認。012→011の承認済み読順で「3. 最後に、結果を出力ロールnorm-valueに格納する.」とつながる。保護された句点を変更しない。'),
        (['u0318-013', 'u0319-011'], '「例えば、図12.4の下部にあるコードを、知識モデルのMATCH手法の制御構造と比較されたい。」と接続する。'),
        (['u0319-013', 'u0320-038'], '一つの大きなウィンドウフレームが三つのサブビューから成る文を接続し、三領域の機能を後続本文と対照。'),
        (['u0320-035', 'u0320-036'], '画面で改行されたtr/ue]を原表記で保持し、notesではtrue（真）を構成する継続と正しく説明する。'),
        (['u0320-040', 'u0321-055'], '新たな情報がいずれかのテキスト領域に書き込まれるたびに停止し、続行ボタンを待つという条件と動作を接続。'),
        (['u0321-056', 'u0321-057'], '抽象化/タスクという分割を接続し、推論が失敗すると抽象化タスクが終了するという条件を保持。'),
        (['u0321-059', 'u0321-061', 'u0321-060', 'u0322-063'], '原画像で確認した順に、括弧内のロールevaluation-results参照、閉じ括弧、入居資格の決定、最後のreport-decisionへつながる。'),
        (['u0322-047', 'u0322-052', 'u0322-056', 'u0322-058', 'u0322-060'], 'norms四要素→norms三要素→選択済みnorm一要素→norm_value→evaluation_resultsという画面の更新を確認。052だけに承認済みOCR訂正を適用する。'),
        (['u0322-067', 'u0323-063'], '「図12.9は、アーキテクチャの概要を示している。」と接続し、四層の列挙に進む。'),
        (['u0323-019', 'u0323-020'], '原画面のfinishe/dに対応し、訳文も終了しまし/たとして終了メッセージを構成する。'),
        (['u0323-066', 'u0324-015'], '汎用的なタスク実装を特定アプリケーション向けにインスタンス化する必要性を接続し、任意に他テンプレートを追加できる条件も保つ。'),
        (['u0324-017', 'u0325-039'], 'モデルを領域非依存のタスク固有部分と領域固有部分に分離することで、同じテンプレートの他アプリケーションでモデルの一部を使いやすくなるという因果を接続。'),
    ],
    'pp325-336': [
        (['u0324-017', 'u0325-039'], '前packetとの接続を再読。これによって、同じテンプレートを組み込むほかのアプリケーションで「モデル」の一部を使いやすくなるという文として完結する。'),
        (['u0325-042', 'u0326-003'], '領域指向/エージェント指向という二種類のうち、後者に行為主体の仕事またはタスクの実装という適用条件が掛かる。'),
        (['u0326-004', 'u0326-005'], 'TaskObjectの開始/終了メソッドの説明は完結し、原文末尾コンマを句点で閉じた注記がある。次段落のインターフェース機構と混同しない。'),
        (['u0327-041', 'u0328-046'], 'CommonKADSトレーサの主語を保ち、Prologと同様にタスク/推論/動的ロールの状態変化で推論過程を記録する説明へ接続。'),
        (['u0328-049', 'u0329-067'], '具体的タスクを一般的taskクラスの下位クラスとして定義することが、知識ロールと推論にも当てはまるという指示対象を接続。'),
        (['u0329-069', 'u0330-003', 'u0330-004', 'u0330-005', 'u0330-006'], '開発者が記述する部分として領域知識とテンプレート拡張を列挙し、必須/任意の区別を保持。概念と関係の型/インスタンスを区別。'),
        (['u0330-011', 'u0331-033', 'u0332-043'], 'Prologの図12.6/12.7とAionの図12.14/12.15の状態対応を確認。captionで評価中とする原文、および画面のnull/yesは原表記のまま保持。'),
        (['u0332-043', 'u0334-001', 'u0334-002'], '第12章の図12.15は文が完結し、PDF333は実見した白紙ページ。PDF334の第13章開始を前章の文の継続と扱わない。'),
        (['u0334-013', 'u0335-003', 'u0335-004'], '高度な領域構成要素の列挙3→4→5を接続し、部分全体関係/数理言語/モジュール化の三項目を区別。'),
        (['u0335-010', 'u0335-011', 'u0335-012', 'u0336-007', 'u0336-008'], '高々一つと少なくとも一つを独立に確認。DISJOINT:NO/COMPLETE:NOは複数の下位型への所属と無所属の双方を許容する。本文/コードの綴り差は注記付きで保持。'),
        (['u0336-011', 'u0337-018', 'u0337-019'], '次packetのfinalと接続して「問題はしばしば、どちらの木も満足のいくものではないことである。」と読む。図13.2の二つの分類順と、次の観点/次元の説明も原図と対照。'),
    ],
}

for suffix in ('313-324', '325-336'):
    batch = 'pp' + suffix
    source_path = f'corpus/packets/pages-{suffix}-compact.json'
    full_path = f'corpus/packets/pages-{suffix}.json'
    revised_path = f'translations/revised/{batch}.json'
    source_review_path = f'reviews/source/{batch}.json'
    final_path = f'translations/final/{batch}.json'
    packet = read(full_path)
    ids = packet['target_ids']
    source = {u['id']: u for u in packet['units']}
    revised = read(revised_path)
    source_review = read(source_review_path)
    draft = read(f'translations/draft/{batch}.json')
    assert AGENT not in (draft['agent'], source_review['agent'])
    assert [u['id'] for u in packet['units']] == ids
    assert [t['id'] for t in revised['translations']] == ids
    read_evidence = [x for x in work['read_evidence'] if x['ids'] and x['ids'][0] in source]
    assert [uid for x in read_evidence for uid in x['ids']] == ids
    assert all(hashlib.sha256(u['en'].encode()).hexdigest() == u['en_sha256'] for u in packet['units'])
    final = copy.deepcopy(revised)
    final['stage'] = 'final'
    final['agent'] = AGENT
    translations = {t['id']: t for t in final['translations']}
    changes = [x for x in work['changes'] if x['id'] in source]
    for change in changes:
        assert translations[change['id']].get(change['field']) == change['before']
        translations[change['id']][change['field']] = copy.deepcopy(change['after'])
    final['self_check']['independent_final_proofreading_completed'] = True
    final['self_check']['all_source_and_revised_units_reread'] = True
    final['self_check']['original_images_and_boundaries_checked'] = True
    final['self_check']['approved_source_corrections_applied'] = True
    write(final_path, final)

    numeric = []
    for uid in ids:
        en_nums = Counter(re.findall(r'\d+(?:[.,]\d+)*', corrections.get(uid, {}).get('after', source[uid]['en'])))
        ja_nums = Counter(re.findall(r'\d+(?:[.,]\d+)*', translations[uid]['ja']))
        if en_nums != ja_nums:
            assert uid in numeric_findings
            numeric.append({'id': uid, 'source_numeric_tokens': dict(en_nums), 'final_numeric_tokens': dict(ja_nums), 'independent_final_finding': numeric_findings[uid], 'status': 'verified_word_to_digit_conversion'})
    assert {x['id'] for x in numeric} == set(numeric_findings) & set(ids)
    protected = [uid for uid in ids if source[uid]['protected']]
    code_ids = [uid for uid in ids if source[uid]['kind'] in ('code', 'code_comment')]
    source_exact = [uid for uid in ids if source[uid]['en'] == translations[uid]['ja']]
    assert all(source[uid]['en'] == translations[uid]['ja'] for uid in set(protected + code_ids))
    assert all(translations[uid].get('preserved_reason') for uid in source_exact)
    assert all(t['ja'] and isinstance(t['ja'], str) for t in final['translations'])
    assert all(t.get('preserved_reason') for t in final['translations'] if t['ja'].isascii())
    assert all(translations[uid].get('notes') for uid in code_ids if source[uid]['en'].lstrip().startswith(('%', '/*')))
    expected_changes = {(x['id'], x['field']) for x in changes}
    actual_changes = set()
    for before in revised['translations']:
        after = translations[before['id']]
        actual_changes |= {(before['id'], field) for field in set(before) | set(after) if before.get(field) != after.get(field)}
    assert actual_changes == expected_changes
    assert all(translations[uid].get('notes') == next(t for t in revised['translations'] if t['id'] == uid).get('notes') for uid in ids if uid != 'u0322-052')

    source_issues = copy.deepcopy(source_review['source_issues'])
    for issue in source_issues:
        issue['independently_rechecked_by'] = AGENT
        if issue['id'] == 'u0322-052':
            issue['action'] = '承認済みoverlayを原画像と拡大画像で独立確認し、finalのjaをnormsへ訂正。notesをoverlayの確定注記と一致させた。凍結原文は維持。'
            issue['status'] = 'approved_source_transcription_correction_applied'
        elif 'reading_order' in issue.get('status', ''):
            issue['action'] = '承認済み表示読順を原画像で独立に再確認。翻訳配列および凍結原文のID順は変更しない。'
    unresolved = [x for x in source_issues if x['status'] == 'unresolved_source_uncertainty_preserved']
    boundary_checks = [{'ids': uids, 'finding': finding} for uids, finding in boundaries[batch]]
    for entry in boundary_checks:
        if entry['ids'][0] == 'u0312-010':
            entry['adjacent_translation_path'] = 'translations/final/pp301-312.json'
            entry['adjacent_translation_hash'] = sha(entry['adjacent_translation_path'])
        if entry['ids'][0] == 'u0336-011':
            entry['adjacent_translation_path'] = 'translations/final/pp337-348.json'
            entry['adjacent_translation_hash'] = sha(entry['adjacent_translation_path'])
    visual_checks = [x for x in work['visual_source_checks'] if packet['page_start'] <= x['pdf_page'] <= packet['page_end'] or (batch == 'pp325-336' and x['pdf_page'] == 337)]
    prior = [{'id': c['id'], 'field': c['field'], 'verdict': 'valid_and_finalized' if c['id'] == 'u0322-052' else 'valid', 'finding': prior_findings[c['id']]} for c in source_review['changes']]
    context_path = f'workflow/context/{batch}.json'
    applied_corrections = [copy.deepcopy(corrections[uid]) for uid in ids if uid in corrections]
    review = {
        'packet_id': batch, 'stage': 'final_proofreading', 'status': 'complete', 'agent': AGENT,
        'source_path': source_path, 'source_hash': sha(source_path),
        'source_full_path': full_path, 'source_full_hash': sha(full_path),
        'source_corpus_hash': sha('corpus/units.json'),
        'revised_hash': sha(revised_path), 'final_hash': sha(final_path),
        'source_review_path': source_review_path, 'source_review_hash': sha(source_review_path),
        'independence': {'draft_author': draft['agent'], 'source_reviewer': source_review['agent'], 'final_reviewer': AGENT, 'different_from_both': True},
        'reviewed_ids': ids, 'reviewed_unit_count': len(ids), 'read_evidence': read_evidence,
        'changes': changes, 'boundary_checks': boundary_checks, 'prior_changes_rechecked': prior,
        'visual_source_checks': visual_checks,
        'context_checks': {'file': context_path, 'hash': sha(context_path), 'before_and_after_read': True, 'packet_embedded_context_also_read': True, 'adjacent_final_translation_evidence_chunk': work['context_evidence_chunk']},
        'term_review': {'file': 'standards/proposals/review_027_028_terms.json', 'hash': sha('standards/proposals/review_027_028_terms.json'), 'term_count': 17, 'glossary_path': 'standards/glossary.json', 'glossary_hash_when_read': work['initial_hashes']['standards/glossary.json'], 'style_guide_hash': sha('standards/style-guide.txt'), 'finding': '17語の採用訳と定義を全件確認。三層/四層の構成、実装クラスの継承、インターフェースのロール、タスク/推論/両手法、領域型/インスタンス、排他性/網羅性を区別して全対象と対照した。'},
        'source_notes_preserved': source_issues,
        'approved_source_corrections_applied': applied_corrections,
        'source_corrections_manifest_hash': sha('workflow/source-corrections.json'),
        'unresolved': unresolved,
        'checks': {
            'all_target_ids_once': True, 'every_source_and_revised_unit_read': True,
            'all_notes_and_preserved_reasons_individually_read': True,
            'meaning_subjects_negation_conditions_modality_checked': True,
            'numbers_units_references_checked': True,
            'numeric_tokens_match_except_individually_reviewed_word_to_digit_conversions': True,
            'numeric_flags_reviewed': numeric, 'numeric_exception_count': len(numeric),
            'type_hierarchy_part_whole_and_functional_decomposition_distinguished': True,
            'japanese_plain_style_and_complete_figure_labels_checked': True,
            'prior_changes_rechecked': True, 'code_and_protected_source_exact': True,
            'source_exact_unit_count': len(source_exact), 'code_natural_language_notes_checked': True,
            'all_existing_source_notes_preserved_except_approved_correction_note_finalized': True,
            'all_source_exact_and_ascii_only_retention_has_reason': True,
            'no_unpermitted_empty_translations': True, 'permitted_empty_units': [],
            'ja_short_count': sum(bool(t.get('ja_short')) for t in final['translations']),
            'actual_diff_matches_changes': True,
            'final_translation_array_identical_to_revised': not changes,
            'frozen_corpus_and_prior_stages_unchanged': True,
            'approved_display_reading_order_independently_verified': True,
            'final_target_html_render_verified': False,
            'live_browser_tests_performed': False,
        },
        'protected_ids_checked': protected, 'code_ids_checked': code_ids,
        'summary': {'reviewed_units': len(ids), 'changed_units': len({c['id'] for c in changes}), 'changed_fields': len(changes), 'prior_source_changes_rechecked': len(prior), 'source_exact_units_checked': len(source_exact), 'numeric_exceptions_individually_checked': len(numeric), 'original_image_pages_checked': len(visual_checks), 'unresolved_translation_issues': 0, 'unresolved_source_issues_preserved': len(unresolved)},
        'review_scope_note': 'draft著者とsource reviewerの双方から独立したfinal校正。全原文とrevisedの訳文・notes・保持理由を一件ずつ実読した。原画像とページ境界も独立に照合し、自動検査はその補助として実施した。最終HTMLの描画およびライブブラウザ操作の検証は本校正の対象外であり、実施済みとはしない。',
        'completed_at': datetime.now(timezone.utc).isoformat(),
    }
    if batch == 'pp313-324':
        review['reading_order_reviews'] = [{'path': path, 'sha256': sha(path), 'independent_final_verdict': 'confirmed_against_original_image'} for path in ('reviews/source/reading-order-p0318-flow-009.json', 'reviews/source/reading-order-p0321-flow-009.json')]
        review['source_correction_detail_image'] = {'path': 'workflow/review_027_028_p0322_detail.png', 'sha256': sha('workflow/review_027_028_p0322_detail.png'), 'finding': '三要素集合の直上はnormsであり、その次の一要素の直上normと末尾sの有無を比較して確認。'}
    if work.get('saved_verification_evidence'):
        review['saved_verification_evidence'] = work['saved_verification_evidence']
        review['checks']['saved_boundary_joins_reread'] = True
        review['checks']['final_changes_reread_against_effective_source'] = True
    write(f'reviews/final/{batch}.json', review)
    print(json.dumps({'batch': batch, 'final_hash': review['final_hash'], **review['summary']}, ensure_ascii=False))
