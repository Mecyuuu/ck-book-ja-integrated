"""Compose the independently reviewed editorial overlay; never edit FINAL packets."""
import argparse
import hashlib
import json
from translation_corrections import (
    PROJECT, MANIFEST_FILE, reconstruct_translation_corrections,
    validate_translation_manifest,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true',
                        help='reconstruct reviewed corrections and compare with the saved manifest')
    args = parser.parse_args()
    units = json.loads((PROJECT / 'corpus/units.json').read_text())
    expected = reconstruct_translation_corrections(units)
    output = PROJECT / MANIFEST_FILE
    if args.check_only:
        if not output.is_file():
            raise ValueError('Reviewed translation correction manifest is missing')
        validate_translation_manifest(json.loads(output.read_text()), expected)
    else:
        content = json.dumps(expected, ensure_ascii=False, indent=2) + '\n'
        temporary = output.with_suffix('.json.tmp')
        temporary.write_text(content)
        temporary.replace(output)
    print(json.dumps({'status': 'verified' if args.check_only else 'finalized',
                      'corrections': expected['correction_count'],
                      'scopes': {s['scope']: s['count'] for s in expected['scopes']},
                      'manifest_sha256': hashlib.sha256(output.read_bytes()).hexdigest()},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
