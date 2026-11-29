"""Pinned Banking77 full-test manifest; evaluation deferred until calibration and budget allow."""
import csv,io,json,sys,urllib.request,hashlib
import truststore
from pathlib import Path
truststore.inject_into_ssl();sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.engine import canonical,digest
root=Path(__file__).resolve().parents[1];old=json.loads((root/'data/llm-lock.json').read_text());sets={}
for split in ('train','test'):
 url=f"https://raw.githubusercontent.com/{old['dataset_repository']}/{old['dataset_revision']}/banking_data/{split}.csv"
 with urllib.request.urlopen(url,timeout=60) as r:raw=r.read()
 if hashlib.sha256(raw).hexdigest()!=old[split+'_source_sha256']:raise ValueError('Pinned source data differs')
 rows=list(csv.DictReader(io.StringIO(raw.decode())));counts={};chosen=[]
 for i,row in enumerate(rows):
  if split=='train' and counts.get(row['category'],0)>=2:continue
  chosen.append({'id':f'{split}-{i}','text':row['text'],'label':row['category']});counts[row['category']]=counts.get(row['category'],0)+1
 sets[split]=chosen;(root/f'data/banking77-full-{split}.json').write_text(canonical(chosen)+'\n')
manifest={'kind':'prepared_not_executed','dataset':'Banking77','revision':old['dataset_revision'],'license':'CC-BY-4.0','workload':'public customer-support intent classification across77 intent categories','rows':len(sets['test']),'calibration_rows':len(sets['train']),'labels':sorted({r['label'] for r in sets['test']}),'test_hash':digest(sets['test']),'calibration_hash':digest(sets['train']),'execution_gate':'Separate77-class prompt/model manifest and train-only qualification must pass; only then use remaining approved budget. Four-class worker rejects this task until explicit versioned support is added.'}
(root/'data/expanded-workload-lock.json').write_text(json.dumps(manifest,indent=2)+'\n');print(manifest['rows'],manifest['calibration_rows'])
