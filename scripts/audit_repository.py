"""Scope-limited secret/large-blob audit. Never print matching secret values."""
import json,re,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def git(*args):return subprocess.check_output(['git',*args],cwd=root)
patterns=[re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b'),re.compile(rb'\bhf_[A-Za-z0-9]{25,}\b'),re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b')]
paths=git('ls-files','-z').decode().strip('\0').split('\0');findings=[];large=[];restricted=[]
for name in paths:
 p=root/name
 if not p.is_file():continue
 data=p.read_bytes()
 if any(pattern.search(data) for pattern in patterns):findings.append(name)
 if len(data)>5_000_000:large.append({'path':name,'bytes':len(data)})
 if p.suffix in ('.safetensors','.gguf','.pt','.pth','.bin') or '/models/' in name:restricted.append(name)
objects=git('rev-list','--objects','--all').decode().splitlines();ids=[line.split(' ',1)[0] for line in objects]
checks=subprocess.check_output(['git','cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)'],cwd=root,input=('\n'.join(ids)+'\n').encode()).decode().splitlines()
large_history=[{'object':r.split()[0],'bytes':int(r.split()[2])} for r in checks if len(r.split())==3 and r.split()[1]=='blob' and int(r.split()[2])>5_000_000]
result={'checked_commit':git('rev-parse','HEAD').decode().strip(),'tracked_files':len(paths),'secret_pattern_match_paths':findings,'tracked_large_files':large,'model_weight_artifacts_in_git':restricted,'large_history_blobs':large_history,'remote_configured':bool(git('remote').strip()),'limitations':['Targeted pattern scan and manual source review; not a universal proof of no possible secret','Public dataset records, model hashes and derived metrics are intentionally tracked; tensor weights and environments are ignored']}
print(json.dumps(result,indent=2))
if findings or large or restricted or large_history:raise SystemExit(1)
