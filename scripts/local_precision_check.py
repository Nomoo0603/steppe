"""Frozen precision-equivalence check; no prompt tuning or provider calls."""
import time
PROCESS_BEGIN=time.perf_counter()
import json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.engine import canonical,digest,now
from steppe.llm import MLXAdapter,assets,ROOT
out=ROOT/'evidence/milestone3/local-fp16.json'
if out.exists():raise SystemExit('Preserving existing evidence; choose an explicitly versioned experiment for reruns')
manifest=json.loads((ROOT/'data/shared-model-lock.json').read_text())
for name,h in manifest['files'].items():
 if hashlib.sha256((ROOT/'data/models/steppe-fp16'/name).read_bytes()).hexdigest()!=h:raise ValueError('Shared artifact mismatch')
_,rows,calrows,_=assets(); adapter=MLXAdapter(ROOT/'data/models/steppe-fp16')
ready=time.perf_counter(); started=now(); results=[]
for row in rows:
 result=adapter.predict(row['text']);results.append({'id':row['id'],**result})
 if len(results)%20==0:print('FP16 real inferences:',len(results),flush=True)
accuracy=sum(r['label']==row['label'] for r,row in zip(results,rows))/len(rows)
old=json.loads((ROOT/'evidence/milestone2/llm-baseline/outputs.json').read_text()); previous={r['id']:r['label'] for r in old}
disagreement=sum(r['label']!=previous[r['id']] for r in results)/len(results)
payload={'kind':'measured_local_mlx_dense_fp16','started':started,'artifact_hash':manifest['artifact_hash'],'dataset_hash':digest(rows),'sample_count':len(rows),'accuracy':accuracy,'valid_fraction':sum(r['label'] is not None for r in results)/len(rows),'disagreement_from_4bit':disagreement,'equivalence_rule_frozen':{'max_accuracy_difference':.03,'max_prediction_disagreement':.05},'local_equivalence_passed':abs(accuracy-.91)<=.03 and disagreement<=.05,'process_to_ready_seconds':ready-PROCESS_BEGIN,'model_load_seconds_after_imports':adapter.cold_seconds,'workload_seconds':time.perf_counter()-ready,'process_through_finish_seconds':time.perf_counter()-PROCESS_BEGIN,'input_tokens':sum(r['input_tokens'] for r in results),'output_tokens':sum(r['output_tokens'] for r in results),'results':results,'external_cost_usd':0,'local_economic_cost_usd':None,'limitations':['No NVIDIA measurement','Same100 public test subset; prior model pretraining contamination possible','No subjective LLM judge; comparisons use fixed labels','Process-to-ready includes integrity check and runtime import, downloads excluded']}
out.write_text(canonical({'payload':payload,'sha256':digest(payload)})+'\n');print(json.dumps({k:v for k,v in payload.items() if k!='results'},indent=2))
