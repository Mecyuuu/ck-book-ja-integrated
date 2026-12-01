"""Verify the offline delivery ZIP with Python's standard library only."""
from pathlib import Path, PurePosixPath
from collections import Counter
import argparse
import binascii
import hashlib
import json
import re
import stat
import zipfile

PROJECT_PREFIX = 'work/ja-project/'
MANIFEST = 'bundle-manifest.json'
SOURCE_PDF_SHA256 = '57f4c8aca4a951f56b3f519631581425704cf2d700a5c7663ce4255afdd4e489'
SOURCE_CORPUS_SHA256 = 'dbcd61e377da6cfae31058d59a17db077e7f2c5b0fcf8135d163f5e1949b71f2'
SOURCE_BASELINE_SHA256 = '8368fa359eb7497818116048a516c3d01a4c2b08b642cc36a7ee659b5c0df88f'
REQUIRED = {
    'README-ja.txt', 'upload/ck-book.pdf', 'work/fonts.json', 'work/assemble_book.py',
    'work/flow/structure.json', 'work/flow/render_flow.py',
    'output/ck-book-html/verification/book-records.json',
    'output/ck-book-html/verification/reading-baseline.json',
    'output/ck-book-ja/ck-book.html', 'output/ck-book-ja/translation-data.json',
    'output/ck-book-ja/verification-report.html',
    'output/ck-book-ja/fonts/CKJapanese-Regular.woff2',
    'output/ck-book-ja/fonts/CKJapanese-Bold.woff2',
    'output/ck-book-ja/fonts/CKSymbols-Regular.woff2',
    'output/ck-book-ja/fonts/japanese-font-manifest.json',
} | {PROJECT_PREFIX + name for name in [
    'README-ja.txt', 'requirements.txt', 'build_integrated.py', 'verify_integrated.py',
    'make_report.py', 'package_delivery.py', 'verify_bundle.py',
    'translation_corrections.py', 'finalize_translation_corrections.py',
    'flow_overlay.py', 'display_groups_overlay.py', 'display_reviews.py',
    'corpus/units.json', 'corpus/pages.json', 'corpus/packet-index.json', 'corpus/freeze-manifest.json',
    'corpus/validate_corpus.py', 'standards/glossary.json', 'standards/style-guide.txt',
    'standards/finalize_glossary.py', 'workflow/translation-corrections.json', 'workflow/status.json',
    'ui/viewer.js', 'ui/viewer.css', 'ui/test-results.json', 'ui/test-full-document.cjs',
    'ui/test-viewer.cjs', 'ui/test-display-groups.cjs', 'ui/test-deps/package.json', 'ui/test-deps/package-lock.json',
    'reports/integrated-verification.json', 'reports/full-document-dom.json',
    'reports/translated-label-bounds.json', 'reports/label-rule-overlap.json',
    'reports/layout-checks.json', 'reports/all-flow-ja-390.json',
    'reports/all-flow-ja-960.json', 'reports/all-flow-parallel-1280.json',
    'reports/display-group-code-tests.json', 'reviews/global/restore-display-group-code-review.json',
    'reviews/global/restore-final-visual-review.json',
]}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def safe_member_name(name):
    require(isinstance(name, str) and name and '\\' not in name and ':' not in name
            and not any(ord(c) < 32 for c in name), 'Unsafe ZIP member name: ' + repr(name))
    path = PurePosixPath(name)
    require(not path.is_absolute() and all(part not in {'', '.', '..'} for part in name.split('/'))
            and path.as_posix() == name, 'Noncanonical ZIP member path: ' + repr(name))
    require(not {'node_modules', '__pycache__', 'flow-renderer'} & set(path.parts)
            and 'translated-svg-samples' not in path.parts
            and path.suffix not in {'.pyc', '.pyo'}, 'Excluded installed/derived content: ' + name)
    return path


def sha_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def read_json(archive, name):
    require(archive.getinfo(name).file_size <= 128 * 1024 * 1024, 'Oversized JSON: ' + name)
    return json.loads(archive.read(name))


def report_manifest(archive):
    text = archive.read('output/ck-book-ja/verification-report.html').decode('utf-8')
    match = re.search(r'<script type="application/json" id="verification-manifest">(.*?)</script>', text, re.S)
    require(match is not None, 'Report has no embedded verification manifest')
    return json.loads(match[1])


