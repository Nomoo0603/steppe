"""Measured comparison of existing durable operator CLI with direct handler.
No optimizer or native Serverless superiority is asserted.
"""
import sys,os,json,time,runpy,resource,argparse,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'worker'))
parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
if platform.system()!='Linux' or os.environ.get('STEPPE_REMOTE_EXECUTE')!='1' or os.environ.get('STEPPE_ALLOW_CPU'):
 raise SystemExit('Authorized remote Linux NVIDIA execution required')
import handler
from pod_benchmark import assess,fingerprint
rows=json.loads((ROOT/'data/banking77-evaluation.json').read_text());manifest=handler.load_manifest();reference=json.loads((ROOT/'evidence/milestone3/local-fp16.json').read_text())['payload']
out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
observations=[]
for i in range(4):
 cold=handler.MODEL is None;begin=time.perf_counter();folder=out/('run-'+str(i))
 sys.argv=['batch_cli.py','--input',str(ROOT/'data/banking77-evaluation.json'),'--out',str(folder)]
 runpy.run_path(str(ROOT/'worker/batch_cli.py'),run_name='__main__')
 elapsed=time.perf_counter()-begin;bundle=json.loads((folder/'receipt.json').read_text());payload=bundle['payload'];assert fingerprint(payload)==bundle['sha256']
 assert payload['resumed_completed_items']==0
 batches=payload['batch_measurements'];results=payload['results']
 normalized={'runtime':batches[0]['runtime'],'results':results,'input_tokens':sum(r['input_tokens'] for r in results),'output_tokens':sum(r['output_tokens'] for r in results),'handler_total_seconds':elapsed,'warm_inference_seconds':sum(b['warm_inference_seconds'] for b in batches)}
 quality=assess(normalized,rows,reference,manifest)
 record={'repetition':i,'phase':'process_cold' if cold else 'process_warm','wrapper_seconds':elapsed,'inference_seconds':normalized['warm_inference_seconds'],'quality':quality,'output':normalized,'receipt_sha256':bundle['sha256'],'peak_process_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}
 observations.append(record);(out/'observations.json').write_text(json.dumps(observations,sort_keys=True)+'\n');assert quality['accepted']
payload={'kind':'pod_existing_durable_cli_comparison','artifact_hash':manifest['artifact_hash'],'dataset_hash':manifest['dataset_hash'],'observations':observations,'actual_provider_cost_usd':None,'limitations':['Same GPU and frozen model/task; different code wrappers, same internal batch8','CLI uses32-item SQLite checkpoints; this is not the central planner or native Serverless queue','Shared setup/idle and lifetime provider costs are not fabricated per-method invoices','No production customer or Mongolia result']}
(out/'comparison.json').write_text(json.dumps({'payload':payload,'sha256':fingerprint(payload)},sort_keys=True)+'\n')
print(json.dumps({'comparison_completed':True,'repetitions':4,'accepted':all(o['quality']['accepted'] for o in observations)}))
