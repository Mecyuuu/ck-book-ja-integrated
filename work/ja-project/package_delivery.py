"""Package only the fully verified final edition and its reproducible sources."""
from pathlib import Path
import binascii
import hashlib
import json
import re
import stat
import tempfile
import zipfile

from make_report import PROJECT, ROOT, REPORT_HTML, collect_final_evidence, render_report, require, sha, synchronize_status
from verify_bundle import MANIFEST, REQUIRED, safe_member_name, verify_bundle

DESTINATION = ROOT / 'output/ck-book-ja-integrated.zip'
EXCLUDED_PARTS = {'__pycache__', 'node_modules', 'translated-svg-samples', 'tmp-draft_019_020'}
EVIDENCE_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.svg', '.pdf', '.woff', '.woff2', '.json', '.txt', '.tsv'}


def collect_files(evidence):
    """Keep project-relative paths; add only referenced external evidence."""
    files = {}

    def add(path, name=None):
        path = Path(path)
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT.resolve()), 'Missing or unsafe package source: ' + str(path))
        name = name or str(path.relative_to(ROOT))
        safe_member_name(name)
        require(name not in files or files[name] == path, 'Duplicate package destination: ' + name)
        files[name] = path

    for path in sorted(PROJECT.rglob('*')):
        if not path.is_file() or EXCLUDED_PARTS.intersection(path.relative_to(PROJECT).parts) or path.suffix in {'.pyc', '.pyo', '.tmp'}:
            continue
        if path.name == 'bundle-verification.json':
            continue  # Written after the ZIP exists, and therefore never inside it.
        add(path)
    for relative in ['upload/ck-book.pdf', 'work/fonts.json', 'work/assemble_book.py', 'work/convert_book.py']:
        add(ROOT / relative)
    for relative in ['work/converted-svg', 'work/flow', 'output/ck-book-html/fonts', 'output/ck-book-html/verification', 'output/ck-book-ja']:
        for path in sorted((ROOT / relative).rglob('*')):
            if path.is_file() and not EXCLUDED_PARTS.intersection(path.parts) and path.suffix not in {'.pyc', '.pyo', '.tmp'}:
                add(path)
    add(PROJECT / 'README-ja.txt', 'README-ja.txt')
    # Include the original conversion/verification code, while the Japanese
    # rebuild uses the working copies under work/ and work/ja-project/.
    for path in sorted((ROOT / 'output/ck-book-html/provenance').glob('*')):
        if path.is_file() and path.suffix in {'.py', '.js', '.cjs', '.css', '.txt'}:
            add(path)

    referenced, unresolved = set(), set()

    def candidate(value):
        if not isinstance(value, str) or len(value) > 600:
            return
        path = Path(value)
        if path.suffix.lower() not in EVIDENCE_SUFFIXES or '\n' in value or '<' in value:
            return
        if 'translated-svg-samples' in path.parts:
            return
        if path.is_absolute():
            candidates = [path] if path.is_relative_to(ROOT) else []
        else:
            candidates = [ROOT / path, PROJECT / path]
        for resolved in candidates:
            if resolved.is_file() and resolved.resolve().is_relative_to(ROOT.resolve()):
                add(resolved)
                referenced.add(str(resolved.relative_to(ROOT)))
                return
        if value.startswith(('tmp/', 'work/', 'output/', 'upload/')):
            unresolved.add(value)

    def walk(value):
        if isinstance(value, dict):
            for key, child in value.items():
                candidate(key); walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str):
            candidate(value)
            for match in re.finditer(r'(?:tmp|work|output|upload)/[^\s<>"\[\]{}]+?\.(?:png|jpg|jpeg|webp|svg|pdf)\b', value):
                candidate(match[0])

    for name, path in list(files.items()):
        if path.suffix == '.json':
            walk(json.loads(path.read_text()))
    # Current evidence paths are checked by the final report's strict gates and
    # display/source loaders. Historical review prose may mention regenerated
    # temporary screenshots; those absent references are recorded, not invented.
    for field in ['input_files_sha256', 'qa_files_sha256']:
        for name, digest in evidence['manifest'][field].items():
            add(ROOT / name)
            require(sha(files[name]) == digest, 'Final evidence changed while collecting: ' + name)
    require(REQUIRED <= set(files), 'Missing required package sources: ' + ', '.join(sorted(REQUIRED - set(files))))
    return dict(sorted(files.items())), sorted(referenced), sorted(unresolved)


def file_record(name, path):
    digest, crc, count = hashlib.sha256(), 0, 0
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block); crc = binascii.crc32(block, crc); count += len(block)
    return {'path': name, 'sha256': digest.hexdigest(), 'bytes': count, 'crc32': f'{crc & 0xffffffff:08x}'}


def write_member(archive, name, path):
    info = zipfile.ZipInfo(name, date_time=(2026, 12, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    with path.open('rb') as source, archive.open(info, 'w', force_zip64=True) as destination:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            destination.write(block)


def main():
    evidence = collect_final_evidence()
    synchronize_status(evidence, check_only=True)
    require(REPORT_HTML.is_file() and REPORT_HTML.read_text() == render_report(evidence), 'Generate and verify the final report before packaging')
    files, referenced, unresolved = collect_files(evidence)
    records = [file_record(name, path) for name, path in files.items()]
    manifest = {'schema': 'ck-offline-bundle-v1', 'status': 'PASS', 'self_excluded': MANIFEST,
                'edition': evidence['manifest'], 'members': records, 'referenced_evidence_files': referenced,
                'absent_historical_temporary_references': unresolved,
                'excluded': ['node_modules and installed runtime libraries', 'regenerable translated-svg-samples',
                             'older recovery snapshot inputs', 'post-package whole-ZIP verification result'],
                'verification_scope': 'Every archived member except this self-referential manifest has SHA-256, byte length and CRC32; the complete ZIP has a separate SHA-256 sidecar.'}
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ck-package-', dir=DESTINATION.parent) as temporary:
        temp_dir = Path(temporary)
        manifest_path = temp_dir / MANIFEST
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
        zip_path = temp_dir / DESTINATION.name
        with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as archive:
            for name, path in files.items():
                write_member(archive, name, path)
            write_member(archive, MANIFEST, manifest_path)
        verified = verify_bundle(zip_path, check_sidecar=False)
        zip_path.replace(DESTINATION)
    sidecar = DESTINATION.with_name(DESTINATION.name + '.sha256')
    sidecar.write_text(verified['zip_sha256'] + '  ' + DESTINATION.name + '\n')
    (PROJECT / 'reports/bundle-verification.json').write_text(json.dumps(verified, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(verified, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
