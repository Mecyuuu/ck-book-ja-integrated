#!/usr/bin/env python3
"""Build translation units while retaining an exact, exclusive source-ID map."""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import json
import re
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
WORK=ROOT/'work'
OUT=WORK/'ja-project/corpus'

# Manual review of the 86 line-end ambiguities in the first corpus pass.
# These fragments are ordinary word breaks, not lexical compound hyphens.
# All original glyph strings remain intact in raw_records.
REVIEWED_WORD_JOINS={
    're-trieval','Ottos-son','Weg-ner','FIN-CANTIERI','rev-olutionizing',
    'philosoph-ical','zil-lions','anec-dote','aid-ing','frequen-cies',
    'men-tioning','main-stream','back-grounds','solvingfunc-tions','af-fects',
    'brain-storming','com-promise','pre-dominantly','experimen-tation',
    'Imple-menta','hind-sight','perspec-tives','recipi-ents','strength-ening',
    'dele-gated','justifica-tions','unde-tected','nonsys-tems','Mathe-matically',
    'suf-fices','config-ure','con-fronted','under-taking','practic-ing',
    'prob-abilities','partic-ipant','ac-quainted','sub-stations','switch-ing',
    'main-tains','unambigu-ous','boot-strapping','partic-ipates','pa-rameterization',
    'con-nectedness','rul-ing','ex-pressivity','electromag-netism','Informat-ics',
}


def load(p): return json.loads(Path(p).read_text())
def sha(v): return hashlib.sha256(v.encode()).hexdigest()
def nfc(s): return unicodedata.normalize('NFC',s.replace('ﬁ','fi').replace('ﬂ','fl'))
def union(boxes):
    return [round(min(b[0] for b in boxes),5),round(min(b[1] for b in boxes),5),
            round(max(b[2] for b in boxes),5),round(max(b[3] for b in boxes),5)]


