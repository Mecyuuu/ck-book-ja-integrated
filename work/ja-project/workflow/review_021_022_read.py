import json
import sys
from pathlib import Path

start, end = map(int, sys.argv[1:3])
for packet in ('pp241-252', 'pp253-264'):
    source = json.loads(Path('corpus/packets/pages-' + packet[2:] + '-compact.json').read_text())
    draft = json.loads(Path('translations/draft/' + packet + '.json').read_text())
    by_id = {entry['id']: entry for entry in draft['translations']}
    for unit in source['units']:
        if start <= unit['page'] <= end:
            entry = by_id[unit['id']]
            print('\n' + unit['id'] + ' [' + unit['kind'] + '] protected=' + str(unit.get('protected', False)))
            print('EN: ' + unit['en'])
            print('JA: ' + entry['ja'])
            if entry.get('ja_short') is not None:
                print('SHORT: ' + entry['ja_short'])
            if entry.get('preserved_reason'):
                print('REASON: ' + entry['preserved_reason'])
            if entry.get('notes'):
                print('NOTES: ' + json.dumps(entry['notes'], ensure_ascii=False))
            if unit.get('continuation_from') or unit.get('continuation_to'):
                print('CONTINUATION: ' + json.dumps({k: v for k, v in unit.items() if k.startswith('continuation')}, ensure_ascii=False))
