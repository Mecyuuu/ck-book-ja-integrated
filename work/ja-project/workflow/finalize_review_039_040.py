import copy
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = '/root/review_039_040'


def read(path):
    return json.loads((ROOT / path).read_text())


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def save(path, obj):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


state = read('workflow/review_039_040_state.json')
for path, expected in state['initial_hashes'].items():
    if path.startswith(('corpus/', 'translations/draft/')) or path.endswith('draft_039_040_terms.json'):
        assert sha(path) == expected, path

edits = {
    'u0464-082': {'ja': '事業上の実現可能性, 35'},
    'u0464-086': {
        'ja': '多重度（cardinality）, 94, 361, 418',
        'preserved_reason': 'multiplicityと同じ訳語となる索引項目を識別し、u0468-095の相互参照先と一致させるため、原語cardinalityを併記。',
    },
    'u0465-005': {'ja': '科目管理支援, 371'},
    'u0465-068': {'ja': '科目管理支援の事例研究, 371'},
    'u0466-057': {'ja': '事業上の実現可能性, 43'},
    'u0466-061': {'ja': '技術上の実現可能性, 35, 44'},
    'u0471-087': {'ja': '技術上の実現可能性, 35'},
    'u0472-009': {'ja': '型の範囲, 410'},
    'u0472-019': {
        'ja': 'use構成要素, 406',
        'preserved_reason': '形式言語のキーワードuseを原綴りで保持し、構成要素を示す名称として用いる。',
    },
}
issues = {
    'u0464-082': '参照先の本文とワークシートで確定したbusiness feasibilityの訳語「事業上の実現可能性」に統一。',
    'u0464-086': 'multiplicity項目u0468-095の参照先「多重度（cardinality）」と実際の索引見出しを一致させ、同訳語を識別。',
    'u0465-005': '参照先のCAS事例本文u0388-014の定義「科目管理支援」に統一。',
    'u0465-068': '参照先のCAS事例本文u0388-014の定義「科目管理支援」に統一。',
    'u0466-057': '参照先u0060-008を含む本文とワークシートのbusiness feasibilityの訳語に統一。',
    'u0466-061': '参照先の本文とワークシートで確定したtechnical feasibilityの訳語「技術上の実現可能性」に統一。',
    'u0471-087': '参照先の本文とワークシートで確定したtechnical feasibilityの訳語「技術上の実現可能性」に統一。',
    'u0472-009': '参照先付録のType Range見出しu0427-005の「型の範囲」に統一。',
    'u0472-019': '形式構文u0423-033のuseキーワードを構成要素名として明示し、一般的な使用操作との混同を避ける。',
}
term_sources = {
    'u0464-082': ['u0051-005', 'u0052-023'],
    'u0464-086': ['u0468-095'],
    'u0465-005': ['u0388-014'],
    'u0465-068': ['u0388-014'],
    'u0466-057': ['u0060-008'],
    'u0466-061': ['u0051-013', 'u0052-024'],
    'u0471-087': ['u0051-013', 'u0052-024'],
    'u0472-009': ['u0427-005'],
    'u0472-019': ['u0423-021', 'u0423-022', 'u0423-033'],
}

