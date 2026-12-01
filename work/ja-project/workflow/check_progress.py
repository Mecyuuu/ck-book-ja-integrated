#!/usr/bin/env python3
"""Verify saved translation coverage and summarize actual workflow progress."""
from pathlib import Path
from collections import Counter
import argparse, hashlib, json, re, unicodedata, sys

PROJECT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(PROJECT))
from source_corrections import load_corrections

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(path):
    return json.loads(Path(path).read_text())

def numbers(text):
    text=unicodedata.normalize('NFKC',text)
    text=re.sub(r'(?<=\d),(?=\d{3}(?:\D|$))','',text)
    return Counter(re.findall(r'\d+(?:\.\d+)*',text))

def inspect(path, packet, units, corrections=None):
    data=load(path)
    translations=data.get('translations',[])
    if isinstance(translations,dict):
        translations=[{'id':k,'ja':v} if isinstance(v,str) else {'id':k,**v} for k,v in translations.items()]
    seen=Counter(t.get('id') for t in translations)
    expected=set(packet['target_ids'])
    fatal=[];warnings=[]
    missing=sorted(expected-set(seen));extra=sorted(set(seen)-expected)
    if extra:fatal.append({'kind':'unknown_ids','ids':extra})
    if any(v!=1 for v in seen.values()):fatal.append({'kind':'duplicate_ids','ids':[k for k,v in seen.items() if v!=1]})
    for t in translations:
        identifier=t.get('id');ja=t.get('ja');u=units.get(identifier)
        preserved_empty=bool(u and u.get('protected') and not u['en'].strip() and ja==u['en'])
        if not isinstance(ja,str) or (not ja.strip() and not preserved_empty):
            fatal.append({'kind':'empty_translation','id':identifier});continue
        if not u:continue
        if not re.search('[ぁ-ゖァ-ヺ一-龯]',ja) and re.search('[A-Za-z]',u['en']) and not u.get('protected') and not t.get('preserved_reason'):
            warnings.append({'kind':'no_japanese_or_preservation_reason','id':identifier,'en':u['en'][:120],'ja':ja[:120]})
        effective_en=(corrections or {}).get(identifier,{}).get('after',u['en']) if path.parent.name=='final' else u['en']
        source_numbers=numbers(effective_en);ja_numbers=numbers(ja)
        if source_numbers-ja_numbers:
            warnings.append({'kind':'source_numeric_tokens_not_in_ja','id':identifier,'missing':dict(source_numbers-ja_numbers)})
        if u['kind']=='paragraph' and len(u['en'])>250 and len(ja)<len(u['en'])*.16:
            warnings.append({'kind':'unusually_short_translation','id':identifier,'en_chars':len(u['en']),'ja_chars':len(ja)})
    return {'file':str(path.relative_to(PROJECT)), 'sha256':sha(path),'batch_id':packet['packet_id'],
            'expected':len(expected),'saved':len(translations),'missing_count':len(missing),
            'complete':not missing and not fatal,'fatal':fatal,'warnings':warnings,
            'ja_characters':sum(len(t.get('ja','')) for t in translations)}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--stage',choices=['draft','revised','final'])
    parser.add_argument('--details',action='store_true')
    args=parser.parse_args()
    units={u['id']:u for u in load(PROJECT/'corpus/units.json')}
    _,corrections=load_corrections(list(units.values()))
    packets=[]
    for p in load(PROJECT/'corpus/packet-index.json'):
        packets.append(load(PROJECT/'corpus/packets'/p['compact_file']))
    results=[]
    for stage in ([args.stage] if args.stage else ['draft','revised','final']):
        files=[]
        for packet in packets:
            path=PROJECT/'translations'/stage/(packet['packet_id']+'.json')
            if path.exists():files.append(inspect(path,packet,units,corrections))
        result={'stage':stage,'complete_packets':sum(x['complete'] for x in files),'total_packets':len(packets),
                'saved_units':sum(x['saved'] for x in files),'total_units':len(units),
                'ja_characters':sum(x['ja_characters'] for x in files),
                'fatal_count':sum(len(x['fatal']) for x in files),'warning_count':sum(len(x['warnings']) for x in files),
                'packets':files}
        results.append(result)
    (PROJECT/'reports/progress-validation.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    for result in results:
        print(json.dumps({k:v for k,v in result.items() if k!='packets'},ensure_ascii=False))
        if args.details:
            for packet in result['packets']:
                print(json.dumps(packet,ensure_ascii=False))

if __name__=='__main__':main()