def validate_packet_inventory(archive, members):
    packets = read_json(archive, PROJECT_PREFIX + 'corpus/packet-index.json')
    units = read_json(archive, PROJECT_PREFIX + 'corpus/units.json')
    require(len(packets) == 40 and len(units) == 9499, 'Corpus inventory is incomplete')
    names = [f'pp{p["page_start"]:03}-{p["page_end"]:03}.json' for p in packets]
    require(len(set(names)) == 40, 'Duplicate packet ranges')
    pages = [n for p in packets for n in range(p['page_start'], p['page_end'] + 1)]
    require(pages == list(range(1, 473)), 'Packet ranges do not cover exactly 472 pages')
    for folder in ['translations/draft', 'translations/revised', 'translations/final', 'reviews/source', 'reviews/final']:
        prefix = PROJECT_PREFIX + folder + '/'
        actual = {n[len(prefix):] for n in members if n.startswith(prefix)
                  and (n.endswith('.json') if folder.startswith('translations/') else re.fullmatch(r'pp\d{3}-\d{3}\.json', n[len(prefix):]))}
        require(actual == set(names), 'Expected forty complete packet files: ' + folder)
    seen = set()
    for packet, name in zip(packets, names):
        compact = read_json(archive, PROJECT_PREFIX + 'corpus/packets/' + packet['compact_file'])
        target = compact['target_ids']
        stages = {}
        for stage in ['draft', 'revised', 'final']:
            stages[stage] = read_json(archive, PROJECT_PREFIX + 'translations/' + stage + '/' + name)
            require(Counter(x['id'] for x in stages[stage]['translations']) == Counter(target), 'Unit coverage differs in ' + stage + '/' + name)
        source = read_json(archive, PROJECT_PREFIX + 'reviews/source/' + name)
        final = read_json(archive, PROJECT_PREFIX + 'reviews/final/' + name)
        actors = [stages['draft'].get('agent'), source.get('agent'), final.get('agent')]
        require(all(actors) and len(set(actors)) == 3, 'Three distinct reviewers are required: ' + name)
        require(Counter(source['reviewed_ids']) == Counter(target) == Counter(final['reviewed_ids']), 'Incomplete review scope: ' + name)
        compact_name = PROJECT_PREFIX + 'corpus/packets/' + packet['compact_file']
        full_name = PROJECT_PREFIX + 'corpus/packets/' + packet['file']
        for review, before, after in [(source, 'draft', 'revised'), (final, 'revised', 'final')]:
            require(review['source_hash'] in {members[compact_name]['sha256'], members[full_name]['sha256']}, 'Review source changed: ' + name)
            require(review[before + '_hash'] == members[PROJECT_PREFIX + 'translations/' + before + '/' + name]['sha256'], 'Review input changed: ' + name)
            require(review.get(after + '_hash') == members[PROJECT_PREFIX + 'translations/' + after + '/' + name]['sha256'], 'Review output changed: ' + name)
        if 'source_review_hash' in final:
            require(final['source_review_hash'] == members[PROJECT_PREFIX + 'reviews/source/' + name]['sha256'], 'SOURCE receipt changed: ' + name)
        require(not seen.intersection(target), 'Duplicate packet ownership: ' + name)
        seen.update(target)
    require(seen == {u['id'] for u in units}, 'Final packets do not cover all canonical units')