proposal_path = 'standards/proposals/draft_039_040_terms.json'
proposal = read(proposal_path)
term_reason = [
    'u0335-011のat least oneとpartial、u0335-012の両方またはどちらでもないという例を確認。訳語と定義を採用する。既存の独立審査済みcompleteness項目が同じ下位型関係の概念を表すため、enキーをcompletenessへ統合し、一般的完全性との区別は定義内に保持する。',
    'u0335-010のat most oneと複数所属可能なoverlapping、u0335-012の二つの意味的性質を確認。網羅性と排他性を独立とする定義を採用する。相互関係の参照キーだけを既存のcompletenessへ合わせる。',
    'u0371-011は状態に入るときに必ず実行すると明記する。entryは状態内の処理の種類であり、状態そのものや状態遷移を意味しない。UMLのactionの種類とする関係を確認。',
    'u0371-012は状態が終了するたびに実行すると明記する。状態からの退出時の動作という意味を保持し、アクティビティの完了条件と混同しない。entry actionとの対照関係を確認。',
    'u0109-026はUNIVERSALを任意の値を許す値型とし、u0377-023もany value is allowedと明示する。型の選択操作とは解釈せず、値型の一種とする定義と関係を採用する。',
]
terms = []
for i, original in enumerate(proposal['entries']):
    t = copy.deepcopy(original)
    t.update({
        'decision': 'accept',
        'translation_decision': 'retain_draft_ja',
        'definition_decision': 'retain_draft_definition',
        'relations_decision': 'retain_draft_relations',
        'relations_checked': True,
        'review_reason': term_reason[i],
        'independently_checked_source_ids': t['source_unit_ids'],
    })
    if i == 0:
        t['proposed_en'] = t['en']
        t['en'] = 'completeness'
        t['decision'] = 'accept_with_existing_term_alignment'
    elif i == 1:
        t['relations_before'] = copy.deepcopy(t['relations'])
        for rel in t['relations']:
            if rel['target_en'] == 'completeness (subtype relation)':
                rel['target_en'] = 'completeness'
        t['relations_decision'] = 'align_target_with_existing_term'
        t['decision'] = 'accept_with_relation_alignment'
    terms.append(t)

term_review_path = 'standards/proposals/review_039_040_terms.json'
term_review = {
    'agent': AGENT,
    'status': 'independently_reviewed',
    'basis': 'PDF457–472の全1,024単位の英語・日本語・notes・preserved_reasonを個別に実読照合。索引9ページの原画像と参照先本文u0335-010–012、u0371-011–012、u0109-026、u0377-023を独立に読み、5件の訳語・定義・関係を個別審査した。',
    'proposal_path': proposal_path,
    'proposal_hash': sha(proposal_path),
    'source_hashes': {p: sha('corpus/packets/pages-' + p[2:] + '-compact.json') for p in ['pp109-120', 'pp325-336', 'pp361-372', 'pp373-384', 'pp457-468', 'pp469-472']},
    'terms': terms,
    'summary': {'reviewed_terms': 5, 'accepted_terms': 5, 'ja_retained': 5, 'definitions_retained': 5, 'canonical_term_keys_aligned': 1, 'relation_targets_aligned': 1, 'unresolved_count': 0},
    'index_relationship_policy': proposal['index_relationship_policy'],
    'glossary_alignment': {'path': 'standards/glossary.json', 'hash': sha('standards/glossary.json'), 'existing_term_keys': ['completeness', 'disjointedness'], 'finding': '同一概念の重複キーを新設せず、索引の用例と定義の出典を既存キーへ追加できる形式とした。'},
    'read_evidence': {'source_and_prior_translation_chunks': ['30158c', 'a6bf58'], 'existing_glossary_alignment_chunk': '60b77f'},
    'unresolved': [],
}
save(term_review_path, term_review)

visual_findings = {
    457: '原画像は空白ページであり、翻訳対象文字を含まない。',
    458: 'References見出しと書誌レコードを確認。Method-/ologyの断片を含め、英語書誌の全情報を保持し題名を日本語で補足する構成を照合。',
    459: '書誌レコードと改頁直前のHoriのレコードを確認。directions,.という原文句読点の異常は修正せず注記で保持。',
    460: '書誌レコードを確認。Honda, Takenaka, T.とIII, W. A. W.の著者表記、頁末FreeCall題名の翌頁への継続を原画像で確認。',
    461: '書誌レコードを確認。FreeCall題名の続き、Springer-/Verlagの断片、頁末PROTÉGÉ-II題名の翌頁への継続を照合。',
    462: '書誌レコードを確認。PROTÉGÉ-IIの続き、Akkermansの分割、Espritの分割、PAKM ’9の原表記を照合し、年号の推測補完をしないことを確認。',
    463: '書誌が続くページの柱がIndexであること、および末尾Zwebenのレコードを確認。柱をReferencesへ改変しない。',
    464: '索引の導入文、2段組の読み順、architectureの子項目の段またぎとcardinalityの次頁への親子継続を確認。全項目と参照ページを照合。',
    465: '前頁cardinalityのattribute子項目、case studyの字下げ、completeness項目を含む全項目と参照ページを照合。',
    466: 'disjointedness、entry/exit action、feasibilityの子項目など全項目の字下げ・相互参照・ページ番号を照合。',
    467: 'inference structureの子項目の段またぎ、knowledge engineeringから次頁への継続を含め全項目と参照ページを照合。',
    468: '前頁knowledge engineeringの子項目と知識モデルの数字だけの続行、多重度の相互参照を含め全項目と参照ページを照合。',
    469: 'obtainの数字だけの続行とprotocol analysisなどの字下げを含め全項目・相互参照・参照ページを照合。',
    470: 'Schreiberの参照ページの続行、relationの子項目など全項目の字下げ・相互参照・ページ番号を照合。',
    471: 'task modelの子項目の段またぎ、transfer functionと子項目の次頁への継続を含め全項目と参照ページを照合。',
    472: '前頁transfer functionのreceive子項目、type range、universal、use constructと最終Zweben項目まで全項目と参照ページを照合。',
}

