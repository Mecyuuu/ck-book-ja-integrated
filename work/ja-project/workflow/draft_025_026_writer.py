import json
from pathlib import Path
P=Path('/workspace/scratch/9e35fba136f5/work/ja-project')

def save(packet, text, extras=None):
    source=json.loads((P/'corpus/packets'/('pages-'+packet[2:]+'-compact.json')).read_text())
    units={u['id']:u for u in source['units']}
    out=P/'translations/draft'/(packet+'.json')
    if out.exists():
        data=json.loads(out.read_text())
    else:
        data={'batch_id':packet,'stage':'draft','agent':'/root/draft_025_026','translations':[], 'self_check':{'all_target_ids':False,'meaning_checked':False,'numbers_checked':False,'terminology_checked':False}}
    found={x['id']:x for x in data['translations']}
    extras=extras or {}
    for line in text.strip().splitlines():
        uid,ja=line.split('\t',1)
        assert uid in units,uid
        item={'id':uid,'ja':ja}
        if ja=='[[SOURCE]]':
            item['ja']=units[uid]['en']
            item['preserved_reason']='原本の頁番号または形式記号を原文どおり保持。'
        if 'CommonKADS' in item['ja']:
            item['preserved_reason']='方法論の固有名CommonKADSを原綴りで保持。'
        item.update(extras.get(uid,{}))
        found[uid]=item
    data['translations']=[found[uid] for uid in source['target_ids'] if uid in found]
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    print(packet,len(data['translations']),'/',len(source['target_ids']))
