"""Create the delivery report only from passing evidence for the final HTML."""
from pathlib import Path
from collections import Counter
import argparse
import hashlib
import html
import json
import re

from translation_corrections import load_translation_corrections
from flow_overlay import load_boundary_flow, load_page_reference_targets
from display_reviews import load_display_groups
from display_groups_overlay import load_display_groups_overlay

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]
OUTPUT = ROOT / 'output/ck-book-ja'
FINAL_HTML = OUTPUT / 'ck-book.html'
REPORT_HTML = OUTPUT / 'verification-report.html'
VISUAL_REVIEW = 'reviews/global/restore-final-visual-review.json'
HTML_REPORTS = [
    'reports/integrated-verification.json', 'reports/full-document-dom.json',
    'reports/translated-label-bounds.json', 'reports/label-rule-overlap.json',
    'reports/layout-checks.json', 'reports/all-flow-ja-390.json',
    'reports/all-flow-ja-960.json', 'reports/all-flow-parallel-1280.json',
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):
    require(Path(path).is_file(), 'Required final evidence is missing: ' + str(path))
    return json.loads(Path(path).read_text())


def embedded_json(text, identifier):
    match = re.search(r'<script\b[^>]*\bid="' + re.escape(identifier) + r'"[^>]*>(.*?)</script>', text, re.S)
    require(match is not None, 'Missing HTML data: ' + identifier)
    return json.loads(match[1])


def evidence_file(record):
    value = record.get('file', record.get('path'))
    require(isinstance(value, str) and value, 'Visual evidence path is missing')
    path = Path(value)
    path = path if path.is_absolute() else ROOT / path
    require(path.resolve().is_relative_to(ROOT.resolve()) and path.is_file(), 'Visual evidence is missing or outside this edition: ' + value)
    require(sha(path) == record.get('sha256'), 'Visual evidence SHA differs: ' + value)
    return path


def packet_provenance(units, embedded, corrections):
    packets = read(PROJECT / 'corpus/packet-index.json')
    require(len(packets) == 40, 'Expected forty translation packets')
    rows, input_files, seen = [], {}, set()
    byid = {u['id']: u for u in embedded['units']}
    for packet in packets:
        batch = f'pp{packet["page_start"]:03}-{packet["page_end"]:03}'
        compact = PROJECT / 'corpus/packets' / packet['compact_file']
        full = PROJECT / 'corpus/packets' / packet['file']
        expected = read(compact)['target_ids']
        stages, paths = {}, {}
        for stage in ['draft', 'revised', 'final']:
            path = PROJECT / 'translations' / stage / (batch + '.json')
            data = read(path); ids = [t['id'] for t in data['translations']]
            require(Counter(ids) == Counter(expected), 'Packet coverage differs: ' + batch + '/' + stage)
            stages[stage], paths[stage] = data, path
            input_files[str(path.relative_to(ROOT))] = sha(path)
        source_path = PROJECT / 'reviews/source' / (batch + '.json')
        final_path = PROJECT / 'reviews/final' / (batch + '.json')
        source, final = read(source_path), read(final_path)
        actors = [stages['draft'].get('agent'), source.get('agent'), final.get('agent')]
        require(all(actors) and len(set(actors)) == 3, 'Packet does not have three independent actors: ' + batch)
        for review, before, after in [(source, 'draft', 'revised'), (final, 'revised', 'final')]:
            require(Counter(review.get('reviewed_ids', [])) == Counter(expected), 'Review does not cover every unit exactly once: ' + batch)
            require(review.get('source_hash') in {sha(compact), sha(full)}, 'Review source hash differs: ' + batch)
            require(review.get(before + '_hash') == sha(paths[before]), 'Review input packet changed: ' + batch)
            require(review.get(after + '_hash') == sha(paths[after]), 'Review output packet changed: ' + batch)
        if 'source_review_hash' in final:
            require(final['source_review_hash'] == sha(source_path), 'SOURCE receipt changed after FINAL: ' + batch)
        for t in stages['final']['translations']:
            require(t['id'] not in seen, 'Duplicate packet ownership: ' + t['id']); seen.add(t['id'])
            wanted = corrections.get(t['id'], {}).get('after', {}).get('ja', t['ja'])
            require(byid[t['id']]['ja'] == wanted and byid[t['id']]['review_status'] == 'proofread', 'Published translation differs: ' + t['id'])
        for path in [compact, full, source_path, final_path]:
            input_files[str(path.relative_to(ROOT))] = sha(path)
        rows.append({'packet': batch, 'page_start': packet['page_start'], 'page_end': packet['page_end'],
                     'units': len(expected), 'actors': actors, 'source_changes': len(source.get('changes', [])),
                     'final_changes': len(final.get('changes', []))})
    require(seen == {u['id'] for u in units}, 'Translation packets do not cover the full corpus')
    return rows, input_files


