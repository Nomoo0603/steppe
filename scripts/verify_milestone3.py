"""Independent reconciliation of actual local evidence, with no provider calls."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.engine import digest
root=Path(__file__).resolve().parents[1];lock=json.loads((root/'data/shared-model-lock.json').read_text())
assert digest({k:v for k,v in lock.items() if k!='artifact_hash'})==lock['artifact_hash']
r=json.loads((root/'evidence/milestone3/local-fp16.json').read_text());p=r['payload'];assert digest(p)==r['sha256'];assert p['artifact_hash']==lock['artifact_hash']
rows=json.loads((root/'data/banking77-evaluation.json').read_text());truth={r['id']:r['label'] for r in rows};outputs=p['results'];assert len({r['id'] for r in outputs})==len(rows)==p['sample_count']
assert sum(r['label']==truth[r['id']] for r in outputs)/len(rows)==p['accuracy']
old={r['id']:r['label'] for r in json.loads((root/'evidence/milestone2/llm-baseline/outputs.json').read_text())}
assert sum(r['label']!=old[r['id']] for r in outputs)/len(rows)==p['disagreement_from_4bit']
assert sum(r['input_tokens'] for r in outputs)==p['input_tokens'];assert sum(r['output_tokens'] for r in outputs)==p['output_tokens']
assert p['accuracy']==.91 and p['local_equivalence_passed']
text=(root/'evidence/milestone3/x86-compatibility.txt').read_text();compat=json.loads(text[text.index('{'):]);assert compat['platform']=='x86_64' and compat['cuda_runtime_compiled']=='12.8';assert compat['checked_tensor_count']==338 and not compat['missing_keys'] and not compat['unexpected_keys'] and not compat['shape_mismatch'];assert compat['first_input_tokens']==outputs[0]['input_tokens'];assert compat['cuda_device_available'] is False
expanded=json.loads((root/'data/expanded-workload-lock.json').read_text());assert expanded['rows']==3080;assert digest(json.loads((root/'data/banking77-full-test.json').read_text()))==expanded['test_hash']
readiness=json.loads((root/'evidence/milestone3/readiness.json').read_text())
from verify_nvidia_experiment import verify
verified=verify();assert readiness['nvidia_executed'] is True and readiness['actual_nvidia_cost_usd']==verified['actual_attributable_usd']
print('Verified actual FP16 quality/tokens/agreement, shared manifest,338 x86 tensor shapes/tokenizer, and prepared dataset hashes. Real NVIDIA outputs, corrected runtime, checkpoints and cleanup also reconciled; final itemized billing remains explicit in receipt.')
