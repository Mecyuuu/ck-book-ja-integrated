"""Validate the explicit, independently confirmed source-transcription overlay."""
from pathlib import Path
import hashlib
import json

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parents[1]


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def load_corrections(units):
    manifest = json.loads((PROJECT / 'workflow/source-corrections.json').read_text())
    byid = {unit['id']: unit for unit in units}
    corrections = {}
    pdf_hash = sha_bytes((ROOT / 'upload/ck-book.pdf').read_bytes())
    for entry in manifest['corrections']:
        uid = entry['id']
        if uid in corrections or uid not in byid:
            raise ValueError('Unknown or duplicate source correction: ' + uid)
        unit = byid[uid]
        evidence = ROOT / entry['evidence_image']
        checks = [
            entry['status'] == 'approved',
            entry['discovered_by'] != entry['independently_confirmed_by'],
            bool(entry['discovered_by']) and bool(entry['independently_confirmed_by']),
            entry['before'] == unit['en'],
            entry['source_en_sha256'] == unit['en_sha256'] == sha_bytes(entry['before'].encode()),
            entry['corrected_en_sha256'] == sha_bytes(entry['after'].encode()),
            entry['source_ids'] == unit['source_ids'],
            entry['page'] == unit['page'],
            entry['source_pdf_sha256'] == pdf_hash,
            evidence.is_file() and sha_bytes(evidence.read_bytes()) == entry['evidence_sha256'],
        ]
        if not all(checks):
            raise ValueError('Source correction evidence failed: ' + uid)
        corrections[uid] = entry
    return manifest, corrections


def apply_correction(row, correction):
    """Retain the frozen extraction beside the corrected reading text."""
    row['source_en'] = row['en']
    row['source_en_sha256'] = row['en_sha256']
    row['en'] = correction['after']
    row['en_sha256'] = correction['corrected_en_sha256']
    row['source_correction'] = correction
    row['notes'] = list(dict.fromkeys(row.get('notes', []) + [correction['note_ja']]))
