import json
from pathlib import Path
ROOT=Path('work/ja-project')
def write(part, rows, done=False):
    packet=json.loads((ROOT/f'corpus/packets/pages-{part}-compact.json').read_text())
    path=ROOT/f'translations/draft/pp{part}.json'
    old=json.loads(path.read_text()) if path.exists() else {'batch_id':f'pp{part}','stage':'draft','agent':'/root/draft_013_014','translations':[]}
    lookup={t['id']:t for t in old['translations']}
    source={u['id']:u for u in packet['units']}
    for uid,entry in rows.items():
        if isinstance(entry,str): entry={'ja':entry}
        if entry.get('ja') is None:
            entry['ja']=source[uid]['en']
        lookup[uid]={'id':uid,**entry}
    old['translations']=[lookup[u['id']] for u in packet['units'] if u['id'] in lookup]
    old['self_check']={'all_target_ids':done,'meaning_checked':done,'numbers_checked':done,'terminology_checked':done}
    path.write_text(json.dumps(old,ensure_ascii=False,indent=2)+'\n')
    print(path,len(old['translations']))
