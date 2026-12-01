"""Build a provenance-preserving translation transcript from the verified page data."""
from pathlib import Path
import json, hashlib, collections
ROOT=Path('/workspace/scratch/9e35fba136f5')
WORK=ROOT/'work'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

# Each replacement below was verified against the corresponding PDF line crop.
ACCENTS={
 (20,'b6l4'):[('p´eriph´erique','périphérique')],
 (40,'b7l5'):[('PROT´EG´E','PROTÉGÉ')],
 (138,'b2l3'):[('PROT ´EG´E','PROTÉGÉ')],
 (220,'b98l0'):[('J¨urgen','Jürgen')],
 (255,'b3l3'):[('vis-`a-vis','vis-à-vis')],
 (458,'b4l2'):[('W¨urzburg','Würzburg')],
 (461,'b3l0'):[('Probleml¨osungsmethoden','Problemlösungsmethoden')],
 (461,'b26l1'):[('PROT´EG´E','PROTÉGÉ')],
 (462,'b5l1'):[('Bartsch-Sp¨orl','Bartsch-Spörl')],
 (462,'b8l0'):[('H¨o¨ok','Höök')],
 (462,'b10l2'):[('W¨urzburg','Würzburg')],
 (464,'b5l2'):[('Bartsch-Sp¨orl','Bartsch-Spörl')],
 (467,'b1l8'):[('H¨o¨ok','Höök')],
 (469,'b4l37'):[('PROT´EG´E','PROTÉGÉ')],
}
LIGATURES={'ﬁ':'fi','ﬂ':'fl'}
changes=[]
coverage=[]
uncertainties=[]
source_hashes={}
record_line_differences=[]
ocr_by_page=collections.defaultdict(list)
a=read(ROOT/'tmp/ocr_a/ocr-reviewed.json')
b=read(ROOT/'tmp/ocr_b/ocr-reviewed.json')
for p in a['pages']:
    for row in p['lines']:
        ocr_by_page[p['page']].append({**row,'page':p['page'],'image_index':p['image_index'],'provenance':'ocr_a'})
for row in b['lines']:
    ocr_by_page[row['page']].append({**row,'provenance':'ocr_b'})
source_hashes['ocr_a']=sha(ROOT/'tmp/ocr_a/ocr-reviewed.json')
source_hashes['ocr_b']=sha(ROOT/'tmp/ocr_b/ocr-reviewed.json')
for p,rows in ocr_by_page.items():
    for row in rows:
        if row.get('uncertain'):
            uncertainties.append({'page':p,'id':row['id'],'source_text':row['source_text'],'bbox':row.get('bbox'),'reason':row.get('note','Source transcription marked uncertain.'),'provenance':row['provenance']})

transcript=[
 'Knowledge Engineering and Management — The CommonKADS Methodology',
 '全472ページの翻訳用原文テキスト（画像内文字の文字起こしを含む）',
 '',
 'PDFの物理ページ番号を示します。本文・図表ラベルは原PDFの抽出行順を保持しています。',
 '行末のハイフン、表のセル間の改行、ページをまたぐ文は自動結合していません。',
 '合字、目視確認済みの分離アクセント、©、≠だけを論理的なUnicode文字に正規化しました。',
 '画像内文字は各ページ末尾の独立した節に収録しています。未確定箇所は別ファイルの注記をご確認ください。',
 '',
]
output_lines={}
seen_raw=[]
seen_record_ids=[]
seen_ocr_ids=[]
normalization_counts=collections.Counter()

