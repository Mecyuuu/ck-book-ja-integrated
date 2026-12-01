#!/usr/bin/env python3
"""Check frozen translation inputs without mutating them."""
from pathlib import Path
from collections import Counter
import hashlib,json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def load(p):return json.loads(p.read_text())
def digest(value):return hashlib.sha256(value.encode()).hexdigest()

units=load(HERE/'units.json')
book=load(ROOT/'output/ck-book-html/verification/book-records.json')
records={r['id']:r for r in book['records']}
manifest=load(HERE/'freeze-manifest.json')
assert manifest['source_pdf_sha256']==book['source_sha256']
for name,expected in manifest['files'].items():
    assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected,name
counts=Counter(rid for u in units for rid in u['source_ids'])
assert set(counts)==set(records) and all(v==1 for v in counts.values())
assert len({u['id'] for u in units})==len(units)
for u in units:
    assert u['en']==u['source_text'] and digest(u['en'])==u['en_sha256'],u['id']
    assert digest('\n'.join(u['source_ids']))==u['source_ids_sha256'],u['id']
    assert u['raw_records']==[{'id':rid,'text':records[rid]['source_text']} for rid in u['source_ids']],u['id']
    assert u['raw_source_text']=='\n'.join(records[rid]['source_text'] for rid in u['source_ids']),u['id']
    assert digest(u['raw_source_text'])==u['raw_source_sha256'],u['id']
    assert all(records[rid]['page']==u['page'] for rid in u['source_ids']),u['id']
    if u['figure_id']:assert u['bbox'] and u['font_size']>0,u['id']
packet_ids=[]
byid={u['id']:u for u in units}
for entry in load(HERE/'packet-index.json'):
    packet=load(HERE/'packets'/entry['file'])
    assert packet['target_ids']==[u['id'] for u in packet['units']]
    packet_ids+=packet['target_ids']
    for u in packet['units']:assert u==byid[u['id']],u['id']
    for c in packet['context_before']+packet['context_after']:
        assert c['context_only'] and c['id'] not in packet['target_ids']
assert Counter(packet_ids)==Counter(byid.keys())
for link in load(HERE/'continuations.json'):
    assert byid[link['from']]['continuation_to']==link['to']
    assert byid[link['to']]['continuation_from']==link['from']
print(json.dumps({'passed':True,'pages':472,'units':len(units),'source_records_exact_once':len(counts),
                  'packet_targets_exact_once':len(packet_ids),'manifest_files':len(manifest['files']),
                  'units_sha256':hashlib.sha256((HERE/'units.json').read_bytes()).hexdigest()},indent=2))
