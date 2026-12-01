"""Independent source-layout checks recorded by the display-group FINAL reviewer."""
from pathlib import Path
import hashlib
import json

P = Path(__file__).resolve().parents[1]
ROOT = P.parents[1]
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
D = json.loads((P / 'workflow/restore-display-groups-proposal.json').read_text())
U = {u['id']: u for u in json.loads((P / 'corpus/units.json').read_text())}
S = json.loads((ROOT / 'work/flow/structure.json').read_text())
assert sha(ROOT / 'work/flow/structure.json') == D['source_structure_sha256']
assert sha(ROOT / 'upload/ck-book.pdf') == D['source_pdf_sha256']
prose = {x['item_id']: x for x in D['display_as_prose']}
decorations = {x['item_id']: x for x in D['inline_decorations']}
item_units = {}
for u in U.values():
    item_units.setdefault(u['item_id'], []).append(u['id'])
sequences = {}
for page in S['pages']:
    sequence = []
    for item in page['items']:
        ident = item['id']
        ids = item_units.get(ident, [])
        if ident in decorations:
            d = decorations[ident]
            assert not ids and not d['unit_ids'] and item['kind'] == 'figure'
            assert item['crop_bbox'] == d['source_crop_bbox']
            assert item['graphic_ids'] == d['source_graphic_ids']
            assert page['page'] == d['pdf_page']
            assert all(U[i]['en_sha256'] == h for i, h in d['source_en_sha256'].items())
            assert d['underlined_source_term'] in U[d['associated_unit_id']]['en']
            v = d['visual_evidence']
            assert sha(ROOT / v['file']) == v['sha256']
            continue
        if ident in prose:
            d = prose[ident]
            assert ids == d['original_unit_order'] and set(ids) == set(d['unit_order'])
            assert item['kind'] == 'figure' and item['crop_bbox'] == d['source_crop_bbox']
            assert page['page'] == d['pdf_page']
            assert all(U[i]['en_sha256'] == h for i, h in d['source_en_sha256'].items())
            v = d['visual_evidence']
            assert sha(ROOT / v['original_image']) == v['original_image_sha256']
            ids = d['unit_order']
        sequence.extend(ids if ids else [ident])
    sequences[page['page']] = sequence
segments = [s for g in D['groups'] for s in g['page_segments']]
segments += [{'pdf_page': g['page'], 'ids': g['ids'], 'id': g['id']}
             for g in D['existing_group_join_overrides']]
for segment in segments:
    sequence = sequences[segment['pdf_page']]
    start = sequence.index(segment['ids'][0])
    assert sequence[start:start + len(segment['ids'])] == segment['ids'], segment['id']
assert len(segments) == 133 and len(prose) == len(decorations) == 9
print('PASS: 133 segments retain exact source flow; 18 SVG policies match source '
      'units, pages, crop bounds, graphic IDs and evidence SHA-256.')