for page in range(1,473):
    rawpath=WORK/f'raw-lines/page-{page:04d}.json'
    recpath=WORK/f'page-records/page-{page:04d}.json'
    raw=read(rawpath);records=read(recpath)
    raw_ids=[r['id'] for r in raw]
    assert len(raw_ids)==len(set(raw_ids)),('Duplicate source line',page)
    grouped=collections.defaultdict(list)
    for rec in records:
        grouped[rec['line']].append(rec)
        seen_record_ids.append(rec['id'])
    assert set(grouped)==set(raw_ids),('Record / raw line coverage mismatch',page)
    for r in raw:
        combined=''.join(rec['source_text'] for rec in grouped[r['id']])
        if combined!=r['source_text']:
            record_line_differences.append({'page':page,'line_id':r['id'],'raw_source':r['source_text'],'record_source':combined,'decision':'Use raw source line; apply only separately logged, visually verified normalization.'})
    assert all(rec['page']==page for rec in records)
    transcript.extend(['',f'===== PDF PHYSICAL PAGE {page:04d} / 0472 =====',''])
    lines=[]
    i=0
    while i<len(raw):
        row=raw[i]
        line_ids=[row['id']]
        source=row['source_text']
        normalized=source
        operations=[]
        # The first visible mark on physical page 5 is a composed copyright symbol.
        if page==5 and row['id']=='b0l0':
            assert source=='c'
            nxt=raw[i+1]
            assert nxt['id']=='b1l0' and nxt['source_text'].startswith('◯ ')
            source=source+'\n'+nxt['source_text']
            line_ids.append(nxt['id'])
            normalized='©'+nxt['source_text'][1:]
            operations.append({'source':'c\n◯','result':'©','reason':'The PDF overlays a Times-Roman c and Type3 circle at the same position; verified source symbol is copyright.'})
            normalization_counts['copyright_composition']+=1
            i+=1
        if page==279 and row['id']=='b2l8':
            assert normalized=='\u0338=,'
            normalized='≠,'
            operations.append({'source':'\u0338=','result':'≠','reason':'The PDF overlays a slash and equal sign; logical Unicode is NOT EQUAL TO.'})
            normalization_counts['not_equal_composition']+=1
        for a0,b0 in ACCENTS.get((page,row['id']),[]):
            assert a0 in normalized,(page,row['id'],a0)
            assert normalized.count(a0)==1
            normalized=normalized.replace(a0,b0)
            operations.append({'source':a0,'result':b0,'reason':'Separately positioned accent glyphs visually verified on the source PDF line; normalize to the corresponding precomposed letters.'})
            normalization_counts['accent_token_composition']+=1
        for a0,b0 in LIGATURES.items():
            count=normalized.count(a0)
            if count:
                normalized=normalized.replace(a0,b0)
                operations.append({'source':a0,'result':b0,'count':count,'reason':'Unicode presentation-form ligature expanded to its equivalent Latin letters for translation and text search.'})
                normalization_counts[f'ligature_{b0}']+=count
        for lid in line_ids:
            seen_raw.append((page,lid))
        out_index=len(lines)
        lines.append(normalized)
        if source!=normalized:
            changes.append({'page':page,'line_ids':line_ids,'source':source,'result':normalized,'reason':'; '.join(dict.fromkeys(op['reason'] for op in operations)),'operations':operations,'normalized_page_line_index':out_index})
        i+=1
    transcript.extend(lines)
    ocrrows=ocr_by_page.get(page,[])
    if ocrrows:
        transcript.extend(['','----- 画像内テキスト / TEXT WITHIN ORIGINAL IMAGES -----',''])
        current_image=None
        for row in ocrrows:
            image=row.get('image_index',0)
            if current_image!=image:
                transcript.append(f'[Image {image+1}]')
                current_image=image
            transcript.append(row['source_text'])
            seen_ocr_ids.append(row['id'])
    elif not raw:
        transcript.append('[このページに抽出可能な文字はありません。原ページを保持しています。]')
    coverage.append({'page':page,'source_raw_lines':len(raw),'source_records':len(records),'source_raw_characters':sum(len(x['source_text']) for x in raw),'normalized_native_lines':len(lines),'normalized_native_characters':sum(map(len,lines)),'ocr_lines':len(ocrrows),'ocr_characters':sum(len(x['source_text']) for x in ocrrows),'all_source_lines_accounted_for':True,'all_source_records_accounted_for':True,'raw_lines_sha256':sha(rawpath),'page_records_sha256':sha(recpath)})
    output_lines[page]=lines