boundaries_a = [
    ('u0456-020', 'u0458-001', False, '付録のsubstateで前範囲が終わり、空白PDF457を挟んで参考文献が始まる。未完文の接続はない。'),
    ('u0458-004', 'u0458-005', True, 'Method-/ologyの題名の分割を接続し、全題名の日本語を後半単位に保持。'),
    ('u0459-029', 'u0460-003', True, 'Horiのレコードの研究所・所在地情報が次頁に続き、別文献として扱わない。'),
    ('u0460-028', 'u0461-003', True, 'FreeCallの題名が改頁を越えて続き、日本語題名を完結する側に付す。'),
    ('u0461-005', 'u0461-006', True, 'Springer-/Verlagという出版社名の分割を保持し、題名と混同しない。'),
    ('u0461-029', 'u0462-003', True, 'PROTÉGÉ-IIの題名はu0461-030を経て次頁まで続く。3単位の英語を保持し、完結する題名を訳す。'),
    ('u0462-007', 'u0462-009', True, 'Akker-/mansの著者名分割と書籍情報の続きは同じ文献に属する。'),
    ('u0462-012', 'u0462-013', True, 'Es-/pritの分割と報告書の入手情報が同じレコードに続く。'),
    ('u0462-015', 'u0462-016', True, '出版社と所在地の続行を同じ文献の書誌情報として保持。'),
    ('u0463-004', 'u0464-001', False, '参考文献末尾から索引へ移る。PDF463の柱Indexは原本通りで、索引本文はPDF464から始まる。'),
    ('u0464-002', 'u0464-003', True, '導入文のinfer-/encesを「推論」としてつなぎ、書体による区別の説明を保持。'),
    ('u0464-044', 'u0464-045', False, 'architectureの子項目が左段末から右段冒頭へ続く。u0464-048まで親u0464-041を保持。'),
    ('u0464-086', 'u0465-003', False, 'cardinalityの親見出しから次頁のattribute子項目へ続く。字下げに対応する親IDを保持。'),
    ('u0467-052', 'u0467-053', False, 'inference structureの子項目が段を越えてu0467-054まで続く。'),
    ('u0467-101', 'u0468-003', False, 'knowledge engineeringの子項目u0468-003–007は前頁末の親項目に属する。'),
    ('u0468-019', 'u0468-020', False, '405はknowledge modelの参照ページの続行であり、独立した見出しにしない。'),
    ('u0468-101', 'u0469-003', False, 'Newell A.からNielsen J.へ独立した索引見出しが続く。packet間の未完文・子項目継続はない。'),
]
boundaries_b = [
    boundaries_a[-1],
    ('u0469-012', 'u0469-013', False, '343はobtainの参照ページの続行であり、別項目ではない。'),
    ('u0470-056', 'u0470-057', False, 'Schreiberの参照ページ列が続行し、数字のみの保護単位を原本通り保持。'),
    ('u0471-052', 'u0471-053', False, 'task modelの子項目が左段末から右段冒頭へ続き、親u0471-051への所属を保持。'),
    ('u0471-099', 'u0472-003', False, 'transfer functionの子項目obtain/present/provideからreceiveへ改頁を越えて続く。obtainの数字続行u0471-101も保持。'),
    ('u0472-086', None, False, '最終Zweben項目で索引と本文が終了し、後続に継続文はない。'),
]