def collect_final_evidence():
    """No preview, stale report, failed check, or unreviewed collision is accepted."""
    require(FINAL_HTML.is_file(), 'The final output/ck-book-ja/ck-book.html has not been built')
    html_hash = sha(FINAL_HTML); text = FINAL_HTML.read_text()
    data = embedded_json(text, 'translation-data')
    dataset_path = OUTPUT / 'translation-data.json'
    require(data == read(dataset_path), 'Published JSON differs from embedded translation data')
    require(data.get('preview') is False and data.get('pages') == 472, 'Only the final 472-page edition may be reported')
    units, pages = read(PROJECT / 'corpus/units.json'), read(PROJECT / 'corpus/pages.json')
    require(len(units) == len(data['units']) == 9499 and len(pages) == 472, 'Source or translation coverage is incomplete')
    require({u['id'] for u in units} == {u['id'] for u in data['units']}, 'Published unit IDs differ')
    require(data.get('corpus_sha256') == sha(PROJECT / 'corpus/units.json'), 'Published corpus identity differs')
    original_display_groups = load_display_groups(units)
    display = load_display_groups_overlay(data['units'], read(ROOT / 'work/flow/structure.json'), original_display_groups)
    require(data['display_groups'] == display['groups']
            and data['display_group_review'] == {k: v for k, v in display.items() if k != 'groups'},
            'Reviewed continuous-reading groups differ from the publication')
    checks, qa_hashes = {}, {}
    for relative in HTML_REPORTS:
        path = PROJECT / relative; report = read(path)
        require(report.get('status') == 'PASS', 'A final QA gate is not PASS: ' + relative)
        require(report.get('html_sha256') == html_hash, 'QA belongs to a different HTML: ' + relative)
        if relative == 'reports/integrated-verification.json':
            require(report.get('scope') == 'complete edition structural and review provenance checks', 'Structural evidence is a preview')
            require(not report.get('failures') and all(c.get('pass') is True for c in report.get('checks', {}).values()), 'Structural checks contain a failure')
            require(report.get('completed_packets') == {'draft': 40, 'revised': 40, 'final': 40}, 'Packet stages are incomplete')
        else:
            require(report.get('preview') is False, 'QA evidence is a preview: ' + relative)
        checks[relative], qa_hashes[str(path.relative_to(ROOT))] = report, sha(path)
    integrated = checks[HTML_REPORTS[0]]; dom = checks[HTML_REPORTS[1]]
    require(dom.get('audit', {}).get('units') == dom.get('audit', {}).get('displayed_units') == 9499
            and dom['audit'].get('source_pages') == dom.get('navigated_pages') == 472
            and not dom['audit'].get('missing_unit_ids'), 'Full document DOM coverage is incomplete')
    require(dom.get('source_svg_pages_unchanged') == 472 and dom.get('figure_shapes_unchanged') is True,
            'Source SVG/shape evidence is incomplete')
    reading_markup = text.split('<div id="source-svg-pool"', 1)[0]
    visible_figure_ids = set(re.findall(r'<figure\b[^>]*\bdata-figure-id="([^"]+)"', reading_markup))
    expected_svg_pages = set()
    for unit in data['units']:
        if unit.get('display_as_prose'):
            continue
        figure_id = unit.get('figure_id') or unit.get('figureId')
        if not figure_id and re.search(r'figure|table|ocr|label', unit['kind']):
            figure_id = unit.get('item_id')
        if figure_id in visible_figure_ids:
            expected_svg_pages.add(unit['page'])
    export_pages = [row['page'] for row in dom['svg_exports']]
    require(expected_svg_pages and len(export_pages) == len(set(export_pages))
            and set(export_pages) == expected_svg_pages, 'Full translated SVG export is incomplete; CK_SAVE_ALL_SVG=1 is required')
    for row in dom['svg_exports']:
        require(sha(PROJECT / f'reports/translated-svg-samples/page-{row["page"]:04}.svg') == row['sha256'],
                'Translated SVG export changed after the DOM test: ' + str(row['page']))
    viewer_path = PROJECT / 'ui/viewer.js'; viewer_hash = sha(viewer_path)
    viewer_tests = read(PROJECT / 'ui/test-results.json')
    require(viewer_tests.get('status') == 'PASS' and viewer_tests.get('viewer_sha256') == dom.get('viewer_sha256') == viewer_hash,
            'Viewer test or full-document script evidence is stale')
    require(text.endswith('<script>' + viewer_path.read_text() + '</script></body></html>'), 'HTML does not contain the tested viewer')
    qa_hashes['work/ja-project/ui/test-results.json'] = sha(PROJECT / 'ui/test-results.json')
    group_test_path = PROJECT / 'reports/display-group-code-tests.json'
    group_tests = read(group_test_path)
    require(group_tests.get('status') == 'PASS' and group_tests.get('html_sha256') == html_hash
            and group_tests.get('viewer_sha256') == viewer_hash, 'Display-group tests are missing or stale')
    for key, relative in [('python_helper_sha256', 'display_groups_overlay.py'),
                          ('builder_sha256', 'build_integrated.py'), ('test_sha256', 'ui/test-display-groups.cjs')]:
        require(group_tests.get(key) == sha(PROJECT / relative), 'Display-group test implementation changed: ' + relative)
    bibliography_segments = [g for g in display['groups'] if g['kind'] == 'bibliography']
    bibliography_groups = Counter(g['group_id'] for g in bibliography_segments)
    bibliography_units = {uid for g in bibliography_segments for uid in g['ids']}
    expected_group_coverage = {
        'segments': len(display['groups']), 'unique_units': len({u for g in display['groups'] for u in g['ids']}),
        'initial_language_strings': len(display['groups']) * 2,
        'bibliography_groups': len(bibliography_groups), 'bibliography_segments': len(bibliography_segments),
        'bibliography_units': len(bibliography_units), 'noncanonical_edit_cases': len(bibliography_units) * 4,
        'crosspage_citations': sum(count > 1 for count in bibliography_groups.values())}
    require(group_tests.get('coverage') == expected_group_coverage
            and group_tests.get('test_groups') == len(group_tests.get('groups', [])) > 0, 'Display-group test coverage differs')
    code_review_path = PROJECT / 'reviews/global/restore-display-group-code-review.json'
    code_review = read(code_review_path); validation = code_review.get('validation', {})
    require(code_review.get('status') == 'approved_for_reviewed_code_snapshot'
            and not code_review.get('findings') and not code_review.get('unresolved_code_findings')
            and validation.get('status') == 'PASS' and validation.get('final_html_rechecked') is True,
            'Display-group code review has not approved the final HTML')
    reviewed_code = {str(evidence_file(row).relative_to(ROOT)) for row in code_review.get('reviewed_files', [])}
    require(reviewed_code == {'work/ja-project/' + relative for relative in
                             ['ui/viewer.js', 'ui/viewer.css', 'build_integrated.py', 'display_groups_overlay.py', 'ui/test-display-groups.cjs']},
            'Display-group review code scope differs')
    require(evidence_file(validation['report']) == group_test_path
            and evidence_file(validation['final_html']) == FINAL_HTML, 'Display-group code review refers to different final artifacts')
    for record in code_review.get('source_review_provenance', []):
        evidence_file(record)
    for path in [group_test_path, code_review_path]:
        qa_hashes[str(path.relative_to(ROOT))] = sha(path)
    pdf_hash = sha(ROOT / 'upload/ck-book.pdf')
    require(pdf_hash == data['source_sha256'] == integrated['source_pdf_sha256'] == dom['source_pdf_sha256'], 'Original PDF identity differs')
    bounds = checks['reports/translated-label-bounds.json']; rules = checks['reports/label-rule-overlap.json']
    for report in [bounds, rules]:
        require(report.get('checked_svg_pages') == len(dom['svg_exports'])
                and report.get('checked_labels') == dom['translated_svg_label_count']
                and not report.get('missing_glyphs'), 'Label QA coverage is incomplete')
    require(not bounds.get('outside_label_box'), 'A translated label leaves its approved box')
    require(bounds['font_sha256'] == sha(OUTPUT / 'fonts/CKJapanese-Regular.woff2')
            and bounds['fallback_font_sha256'] == sha(OUTPUT / 'fonts/CKSymbols-Regular.woff2'), 'Label bounds use stale fonts')
    require(rules['svg_inventory_sha256'] == sha(PROJECT / 'reports/full-document-dom.json')
            and rules['source_pdf_sha256'] == pdf_hash and rules['viewer_sha256'] == viewer_hash,
            'Label-rule evidence dependencies differ')
    require(rules['geometry_helper_sha256'] == sha(PROJECT / 'label_rule_geometry.py')
            and rules['diagnostic_script_sha256'] == sha(PROJECT / 'verify_label_rules.py'), 'Label-rule diagnostic implementation changed')
    for name, digest in rules['font_files_sha256'].items():
        require(sha(OUTPUT / 'fonts' / name) == digest, 'Label-rule font changed: ' + name)
    review = rules['review']; candidate_ids = [c['pair_id'] for c in rules['candidates']]
    decisions = review.get('decisions', [])
    require(not review.get('errors') and not review.get('confirmed_layout_issue_pairs'), 'Label-rule review has unresolved findings')
    require(Counter(d.get('pair_id') for d in decisions) == Counter(candidate_ids)
            and len(candidate_ids) == len(set(candidate_ids)), 'Label-rule review does not cover every candidate once')
    if candidate_ids:
        review_path = PROJECT / review['file']; raw_review = read(review_path)
        require(sha(review_path) == review['sha256'] and raw_review['decisions'] == decisions, 'Label-rule review receipt changed')
        for key in ['html_sha256', 'source_pdf_sha256', 'svg_inventory_sha256', 'candidate_set_sha256']:
            require(raw_review[key] == rules[key], 'Label-rule review is stale: ' + key)
        qa_hashes[str(review_path.relative_to(ROOT))] = sha(review_path)
    for decision in decisions:
        require(decision.get('decision') in {'no_visible_collision', 'source_intentional'}
                and decision.get('reason_ja') and decision.get('evidence_files'), 'Unresolved label-rule classification')
        for record in decision['evidence_files']:
            evidence_file(record)
    layout = checks['reports/layout-checks.json']
    require(layout.get('dom_inventory_sha256') == sha(PROJECT / 'reports/full-document-dom.json'),
            'Layout cases used a different translated SVG inventory')
    require(layout.get('all_cases_without_unexpected_overflow') is True and layout.get('cases'), 'Local layout checks are incomplete')
    require(all(not case['unexpected_horizontal_overflow'] for case in layout['cases']), 'Local layout has unexpected overflow')
    case_images = {case['case']: evidence_file({'file': case['png'], 'sha256': case['png_sha256']})
                   for case in layout['cases']}
    require(len(case_images) == len(layout['cases']), 'Duplicate local layout case names')
    for relative, width, mode in [('reports/all-flow-ja-390.json', 390, 'ja'),
                                   ('reports/all-flow-ja-960.json', 960, 'ja'),
                                   ('reports/all-flow-parallel-1280.json', 1280, 'parallel')]:
        flow = checks[relative]
        require(flow.get('width_css_pixels') == width and flow.get('mode') == mode
                and flow.get('units_found') == flow.get('expected_units') == 9499
                and flow.get('source_pages_found') == 472 and not flow.get('missing_units')
                and flow.get('translated_svg_pages') == len(expected_svg_pages)
                and not flow.get('unexpected_horizontal_overflow')
                and flow.get('dom_inventory_sha256') == sha(PROJECT / 'reports/full-document-dom.json'),
                'All-page layout coverage differs: ' + relative)
    visual = read(PROJECT / VISUAL_REVIEW)
    require(visual.get('status') == 'approved' and visual.get('html_sha256') == html_hash
            and visual.get('preview') is not True, 'Final visual review is missing or stale')
    require(visual.get('layout_report_sha256') == sha(PROJECT / 'reports/layout-checks.json')
            and visual.get('label_rule_report_sha256') == sha(PROJECT / 'reports/label-rule-overlap.json'), 'Final visual review dependencies changed')
    cases = visual.get('reviewed_layout_cases', [])
    require(cases and len(cases) == len(set(cases)) and set(cases) == {c['case'] for c in layout['cases']}, 'Visual review must cover every final layout case exactly once')
    require(visual.get('evidence_files') and visual.get('limitations'), 'Visual review lacks evidence or scope limits')
    visual_images = {evidence_file(record) for record in visual['evidence_files']}
    require({case_images[name] for name in cases} <= visual_images, 'A reviewed layout image lacks its exact visual evidence')
    qa_hashes['work/ja-project/' + VISUAL_REVIEW] = sha(PROJECT / VISUAL_REVIEW)
    bullet_path = PROJECT / 'reviews/global/restore-bullet-renderer-review.json'
    bullet_review = read(bullet_path)
    require(bullet_review.get('status') == 'approved', 'Bullet renderer limitation has not been reviewed')
    bullet_files = {str(evidence_file(record).relative_to(ROOT)): evidence_file(record)
                    for record in bullet_review.get('evidence_files', [])}
    bullet_manifest_path = ROOT / 'tmp/bullet-visual-review/render-manifest.json'
    require(str(bullet_manifest_path.relative_to(ROOT)) in bullet_files, 'Bullet renderer source manifest is missing')
    bullet_manifest = read(bullet_manifest_path)
    require(bullet_manifest.get('html_sha256') == bullet_review.get('html_sha256'), 'Bullet renderer review refers to another snapshot')
    exported_svg = {row['page']: row['sha256'] for row in dom['svg_exports']}
    require(bullet_manifest.get('pages') and all(row['source_svg_sha256'] == exported_svg.get(row['page'])
            for row in bullet_manifest['pages']), 'Bullet review SVG differs from the final HTML SVG')
    for path in [bullet_path, bullet_manifest_path]:
        qa_hashes[str(path.relative_to(ROOT))] = sha(path)
    correction_manifest, corrections = load_translation_corrections(units)
    require(len(corrections) == 159 and data['translation_corrections'] == correction_manifest, 'Approved corrections differ')
    packet_rows, input_hashes = packet_provenance(units, data, corrections)
    glossary = read(PROJECT / 'standards/glossary.json'); glossary_report = read(PROJECT / 'reports/glossary-final.json')
    relations = sum(len(term.get('relations', [])) for term in glossary['entries'])
    require(glossary_report['status'] == 'PASS' and glossary_report['output_sha256'] == sha(PROJECT / 'standards/glossary.json')
            and glossary == data['glossary'] and len(glossary['entries']) == 547 and relations == 514,
            'Approved glossary is incomplete or stale')
    for relative, digest in glossary_report['inputs_sha256'].items():
        require(sha(PROJECT / relative) == digest, 'Glossary review input changed: ' + relative)
    qa_hashes['work/ja-project/reports/glossary-final.json'] = sha(PROJECT / 'reports/glossary-final.json')
    references = load_page_reference_targets(units, pages); boundaries = load_boundary_flow(units)
    require(len(references['toc_targets']) == 139 and len(references['targets']) == 464
            and references['targets']['ix'] == 10 and pages[9]['printed_page'] is None, 'Page-reference ledger differs')
    require(data['printed_page_targets'] == references['targets'] and data['boundary_review'] == boundaries
            and len(boundaries['physical_boundaries']) == 471, 'Page-boundary audit differs')
    # Freeze the authoring inputs supporting the public claims, including every
    # packet and receipt. Derived image sets and older snapshots are not inputs.
    for relative in ['upload/ck-book.pdf', 'work/flow/structure.json', 'work/fonts.json',
                     'output/ck-book-html/verification/book-records.json', 'output/ck-book-html/verification/reading-baseline.json']:
        input_hashes[relative] = sha(ROOT / relative)
    for folder in ['corpus', 'standards', 'reviews']:
        for path in sorted((PROJECT / folder).rglob('*')):
            if path.is_file() and path.suffix in {'.json', '.txt', '.tsv'}:
                input_hashes[str(path.relative_to(ROOT))] = sha(path)
    for path in list(PROJECT.glob('*.py')) + list((PROJECT / 'ui').glob('*.js')) + list((PROJECT / 'ui').glob('*.css')) + list((PROJECT / 'ui').glob('*.cjs')):
        input_hashes[str(path.relative_to(ROOT))] = sha(path)
    for path in (PROJECT / 'workflow').glob('*.json'):
        input_hashes[str(path.relative_to(ROOT))] = sha(path)
    uncertain = [u for u in data['units'] if u.get('uncertain')]
    require({u['id'] for u in uncertain} == {'u0012-035', 'u0012-038', 'u0329-039'}, 'Source uncertainty inventory changed')
    source_issues = []
    unit_pages = {u['id']: u['page'] for u in units}
    for path in sorted((PROJECT / 'reviews/final').glob('pp*.json')):
        for row in read(path).get('unresolved', []):
            require(row.get('type') in {'source_uncertainty', 'source_anomaly', 'source_reference_ambiguity'}
                    or (row.get('status') == 'unresolved_source_uncertainty_preserved' and row.get('translation_blocker') is False),
                    'An unresolved FINAL finding is not a documented source limitation: ' + path.name)
            source_issues.append({**row, 'page': unit_pages[row['id']], 'receipt': str(path.relative_to(ROOT))})
    require(len(source_issues) == len({r['id'] for r in source_issues}) == 12, 'Preserved source-issue inventory changed')
    page_counts = Counter(u['page'] for u in units); protected_counts = Counter(u['page'] for u in units if u.get('protected'))
    manifest = {'schema': 'ck-final-report-v1', 'status': 'PASS', 'preview': False,
                'html_file': 'output/ck-book-ja/ck-book.html', 'html_sha256': html_hash,
                'dataset_sha256': sha(dataset_path), 'source_pdf_sha256': pdf_hash,
                'qa_files_sha256': dict(sorted(qa_hashes.items())), 'input_files_sha256': dict(sorted(input_hashes.items())),
                'counts': {'pages': 472, 'units': 9499, 'source_records': integrated['source_records'],
                           'translation_packets_per_stage': 40, 'editorial_corrections': 159, 'glossary_terms': 547,
                           'concept_relations': relations, 'toc_references': 139, 'printed_page_targets': 464,
                           'physical_boundaries_reviewed': 471, 'source_uncertain_units': 3,
                           'preserved_source_issues': len(source_issues),
                           'new_display_groups': len({g['group_id'] for g in display['groups']}) - len(original_display_groups),
                           'visual_layout_cases_reviewed': len(cases), 'local_layout_cases': len(layout['cases'])}}
    return {'manifest': manifest, 'data': data, 'source_units': units, 'pages': pages, 'packets': packet_rows,
            'checks': checks, 'viewer_tests': viewer_tests, 'display_group_tests': group_tests,
            'visual': visual, 'uncertain': uncertain, 'source_issues': source_issues,
            'page_counts': page_counts, 'protected_counts': protected_counts, 'references': references, 'boundaries': boundaries}


