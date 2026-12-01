#!/usr/bin/env python3
"""Rebuild the glossary from the frozen 517-entry baseline and reviewed overlays.

No review receipt is generated here. Missing, stale, non-independent, or incomplete
receipts stop the build before the published glossary is touched. --check-only runs
the same gate and validation without replacing any output file.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]
BASE = 'standards/glossary-base-reviewed-517.json'
BASE_SHA = '0aaa0fdad064fbb47547ac4bb8a668be8ef2329185b58b537f31c470f3e15969'
CORPUS = 'corpus/units.json'
CORPUS_SHA = 'dbcd61e377da6cfae31058d59a17db077e7f2c5b0fcf8135d163f5e1949b71f2'
LINKING = [
    ('standards/proposals/review_global_linking_terms.json',
     'a99f106bb97198eee808759e972619c9b05a0b562713f5c88393d9e211d56817'),
    ('standards/proposals/review_global_linking_terms_2.json',
     '45ac1737d4fdbd231903c7dbd278110ab80064cd68418454af9b54da7ff3d736'),
]
LINKING_FINAL = 'reviews/global/restore-linking-terms-final.json'
CORRECTIONS = 'workflow/restore-glossary-corrections-proposal.json'
CORRECTIONS_SOURCE = 'reviews/global/restore-glossary-corrections-source.json'
CORRECTIONS_FINAL = 'reviews/global/restore-glossary-corrections-final.json'
LABELS = 'workflow/restore-glossary-labels-proposal.json'
LABELS_REVIEW = 'reviews/global/restore-glossary-labels-source.json'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(relative):
    return hashlib.sha256((ROOT / relative).read_bytes()).hexdigest()


def load(relative, expected_sha=None):
    require((ROOT / relative).is_file(), 'Missing required input: ' + relative)
    if expected_sha:
        require(sha(relative) == expected_sha, 'Changed pinned input: ' + relative)
    return json.loads((ROOT / relative).read_text())


def save(relative, data):
    path = ROOT / relative
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def approved(relative, proposal_file=None):
    receipt = load(relative)
    require(receipt.get('status') == 'approved', 'Unapproved receipt: ' + relative)
    require(receipt.get('agent'), 'Missing reviewer: ' + relative)
    for key in ('unresolved', 'open_findings', 'changes_required'):
        require(not receipt.get(key), 'Unresolved review findings: ' + relative)
    require(all(f.get('decision') in ('approved', 'accept')
                for f in receipt.get('findings', [])),
            'Unapproved finding in receipt: ' + relative)
    if proposal_file:
        require(receipt.get('proposal_file') == proposal_file,
                'Receipt points at another proposal: ' + relative)
        require(receipt.get('proposal_sha256') == sha(proposal_file),
                'Stale proposal approval: ' + relative)
    return receipt


def checked_sources(record, units, context):
    ids = record.get('source_unit_ids', [])
    for uid in ids:
        require(uid in units, 'Unknown source unit in ' + context + ': ' + uid)
    for uid, digest in record.get('source_en_sha256', {}).items():
        require(uid in units and units[uid]['en_sha256'] == digest,
                'Changed original wording in ' + context + ': ' + uid)


def provenance(relative, receipt):
    return {'file': relative, 'sha256': sha(relative), 'reviewer': receipt['agent']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    glossary = load(BASE, BASE_SHA)
    units = {u['id']: u for u in load(CORPUS, CORPUS_SHA)}
    entries = glossary['entries']
    require(len(entries) == 517, 'The frozen baseline is not the reviewed 517-entry baseline')
    by_name = {e['en'].casefold(): e for e in entries}
    by_id = {e['id'] for e in entries}
    require(len(by_name) == len(entries) == len(by_id), 'Duplicate baseline names or IDs')
    inputs = {BASE: sha(BASE), CORPUS: sha(CORPUS)}
    added = []
    additional_edges = []
    reviewed_sources = []

    linking_final = approved(LINKING_FINAL)
    inputs[LINKING_FINAL] = sha(LINKING_FINAL)
    pins = {r['file']: r for r in linking_final['reviews']}
    for relative, digest in LINKING:
        review = load(relative, digest)
        require(review['status'] == 'independently_reviewed', 'Unreviewed terms: ' + relative)
        require(not review.get('unresolved'), 'Unresolved terms: ' + relative)
        require(review['base_glossary_hash'] == BASE_SHA, 'Different reviewed baseline')
        proposal = load(review['proposal_path'], review['proposal_hash'])
        require(review['agent'] != proposal['agent'] != linking_final['agent']
                and review['agent'] != linking_final['agent'],
                'Linking terms need three independent actors')
        require(pins.get(relative, {}).get('sha256') == digest, 'Missing linking FINAL pin')
        require(set(pins[relative]['accepted_terms']) == {t['en'] for t in review['terms']},
                'Incomplete linking FINAL term coverage')
        require(set(pins[relative]['additional_relation_records']) ==
                {r['en'] for r in review.get('additional_relation_reviews', [])},
                'Incomplete linking FINAL relation coverage')
        for uid, source_sha in review['source_unit_hashes'].items():
            require(uid in units and units[uid]['en_sha256'] == source_sha,
                    'Changed linking source unit: ' + uid)
        inputs[relative] = digest
        inputs[review['proposal_path']] = review['proposal_hash']
        pv = provenance(relative, review)
        pv['final_review'] = provenance(LINKING_FINAL, linking_final)
        reviewed_sources.append(pv)
        for original in review['terms']:
            require(original.get('decision', '').startswith('accept'), 'Unaccepted linking term')
            term = copy.deepcopy(original)
            checked_sources(term, units, relative)
            key = term['en'].casefold()
            require(key not in by_name, 'Linking term already in frozen baseline: ' + term['en'])
            term['id'] = re.sub(r'[^a-z0-9]+', '_', key).strip('_')
            require(term['id'] not in by_id, 'Conflicting new term ID: ' + term['id'])
            term.setdefault('alternatives', [])
            term.setdefault('rejected', [])
            term.setdefault('protected_identifier', False)
            term.setdefault('identifier_policy', '自然言語の説明では文脈に沿って訳し、コード・形式構文中の識別子は原綴りを保持する。')
            term['review_provenance'] = copy.deepcopy(pv)
            entries.append(term)
            by_name[key] = term
            by_id.add(term['id'])
            added.append(term['en'])
        for record in review.get('additional_relation_reviews', []):
            require(record['decision'].startswith('accept'), 'Unaccepted additional relation')
            checked_sources(record, units, relative)
            entry = by_name[record['en'].casefold()]
            for relation in record['relations']:
                if relation not in entry.setdefault('relations', []):
                    entry['relations'].append(copy.deepcopy(relation))
                    additional_edges.append({'en': entry['en'], **relation})
                if record.get('scope'):
                    note = {**relation, 'scope': record['review_reason']}
                    if note not in entry.setdefault('relation_scope_notes', []):
                        entry['relation_scope_notes'].append(note)
            entry['source_unit_ids'] = sorted(set(entry.get('source_unit_ids', [])) |
                                              set(record.get('source_unit_ids', [])))
            entry['source_pdf_pages'] = sorted(set(entry.get('source_pdf_pages', [])) |
                                               set(record.get('source_pdf_pages', [])) |
                                               {units[uid]['page'] for uid in entry['source_unit_ids']})
            entry.setdefault('supplemental_review_provenance', []).append(copy.deepcopy(pv))

    proposal = load(CORRECTIONS)
    require(proposal['base_glossary_sha256'] == BASE_SHA and
            proposal['source_corpus_sha256'] == CORPUS_SHA, 'Changed correction source baseline')
    source = approved(CORRECTIONS_SOURCE, CORRECTIONS)
    final = approved(CORRECTIONS_FINAL, CORRECTIONS)
    require(len({proposal['agent'], source['agent'], final['agent']}) == 3,
            'Glossary corrections need three independent actors')
    require(final.get('source_review_file') == CORRECTIONS_SOURCE and
            final.get('source_review_sha256') == sha(CORRECTIONS_SOURCE),
            'Stale or missing correction SOURCE pin in FINAL')
    correction_names = {x['en'] for x in proposal['corrections']}
    new_names = {x['en'] for x in proposal['new_entries']}
    for receipt in (source, final):
        require(set(receipt['approved_terms']) == correction_names and
                set(receipt['approved_new_entries']) == new_names,
                'Incomplete correction review coverage')
    correction_pv = {'proposal': CORRECTIONS, 'proposal_sha256': sha(CORRECTIONS),
                     'source': provenance(CORRECTIONS_SOURCE, source),
                     'final': provenance(CORRECTIONS_FINAL, final)}
    for change in proposal['corrections']:
        checked_sources(change, units, CORRECTIONS)
        entry = by_name[change['en'].casefold()]
        for key, before in change['before'].items():
            require(entry.get(key) == before, 'Correction no longer matches baseline: ' + change['en'] + '/' + key)
        entry.update(copy.deepcopy(change['after']))
        entry['source_unit_ids'] = sorted(set(entry.get('source_unit_ids', [])) |
                                          set(change.get('source_unit_ids', [])))
        entry['source_pdf_pages'] = sorted(set(entry.get('source_pdf_pages', [])) |
                                           {units[uid]['page'] for uid in entry['source_unit_ids']})
        entry.setdefault('correction_review_provenance', []).append(copy.deepcopy(correction_pv))
    for original in proposal['new_entries']:
        checked_sources(original, units, CORRECTIONS)
        term = copy.deepcopy(original)
        require(term['en'].casefold() not in by_name and term['id'] not in by_id,
                'Duplicate correction entry')
        term.setdefault('alternatives', [])
        term.setdefault('rejected', [])
        term['review_provenance'] = copy.deepcopy(correction_pv)
        entries.append(term)
        by_name[term['en'].casefold()] = term
        by_id.add(term['id'])
        added.append(term['en'])
    for relative in (CORRECTIONS, CORRECTIONS_SOURCE, CORRECTIONS_FINAL):
        inputs[relative] = sha(relative)

    labels = load(LABELS)
    label_review = approved(LABELS_REVIEW, LABELS)
    require(label_review['agent'] != labels['agent'], 'Label author cannot self-approve')
    require(set(label_review['relationship_label_keys']) == set(labels['relationship_labels'])
            and set(label_review['category_label_keys']) == set(labels['category_labels']),
            'Incomplete label approval coverage')
    require(sha(labels['source_mapping_file']) == labels['source_mapping_sha256'],
            'Changed source label mapping')
    inputs[LABELS] = sha(LABELS)
    inputs[LABELS_REVIEW] = sha(LABELS_REVIEW)
    inputs[labels['source_mapping_file']] = labels['source_mapping_sha256']
    glossary['relationship_labels'] = copy.deepcopy(labels['relationship_labels'])
    glossary['category_labels'] = copy.deepcopy(labels['category_labels'])
    missing_targets = []
    missing_labels = []
    relation_count = 0
    for term in entries:
        checked_sources(term, units, term['en'])
        require(all(units[uid]['page'] in term.get('source_pdf_pages', [])
                    for uid in term.get('source_unit_ids', [])),
                'A source unit is missing from the page reference list: ' + term['en'])
        category = term['conceptual_category']
        if not glossary['category_labels'].get(category):
            missing_labels.append({'category': category, 'en': term['en']})
        for relation in term.get('relations', []):
            relation_count += 1
            if relation.get('target_en', '').casefold() not in by_name:
                missing_targets.append({'en': term['en'], **relation})
            if not glossary['relationship_labels'].get(relation['type']):
                missing_labels.append({'relation_type': relation['type'], 'en': term['en']})
        for scope in term.get('relation_scope_notes', []):
            require(any(r['type'] == scope['type'] and r['target_en'] == scope['target_en']
                        for r in term.get('relations', [])), 'Scope note has no relation: ' + term['en'])
        for contextual in term.get('contextual_definitions', []):
            checked_sources(contextual, units, term['en'] + ' contextual definition')
    require(not missing_targets, 'Unresolved relation targets: ' + json.dumps(missing_targets, ensure_ascii=False))
    require(not missing_labels, 'Unlabelled glossary fields: ' + json.dumps(missing_labels, ensure_ascii=False))
    glossary['version'] = '1.3'
    glossary['editorial_status'] = 'Frozen 517-entry baseline, independently SOURCE-reviewed and FINAL-reproofread linking terms and corrections; all used relationship/category labels independently reviewed.'
    glossary.setdefault('review_sources', []).extend(reviewed_sources)
    glossary['finalization'] = {'script': 'standards/finalize_glossary.py',
                                'inputs_sha256': inputs,
                                'correction_review': correction_pv,
                                'label_review': provenance(LABELS_REVIEW, label_review)}
    report = {'status': 'PASS', 'baseline_entries': 517, 'entries': len(entries),
              'new_entries': added, 'existing_entry_corrections': sorted(correction_names),
              'additional_relation_edges': additional_edges,
              'relations': relation_count,
              'relationship_labels': len(glossary['relationship_labels']),
              'category_labels': len(glossary['category_labels']),
              'unresolved_relation_targets': missing_targets, 'missing_labels': missing_labels,
              'inputs_sha256': inputs, 'check_only': args.check_only}
    if not args.check_only:
        save('standards/glossary.json', glossary)
        compact = 'en\tja\tcategory\tnote\n' + ''.join(
            '\t'.join(str(term[k]).replace('\t', ' ').replace('\n', ' ') for k in
                      ('en', 'ja', 'conceptual_category', 'definition_ja')) + '\n' for term in entries)
        (ROOT / 'standards/glossary-compact.tsv').write_text(compact)
        report['output_sha256'] = sha('standards/glossary.json')
        save('reports/glossary-final.json', report)
    print(json.dumps({k: report[k] for k in ('status', 'entries', 'relations', 'relationship_labels', 'category_labels', 'check_only')}, ensure_ascii=False))


if __name__ == '__main__':
    main()
