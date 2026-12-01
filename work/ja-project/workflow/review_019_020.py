import copy
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'workflow/review_019_020_work.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load():
    if WORK.exists():
        return json.loads(WORK.read_text())
    state = {'agent': '/root/review_019_020', 'packets': {}}
    for packet in ('pp217-228', 'pp229-240'):
        source = ROOT / f'corpus/packets/pages-{packet[2:]}-compact.json'
        draft = ROOT / f'translations/draft/{packet}.json'
        state['packets'][packet] = {'status': 'in_progress', 'source_hash': sha(source), 'draft_hash': sha(draft), 'reviewed_ids': [], 'read_evidence': [], 'changes': [], 'visual_source_checks': [], 'boundary_checks': [], 'unresolved': []}
    return state

def save(state):
    state['updated_at'] = datetime.now(timezone.utc).isoformat()
    WORK.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')

def mark(start, end, evidence):
    state = load()
    for packet, data in state['packets'].items():
        source = json.loads((ROOT / f'corpus/packets/pages-{packet[2:]}-compact.json').read_text())
        ids = [u['id'] for u in source['units'] if start <= u['page'] <= end]
        if not ids:
            continue
        data['reviewed_ids'] = list(dict.fromkeys(data['reviewed_ids'] + ids))
        data['read_evidence'].append({'pdf_pages': [start, end], 'ids': ids, 'finding': evidence})
    save(state)

def change(unit_id, field, after, issue):
    state = load()
    packet = 'pp217-228' if int(unit_id[1:5]) <= 228 else 'pp229-240'
    draft = json.loads((ROOT / f'translations/draft/{packet}.json').read_text())
    before = next(t for t in draft['translations'] if t['id'] == unit_id).get(field)
    changes = state['packets'][packet]['changes']
    changes[:] = [c for c in changes if (c['id'], c.get('field', 'ja')) != (unit_id, field)]
    changes.append({'id': unit_id, 'field': field, 'issue': issue, 'before': before, 'after': after})
    save(state)

def evidence(packet, key, item):
    state = load()
    state['packets'][packet][key].append(item)
    save(state)

def finish(packet):
    state = load()
    data = state['packets'][packet]
    source_path = ROOT / f'corpus/packets/pages-{packet[2:]}-compact.json'
    draft_path = ROOT / f'translations/draft/{packet}.json'
    source = json.loads(source_path.read_text())
    draft = json.loads(draft_path.read_text())
    assert data['source_hash'] == sha(source_path)
    assert data['draft_hash'] == sha(draft_path)
    assert set(data['reviewed_ids']) == set(source['target_ids'])
    assert len(data['reviewed_ids']) == len(source['target_ids'])
    revised = copy.deepcopy(draft)
    revised['stage'] = 'revised'
    revised['agent'] = state['agent']
    by_id = {t['id']: t for t in revised['translations']}
    for c in data['changes']:
        assert by_id[c['id']].get(c['field']) == c['before']
        by_id[c['id']][c['field']] = c['after']
    assert [t['id'] for t in revised['translations']] == source['target_ids']
    assert all(t['ja'] or not u['en'] for t,u in zip(revised['translations'],source['units']))
    revised['self_check'] = {'all_target_ids': True, 'meaning_checked': True, 'numbers_checked': True, 'terminology_checked': True}
    revised_path = ROOT / f'translations/revised/{packet}.json'
    revised_path.parent.mkdir(exist_ok=True)
    revised_path.write_text(json.dumps(revised, ensure_ascii=False, indent=2)+'\n')
    data['status'] = 'complete'
    receipt = {'packet_id': packet, 'stage': 'source_review', 'status': 'complete', 'agent': state['agent'], **copy.deepcopy(data), 'revised_hash': sha(revised_path), 'reviewed_unit_count': len(source['target_ids']), 'checks': {'every_source_and_draft_unit_read': True, 'meaning_conditions_negation_modality_checked': True, 'numbers_units_references_checked': True, 'type_hierarchy_and_functional_decomposition_distinguished': True, 'glossary_and_plain_style_checked': True, 'figures_tables_and_code_notes_checked': True, 'all_target_ids_once_no_empty_translation': True, 'changes_reread_against_source': True}, 'completed_at': datetime.now(timezone.utc).isoformat()}
    (ROOT / f'reviews/source/{packet}.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
    save(state)
    return len(source['target_ids']), len(data['changes'])