def current_status(evidence):
    """The current edition state is separate from the preserved task history."""
    manifest = evidence['manifest']
    return {'status': 'complete', 'preview': False,
            'html_file': manifest['html_file'], 'html_sha256': manifest['html_sha256'],
            'dataset_sha256': manifest['dataset_sha256'], 'source_pdf_sha256': manifest['source_pdf_sha256'],
            'translation_packets': {'draft': 40, 'revised': 40, 'final': 40},
            'counts': manifest['counts'], 'qa_status': 'PASS',
            'qa_files_sha256': manifest['qa_files_sha256'],
            'limitations': ['ライブブラウザ・実機のネイティブPDFビューアは実行していません。',
                            '原画像の判読不確実性は3単位に残り、PDF329画像下端にも判読不能な領域があります。',
                            '原書内の表記・参照の疑義8件も原文と注記を保持しており、著者の意図を推定して訂正していません。',
                            'WeasyPrintの反復するマスク付きSVG描画で箇条書きに残像が出る制約を、同一SVGのInkscape描画と4点の目視で切り分けています。',
                            '意味の正確さは記録された原文照合・再校正に基づき、ハッシュだけで保証するものではありません。']}


def synchronize_status(evidence, check_only=False):
    path = PROJECT / 'workflow/status.json'
    old = read(path)
    wanted = current_status(evidence)
    if check_only:
        require(old.get('schema') == 'ck-edition-status-v2' and old.get('current') == wanted,
                'Current workflow status differs from the passing final evidence')
    elif old.get('schema') != 'ck-edition-status-v2' or old.get('current') != wanted:
        history = old.get('history', {}) if old.get('schema') == 'ck-edition-status-v2' else old
        content = {'schema': 'ck-edition-status-v2', 'current': wanted, 'history': history}
        temporary = path.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(content, ensure_ascii=False, indent=2) + '\n')
        temporary.replace(path)
    evidence['manifest']['input_files_sha256'][str(path.relative_to(ROOT))] = sha(path)


