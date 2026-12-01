"""Independent exact reconstruction for reading the display grouping proposal."""
from pathlib import Path
import hashlib,json,sys
P=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
digest=lambda s:hashlib.sha256(s.encode()).hexdigest()
proposal_path=P/'workflow/restore-display-groups-proposal.json'
D=json.loads(proposal_path.read_text());U={u['id']:u for u in json.loads((P/'corpus/units.json').read_text())};T={}
for path in (P/'translations/final').glob('pp*.json'):
    for t in json.loads(path.read_text())['translations']:T[t['id']]=t
assert sha(P/'corpus/units.json')==D['source_corpus_sha256']
assert all(sha(P/p)==v for p,v in D['inputs'].items())
assert all(sha(P/p)==v for p,v in D['base_final_files_sha256'].items())
rows=[];owned=set()
for kind in ['groups','existing_group_join_overrides']:
    for g in D[kind]:
        ids=g['ids'];assert not owned&set(ids);owned.update(ids)
        assert len(ids)==len(set(ids))
        assert [(j['from'],j['to']) for j in g['joins']]==list(zip(ids,ids[1:]))
        assert set(g['source_en_sha256'])==set(ids)==set(g['final_ja_sha256'])
        assert all(U[u]['en_sha256']==digest(U[u]['en'])==g['source_en_sha256'][u] for u in ids)
        assert all(digest(T[u]['ja'])==g['final_ja_sha256'][u] for u in ids)
        suffixes={s['id']:s for s in g.get('bibliography_suffixes',[])}
        for uid,s in suffixes.items():
            assert s['ja_prefix']+s['exact_suffix']==T[uid]['ja']
            assert s['source_ja_sha256']==digest(T[uid]['ja']) and s['source_notes']==T[uid].get('notes',[])
        assembled={};edges=[]
        for lang in ['en','ja']:
            values={u:(U[u]['en'] if lang=='en' else suffixes[u]['ja_prefix'] if u in suffixes else T[u]['ja']) for u in ids}
            text=values[ids[0]]
            for j in g['joins']:
                rule=j[lang];assert rule['joiner'] in ['',' ']
                if rule['remove_trailing_hyphen']:assert text.endswith('-');text=text[:-1]
                edges.append({'from':j['from'],'to':j['to'],'lang':lang,'left_tail':values[j['from']][-30:],'right_head':values[j['to']][:30],**rule})
                text+=rule['joiner']+values[j['to']]
            if lang=='ja' and suffixes:
                unique=[]
                for uid in ids:
                    if uid in suffixes and suffixes[uid]['exact_suffix'] and suffixes[uid]['exact_suffix'] not in unique:unique.append(suffixes[uid]['exact_suffix'])
                assert [s['text'] for s in g['visible_bibliography_suffixes']]==unique
                assert all(s['source_pdf_page']==U[s['source_unit_id']]['page'] for s in g['visible_bibliography_suffixes'])
                text+=''.join(unique)
            assembled[lang]=text
        if kind=='groups':
            assert [u for segment in g['page_segments'] for u in segment['ids']]==ids
            assert all(U[u]['page']==s['pdf_page'] for s in g['page_segments'] for u in s['ids'])
            assert all([(j['from'],j['to']) for j in s['joins']]==list(zip(s['ids'],s['ids'][1:])) for s in g['page_segments'])
        else:assert all(U[u]['page']==g['page'] for u in ids)
        rows.append({'id':g['id'],'category':kind,'kind':g['kind'],'ids':ids,'pages':[U[u]['page'] for u in ids],
                     'en':assembled['en'],'ja':assembled['ja'],'join_edges':edges,
                     'bibliography_suffixes':g.get('bibliography_suffixes',[])})
out=P/'workflow/restore-display-final-read.json'
out.write_text(json.dumps({'proposal_sha256':sha(proposal_path),'groups':rows,'unit_count':len(owned)},ensure_ascii=False,indent=2)+'\n')
a,b=map(int,sys.argv[1:3]);print('GROUP TOTAL',len(rows),'range',a,b,'UNITS',len(owned))
for i,g in enumerate(rows[a:b],a):
    print('\nGROUP',i,g['id'],g['kind'],'PAGES',sorted(set(g['pages'])),'IDS',','.join(g['ids']))
    print('EN',g['en']);print('JA',g['ja'])
    for e in g['join_edges']:
        print('EDGE',e['lang'],e['from'],e['to'],repr(e['left_tail']),'|',repr(e['right_head']), 'JOIN',repr(e['joiner']),'DROP',e['remove_trailing_hyphen'])
