import sys, json
from pathlib import Path

project = Path(__file__).resolve().parent.parent
start, end = map(int, sys.argv[1:3])
count = 0
for batch in ('409-420', '421-432', '433-444', '445-456'):
    first, last = map(int, batch.split('-'))
    if last < start or first > end:
        continue
    source = json.loads((project / f'corpus/packets/pages-{batch}.json').read_text())
    revised = json.loads((project / f'translations/revised/pp{batch}.json').read_text())
    translations = {x['id']: x for x in revised['translations']}
    for unit in source['units']:
        if not start <= unit['page'] <= end:
            continue
        translated = translations[unit['id']]
        print(f"\n{unit['id']} | {unit['kind']} | protected={unit['protected']}")
        print('EN: ' + unit['en'])
        print('JA: ' + translated['ja'])
        for name in ('ja_short', 'preserved_reason', 'notes'):
            print(name + ': ' + json.dumps(translated.get(name), ensure_ascii=False))
        if unit.get('source_notes') or unit.get('uncertain_source'):
            print('SOURCE_NOTES: ' + json.dumps(unit.get('source_notes'), ensure_ascii=False))
            print('UNCERTAIN_SOURCE: ' + str(unit.get('uncertain_source')))
        count += 1
print('\nUNIT_COUNT', count)