# Coverage checks are by identities, not only by equal aggregate counts.
expected_raw={(p,l['id']) for p in range(1,473) for l in read(WORK/f'raw-lines/page-{p:04d}.json')}
assert len(seen_raw)==len(expected_raw) and set(seen_raw)==expected_raw
assert len(seen_record_ids)==len(set(seen_record_ids))
expected_ocr=[r['id'] for rows in ocr_by_page.values() for r in rows]
assert len(seen_ocr_ids)==len(expected_ocr)==len(set(seen_ocr_ids)) and set(seen_ocr_ids)==set(expected_ocr)
assert sum(x['source_records'] for x in coverage)==len(seen_record_ids)
# Reconstruct the exact pre-normalization raw sequence for every page using logged changes.
changes_by_page=collections.defaultdict(dict)
for c in changes:
    changes_by_page[c['page']][c['normalized_page_line_index']]=c
for p in range(1,473):
    recovered=[]
    for index,text in enumerate(output_lines[p]):
        c=changes_by_page[p].get(index)
        if c:
            assert text==c['result']
            recovered.extend(c['source'].split('\n'))
        else:recovered.append(text)
    raw_expected=[r['source_text'] for r in read(WORK/f'raw-lines/page-{p:04d}.json')]
    assert recovered==raw_expected,('Reversible source recovery mismatch',p)

text='\n'.join(transcript)+'\n'
out=WORK/'normalized-text.txt';out.write_text(text,encoding='utf-8')
summary={'pages':472,'source_raw_lines':len(expected_raw),'source_records':len(seen_record_ids),'source_raw_characters':sum(x['source_raw_characters'] for x in coverage),'normalized_native_lines':sum(x['normalized_native_lines'] for x in coverage),'normalized_native_characters':sum(x['normalized_native_characters'] for x in coverage),'ocr_lines':len(expected_ocr),'ocr_characters':sum(x['ocr_characters'] for x in coverage),'normalization_counts':dict(normalization_counts),'changed_source_groups':len(changes),'raw_record_text_differences':len(record_line_differences),'source_lines_recovered_exactly_from_logs':True,'all_raw_lines_accounted_for':True,'all_record_ids_accounted_for':True,'all_ocr_ids_accounted_for':True,'uncertain_ocr_lines':len(uncertainties),'unresolved_ocr_regions':len(b.get('unresolved_regions',[])),'output_sha256':sha(out)}
log={'title':'Normalization log for the complete translation transcript','source':'ck-book.pdf','output':'normalized-text.txt','summary':summary,'source_hashes':source_hashes,'changes':changes,'raw_record_text_differences':record_line_differences,'page_coverage':coverage}
(WORK/'normalization-log.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
notes={'title':'Independent uncertainty notes for the translation transcript','uncertain_transcriptions':uncertainties,'unresolved_regions':b.get('unresolved_regions',[]),'limitations':a['limitations']+b['limitations'],'native_text_notes':['Reading order follows the PDF raw-line extraction order; original page/column/diagram layout is represented by SVG, not by this plain-text supplement.','Original line-end hyphenation, code, spelling and punctuation are retained unless a specific normalization is logged.','The standalone modifier circumflex in the UML notation on physical page 372 is retained; it is not treated as an accent over a word.','All raw source lines can be reconstructed exactly by reversing the logged normalizations. This verifies extraction-data coverage, not the semantic accuracy of every original glyph or screenshot transcription.']}
notes['source_visibility_and_bbox_notes']=[{'page':p,'id':r['id'],'source_text':r['source_text'],'note':r['note']} for p,rows in ocr_by_page.items() for r in rows if r.get('note') and not r.get('uncertain')]
(WORK/'translation-text-notes.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
print('Output bytes:',out.stat().st_size,'log bytes:',(WORK/'normalization-log.json').stat().st_size)
