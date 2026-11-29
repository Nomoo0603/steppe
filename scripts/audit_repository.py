"""Scope-limited secret/large-blob audit. Never print matching secret values."""
import json,re,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def git(*args):return subprocess.check_output(['git',*args],cwd=root)
patterns=[re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),re.compile(rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b'),re.compile(rb'\bhf_[A-Za-z0-9]{25,}\b'),re.compile(rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b'),re.compile(rb'\brpa_[A-Za-z0-9_-]{20,}\b')]
tracked=[p for p in git('ls-files','-z').decode().split('\0') if p]
untracked=[p for p in git('ls-files','--others','--exclude-standard','-z').decode().split('\0') if p]
paths=tracked+untracked;findings=[];large=[];restricted=[]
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
history_findings=[];history_scanned=0
for row in checks:
 fields=row.split()
 if len(fields)!=3 or fields[1]!='blob' or int(fields[2])>5_000_000:continue
 history_scanned+=1
 blob=git('cat-file','blob',fields[0])
 if any(pattern.search(blob) for pattern in patterns):history_findings.append(fields[0])
result={'checked_commit':git('rev-parse','HEAD').decode().strip(),'tracked_files':len(tracked),'untracked_nonignored_files_scanned':len(untracked),'secret_pattern_match_paths':findings,'tracked_or_candidate_large_files':large,'model_weight_artifacts_in_git':restricted,'large_history_blobs':large_history,'history_blobs_scanned':history_scanned,'history_secret_pattern_match_objects':history_findings,'remote_configured':bool(git('remote').strip()),'limitations':['Targeted pattern scan of current candidates and reachable Git history; not a universal proof of no possible secret','Public dataset records, model hashes and derived metrics are intentionally tracked; tensor weights and environments are ignored','Ignored files and unreachable Git objects are not proposed for upload and are not scanned']}
print(json.dumps(result,indent=2))
if findings or large or restricted or large_history or history_findings:raise SystemExit(1)
