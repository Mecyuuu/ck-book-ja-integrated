from pathlib import Path
import json,sys,re,collections
P=Path(__file__).resolve().parents[2];O=Path(__file__).parent
U=json.loads((P/'corpus/units.json').read_text());by={u['id']:u for u in U};J={}
for stage in ('draft','revised','final'):
 for p in sorted((P/'translations'/stage).glob('*.json')):
  d=json.loads(p.read_text());J.update({x['id']:x for x in d.get('translations',[])})
ex=json.loads((P/'workflow/restore-figure-prose-extractions-proposal.json').read_text());prose={k for e in ex['figure_extractions']for k in e['prose_unit_ids']};heads={k for e in ex['figure_extractions']for g in e['heading_groups']for k in g}
inline=['p0123-flow-004','p0125-flow-003','p0127-flow-007','p0132-flow-004','p0277-flow-004','p0283-flow-005','p0318-flow-009','p0321-flow-009','p0383-flow-008']
prose|={u['id']for u in U if u['item_id']in inline}
orders={}
for f in (P/'reviews/source').glob('reading-order-*.json'):
 d=json.loads(f.read_text());orders[d['item_id']]=d['approved_unit_order']
for d in json.loads((P/'workflow/restore-reading-order-proposal.json').read_text()):orders[d['item_id']]=d['unit_order']
ordered=[];seen=set()
for u in U:
 if u['item_id']in orders:
  if u['item_id']not in seen:ordered.extend(by[k]for k in orders[u['item_id']]);seen.add(u['item_id'])
 else:ordered.append(u)
body=collections.defaultdict(list)
for u in ordered:
 if u['kind']in ('paragraph','text_fragment','heading')or u['id']in prose|heads:body[u['page']].append(u)
nums=[11,49,57,66,67,69,70,76,77,78,86,89,94,103,106,108,109,110,114,118,122,123,127,141,143,144,150,151,153,160,167,176,178,180,181,185,192,223,225,226,227,229,230,232,237,239,244,246,248,249,253,258,259,261,262,263,267,273,275,278,279,282,285,292,294,296,299,312,318,319,320,321,322,323,324,327,328,336,337,346,366,367,368,369,372,378,379,385,387,390,391,396,398,399,400,403,405,409,412,414,459]
override={253:'u0254-005',278:'u0279-004',337:'u0338-007',403:'u0405-006',405:'u0406-006'}
pairs=[]
for n,p in enumerate(nums):
 left=body[p][-1];q=p+1
 while not body[q]:q+=1
 right=by[override[p]]if p in override else body[q][0]
 if right['kind']=='heading':print('HEADING',p,right['id'])
 pairs.append({'n':n,'from':left['id'],'to':right['id'],'pages':[p,right['page']],'en_tail':left['en'][-260:],'en_head':right['en'][:260],'ja_tail':J.get(left['id'],{}).get('ja','')[-220:],'ja_head':J.get(right['id'],{}).get('ja','')[:220]})
(O/'additional-crosspage-review.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in pairs))
known={(x['from'],x['to'])for x in json.loads((O/'continuation-decisions.json').read_text())}
# Additional same-page candidates, including first halves of line-end-hyphen headings.
sp=[]
for p,us in body.items():
 for a,b in zip(us,us[1:]):
  if (a['id'],b['id'])in known:continue
  if a['kind']=='heading'or b['kind']=='heading'or a['id']in heads or b['id']in heads:continue
  if a['kind']not in('paragraph','text_fragment')and a['id']not in prose:continue
  if b['kind']not in('paragraph','text_fragment')and b['id']not in prose:continue
  if re.search(r'[.!?。;:：][”"\'’\)]?$',a['en'].strip()):continue
  if b['en'].startswith(('Rationale:','Guideline ','•','–')):continue
  sp.append({'n':len(sp),'from':a['id'],'to':b['id'],'page':p,'en_tail':a['en'][-200:],'en_head':b['en'][:200],'ja_tail':J.get(a['id'],{}).get('ja','')[-180:],'ja_head':J.get(b['id'],{}).get('ja','')[:180]})
(O/'additional-samepage-review.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n'for x in sp))
print('cross',len(pairs),'same',len(sp))