source_all = read('corpus/units.json')
source_all = source_all.get('units', []) if isinstance(source_all, dict) else source_all
source_map = {s['id']: s for s in source_all}
translation_paths = {}
for stage in ['draft', 'revised', 'final']:
    for path in sorted((ROOT / 'translations' / stage).glob('*.json')):
        for t in json.loads(path.read_text()).get('translations', []):
            if any(t['id'] in ids for ids in term_sources.values()):
                translation_paths[t['id']] = str(path.relative_to(ROOT))

packet_output = {}
for packet in ['pp457-468', 'pp469-472']:
    compact_path = 'corpus/packets/pages-' + packet[2:] + '-compact.json'
    full_path = 'corpus/packets/pages-' + packet[2:] + '.json'
    draft_path = 'translations/draft/' + packet + '.json'
    revised_path = 'translations/revised/' + packet + '.json'
    source = read(compact_path)
    draft = read(draft_path)
    revised = copy.deepcopy(draft)
    revised.update({'stage': 'revised', 'agent': AGENT})
    changes = []
    for t in revised['translations']:
        for field, after in edits.get(t['id'], {}).items():
            before = t.get(field)
            assert before != after
            changes.append({'id': t['id'], 'field': field, 'issue': issues[t['id']], 'before': before, 'after': after, 'checked_source_ids': term_sources[t['id']]})
            t[field] = after
    revised['self_check'] = {
        'all_target_ids': True, 'meaning_checked': True, 'numbers_checked': True,
        'terminology_checked': True, 'independent_source_review': True,
        'source_and_draft_all_units_read': True, 'notes_checked': True,
        'preserved_reasons_checked': True,
        'changes_reread_against_source': False,
    }
    save(revised_path, revised)
    reviewed_ids = [s['id'] for s in source['units']]
    context_path = 'workflow/context/' + packet + '.json'
    page_start, page_end = source['page_start'], source['page_end']
    evidence = []
    for e in state['read_evidence']:
        pages = [p for p in e['pdf_pages'] if page_start <= p <= page_end]
        if pages:
            evidence.append({**e, 'pdf_pages': pages, 'ids': [s['id'] for s in source['units'] if s['page'] in pages], 'method': '各単位のEN・JA・notes・preserved_reasonを個別に表示し、意味と保持理由を実読対照。索引はbboxと原画像も照合。'})
    assert [i for e in evidence for i in e['ids']] == reviewed_ids
    visual = []
    for page in range(page_start, page_end + 1):
        image_path = Path('/workspace/scratch/9e35fba136f5/tmp/visual-verification/pdf') / f'page-{page:04d}.png'
        visual.append({'pdf_page': page, 'image_path': str(image_path), 'image_sha256': hashlib.sha256(image_path.read_bytes()).hexdigest(), 'finding': visual_findings[page]})
    selected_refs = sorted({i for c in changes for i in c['checked_source_ids']})
    reference_checks = []
    for uid in selected_refs:
        path = translation_paths.get(uid)
        reference_checks.append({'id': uid, 'pdf_page': source_map[uid]['page'], 'source_en_sha256': source_map[uid]['en_sha256'], 'translation_path': path, 'translation_hash': sha(path) if path else None, 'reread_chunk': 'a6bf58' if uid != 'u0468-095' else '719a16'})
    report = {
        'packet_id': packet, 'stage': 'source_review', 'status': 'awaiting_changes_reread', 'agent': AGENT,
        'source_hash': sha(compact_path), 'source_hash_path': compact_path,
        'source_full_hash': sha(full_path), 'source_full_hash_path': full_path,
        'draft_hash': sha(draft_path), 'revised_hash': sha(revised_path),
        'reviewed_ids': reviewed_ids, 'reviewed_unit_count': len(reviewed_ids),
        'read_evidence': evidence, 'changes': changes, 'unresolved': [],
        'boundary_checks': [{'from': f, 'to': t, 'sentence_continues': c, 'finding': v} for f, t, c, v in (boundaries_a if packet == 'pp457-468' else boundaries_b)],
        'boundaries': {'checked': True, 'detail_field': 'boundary_checks', 'context_before_and_after_read': True},
        'visual_source_checks': visual,
        'conceptual_checks': [
            '索引の字下げは検索上の親子・話題関係であり、型階層へ一律変換しない。親IDと段・頁を越える継続を確認した。',
            'assessment/evaluate、assignment/assign、classification/classify、prediction/predictはタスクと推論の違いを原語併記で識別し、同じ日本語による混同を防いでいる。',
            'completenessは下位型関係では網羅性、disjointednessは排他性とし、少なくとも一つと高々一つ、所属なしと複数所属を区別した。',
            'seeの参照方向と参照先見出しを確認した。上位型関係から下位型関係への索引参照を同方向の型関係と解釈しない。',
            '索引の数値は紙面のページ番号を保持し、PDF物理ページ番号への変換を行っていない。',
            '全書籍用語集470項目の対訳と関連する定義を参照し、索引参照先の本文訳を照合した。feasibility/CAS/Type Range/useの差だけを必要箇所で修正した。',
        ],
        'confirmed_source_notes': [],
        'context_checks': {'file': context_path, 'hash': sha(context_path), 'before_and_after_read': True, 'draft_author': draft['agent'], 'independent_reviewer': AGENT},
        'reference_target_checks': reference_checks,
        'checks': {
            'every_source_and_draft_unit_read': True,
            'every_notes_and_preserved_reason_read': True,
            'meaning_conditions_negation_modality_subjects_checked': True,
            'numbers_units_references_checked': True,
            'type_hierarchy_part_whole_and_functional_decomposition_distinguished': True,
            'glossary_and_plain_style_checked': True,
            'bibliography_titles_and_record_continuations_checked': True,
            'index_parent_child_indentation_and_crossreferences_checked': True,
            'all_nine_index_original_page_images_viewed': True,
            'changes_reread_against_source': False,
        },
        'summary': {'reviewed_units': len(reviewed_ids), 'changed_units': len({c['id'] for c in changes}), 'changed_fields': len(changes), 'ja_fields_changed': sum(c['field'] == 'ja' for c in changes), 'notes_fields_changed': sum(c['field'] == 'notes' for c in changes), 'preserved_reason_fields_changed': sum(c['field'] == 'preserved_reason' for c in changes), 'unresolved_count': 0},
        'verification_note': '全対象の英語・日本語・notes・preserved_reasonを一つずつ実読した独立原文対照である。機械検査はID・hash・数字・原綴り等の整合性の補助とし、意味確認の代用にはしていない。原本画像を照合し、最終日本語レイアウトの検証と独立final再校正はこの工程に含めない。',
        'term_review': {'path': term_review_path, 'hash': sha(term_review_path), 'reviewed_terms': 5},
    }
    if packet == 'pp457-468':
        report['confirmed_source_notes'] = [
            {'id': 'u0459-003', 'status': 'retain_source_anomaly', 'finding': '原文directions,.の句読点は原画像通り保持し、既存notesを確認。'},
            {'id': 'u0460-004', 'status': 'retain_source_anomaly', 'finding': '書誌のHonda, Takenaka, T.と索引のHonda Takenaka T.は表記が異なる。推定で訂正せず原綴りと既存notesを保持。'},
            {'id': 'u0460-007', 'status': 'retain_source_anomaly', 'finding': 'III, W. A. W.は原画像通りであり、Wheeler III W. A.へ書誌を改変せず既存notesで違いを示す。'},
            {'id': 'u0462-024', 'status': 'retain_source_anomaly', 'finding': 'PAKM ’9という原表記を確認し、1996を根拠に数字を補完しない。'},
            {'id': 'u0463-001', 'status': 'retain_source_anomaly', 'finding': '書誌継続ページの柱Indexを原本通り索引と訳し、既存notesを保持。'},
        ]
    save('reviews/source/' + packet + '.json', report)
    packet_output[packet] = report['summary']

state['viewed_images'] = list(range(457, 473))
state['edits'] = [{'id': k, 'fields': list(v)} for k, v in edits.items()]
state['status'] = 'saved_awaiting_changes_reread'
state['updated_at'] = datetime.now(timezone.utc).isoformat()
save('workflow/review_039_040_state.json', state)
print(json.dumps(packet_output, ensure_ascii=False, indent=2))
print('Term review: 5 accepted; 1 existing key alignment; 1 relation target alignment.')
