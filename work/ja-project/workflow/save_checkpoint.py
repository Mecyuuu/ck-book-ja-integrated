"""Save a reproducible work checkpoint; never label it as the completed edition."""
from pathlib import Path
import hashlib,json,zipfile,datetime
P=Path(__file__).resolve().parents[1];ROOT=P.parents[1]
excluded={'node_modules','test-deps','test-runtime','library-helpers','__pycache__','tmp','fonts','.git'}
allowed={'.py','.js','.cjs','.css','.html','.txt','.md','.json','.tsv','.yaml','.yml'}
files={}
for f in sorted(P.rglob('*')):
 rel=f.relative_to(P)
 if f.is_file() and not (set(rel.parts)&excluded) and f.suffix in allowed:files['ja-project/'+str(rel)]=f.read_bytes()
evidence=ROOT/'tmp/proof_019_020/p229-room-label.png'
if evidence.exists():files['source-evidence/p229-room-label.png']=evidence.read_bytes()
evidence=P/'workflow/review_027_028_p0322_detail.png'
if evidence.exists():files['source-evidence/p322-role-label.png']=evidence.read_bytes()
manifest={'status':'WORK_IN_PROGRESS_NOT_FINAL','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_pdf_sha256':'57f4c8aca4a951f56b3f519631581425704cf2d700a5c7663ce4255afdd4e489','files':[{ 'path':n,'bytes':len(v),'sha256':hashlib.sha256(v).hexdigest()} for n,v in files.items()]}
output=ROOT/'output/ck-book-ja-work-checkpoint.zip'
with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n,v in files.items():z.writestr(n,v)
 z.writestr('WIP-CHECKPOINT.json',json.dumps(manifest,ensure_ascii=False,indent=2))
print(json.dumps({'path':str(output),'files':len(files),'bytes':output.stat().st_size,'sha256':hashlib.sha256(output.read_bytes()).hexdigest()}))
