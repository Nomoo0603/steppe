"""Operator-run offline Linux benchmark with durable per-item checkpoints.
The worker has no inbound service and receives no reference labels in inference.
"""
import argparse,json,sqlite3,time
from pathlib import Path
from handler import infer,validate,load_manifest,fingerprint
parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--out',required=True);args=parser.parse_args()
rows=json.loads(Path(args.input).read_text())
if not isinstance(rows,list) or not 1<=len(rows)<=10000 or len({r['id'] for r in rows})!=len(rows):raise ValueError('Invalid input manifest')
items=[validate({'id':r['id'],'text':r['text']}) for r in rows];manifest=load_manifest();out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
db=sqlite3.connect(out/'checkpoints.sqlite3');db.executescript('CREATE TABLE IF NOT EXISTS metadata(hash TEXT); CREATE TABLE IF NOT EXISTS results(id TEXT PRIMARY KEY,output TEXT);')
bound=fingerprint({'artifact':manifest['artifact_hash'],'inputs':items})
prior=db.execute('SELECT hash FROM metadata').fetchone()
if prior and prior[0]!=bound:raise ValueError('Checkpoint belongs to a different artifact or input')
if not prior:
 with db:db.execute('INSERT INTO metadata VALUES(?)',(bound,))
completed={r[0] for r in db.execute('SELECT id FROM results')};pending=[r for r in items if r['id'] not in completed];start=time.perf_counter();batches=[]
for offset in range(0,len(pending),32):
 output=infer(pending[offset:offset+32]);batches.append({k:v for k,v in output.items() if k!='results'})
 with db:
  for result in output['results']:db.execute('INSERT OR IGNORE INTO results VALUES(?,?)',(result['id'],json.dumps(result,sort_keys=True)))
results=[json.loads(r[0]) for r in db.execute('SELECT output FROM results ORDER BY rowid')]
payload={'kind':'operator_authorized_partner_execution','artifact_hash':manifest['artifact_hash'],'input_hash':bound,'result_count':len(results),'resumed_completed_items':len(completed),'new_work_seconds':time.perf_counter()-start,'results':results,'batch_measurements':batches,'actual_provider_cost_usd':None,'cost_status':'requires owner-provided usage/invoice; not zero','limitations':['Run on a real NVIDIA device before claiming GPU performance','No customer data or external network required','Checkpoint resume excludes already durable outputs; in-flight batch may need rerun']}
(out/'receipt.json').write_text(json.dumps({'payload':payload,'sha256':fingerprint(payload)},sort_keys=True)+'\n');db.close();print(json.dumps({k:v for k,v in payload.items() if k not in ('results','batch_measurements')},indent=2))
