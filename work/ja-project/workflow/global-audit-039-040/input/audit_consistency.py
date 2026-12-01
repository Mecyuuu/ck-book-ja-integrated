#!/usr/bin/env python3
"""Produce review candidates; lexical matches are not semantic verdicts."""
from pathlib import Path
from collections import defaultdict
import argparse,hashlib,json,re
PROJECT=Path(__file__).resolve().parent
def load(p):return json.loads(Path(p).read_text())
def norm(s):return re.sub(r'\s+',' ',s).strip().casefold()

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['draft','revised','final','latest'],default='final');args=ap.parse_args()
    units=load(PROJECT/'corpus/units.json');byid={u['id']:u for u in units};translation={};inputs={}
    for stage in (['draft','revised','final'] if args.stage=='latest' else [args.stage]):
        for p in sorted((PROJECT/'translations'/stage).glob('pp*.json')):
            inputs[stage+'/'+p.name]=hashlib.sha256(p.read_bytes()).hexdigest()
            translation.update({u['id']:u for u in load(p)['translations']})
    def pair(u):return {k:u[k] for k in ['id','page','kind','en','chapter_id'] if k in u}|{'ja':translation.get(u['id'],{}).get('ja')}
    glossary=load(PROJECT/'standards/glossary.json')['entries'];terminology=[]
    for term in glossary:
        en=term['en'];ja=term['ja']
        if len(en)<4 or term.get('protected_identifier'):continue
        pattern=re.compile(r'(?<![A-Za-z])'+re.escape(en).replace(r'\ ',r'\s+')+r'(?:s|es)?(?![A-Za-z])',re.I)
        for u in units:
            t=translation.get(u['id'])
            if not t or u['protected'] or u['kind'] in ['code','page_number']:continue
            if pattern.search(u['en']) and ja not in t['ja'] and t['ja']!=u['en']:
                terminology.append({'term_en':en,'preferred_ja':ja,'definition_ja':term.get('definition_ja'),**pair(u)})
    repeats=defaultdict(list)
    for u in units:
        if u['id'] in translation and not u['protected'] and u['kind'] in ['figure_label','image_label','heading','running_header','index_entry'] and len(u['en'])<=110:repeats[norm(u['en'])].append(pair(u))
    variation=[{'source':key,'variants':sorted(set(u['ja'] for u in group)),'units':group} for key,group in repeats.items() if len(set(u['ja'] for u in group))>1]
    body=[u for u in units if u['kind'] in ['paragraph','text_fragment','code_comment']]
    boundaries=[]
    for page in range(1,472):
        before=[u for u in body if u['page']<=page][-2:]
        after=[u for u in body if u['page']>page][:2]
        if not before or not after:continue
        if before[-1]['id'] not in translation or after[0]['id'] not in translation:continue
        # Several intervening figure-only pages share the same semantic pair.
        key=(before[-1]['id'],after[0]['id'])
        if boundaries and (boundaries[-1]['before'][-1]['id'],boundaries[-1]['after'][0]['id'])==key:
            boundaries[-1]['physical_boundaries'].append(page);continue
        boundaries.append({'physical_boundaries':[page],'before':[pair(u) for u in before],'after':[pair(u) for u in after],
            'source_likely_continues':not bool(re.search(r'[.!?:;][”\"\')\]]*$',before[-1]['en'].strip()))})
    out=PROJECT/'reports/consistency';out.mkdir(exist_ok=True)
    payload={'stage':args.stage,'translation_files_sha256':inputs,'translated_units':len(translation),'terminology_candidates':terminology,'repeated_short_text_variations':variation,'page_boundaries':boundaries,
        'interpretation':'Candidates require contextual review. Generic terms, proper titles, identifiers and grammatical differences may legitimately use another expression.'}
    (out/f'{args.stage}-candidates.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2))
    for name,rows in [('terminology',terminology),('repeated-labels',variation),('page-boundaries',boundaries)]:
        (out/f'{args.stage}-{name}.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    print(json.dumps({'stage':args.stage,'translated_units':len(translation),'term_candidates':len(terminology),'repeated_label_groups':len(variation),'boundary_pairs':len(boundaries)}))

if __name__=='__main__':main()