class Corpus:
    def __init__(self):
        self.book=load(ROOT/'output/ck-book-html/verification/book-records.json')
        self.records={r['id']:r for r in self.book['records']}
        self.details={}
        self.raw={}
        self.line_records=defaultdict(list)
        for p in range(1,473):
            for r in load(WORK/f'page-records/page-{p:04}.json'):
                self.details[r['id']]=r
                self.line_records[(p,r['line'])].append(r['id'])
            for r in load(WORK/f'raw-lines/page-{p:04}.json'):
                self.raw[(p,r['id'])]=r
        self.structure=load(WORK/'flow/structure.json')
        self.changes=load(WORK/'normalization-log.json')['changes']
        self.change_by_line={}
        for c in self.changes:
            for lid in c['line_ids']:
                self.change_by_line[(c['page'],lid)]=c
        # A join is certain when the unbroken word occurs elsewhere in this same
        # supplied book; ambiguous forms remain explicitly flagged for review.
        alltext=nfc(' '.join(r['source_text'] for r in self.records.values()))
        self.vocabulary=set(re.findall(r"[A-Za-z][A-Za-z’']+",alltext.lower()))
        self.compounds=set(re.findall(r"[A-Za-z]+-[A-Za-z]+",alltext.lower()))
        self.units=[]
        self.counters=Counter()

    def logical_line(self,p,ids):
        """Use exact raw lines and previously verified normalization where possible."""
        lids=[]
        for rid in ids:
            lid=self.details.get(rid,{}).get('line')
            if lid and lid not in lids:lids.append(lid)
        ids_set=set(ids)
        pieces=[]; used=set(); notes=[]
        for rid in ids:
            if rid in used:continue
            rec=self.records[rid];detail=self.details.get(rid,{})
            lid=detail.get('line')
            if not lid:
                pieces.append(rec['source_text']);used.add(rid);continue
            c=self.change_by_line.get((p,lid))
            cids=[q for qlid in c['line_ids'] for q in self.line_records[(p,qlid)]] if c else []
            if c and set(cids)<=ids_set and not set(cids)&used:
                pieces.append(c['result']);used.update(cids)
                notes.append({'kind':'verified_unicode_normalization','line_ids':c['line_ids'],'source':c['source'],'result':c['result']})
                continue
            lineids=self.line_records[(p,lid)]
            if set(lineids)<=ids_set and not set(lineids)&used:
                text=self.raw[(p,lid)]['source_text']
                pieces.append(nfc(text));used.update(lineids)
            else:
                pieces.append(nfc(rec['source_text']));used.add(rid)
        # Separate PDF raw lines can occupy the same baseline (section numbers,
        # bullets and their text). Their identity is kept in raw_records below.
        text=''
        for piece in pieces:
            if text and piece and not text[-1].isspace() and not piece[0].isspace():
                if text[-1] not in '([{\u0338' and piece[0] not in '.,;:!?)]}':text+=' '
            text+=piece
        return nfc(text),notes

    def join_lines(self,lines,code=False):
        notes=[]
        if code:return '\n'.join(lines),notes
        result=''
        for line in lines:
            line=line.strip()
            if not result:result=line;continue
            left=re.search(r'([A-Za-z]+)-$',result)
            right=re.match(r'([A-Za-z]+)',line)
            if left and right:
                a,b=left.group(1),right.group(1)
                joined=(a+b).lower();compound=(a+'-'+b).lower()
                if a+'-'+b in REVIEWED_WORD_JOINS:
                    result=result[:-1]+line
                    notes.append({'kind':'reviewed_line_end_hyphen_join','left':a+'-','right':b,'result':a+b,'evidence':'Manual review of the surrounding source sentence; ordinary word or proper-name continuation.'})
                elif joined in self.vocabulary and compound not in self.compounds:
                    result=result[:-1]+line
                    notes.append({'kind':'line_end_hyphen_join','left':a+'-','right':b,'result':a+b,'evidence':'Unbroken word occurs elsewhere in supplied book; compound does not.'})
                elif compound in self.compounds and joined not in self.vocabulary:
                    result+=line
                    notes.append({'kind':'lexical_hyphen_retained','left':a+'-','right':b,'result':a+'-'+b})
                else:
                    result+=line
                    notes.append({'kind':'reviewed_compound_hyphen_retained','left':a+'-','right':b,'joined_candidate':a+b,'hyphenated_candidate':a+'-'+b,'instruction':'Compound/domain identifier or original hyphenated spelling is retained; do not treat this as an omitted word.'})
            else:
                result+=('' if result[-1:].isspace() or line[:1].isspace() else ' ')+line
        return result,notes

    def raw_line_groups(self,ids):
        groups=[];seen={}
        for rid in ids:
            d=self.details.get(rid)
            key=d['line'] if d else rid
            if key not in seen:
                seen[key]=len(groups);groups.append([])
            groups[seen[key]].append(rid)
        return groups

    def spatial_label_groups(self,rows):
        """Split PDF blocks that contain separate same-y diagram labels.

        MuPDF may put 'man' and 'woman' from opposite UML boxes into one block.
        Only consecutive wrapping lines in one visual label are joined here.
        """
        groups=[]
        for row in rows:
            box=union([self.records[r]['bbox'] for r in row])
            fs=max([self.records[r].get('font_size',0) for r in row]+[4])
            join=False
            if groups:
                prev=groups[-1][-1]
                old=union([self.records[r]['bbox'] for r in prev])
                oldfs=max([self.records[r].get('font_size',0) for r in prev]+[4])
                font=max(fs,oldfs)
                dy=(box[1]+box[3]-old[1]-old[3])/2
                left_difference=abs(box[0]-old[0])
                overlap=min(box[2],old[2])-max(box[0],old[0])
                typical_wrap=.3*font<dy<=1.9*font and (left_difference<1.6*font or overlap>min(box[2]-box[0],old[2]-old[0])*.45)
                inline_symbols=all(self.records[r]['kind']=='symbol' for r in prev) and abs(dy)<font*.7 and 0<=box[0]-old[2]<font*2
                close_baseline=abs(dy)<font*.3 and 0<=box[0]-old[2]<font*.75
                join=typical_wrap or inline_symbols or close_baseline
            if join:groups[-1].append(row)
            else:groups.append([row])
        return groups

    def add(self,p,kind,ids,item=None,line_groups=None,protected=False,protection=None):
        if not ids:return None
        self.counters[p]+=1
        identifier=f'u{p:04}-{self.counters[p]:03}'
        groups=line_groups or self.raw_line_groups(ids)
        rows=[];normalizations=[]
        for group in groups:
            line,notes=self.logical_line(p,group);rows.append(line);normalizations+=notes
        code=kind in ('code','code_comment')
        source,joins=self.join_lines(rows,code)
        if not re.search(r'[A-Za-z\u00c0-\u024f]',source):
            protected=True;protection=protection or 'numeric_or_symbol_literal'
        numbers=re.findall(r'(?<![\w])(?:[<>≤≥]=?\s*)?\d+(?:[.,]\d+)*(?:[–-]\d+(?:[.,]\d+)*)?(?:%|\+)?',source)
        identifiers=sorted(set(re.findall(r'\b[A-Za-z_][\w]*(?:[.:-][A-Za-z_][\w]*)+\b|[A-Za-z]:\\[^\s]+',source)))
        sizes=Counter()
        for rid in ids:
            rec=self.records[rid]
            if rec.get('font_size',0)>1:sizes[round(rec['font_size'],4)]+=max(1,len(rec['source_text']))
        font_size=sizes.most_common(1)[0][0] if sizes else 9.9626
        u={'id':identifier,'page':p,'pages':[p],'page_end':p,'kind':kind,
           'item_id':item['id'] if item else None,'source_ids':ids,
           'figure_id':item['id'] if item and item['kind']=='figure' else None,
           'raw_source_text':'\n'.join(self.records[rid]['source_text'] for rid in ids),
           'raw_records':[{'id':rid,'text':self.records[rid]['source_text']} for rid in ids],
           'source_text':source,'en':source,'source_lines':rows,
           'bbox':union([self.records[rid]['bbox'] for rid in ids]),
           'font_size':font_size,
           'protected':protected,'protection':protection,'numeric_tokens':numbers,
           'identifier_tokens':identifiers,'normalization_notes':normalizations+joins,
           'uncertain_source':any(self.records[rid].get('uncertain',False) for rid in ids),
           'source_notes':[self.records[rid]['note'] for rid in ids if self.records[rid].get('note')],
           'translation_key':sha(kind+'\n'+source),
           'translation_reuse_is_suggestion_only':True,
           'en_sha256':sha(source),
           'raw_source_sha256':sha('\n'.join(self.records[rid]['source_text'] for rid in ids)),
           'source_ids_sha256':sha('\n'.join(ids)),
           'ja':None,'review_status':'untranslated'}
        if item:
            if 'level' in item:u['heading_level']=item['level']
            if item.get('reference_entry'):u['bibliographic_entry']=True
        self.units.append(u)
        return u

    def figure(self,p,item):
        ids=item['source_ids']
        native=[rid for rid in ids if self.records[rid]['kind']!='ocr']
        ocr=[rid for rid in ids if self.records[rid]['kind']=='ocr']
        if p in range(6,10):
            # TOC structure rows align section number, title and target page.
            for row in item['lines']:
                self.add(p,'contents_entry',row['source_ids'],item,[row['source_ids']])
        elif p>=464:
            # Index blocks are PDF columns. Preserve that extraction order,
            # never flatten a same-y row across the two columns.
            rows=self.raw_line_groups(sorted(native,key=lambda rid:(self.details[rid]['block'],int(self.details[rid]['line'].split('l')[-1]),self.details[rid]['origin'][0])))
            for row in rows:self.add(p,'index_entry',row,item,[row])
        elif not item['graphic_ids'] and item['lines'] and all(row['font'].startswith('Times') for row in item['lines']):
            self.add(p,'text_fragment',native,item,[row['source_ids'] for row in item['lines']])
        else:
            byblock=defaultdict(list)
            for rid in native:byblock[self.details[rid]['block']].append(rid)
            groups=list(byblock.values())
            # Copyright is an overprinted c+circle in two different raw blocks.
            for c in self.changes:
                if c['page']!=p or len(c['line_ids'])<2:continue
                cids={rid for lid in c['line_ids'] for rid in self.line_records[(p,lid)]}
                selected=[g for g in groups if cids.intersection(g)]
                if selected and cids<=set(native):
                    groups=[g for g in groups if g not in selected]
                    groups.append([rid for rid in native if any(rid in g for g in selected)])
            groups.sort(key=lambda g:(min(self.records[r]['bbox'][1] for r in g),min(self.records[r]['bbox'][0] for r in g)))
            for group in groups:
                rows=self.raw_line_groups(sorted(group,key=lambda rid:(self.details[rid]['block'],int(self.details[rid]['line'].split('l')[-1]),self.details[rid]['origin'][0])))
                fonts=[self.details[rid].get('font','') for rid in group if self.records[rid]['kind']=='native']
                courier=fonts and all('Courier' in f for f in fonts)
                raw='\n'.join(self.records[rid]['source_text'] for rid in group)
                comment=courier and ('/*' in raw or raw.lstrip().startswith('//'))
                kind='code_comment' if comment else 'code' if courier else 'figure_label'
                for spatial_rows in ([rows] if courier else self.spatial_label_groups(rows)):
                    spatial_ids=[rid for row in spatial_rows for rid in row]
                    self.add(p,kind,spatial_ids,item,spatial_rows,protected=bool(courier and not comment),protection='code_identifiers_and_syntax' if courier else None)
        for rid in ocr:
            self.add(p,'image_label',[rid],item,[[rid]])

    def chapters(self):
        starts=[{'id':'front','page':1,'title_en':'Front matter'}]
        for p in self.structure['pages']:
            titles=[];number=None
            for i in p['items']:
                if i['kind']=='heading' and i.get('level')==1:
                    text=' '.join(x['text'] for x in i['lines']).strip()
                    if text.isdigit():number=text
                    elif text:titles.append(text)
            if number and titles:starts.append({'id':f'ch{int(number):02}','page':p['page'],'title_en':' '.join(titles)})
            elif titles and p['page']>=400:starts.append({'id':f'appendix-{p["page"]}','page':p['page'],'title_en':' '.join(titles)})
        if not any(c['page']==458 for c in starts):starts.append({'id':'references','page':458,'title_en':'References'})
        if not any(c['page']==464 for c in starts):starts.append({'id':'index','page':464,'title_en':'Index'})
        starts.sort(key=lambda c:c['page'])
        for j,c in enumerate(starts):c['page_end']=starts[j+1]['page']-1 if j+1<len(starts) else 472
        return starts

    def run(self):
        for p in self.structure['pages']:
            pn=p['page']
            self.add(pn,'running_header',p['running_header_ids'])
            self.add(pn,'page_number',p['page_number_ids'],protected=True,protection='source_printed_page_number')
            for item in p['items']:
                if item['kind']=='figure':self.figure(pn,item)
                else:self.add(pn,item['kind'],item['source_ids'],item,[r['source_ids'] for r in item['lines']])
        chapters=self.chapters()
        for u in self.units:
            c=next(c for c in chapters if c['page']<=u['page']<=c['page_end'])
            u['chapter_id']=c['id'];u['chapter_title_en']=c['title_en']
            p=self.structure['pages'][u['page']-1]
            visible=''.join(self.records[rid]['source_text'] for rid in p['page_number_ids'])
            u['printed_page']=visible or (str(u['page']-17) if u['page']>=18 else None)
            u['printed_page_basis']='visible_source_record' if visible else ('body_pagination_sequence' if u['page']>=18 else 'not_printed')
        prose=[u for u in self.units if u['kind'] not in ('running_header','page_number')]
        for j,u in enumerate(prose):
            if j:u['context_before']=prose[j-1]['source_text'][-800:]
            if j+1<len(prose):u['context_after']=prose[j+1]['source_text'][:800]
        bypage=defaultdict(list)
        for u in prose:bypage[u['page']].append(u)
        continuations=[]
        for a,b in zip(prose,prose[1:]):
            if a['page']!=b['page'] or 'text_fragment' not in (a['kind'],b['kind']):continue
            if a['kind'] not in ('paragraph','text_fragment') or b['kind'] not in ('paragraph','text_fragment'):continue
            ablocks={self.details[rid]['block'] for rid in a['source_ids'] if rid in self.details}
            bblocks={self.details[rid]['block'] for rid in b['source_ids'] if rid in self.details}
            if not ablocks.intersection(bblocks):continue
            left=a['source_text'];right=b['source_text']
            if left and right and not re.search(r'[.!?:][”\"\')\]]?$',left):
                a['continuation_to']=b['id'];b['continuation_from']=a['id']
                continuations.append({'from':a['id'],'to':b['id'],'pages':[a['page']],
                                      'left_tail':left[-200:],'right_head':right[:200],
                                      'reason':'One source paragraph was split only to preserve a composed glyph as SVG; translate with both units in context.'})
        for p in range(1,472):
            if not bypage[p] or not bypage[p+1]:continue
            a,b=bypage[p][-1],bypage[p+1][0]
            if a['kind'] not in ('paragraph','text_fragment') or b['kind'] not in ('paragraph','text_fragment'):continue
            left=a['source_text'];right=b['source_text']
            if left and right and not re.search(r'[.!?:][”\"\')\]]?$',left) and (right[0].islower() or left.endswith('-')):
                a['continuation_to']=b['id'];b['continuation_from']=a['id']
                continuations.append({'from':a['id'],'to':b['id'],'pages':[p,p+1],
                                      'left_tail':left[-200:],'right_head':right[:200],
                                      'reason':'Adjacent prose units straddle PDF boundary; prior unit has no sentence-ending punctuation.'})
        byid={u['id']:u for u in self.units}
        for u in self.units:
            if 'continuation_to' in u and 'continuation_from' not in u:
                members=[u];current=u
                while 'continuation_to' in current:
                    current=byid[current['continuation_to']];members.append(current)
                for member in members:
                    member['continuation_group']='g-'+u['id']
                    member['continuation_group_ids']=[m['id'] for m in members]
                    member['continuation_pages']=sorted({m['page'] for m in members})
        return chapters,continuations


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    c=Corpus();chapters,continuations=c.run()
    allids=[rid for u in c.units for rid in u['source_ids']]
    assert len(allids)==len(c.records)==25210
    assert set(allids)==set(c.records) and all(v==1 for v in Counter(allids).values())
    for u in c.units:
        assert u['raw_records']==[{'id':rid,'text':c.records[rid]['source_text']} for rid in u['source_ids']]
    (OUT/'units.json').write_text(json.dumps(c.units,ensure_ascii=False,indent=2))
    (OUT/'chapters.json').write_text(json.dumps(chapters,ensure_ascii=False,indent=2))
    (OUT/'continuations.json').write_text(json.dumps(continuations,ensure_ascii=False,indent=2))
    page_metadata=[]
    for p in c.structure['pages']:
        visible=''.join(c.records[rid]['source_text'] for rid in p['page_number_ids'])
        page_metadata.append({'page':p['page'],'printed_page':visible or (str(p['page']-17) if p['page']>=18 else None),
                              'printed_page_basis':'visible_source_record' if visible else ('body_pagination_sequence' if p['page']>=18 else 'not_printed'),
                              'printed_page_source_ids':p['page_number_ids'],'blank_source':p['blank'],
                              'unit_ids':[u['id'] for u in c.units if u['page']==p['page']]})
    (OUT/'pages.json').write_text(json.dumps(page_metadata,ensure_ascii=False,indent=2))
    summary={'source_sha256':c.book['source_sha256'],'pages':472,'records':len(allids),'units':len(c.units),
             'kinds':dict(Counter(u['kind'] for u in c.units)),
             'source_characters':sum(len(u['source_text']) for u in c.units),
             'source_words':sum(len(u['source_text'].split()) for u in c.units),
             'protected_units':sum(u['protected'] for u in c.units),
             'unique_translation_keys':len({u['translation_key'] for u in c.units}),
             'continuation_links':len(continuations),'coverage_exact_once':True,'raw_source_strings_exact':True,
             'normalization_counts':dict(Counter(n['kind'] for u in c.units for n in u['normalization_notes'])),
             'chapters':chapters}
    (OUT/'coverage.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
    bychapter=OUT/'chapters';bychapter.mkdir(exist_ok=True)
    for ch in chapters:
        units=[u for u in c.units if u['chapter_id']==ch['id']]
        (bychapter/f'{ch["id"]}.json').write_text(json.dumps({'chapter':ch,'units':units},ensure_ascii=False,indent=2))
        with (bychapter/f'{ch["id"]}.tsv').open('w',encoding='utf-8',newline='') as f:
            writer=csv.writer(f,delimiter='\t');writer.writerow(['id','pdf_page','kind','protected','source_text','ja'])
            for u in units:writer.writerow([u['id'],u['page'],u['kind'],u['protected'],u['source_text'],''])
    packets=OUT/'packets';packets.mkdir(exist_ok=True)
    packet_index=[]
    for start in range(1,473,12):
        end=min(start+11,472);units=[u for u in c.units if start<=u['page']<=end]
        context_before=[u for u in c.units if u['page']<start and u['kind'] not in ('running_header','page_number')][-2:]
        context_after=[u for u in c.units if u['page']>end and u['kind'] not in ('running_header','page_number')][:2]
        payload={'packet_id':f'pp{start:03}-{end:03}','page_start':start,'page_end':end,
                 'source_words':sum(len(u['source_text'].split()) for u in units),'target_ids':[u['id'] for u in units],
                 'context_before':[{**u,'context_only':True} for u in context_before],
                 'context_after':[{**u,'context_only':True} for u in context_after],'units':units}
        name=f'pages-{start:03}-{end:03}.json';(packets/name).write_text(json.dumps(payload,ensure_ascii=False,indent=2))
        compact=[{'id':u['id'],'page':u['page'],'kind':u['kind'],'en':u['en'],'en_sha256':u['en_sha256'],'protected':u['protected'],
                  **({'continuation_from':u['continuation_from']} if 'continuation_from'in u else {}),
                  **({'continuation_to':u['continuation_to']} if 'continuation_to'in u else {})} for u in units]
        compact_payload={k:v for k,v in payload.items() if k not in ('units','context_before','context_after')}
        compact_payload['context_before']=[{'id':u['id'],'page':u['page'],'en':u['en'],'context_only':True} for u in context_before]
        compact_payload['units']=compact
        compact_payload['context_after']=[{'id':u['id'],'page':u['page'],'en':u['en'],'context_only':True} for u in context_after]
        (packets/name.replace('.json','-compact.json')).write_text(json.dumps(compact_payload,ensure_ascii=False,indent=2))
        packet_index.append({'file':name,'compact_file':name.replace('.json','-compact.json'),'page_start':start,'page_end':end,'units':len(units),'words':payload['source_words']})
    (OUT/'packet-index.json').write_text(json.dumps(packet_index,indent=2))
    hashes={str(p.relative_to(OUT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name not in ('freeze-manifest.json','prepare_corpus.py')}
    (OUT/'freeze-manifest.json').write_text(json.dumps({'status':'frozen-v1','source_pdf_sha256':c.book['source_sha256'],'files':hashes,'unit_count':len(c.units),'source_record_count':len(allids)},indent=2))
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
