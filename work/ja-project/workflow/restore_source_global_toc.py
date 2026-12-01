from pathlib import Path
import json,re,hashlib,datetime
P=Path(__file__).resolve().parents[1]
ROOT=P.parents[1]
units=json.loads((P/'corpus/units.json').read_text());pages=json.loads((P/'corpus/pages.json').read_text());T={};F={};U={u['id']:u for u in units}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for stage in ['draft','revised','final']:
    for path in sorted((P/'translations'/stage).glob('pp*.json')):
        for t in json.loads(path.read_text())['translations']:T[t['id']]=t;F[t['id']]=(path,stage)
# Only proposed changes affect a future target heading.  A preferred-label
# inventory may also contain unchanged headings with incidental spacing.
preferred={c['id']:c['after'] for f in ['workflow/restore-global-repeated-proposal.json','workflow/restore-global-terminology-proposal.json'] for c in json.loads((P/f).read_text())['changes']}
def norm(s):
    return re.sub(r'[^a-z0-9]','',re.sub(r'^(?:[0-9]+(?:\.[0-9]+)*|A\.[0-9]+)\s+','',s).lower())
pairs=[];changes=[]
for u in units:
    if u['kind']!='contents_entry' or u['en']=='Contents':continue
    m=re.search(r'\s([0-9]+|[ivxlcdm]+)$',u['en']);printed=m[1];physical=10 if printed=='ix' else int(printed)+17
    title=re.sub(r'(?:\.\s*){2,}',' ',u['en'][:m.start()]).strip()
    found=[x for x in units if x['page']==physical and x['kind']=='heading' and norm(x['en'])==norm(title)]
    if not found:found=[x for x in units if x['page']==physical and x['kind'] not in ['running_header','page_number'] and norm(x['en'])==norm(title)]
    assert len(found)==1,(u['id'],title,[x['id'] for x in found])
    h=found[0];num=re.match(r'^([0-9]+(?:\.[0-9]+)*|A\.[0-9]+)\s+',title);pref=num[1]+'　' if num else ''
    body_current=T[h['id']]['ja'];body_proposed=preferred.get(h['id'],body_current)
    heading=re.sub(r'^(?:[0-9]+(?:\.[0-9]+)*|A\.[0-9]+)[\s\u3000]+','',body_proposed)
    wanted=pref+heading+'　'+printed;before=T[u['id']]['ja'];path,stage=F[u['id']];assert stage=='final'
    targetids=[h['id']]
    if num and not re.match(r'^(?:[0-9]+(?:\.[0-9]+)*|A\.[0-9]+)\s+',h['en']):
        previous=[x for x in units if x['page']==physical and x['en']==num[1] and x['id']<h['id']]
        if previous:targetids=[previous[-1]['id'],h['id']]
    pairs.append({'toc_id':u['id'],'source_en':u['en'],'source_en_sha256':u['en_sha256'],'source_title':title,
        'printed_reference':printed,'target_pdf_page':physical,'target_ids':targetids,'target_title_id':h['id'],
        'target_en':h['en'],'target_en_sha256':h['en_sha256'],'target_ja_before':body_current,
        'target_ja_proposed':body_proposed,'toc_ja_before':before,'toc_ja_proposed':wanted,
        'target_visible_page_label':pages[physical-1]['printed_page'],'target_page_label_basis':pages[physical-1]['printed_page_basis'],
        'title_match':'normalized_exact','page_match':'TOC ix reference + Preface title on physical PDF10' if printed=='ix' else 'body physical page = printed reference + 17'})
    if re.sub(r'\s','',before)!=re.sub(r'\s','',wanted):
        changes.append({'id':u['id'],'field':'ja','before':before,'after':wanted,
            'issue':'目次の訳見出しを対応先本文の見出しと一致させる。章節番号と原本の参照ページは保持する。',
            'source_en':u['en'],'source_en_sha256':u['en_sha256'],'base_batch':path.stem,'base_final_sha256':sha(path),
            'target_title_id':h['id'],'target_title_after':body_proposed})
assert len(pairs)==139
out=P/'workflow/restore-global-toc-proposal.json'
result={'schema':'ck-global-proposal-v1','agent':'/root/restore_source_global','status':'pending_independent_review',
    'scope':'目次139参照を同一の原英語見出しとPDF位置へ照合し、本文との訳見出し差分を統一',
    'corpus_sha256':sha(P/'corpus/units.json'),'page_metadata_sha256':sha(P/'corpus/pages.json'),
    'depends_on_repeated_proposal':'workflow/restore-global-repeated-proposal.json',
    'depends_on_repeated_proposal_sha256':sha(P/'workflow/restore-global-repeated-proposal.json'),
    'depends_on_terminology_proposal':'workflow/restore-global-terminology-proposal.json',
    'depends_on_terminology_proposal_sha256':sha(P/'workflow/restore-global-terminology-proposal.json'),
    'toc_pairs':pairs,'changes':changes,'source_read_evidence':['147b19','f1a8f4','096435','992297'],
    'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat()}
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
targets={p['printed_page']:p['page'] for p in pages if p['printed_page']};targets['ix']=10
preface=next(x for x in pairs if x['printed_reference']=='ix')
refs={'schema':'ck-printed-page-reference-proposal-v1','agent':'/root/restore_source_global','status':'pending_independent_review',
    'source_pdf_sha256':sha(ROOT/'upload/ck-book.pdf'),'corpus_sha256':sha(P/'corpus/units.json'),
    'page_metadata_sha256':sha(P/'corpus/pages.json'),'toc_proposal_file':str(out.relative_to(P)),
    'toc_proposal_sha256':sha(out),'targets':targets,'additional_reference_targets':[
        {'printed_reference':'ix','target_pdf_page':10,'source_toc_id':'u0006-002','source_toc_en':'Preface ix',
         'target_heading_id':preface['target_title_id'],'target_heading_en':preface['target_en'],
         'basis':'原目次が序文の参照頁をixと記す。物理PDF10の見出しPrefaceと照合し、直後のPDF11の可視ノンブルxとも連続する。PDF10自体にはixの印字がないため、参照リンクの対応だけを追加し、可視ページラベルを変更しない。',
         'page_label_must_remain':pages[9]['printed_page']}],
    'all_toc_references_resolve':all(targets[r['printed_reference']]==r['target_pdf_page'] for r in pairs),
    'visible_page_metadata_unchanged':True}
out2=P/'workflow/restore-page-reference-proposal.json';out2.write_text(json.dumps(refs,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'pairs':139,'changes':len(changes),'toc_sha256':sha(out),'page_targets':len(targets),'page_reference_sha256':sha(out2)}))
for c in changes:print(c['id'],c['before'],'=>',c['after'])