def render_report(evidence):
    m = evidence['manifest']; counts = m['counts']; esc = lambda x: html.escape(str(x), quote=True)
    page_rows = []
    for page in evidence['pages']:
        n = page['page']; visible = page['printed_page'] or '印字なし'
        reference = 'ix（参照のみ）' if n == 10 else page['printed_page'] or '—'
        notes = ', '.join(u['id'] for u in evidence['source_issues'] if u['page'] == n)
        if n == 329: notes += '／画像下端にも判読不能な領域'
        page_rows.append(f'<tr><th scope="row"><a href="ck-book.html#page-{n:04}">{n}</a></th><td>{esc(visible)}</td><td>{esc(reference)}</td><td>{evidence["page_counts"][n]}</td><td>{evidence["protected_counts"][n]}</td><td>{esc(notes or "—")}</td><td><a href="../../upload/ck-book.pdf#page={n}">PDF</a></td></tr>')
    packet_rows = ''.join('<tr><th scope="row">' + esc(p['packet']) + '</th><td>' + str(p['units']) + '</td><td>' + '<br>'.join(esc(a) for a in p['actors']) + '</td><td>' + str(p['source_changes']) + '</td><td>' + str(p['final_changes']) + '</td></tr>' for p in evidence['packets'])
    qa_rows = ''.join('<tr><th scope="row"><a href="../../' + esc(path) + '">' + esc(path.split('/')[-1]) + '</a></th><td><code>' + digest + '</code></td></tr>' for path, digest in m['qa_files_sha256'].items())
    uncertain_rows = ''.join('<tr><th scope="row"><a href="ck-book.html#' + esc(u['id']) + '">' + esc(u['id']) + '</a></th><td>PDF ' + str(u['page']) + '</td><td>' + esc(u['en']) + '</td><td>' + esc(' '.join(u.get('notes', []))) + '</td></tr>' for u in evidence['uncertain'])
    anomaly_rows = ''.join('<tr><th scope="row"><a href="ck-book.html#' + esc(u['id']) + '">' + esc(u['id']) + '</a></th><td>PDF ' + str(u['page']) + '</td><td>' + esc(u['issue']) + '</td></tr>' for u in evidence['source_issues'] if u.get('type') in {'source_anomaly', 'source_reference_ambiguity'})
    stats = [('原本ページ', 472), ('翻訳・照合単位', 9499), ('3者校正の分割範囲', 40), ('承認済み表記補正', 159), ('定義済み用語', 547), ('概念間の関係', 514)]
    cards = ''.join(f'<div class="stat"><strong>{value:,}</strong><span>{label}</span></div>' for label, value in stats)
    dom = evidence['checks']['reports/full-document-dom.json']; rules = evidence['checks']['reports/label-rule-overlap.json']
    group_coverage = evidence['display_group_tests']['coverage']
    visual_cases = '、'.join(evidence['visual']['reviewed_layout_cases'])
    metadata = json.dumps(m, ensure_ascii=False, sort_keys=True, separators=(',', ':')).replace('<', '\\u003c')
    return f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CommonKADS日本語統合版 — 検証記録</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f7;color:#192d38;font-family:system-ui,"Noto Sans CJK JP",sans-serif;line-height:1.8}}main{{max-width:1120px;margin:auto;padding:42px 24px 90px}}h1{{font-size:clamp(25px,4vw,38px);line-height:1.35}}h2{{margin-top:42px;border-bottom:1px solid #bdcbd1;padding-bottom:8px}}h3{{margin-top:28px}}a{{color:#126078}}.eyebrow{{font-size:13px;letter-spacing:.1em;color:#4d6a78}}.lead{{font-size:18px;max-width:900px}}.status{{display:inline-block;background:#deefe8;color:#215644;border-radius:5px;padding:5px 12px;font-weight:700}}.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:24px 0}}.stat{{background:white;border:1px solid #d4dfe3;padding:18px;border-radius:8px}}.stat strong{{display:block;font-size:30px;line-height:1.3}}.stat span{{font-size:13px;color:#526b78}}.panel{{background:white;border:1px solid #d4dfe3;padding:20px;border-radius:8px}}table{{border-collapse:collapse;width:100%;font-size:14px;background:white}}th,td{{padding:9px 12px;border:1px solid #dbe3e7;text-align:left;vertical-align:top}}thead th{{background:#e9eff2;white-space:nowrap}}code{{font-size:11px;overflow-wrap:anywhere}}.scroll{{overflow:auto}}details{{margin:20px 0}}summary{{cursor:pointer;font-weight:700}}.notice{{border-left:4px solid #a27634;background:#fffaf0;padding:14px 20px}}input{{font:inherit;border:1px solid #9bb0ba;border-radius:5px;padding:8px 12px;max-width:100%;width:370px;margin:12px 0}}small{{color:#536c79}}@media(max-width:640px){{main{{padding:25px 14px 50px}}.stats{{grid-template-columns:repeat(2,1fr)}}th,td{{padding:7px}}}}@media print{{body{{background:white}}main{{padding:0;max-width:none}}details{{display:block}}summary,input{{display:none}}.scroll{{overflow:visible}}}}
