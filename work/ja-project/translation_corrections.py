"""Validate editorial corrections without changing proofread packet history.

The manifest is reconstructed from fixed proposal/SOURCE/FINAL chains.  It
cannot grant itself approval by declaring an approved status or three names.
"""
from pathlib import Path
import hashlib
import json
import re

PROJECT = Path(__file__).resolve().parent
MANIFEST_FILE = 'workflow/translation-corrections.json'
FIELDS = frozenset({'ja', 'ja_short', 'notes', 'preserved_reason'})
SCOPES = {
    'root-first72': {
        'proposal': 'reviews/global/root-first72-proposals.json',
        'source_review': 'reviews/global/restore-first72-source.json',
        'final_review': 'reviews/global/restore-first72-final.json', 'count': 2,
    },
    'restore-repeated-labels': {
        'proposal': 'workflow/restore-global-repeated-proposal.json',
        'source_review': 'reviews/global/restore-global-repeated-source.json',
        'final_review': 'reviews/global/restore-global-repeated-final.json', 'count': 92,
    },
    'restore-terminology': {
        'proposal': 'workflow/restore-global-terminology-proposal.json',
        'source_review': 'reviews/global/restore-global-terminology-source.json',
        'final_review': 'reviews/global/restore-global-terminology-final.json', 'count': 17,
    },
    'restore-toc': {
        'proposal': 'workflow/restore-global-toc-proposal.json',
        'source_review': 'reviews/global/restore-global-toc-source.json',
        'final_review': 'reviews/global/restore-global-toc-final.json', 'count': 48,
    },
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _read_json(project, relative, cache):
    _require(isinstance(relative, str) and relative, 'Empty provenance path')
    _require(not Path(relative).is_absolute() and Path(relative).as_posix() == relative
             and '..' not in Path(relative).parts, 'Unsafe provenance path: ' + relative)
    path = project / relative
    _require(path.resolve().is_relative_to(project.resolve()), 'Provenance path escapes project: ' + relative)
    if relative not in cache:
        _require(path.is_file(), 'Required reviewed file is missing: ' + relative)
        raw = path.read_bytes()
        cache[relative] = (json.loads(raw), _sha(raw))
    return cache[relative]


def _normalize_fields(change):
    before, after = change.get('before'), change.get('after')
    if isinstance(before, dict) and isinstance(after, dict):
        before, after = dict(before), dict(after)
        if 'field' in change:
            _require(set(before) == {change['field']}, 'Conflicting field declaration: ' + change['id'])
    else:
        field = change.get('field', 'ja')
        _require(isinstance(field, str) and field in FIELDS, 'Unsupported correction field: ' + change['id'])
        before, after = {field: before}, {field: after}
    _require(bool(after) and set(before) == set(after) and set(after) <= FIELDS,
             'Unsupported or asymmetric correction fields: ' + change['id'])
    _require(before != after, 'No-op correction: ' + change['id'])
    for field, value in after.items():
        valid = (isinstance(value, list) and all(isinstance(v, str) for v in value)) if field == 'notes' else isinstance(value, str)
        _require(valid, 'Invalid correction value type: ' + change['id'] + '/' + field)
    return before, after


def _approved_ids(receipt, expected, label):
    ids = receipt.get('approved_ids')
    _require(isinstance(ids, list) and all(isinstance(x, str) for x in ids)
             and len(ids) == len(set(ids)) and set(ids) == set(expected),
             'Approved IDs do not match the entire proposal: ' + label)


def _final_packet(project, relative, cache, packets):
    _require(re.fullmatch(r'translations/final/pp\d{3}-\d{3}\.json', relative) is not None,
             'Unsupported FINAL packet path: ' + relative)
    if relative not in packets:
        data, digest = _read_json(project, relative, cache)
        _require(data.get('stage') == 'final' and data.get('batch_id') == Path(relative).stem,
                 'Not a FINAL packet: ' + relative)
        rows = data.get('translations', [])
        _require(all(isinstance(t, dict) and isinstance(t.get('id'), str) for t in rows),
                 'Malformed FINAL packet: ' + relative)
        indexed = {t['id']: t for t in rows}
        _require(len(indexed) == len(rows), 'Duplicate FINAL unit: ' + relative)
        packets[relative] = (indexed, digest)
    return packets[relative]


def _validate_receipt_evidence(receipt, units, project, cache, packets, label):
    if 'source_corpus_sha256' in receipt:
        _, digest = _read_json(project, 'corpus/units.json', cache)
        _require(receipt['source_corpus_sha256'] == digest, 'Reviewed corpus changed: ' + label)
    for field in ['unresolved', 'open_findings']:
        _require(not receipt.get(field), 'Unresolved review findings: ' + label)
    if 'checks' in receipt:
        _require(isinstance(receipt['checks'], dict) and all(v is True for v in receipt['checks'].values()),
                 'Review contains a failed or unconfirmed check: ' + label)
    hashes = receipt.get('source_unit_hashes', {})
    _require(isinstance(hashes, dict), 'Invalid source hash ledger: ' + label)
    for uid, digest in hashes.items():
        _require(uid in units and digest == units[uid]['en_sha256'] == _sha(units[uid]['en'].encode()),
                 'Reviewed source hash changed: ' + label + '/' + uid)
    base_files = receipt.get('base_final_files_sha256', {})
    _require(isinstance(base_files, dict), 'Invalid FINAL hash ledger: ' + label)
    for relative, digest in base_files.items():
        _, actual = _final_packet(project, relative, cache, packets)
        _require(digest == actual, 'Reviewed FINAL packet changed: ' + label + '/' + relative)


def _validate_proposal_dependencies(scope, proposal, project, cache):
    checks = []
    if scope == 'restore-repeated-labels':
        checks.append(('source_candidates', 'source_candidates_sha256', 'reports/consistency/latest-repeated-labels.json'))
    elif scope == 'restore-terminology':
        checks.append(('source_candidates', 'source_candidates_sha256', 'reports/consistency/latest-terminology.json'))
        _, digest = _read_json(project, 'workflow/restore-global-term-working.json', cache)
        _require(proposal.get('working_snapshot_sha256') == digest, 'Terminology working snapshot changed')
    elif scope == 'restore-toc':
        checks.extend([
            ('depends_on_repeated_proposal', 'depends_on_repeated_proposal_sha256', SCOPES['restore-repeated-labels']['proposal']),
            ('depends_on_terminology_proposal', 'depends_on_terminology_proposal_sha256', SCOPES['restore-terminology']['proposal']),
        ])
        for field, relative in [('corpus_sha256', 'corpus/units.json'), ('page_metadata_sha256', 'corpus/pages.json')]:
            _, digest = _read_json(project, relative, cache)
            _require(proposal.get(field) == digest, 'TOC dependency changed: ' + relative)
        pairs = proposal.get('toc_pairs', [])
        _require(len(pairs) == 139 and len({p['toc_id'] for p in pairs}) == 139, 'TOC correspondence ledger is incomplete')
    for path_key, sha_key, expected_path in checks:
        _require(proposal.get(path_key) == expected_path, 'Unexpected proposal dependency path: ' + scope)
        _, digest = _read_json(project, expected_path, cache)
        _require(proposal.get(sha_key) == digest, 'Proposal dependency changed: ' + expected_path)


def reconstruct_translation_corrections(units, project=None):
    """Rebuild the exact manifest from the four independently approved scopes."""
    project = PROJECT if project is None else Path(project)
    cache, packets = {}, {}
    frozen, corpus_hash = _read_json(project, 'corpus/units.json', cache)
    byid = {u['id']: u for u in units}
    _require(len(byid) == len(units) == len(frozen), 'Input corpus IDs are incomplete or duplicated')
    _require({u['id'] for u in frozen} == set(byid), 'Input corpus unit IDs changed')
    for original in frozen:
        unit = byid[original['id']]
        for field in ['en', 'en_sha256', 'protected']:
            _require(unit.get(field) == original.get(field), 'Input source metadata changed: ' + original['id'])
        _require(unit['en_sha256'] == _sha(unit['en'].encode()), 'Invalid source English digest: ' + unit['id'])

    corrections, scopes, seen = [], [], set()
    for scope, spec in SCOPES.items():
        proposal, proposal_sha = _read_json(project, spec['proposal'], cache)
        source, source_sha = _read_json(project, spec['source_review'], cache)
        final, final_sha = _read_json(project, spec['final_review'], cache)
        _require(proposal.get('status', 'pending_independent_review') in {'pending_independent_review', 'approved'},
                 'Unsupported proposal state: ' + scope)
        changes = proposal.get('changes')
        _require(isinstance(changes, list) and len(changes) == spec['count'], 'Unexpected scope size: ' + scope)
        ids = [c.get('id') for c in changes]
        _require(all(isinstance(uid, str) and uid in byid for uid in ids) and len(ids) == len(set(ids)),
                 'Unknown or duplicate proposed unit: ' + scope)
        for receipt, stage, relative in [(source, 'independent_source_review', spec['source_review']),
                                         (final, 'independent_final_proofreading', spec['final_review'])]:
            # These two root-authored SOURCE receipts use the recovered schema
            # without a stage field; their fixed role/path and FINAL hash pin it.
            implicit_stage = stage if receipt is source and scope in {'restore-terminology', 'restore-toc'} else None
            _require(receipt.get('status') == 'approved' and receipt.get('stage', implicit_stage) == stage,
                     'Review is not independently approved: ' + relative)
            _require(receipt.get('proposal_file') == spec['proposal'] and receipt.get('proposal_sha256') == proposal_sha,
                     'Review does not pin the current proposal: ' + relative)
            _approved_ids(receipt, ids, relative)
            _validate_receipt_evidence(receipt, byid, project, cache, packets, relative)
            if 'reviewed_change_count' in receipt:
                _require(receipt['reviewed_change_count'] == len(ids), 'Reviewed count changed: ' + relative)
            if 'checked_count' in receipt:
                _require(receipt['checked_count'] == len(ids), 'Checked count changed: ' + relative)
        _require(final.get('source_review_file') == spec['source_review'] and final.get('source_review_sha256') == source_sha,
                 'FINAL review does not pin the current SOURCE receipt: ' + scope)
        _require(set(ids) <= set(final.get('source_unit_hashes', {})), 'FINAL lacks source hashes: ' + scope)
        _validate_proposal_dependencies(scope, proposal, project, cache)
        provenance = [
            {'role': 'proposal', 'path': spec['proposal'], 'sha256': proposal_sha},
            {'role': 'source_review', 'path': spec['source_review'], 'sha256': source_sha},
            {'role': 'final_review', 'path': spec['final_review'], 'sha256': final_sha},
        ]
        scopes.append({'scope': scope, 'count': len(ids), 'approved_ids': sorted(ids), 'provenance_files': provenance})
        indexed_changes = {}
        for change in changes:
            uid = change['id']; unit = byid[uid]
            _require(uid not in seen, 'Correction unit occurs in more than one scope: ' + uid)
            seen.add(uid)
            before, after = _normalize_fields(change)
            proposer = change.get('proposed_by', proposal.get('agent'))
            if change.get('proposed_by') and proposal.get('agent'):
                _require(change['proposed_by'] == proposal['agent'], 'Conflicting proposing actors: ' + uid)
            actors = [proposer, source.get('agent'), final.get('agent')]
            _require(all(isinstance(a, str) and a.strip() == a and a for a in actors) and len(set(actors)) == 3,
                     'Correction does not have three distinct actors: ' + uid)
            batch = change.get('base_batch', change.get('batch_id'))
            _require(isinstance(batch, str) and re.fullmatch(r'pp\d{3}-\d{3}', batch) is not None,
                     'Invalid correction base batch: ' + uid)
            if 'base_batch' in change and 'batch_id' in change:
                _require(change['base_batch'] == change['batch_id'], 'Conflicting base batch: ' + uid)
            base_path = 'translations/final/' + batch + '.json'
            items, base_hash = _final_packet(project, base_path, cache, packets)
            _require(change.get('base_final_sha256') == base_hash and uid in items,
                     'Correction FINAL base changed: ' + uid)
            _require(final.get('base_final_files_sha256', {}).get(base_path) == base_hash,
                     'FINAL review does not pin the base packet: ' + uid)
            _require(all(items[uid].get(k) == value for k, value in before.items()),
                     'Correction before value changed: ' + uid)
            # The recovered first72 proposal predates per-change source hashes.
            # Its independently approved FINAL ledger supplies that frozen hash.
            source_hash = change.get('source_en_sha256', final['source_unit_hashes'].get(uid))
            _require(source_hash == unit['en_sha256'] == _sha(unit['en'].encode()),
                     'Correction source English changed: ' + uid)
            if scope != 'root-first72':
                _require(change.get('source_en_sha256') == source_hash and change.get('source_en') == unit['en'],
                         'Proposal source evidence is incomplete: ' + uid)
            if 'source_en' in change:
                _require(change['source_en'] == unit['en'], 'Proposal source text changed: ' + uid)
            _require(not (unit.get('protected') and set(after) & {'ja', 'ja_short'}),
                     'Correction alters protected code: ' + uid)
            _require(isinstance(change.get('issue'), str) and bool(change['issue'].strip()), 'Correction has no rationale: ' + uid)
            entry = {
                'id': uid, 'scope': scope, 'batch_id': batch, 'status': 'approved',
                'before': before, 'after': after, 'source_en_sha256': source_hash,
                'base_final_sha256': base_hash, 'proposed_by': actors[0],
                'independently_reviewed_by': actors[1], 'independently_reproofread_by': actors[2],
                'issue': change['issue'], 'provenance_files': provenance,
            }
            corrections.append(entry); indexed_changes[uid] = entry
        for receipt, label in [(source, spec['source_review']), (final, spec['final_review'])]:
            if 'decisions' in receipt:
                decisions = receipt['decisions']
                _require(isinstance(decisions, list) and len(decisions) == len(ids)
                         and {d.get('id') for d in decisions} == set(ids), 'Review decisions are incomplete: ' + label)
                for decision in decisions:
                    _require(decision.get('decision') in {'approve', 'approved'}, 'Rejected decision in approved review: ' + label)
                    if 'before' in decision or 'after' in decision:
                        before, after = _normalize_fields(decision)
                        entry = indexed_changes[decision['id']]
                        _require(before == entry['before'] and after == entry['after'], 'Review decision values changed: ' + decision['id'])
    corrections.sort(key=lambda c: c['id'])
    _require(len(corrections) == sum(s['count'] for s in SCOPES.values()), 'Incomplete global correction set')
    return {'version': 2, 'schema': 'ck-reviewed-translation-corrections-v2',
            'source_corpus_sha256': corpus_hash, 'correction_count': len(corrections),
            'scopes': scopes, 'corrections': corrections}


def validate_translation_manifest(manifest, expected):
    """Reject self-declared provenance, stale values, extra scopes, and omissions."""
    _require(isinstance(manifest, dict), 'Translation correction manifest is not an object')
    entries = manifest.get('corrections')
    _require(isinstance(entries, list), 'Translation correction manifest lacks corrections')
    seen = set()
    expected_scopes = {s['scope']: s for s in expected['scopes']}
    for entry in entries:
        _require(isinstance(entry, dict) and entry.get('scope') in SCOPES, 'Unknown correction scope')
        uid = entry.get('id')
        _require(isinstance(uid, str) and uid not in seen, 'Duplicate correction entry')
        seen.add(uid)
        provenance = expected_scopes[entry['scope']]['provenance_files']
        _require(entry.get('provenance_files') == provenance, 'Correction provenance path or SHA changed: ' + uid)
    _require(manifest == expected, 'Saved correction manifest differs from the independently reviewed reconstruction')


def load_translation_corrections(units):
    """Return (manifest, id -> correction), preserving the reader's API."""
    path = PROJECT / MANIFEST_FILE
    _require(path.is_file(), 'Reviewed translation correction manifest is missing')
    manifest = json.loads(path.read_text())
    expected = reconstruct_translation_corrections(units)
    validate_translation_manifest(manifest, expected)
    return manifest, {entry['id']: entry for entry in manifest['corrections']}
