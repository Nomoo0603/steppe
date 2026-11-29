"""Download public, pinned assets only. No paid service or repository code execution."""
import csv,io,json,sys,urllib.request,hashlib
import truststore
truststore.inject_into_ssl()
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.engine import canonical,digest
ROOT=Path(__file__).resolve().parents[1]
def get(url):
 with urllib.request.urlopen(url,timeout=90) as response: return response.read()
def main():
 from huggingface_hub import snapshot_download
 data=ROOT/'data'; data.mkdir(exist_ok=True)
 lockpath=data/'llm-lock.json'
 if not lockpath.exists(): raise RuntimeError('Tracked data/llm-lock.json is required; do not silently select new revisions')
 lock=json.loads(lockpath.read_text())
 for split,limit in [('test',25),('train',3)]:
  raw=get(f"https://raw.githubusercontent.com/{lock['dataset_repository']}/{lock['dataset_revision']}/banking_data/{split}.csv")
  counts={k:0 for k in lock['labels']}; selected=[]
  for index,row in enumerate(csv.DictReader(io.StringIO(raw.decode()))):
   label=row.get('category')
   if label in counts and counts[label]<limit:
    selected.append({'id':f'{split}-{index}','text':row['text'],'label':label}); counts[label]+=1
  if len(selected)!=limit*4: raise RuntimeError(f'Unexpected labels: {counts}')
  name='evaluation' if split=='test' else 'calibration'
  (data/f'banking77-{name}.json').write_text(canonical(selected)+'\n')
  lock[name+'_hash']=digest(selected); lock[split+'_source_sha256']=hashlib.sha256(raw).hexdigest()
 lockpath.write_text(json.dumps(lock,indent=2)+'\n')
 target=data/'models'/'qwen'
 snapshot_download(lock['model'],revision=lock['revision'],local_dir=target,token=False,allow_patterns=['*.json','*.safetensors','*.txt','*.model','LICENSE*','README.md'])
 hashes={str(p.relative_to(target)):hashlib.sha256(p.read_bytes()).hexdigest() for p in target.rglob('*') if p.is_file() and '.cache' not in p.parts}
 (data/'model-files.json').write_text(json.dumps(hashes,indent=2)+'\n')
 print(json.dumps(lock,indent=2))
if __name__=='__main__': main()