</style></head><body><main><p class="eyebrow">COMMONKADS · JAPANESE READING EDITION</p><h1>日本語・英語・原本PDF 統合版<br>検証記録</h1><p><span class="status">最終版の配布検査：PASS</span></p><p class="lead">全472ページを一続きのHTMLとして読み、各単位から英語原文と元PDFを確認できる版です。この記録は、下記SHA-256の完成HTMLと同じ成果物を検査した証跡から生成しています。</p><p><a href="ck-book.html">統合ページを開く</a> · <a href="translation-data.json">翻訳データ</a> · <a href="../../README-ja.txt">使い方・再生成手順</a></p>{cards}
<div class="panel"><strong>検査対象のHTML</strong><br><code>{m['html_sha256']}</code><br><strong>元PDF</strong><br><code>{m['source_pdf_sha256']}</code></div>
<h2>確認した対応関係</h2><p>元PDF、472個の原SVG、および{counts['source_records']:,}件の原文レコードとの対応を検査しました。9,499単位は、本文・図表ラベル・文献・索引・ページ番号等を含み、読み取り用DOMに各1回存在します。原SVGと図形を保持し、日本語ラベルは派生表示として重ねています。長いラベルを短く表示する場合も、全文と英語原文は対照表に残ります。</p><p>全40分割範囲で、初訳、別担当による原文照合と修正、さらに別担当による再校正を記録しています。担当者の相異、全対象ID、元原文と入力・出力packetのSHAを確認しています。その後の159単位の表記補正は、元FINALを上書きせず、提案・独立SOURCE・独立FINALをたどれる補正層として適用しています。</p><p>用語集は547語と514本の関係を含みます。目次139項目は本文の同じ原英語見出し・日本語見出し・参照ページへ照合し、印刷ページの参照先464件を記録しています。序文のixはPDF10への参照先として扱い、PDF10自体には印刷されていないノンブルを表示しません。原本の全471ページ境界を監査し、文章の継続と章節・図表の切替を区別しています。</p>
<h2>表示と操作の検査</h2><div class="scroll"><table><thead><tr><th>検査</th><th>実施範囲</th><th>結果の意味</th></tr></thead><tbody><tr><th>全文DOMと操作</th><td>472ページ、9,499単位。図形不変、元PDFのバイト一致、全ページ移動。viewer合成DOMテスト {evidence['viewer_tests']['test_groups']} 群。</td><td>NodeとLinkeDOMによるDOM模擬実行で確認しました。</td></tr><tr><th>連続表示と編集・再読込み</th><td>専用 {evidence['display_group_tests']['test_groups']} 群。{group_coverage['segments']}表示区間・{group_coverage['unique_units']}単位、日英{group_coverage['initial_language_strings']}文字列、書誌{group_coverage['bibliography_groups']}件・編集{group_coverage['noncanonical_edit_cases']}ケース。</td><td>元ページと詳細表示を保持した結合、PythonとJavaScriptの一致、HTML保存後の再読込み、ページをまたぐ訳注の更新を確認しました。</td></tr><tr><th>図の文字の領域</th><td>{dom['translated_svg_label_count']:,}ラベル、{len(dom['svg_exports'])}ページの派生SVG。</td><td>埋込みフォントの実輪郭と字送りを用い、表示領域外へのはみ出しと不足字形がないことを確認しました。</td></tr><tr><th>文字と罫線の接近</th><td>{rules['candidate_pairs']}候補を全件判定。</td><td>原画像・派生画像に基づく分類と証跡を確認し、未判定・修正待ちを残していません。</td></tr><tr><th>全ページの連続レイアウト</th><td>日本語390px・960px、対訳1280px。すべての注記とラベル全文を展開。</td><td>WeasyPrintの静的レイアウトで、全ページ・全単位の存在と、意図しない横はみ出しがないことを確認しました。</td></tr><tr><th>目視による表示確認</th><td>{counts['visual_layout_cases_reviewed']} / {counts['local_layout_cases']} ケース。{esc(visual_cases)}</td><td>最終HTMLから生成した指定ケースの画像を確認しました。全ページをライブブラウザで目視したという意味ではありません。</td></tr></tbody></table></div>
<h2>確認の限界と原資料の不確実性</h2><div class="notice"><p>意味の正確さは、記録された原文照合と再校正で確認しています。SHAやIDの一致だけで翻訳の意味を数学的に保証するものではありません。ライブブラウザでの描画、ネイティブPDFビューア、実機のフォント読込み・タッチ操作は実行していません。静的レイアウト検査では画面幅の規則を明示的に適用し、横に広い図はスクロール領域でクリップして評価しています。検証用のWeasyPrintでマスク付きSVGを繰り返すと、箇条書きの下に小さな残像が現れる場合がありました。同一SVGをフォント輪郭化してInkscapeでも描画し、4個の原箇条書きに重複記号や四角形がないことを確認しています。これは検証レンダラーの制約で、ライブブラウザ検査の代わりではありません。</p><p>原画像の判読に不確実性がある単位は次の3件です。さらにPDF329の画面画像下端には判読不能な文字領域があります。読めない文字は推定で補わず、元画像と注記を残しています。</p></div><div class="scroll"><table><thead><tr><th>単位</th><th>位置</th><th>保存した原文の読み</th><th>注記</th></tr></thead><tbody>{uncertain_rows}</tbody></table></div>
<p>このほか、原書の表記・図の説明・参照先が内部で一致しない等の疑義を8件記録しています。原文と訳者注を保持し、著者の意図を推定した訂正は行っていません。これらを含む原資料側の記録は計12単位で、翻訳の未処理項目とは区別しています。</p><details><summary>原書に残る表記・参照の疑義（8件）</summary><div class="scroll"><table><thead><tr><th>単位</th><th>位置</th><th>保持した疑義</th></tr></thead><tbody>{anomaly_rows}</tbody></table></div></details>
<h2>472ページの照合索引</h2><p>左の番号はPDFの先頭から数えた物理ページです。原本に印字がないページは、その事実を保持しています。単位数には本文以外の見出し・図表ラベル・柱なども含みます。</p><label for="page-filter">ページ・原本番号・注記で絞込み</label><br><input id="page-filter" type="search" placeholder="例：329、ix、u0012"><div class="scroll"><table id="page-index"><thead><tr><th>PDF頁</th><th>可視ノンブル</th><th>参照番号</th><th>単位数</th><th>保護単位</th><th>原本に残る注記</th><th>元PDF</th></tr></thead><tbody>{''.join(page_rows)}</tbody></table></div>
<h2>校正と検証の証跡</h2><details><summary>全40分割範囲の担当と変更記録</summary><div class="scroll"><table><thead><tr><th>範囲</th><th>単位数</th><th>初訳／SOURCE／FINAL</th><th>SOURCE変更記録</th><th>FINAL変更記録</th></tr></thead><tbody>{packet_rows}</tbody></table></div></details><p>次の検査ファイルはすべて、このHTMLまたはHTMLに埋め込まれた同一viewer・SVGのSHAへ結び付いています。補正層、用語集、ページ参照、レビュー原本のファイルSHAも、このレポート内の機械可読データとZIPの台帳に保存しています。</p><div class="scroll"><table><thead><tr><th>検査記録</th><th>SHA-256</th></tr></thead><tbody>{qa_rows}</tbody></table></div><p><small>この報告はmake_report.pyで再構築できます。未完了のpreview、異なるHTMLの証跡、未承認の罫線候補、欠損した校正記録がある場合は生成を停止します。</small></p>
<script type="application/json" id="verification-manifest">{metadata}</script><script>document.getElementById('page-filter').addEventListener('input',function(){{var q=this.value.trim().toLowerCase();document.querySelectorAll('#page-index tbody tr').forEach(function(row){{row.hidden=q&&!row.textContent.toLowerCase().includes(q);}});}});</script></main></body></html>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    evidence = collect_final_evidence()
    synchronize_status(evidence, check_only=args.check_only)
    content = render_report(evidence)
    if args.check_only:
        require(REPORT_HTML.is_file() and REPORT_HTML.read_text() == content, 'Saved delivery report differs from current verified inputs')
    else:
        REPORT_HTML.write_text(content)
    print(json.dumps({'status': 'PASS', 'report': str(REPORT_HTML.relative_to(ROOT)),
                      'html_sha256': evidence['manifest']['html_sha256'], 'report_sha256': sha(REPORT_HTML),
                      'counts': evidence['manifest']['counts']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