def verify_bundle(path, check_sidecar=True):
    path = Path(path)
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        name_set = set(names)
        require(len(names) == len(set(names)) == len({n.casefold() for n in names}), 'Duplicate or case-colliding ZIP paths')
        for info in infos:
            safe_member_name(info.filename)
            file_type = stat.S_IFMT(info.external_attr >> 16)
            require(not info.is_dir() and file_type in {0, stat.S_IFREG}, 'ZIP contains a nonregular file: ' + info.filename)
            require(not info.flag_bits & 1, 'Encrypted ZIP member: ' + info.filename)
        require(not any(str(parent) in name_set for name in names for parent in PurePosixPath(name).parents if str(parent) != '.'),
                'A ZIP file path is also used as a directory')
        require(MANIFEST in names, 'Missing bundle manifest')
        manifest = read_json(archive, MANIFEST)
        require(manifest.get('schema') == 'ck-offline-bundle-v1' and manifest.get('status') == 'PASS'
                and manifest.get('self_excluded') == MANIFEST, 'Unknown or incomplete bundle manifest')
        records = manifest.get('members', [])
        members = {x['path']: x for x in records}
        require(len(records) == len(members) and set(members) == set(names) - {MANIFEST}, 'Manifest does not enumerate every ZIP member exactly once')
        require(REQUIRED <= set(members), 'Missing required members: ' + ', '.join(sorted(REQUIRED - set(members))))
        total_bytes = 0
        for info in infos:
            if info.filename == MANIFEST:
                continue
            record = members[info.filename]
            require(set(record) == {'path', 'sha256', 'bytes', 'crc32'}, 'Invalid member record: ' + info.filename)
            digest, crc, count = hashlib.sha256(), 0, 0
            with archive.open(info) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    count += len(block); digest.update(block); crc = binascii.crc32(block, crc)
            require(count == info.file_size == record['bytes'] and digest.hexdigest() == record['sha256']
                    and f'{crc & 0xffffffff:08x}' == f'{info.CRC:08x}' == record['crc32'], 'Member SHA/size/CRC mismatch: ' + info.filename)
            total_bytes += count
        svg_names = {n for n in members if n.startswith('work/converted-svg/')}
        require(svg_names == {f'work/converted-svg/page-{n:04}.svg' for n in range(1, 473)}, 'Expected exactly 472 original SVG files')
        baseline = read_json(archive, 'output/ck-book-html/verification/reading-baseline.json')
        require(members['output/ck-book-html/verification/reading-baseline.json']['sha256'] == SOURCE_BASELINE_SHA256,
                'Frozen source SVG baseline identity differs')
        for page in range(1, 473):
            require(members[f'work/converted-svg/page-{page:04}.svg']['sha256'] == baseline['page_svg_sha256'][str(page)], 'Original SVG differs from baseline: ' + str(page))
        require(members['upload/ck-book.pdf']['sha256'] == SOURCE_PDF_SHA256, 'Original PDF identity differs')
        require(members[PROJECT_PREFIX + 'corpus/units.json']['sha256'] == SOURCE_CORPUS_SHA256, 'Frozen source corpus identity differs')
        frozen = read_json(archive, PROJECT_PREFIX + 'corpus/freeze-manifest.json')
        for name, digest in frozen['files'].items():
            require(members[PROJECT_PREFIX + 'corpus/' + name]['sha256'] == digest, 'Frozen corpus file changed: ' + name)
        fonts = read_json(archive, 'work/fonts.json')
        require(len(fonts) == 10, 'Expected ten original font subsets')
        for font in fonts:
            require(members['output/ck-book-html/fonts/' + font['file']]['sha256'] == font['sha256'], 'Original font identity differs: ' + font['file'])
        validate_packet_inventory(archive, members)
        report = report_manifest(archive)
        require(report == manifest.get('edition') and report.get('status') == 'PASS' and report.get('preview') is False, 'Report and bundle edition evidence differ')
        for key, name in [('html_sha256', 'output/ck-book-ja/ck-book.html'), ('dataset_sha256', 'output/ck-book-ja/translation-data.json'), ('source_pdf_sha256', 'upload/ck-book.pdf')]:
            require(members[name]['sha256'] == report[key], 'Published artifact differs from report: ' + name)
        for field in ['qa_files_sha256', 'input_files_sha256']:
            for name, digest in report[field].items():
                require(name in members and members[name]['sha256'] == digest, 'Report evidence is missing or changed: ' + name)
        status = read_json(archive, PROJECT_PREFIX + 'workflow/status.json')
        require(status.get('current', {}).get('status') == 'complete'
                and status['current'].get('html_sha256') == report['html_sha256']
                and status['current'].get('qa_status') == 'PASS', 'Current workflow status is not complete')
        require(members['README-ja.txt']['sha256'] == members[PROJECT_PREFIX + 'README-ja.txt']['sha256'], 'README copies differ')
    digest = sha_file(path)
    sidecar = path.with_name(path.name + '.sha256')
    if check_sidecar and sidecar.exists():
        require(sidecar.read_text().strip() == digest + '  ' + path.name, 'Whole-ZIP SHA sidecar differs')
    return {'status': 'PASS', 'zip_file': path.name, 'zip_sha256': digest, 'zip_bytes': path.stat().st_size,
            'members': len(names), 'hashed_members': len(members), 'uncompressed_bytes': total_bytes,
            'original_svg_pages': 472, 'translation_packets': {'draft': 40, 'revised': 40, 'final': 40},
            'source_reviews': 40, 'final_reviews': 40, 'html_sha256': report['html_sha256'],
            'manifest_self_exclusion': MANIFEST,
            'scope': 'Archive integrity, exact file inventory, frozen source identity, review coverage and final-evidence hash chain; no new live-browser or semantic review.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip_path', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_bundle(args.zip_path), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
