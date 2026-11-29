"""Bounded Runpod experiment lifecycle. Default is preparation, never spending.
Management API .io and execution API .ai are intentionally separate.
"""
import argparse,json,math,os,re,signal,subprocess,sys,time,urllib.request,urllib.error
from datetime import datetime,timezone,timedelta
from decimal import Decimal,ROUND_CEILING
from pathlib import Path
from .engine import canonical,digest,now
from .runpod import RunpodAdapter,trusted_tls_context
from .llm import ROOT

class APIError(RuntimeError):
 def __init__(self,status): self.status=status;super().__init__('Runpod HTTP '+str(status))

class Management:
 def __init__(self,token,transport=None):self.token=token;self.transport=transport or self._http
 def _http(self,method,path,body=None):
  request=urllib.request.Request('https://api.runpod.io/v2'+path,method=method,data=canonical(body).encode() if body is not None else None,headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
  try:
   with urllib.request.urlopen(request,timeout=20,context=trusted_tls_context()) as r:
    data=r.read();return json.loads(data) if data else None
  except urllib.error.HTTPError as e:raise APIError(e.code) from None
 def call(self,method,path,body=None):return self.transport(method,path,body)

def endpoint_path(endpoint):
 if not re.fullmatch('[A-Za-z0-9_-]{1,100}',endpoint):raise ValueError('Invalid endpoint ID')
 return '/serverless/'+endpoint

def validate_permit(p,clock=time.time):
 if p.get('approved') is not True or not p.get('approval_reference') or p.get('delete_dedicated_endpoint') is not True:raise PermissionError('Explicit experiment and dedicated-endpoint deletion approval required')
 if type(p.get('budget_micro')) is not int or not 0<p['budget_micro']<=1_500_000:raise PermissionError('Approve at most $1.50 per method; three method reservations stay below the $5 experiment ceiling')
 if not clock()<p.get('expires_epoch',0)<=clock()+900:raise ValueError('Permit expired or beyond15 minutes')
 if not re.fullmatch('.+@sha256:[0-9a-f]{64}',p.get('image','')):raise ValueError('Immutable registry image digest required')
 if type(p.get('max_hourly_micro')) is not int or not 0<p['max_hourly_micro']<=600000 or not p.get('billing_overrun_acknowledged'):raise PermissionError('Rate ceiling and provider-overrun acknowledgment required')
 endpoint_path(p.get('endpoint_id',''))

def validate_endpoint(p,description):
 if description.get('id')!=p['endpoint_id'] or description.get('name')!=p['endpoint_name'] or description.get('image')!=p['image']:raise ValueError('Endpoint identity/image differs from approved dedicated resource')
 workers=description.get('workers',{})
 if workers.get('min')!=0 or workers.get('max')!=1 or not 0<=workers.get('idleTimeout',999)<=5:raise ValueError('Worker billing controls absent')
 if not 5000<=description.get('timeout',0)<=120000:raise ValueError('Enforce job timeout of at most120 seconds')
 if description.get('type')!='QUEUE' or description.get('gpu',{}).get('count')!=1:raise ValueError('One-GPU native queue required')
 if not p.get('allowed_gpu_pools') or description.get('gpu',{}).get('pools')!=p['allowed_gpu_pools']:raise ValueError('GPU pool must match the explicit live quote')
 if description.get('ports') or description.get('networkVolumes') or any(description.get('mounts',{}).values()):raise ValueError('No public ports or persistent/network/global storage allowed')
 if type(description.get('disk')) is not int or not 1<=description['disk']<=20:raise ValueError('Ephemeral disk must be bounded at20GB')
 # Actual quoted price is a dated user/provider quote in the permit, never inferred from an advertisement.
 if not p.get('quote_timestamp') or p.get('quoted_hourly_micro') is None or not 0<p['quoted_hourly_micro']<=p['max_hourly_micro']:raise ValueError('Current actual quote within ceiling required')
 return True

def cleanup(client,permit,out,*,attempts=6,sleep=time.sleep):
 """Only the explicitly owned dedicated endpoint; never delete account-wide resources."""
 if permit.get('approved') is not True or permit.get('delete_dedicated_endpoint') is not True:raise PermissionError('Dedicated endpoint cleanup not authorized')
 path=endpoint_path(permit['endpoint_id']);evidence={'endpoint_id':permit['endpoint_id'],'started':now(),'verified_absent':False,'persistent_storage':'prohibited by preflight; none created by runner','errors':[]}
 # An ID alone never authorizes deletion of an unrelated pre-existing endpoint.
 try:
  current=client.call('GET',path)
  if current.get('id')!=permit['endpoint_id'] or current.get('name')!=permit['endpoint_name'] or current.get('image')!=permit['image']:
   evidence['errors'].append('Resource ownership/identity mismatch; deletion denied')
   atomic_json(Path(out)/'cleanup.json',evidence);return evidence
 except APIError as error:
  if error.status!=404:
   evidence['errors'].append(str(error));atomic_json(Path(out)/'cleanup.json',evidence);return evidence
 except Exception as error:
  evidence['errors'].append(type(error).__name__);atomic_json(Path(out)/'cleanup.json',evidence);return evidence
 for _ in range(attempts):
  try:client.call('DELETE',path)
  except APIError as error:
   if error.status!=404:evidence['errors'].append(str(error))
  except Exception as error:evidence['errors'].append(type(error).__name__)
  try:client.call('GET',path)
  except APIError as error:
   if error.status==404:
    try:
     state=client.call('GET',path+'/workers')
     if state.get('summary',{}).get('total')==0 and state.get('workers')==[]:evidence['verified_absent']=True
    except APIError as workers_error:
     evidence['verified_absent']=workers_error.status==404
    except Exception as e:evidence['errors'].append(type(e).__name__)
   else:evidence['errors'].append(str(error))
  except Exception as error:evidence['errors'].append(type(error).__name__)
  if evidence['verified_absent']:break
  sleep(2)
 evidence['finished']=now();evidence['billing_finality']='pending usage reconciliation; deletion is not a final invoice'
 Path(out).mkdir(parents=True,exist_ok=True);atomic_json(Path(out)/'cleanup.json',evidence)
 return evidence

def atomic_json(path,value):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);temp=path.with_suffix(path.suffix+'.tmp-'+str(os.getpid()));temp.write_text(canonical(value)+'\n');temp.replace(path)

def validate_results(output,rows,artifact):
 if not isinstance(output,dict) or output.get('runtime',{}).get('artifact_hash')!=artifact or output['runtime'].get('device')!='cuda':raise ValueError('Not a measured matching-artifact NVIDIA result')
 results=output.get('results',[]);expected={r['id']:r for r in rows}
 if output['runtime'].get('precision')!='float16' or not output['runtime'].get('gpu') or not output['runtime'].get('cuda_runtime'):raise ValueError('Missing CUDA/precision evidence')
 if len(results)!=len(expected) or len({r['id'] for r in results})!=len(results) or {r['id'] for r in results}!=set(expected):raise ValueError('Missing, duplicate or unexpected output IDs')
 labels=json.loads((ROOT/'data/shared-model-lock.json').read_text())['labels']
 for r in results:
  if r['label'] is not None and r['label'] not in labels:raise ValueError('Invalid label schema')
  if r['label'] is not None and (r['raw'].strip() not in ('1','2','3','4') or labels[int(r['raw'].strip())-1]!=r['label']):raise ValueError('Raw/label mismatch')
  if any(type(r.get(k)) is not int or r[k]<0 for k in ('input_tokens','output_tokens')):raise ValueError('Invalid token measurement')
 if output.get('input_tokens')!=sum(r['input_tokens'] for r in results) or output.get('output_tokens')!=sum(r['output_tokens'] for r in results):raise ValueError('Token totals do not reconcile')
 for key in ('warm_inference_seconds','handler_total_seconds'):
  if type(output.get(key)) not in (int,float) or not math.isfinite(output[key]) or output[key]<0:raise ValueError('Invalid measurement boundary')
 return results

def actual_billing(response,endpoint):
 """Dedicated endpoint totals only. Empty or malformed usage remains unknown, never $0."""
 if not isinstance(response,dict) or not response.get('records'):return None
 records=response['records'];total=Decimal(0)
 for r in records:
  if r.get('serverlessId')!=endpoint:raise ValueError('Billing scope mismatch')
  amount=Decimal(str(r['totalAmount']))
  if not amount.is_finite() or amount<0:raise ValueError('Invalid actual usage')
  total+=amount
 return int((total*1_000_000).to_integral_value(rounding=ROUND_CEILING))

def run_method(permit,out,*,management=None,adapter=None,sleep=time.sleep,clock=time.time):
 """One method per disposable endpoint avoids fabricated per-request invoice attribution."""
 validate_permit(permit,clock);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 if (out/'receipt.json').exists():raise ValueError('Completed experiment evidence is immutable')
 client=management or Management(os.environ['RUNPOD_API_KEY']);path=endpoint_path(permit['endpoint_id'])
 description=client.call('GET',path);validate_endpoint(permit,description)
 atomic_json(out/'endpoint-preflight.json',{**description,'env':{'redacted_keys':sorted(description.get('env',{}))}})
 manifest=json.loads((ROOT/'data/shared-model-lock.json').read_text());rows=json.loads((ROOT/'data/banking77-evaluation.json').read_text())
 if permit.get('artifact_hash')!=manifest['artifact_hash']:raise ValueError('Approved model artifact differs')
 if permit.get('method') not in ('direct_transformers','native_runpod_queue','steppe_contract'):raise ValueError('Unknown comparison method')
 # Freeze dataset, contract and method before the first paid submission.
 contract={'version':1,'dataset_hash':digest(rows),'artifact_hash':manifest['artifact_hash'],'min_accuracy':.65,'min_valid_fraction':.95,'deadline_epoch':permit['expires_epoch'],'max_external_micro':permit['budget_micro'],'method':permit['method']}
 atomic_json(out/'contract.json',contract);atomic_json(out/'permit.json',permit)
 runner=adapter or RunpodAdapter(permit['endpoint_id'],os.environ['RUNPOD_API_KEY'],out/'jobs.sqlite3',budget_micro=permit['budget_micro'],permit_live=True,overrun_ack=True)
 started=now();start=clock();observations=[];error=None;cleanup_evidence=None
 try:
  for repetition in range(4): # one cold + three warm runs; same batch size for every method
   all_results=[];job_evidence=[];began=clock()
   chunks=[rows] if permit['method']=='direct_transformers' else [rows[i:i+32] for i in range(0,len(rows),32)]
   for index,chunk in enumerate(chunks):
    if clock()>=permit['expires_epoch']:raise TimeoutError('Experiment wall clock exhausted')
    if permit['method']=='steppe_contract' and observations:
     # Use observed worst elapsed run to reject an infeasible remainder. No competing optimizer.
     from .planner import Contract,Provider,solve
     rate=len(rows)/max(o['client_seconds'] for o in observations)
     remaining=sum(len(c) for c in chunks[index:])
     estimate=solve(Contract(remaining,permit['budget_micro'],permit['expires_epoch']-clock(),max_workers=1,min_quality=0,jurisdictions=('authorized-reference',),hardware='nvidia',software='transformers',model=manifest['artifact_hash'],chunk_sizes=(32,)),[Provider('runpod',rate,permit['quoted_hourly_micro'],quality=1,evidence='measured',slowdown_bound=2,jurisdiction='authorized-reference',hardware='nvidia',software='transformers',model=manifest['artifact_hash'])])
     if not estimate['feasible']:raise TimeoutError('Contract-aware remaining plan infeasible')
    payload={'items':[{'id':r['id'],'text':r['text']} for r in chunk],'artifact_hash':manifest['artifact_hash'],'batch_size':8}
    # Reserve all potential billable time until the approved method deadline.
    # Prior reservations remain until invoice reconciliation; allocate budget across at most16 jobs.
    per_job_bound=permit['budget_micro']//(4*len(chunks))
    if permit['expires_epoch']-clock()<125:raise TimeoutError('Insufficient remaining time for one bounded job and cleanup')
    job=runner.submit(f"{contract['method']}-{repetition}-{index}",payload,per_job_bound,timeout_ms=120000,ttl_ms=min(900000,int((permit['expires_epoch']-clock())*1000)))
    while True:
     status=runner.status(job);atomic_json(out/f'job-{repetition}-{index}.json',status)
     if status['status']=='COMPLETED':break
     if status['status'] in ('FAILED','TIMED_OUT','CANCELLED'):raise RuntimeError('Provider job '+status['status'])
     if clock()>=permit['expires_epoch']:runner.cancel(job);raise TimeoutError('Job polling deadline')
     sleep(1)
    result=validate_results(status.get('output'),chunk,manifest['artifact_hash']);all_results.extend(result)
    job_evidence.append({'id':job,'runtime':status['output']['runtime'],'cold_start_in_handler':status['output'].get('cold_start_in_handler'),'handler_seconds':status['output']['handler_total_seconds'],'warm_inference_seconds':status['output']['warm_inference_seconds'],'provider_delay_ms':status.get('delayTime'),'provider_execution_ms':status.get('executionTime')})
   if len({r['id'] for r in all_results})!=len(rows):raise ValueError('Duplicate/missing accepted results across chunks')
   accuracy=sum(r['label']==next(x['label'] for x in rows if x['id']==r['id']) for r in all_results)/len(rows)
   valid=sum(r['label'] is not None for r in all_results)/len(rows)
   local=json.loads((ROOT/'evidence/milestone3/local-fp16.json').read_text())['payload'];reference={r['id']:r['label'] for r in local['results']}
   disagreement=sum(r['label']!=reference[r['id']] for r in all_results)/len(rows)
   accepted=accuracy>=.65 and valid>=.95 and abs(accuracy-local['accuracy'])<=.03 and disagreement<=.05
   observation={'phase':'cold' if repetition==0 else 'warm','client_seconds':clock()-began,'accuracy':accuracy,'valid_fraction':valid,'disagreement_vs_local_fp16':disagreement,'accepted':accepted,'outputs':all_results,'jobs':job_evidence}
   observations.append(observation);atomic_json(out/'observations.json',observations)
   if not accepted:raise ValueError('Quality/equivalence failed; no further paid runs')
 except BaseException as failure:error=type(failure).__name__+': '+str(failure)[:300]
 finally:
  cleanup_evidence=cleanup(client,permit,out,sleep=sleep)
  try:
   # Dedicated endpoint: all lifetime usage, not only a potentially truncated time bucket.
   usage=client.call('GET','/billing/serverless?serverlessId='+permit['endpoint_id']+'&bucketSize=hour&lastN=24')
   atomic_json(out/'provider-usage.json',usage);incurred=actual_billing(usage,permit['endpoint_id'])
  except Exception:incurred=None;usage=None
  payload={'version':3,'kind':'external_nvidia_experiment','contract':contract,'contract_hash':digest(contract),'started':started,'finished':now(),'client_total_seconds':clock()-start,'observations':observations,'error':error,'cleanup':cleanup_evidence,'estimated_compute_micro':math.ceil((clock()-start)*permit['quoted_hourly_micro']/3600),'estimated_storage_micro':None,'actual_reported_usage_micro':incurred,'billing_final':False,'known_limitations':['Usage may lag; actual_reported_usage is not a settled invoice','All dedicated endpoint startup, idle, compute and disk usage belongs to this method; no invented per-request billing','Cleanup verifies this dedicated endpoint only; unrelated account resources are untouched','No natural failure/reliability claim from this small controlled experiment'],'technical_accepted':error is None and len(observations)==4 and all(o['accepted'] for o in observations) and cleanup_evidence['verified_absent'],'commercial_acceptance':None,'accepted':False if error else None}
  atomic_json(out/'receipt.json',{'payload':payload,'sha256':digest(payload)})
  if usage is not None:
   payload['provider_usage_hash']=digest(usage)
   atomic_json(out/'receipt.json',{'payload':payload,'sha256':digest(payload)})
  if adapter is None:runner.db.close()
 return payload

def verify_method_bundle(directory):
 """Reconcile independent output/cost evidence without contacting the provider."""
 try:
  directory=Path(directory);receipt=json.loads((directory/'receipt.json').read_text());p=receipt['payload'];c=p['contract']
  if digest(p)!=receipt['sha256'] or digest(c)!=p['contract_hash']:return False
  rows=json.loads((ROOT/'data/banking77-evaluation.json').read_text());truth={r['id']:r['label'] for r in rows}
  if digest(rows)!=c['dataset_hash']:return False
  for o in p['observations']:
   if len(o['outputs'])!=len(rows) or len({r['id'] for r in o['outputs']})!=len(rows):return False
   accuracy=sum(r['label']==truth[r['id']] for r in o['outputs'])/len(rows)
   if accuracy!=o['accuracy']:return False
   if any(j['runtime']['device']!='cuda' or j['runtime']['artifact_hash']!=c['artifact_hash'] for j in o['jobs']):return False
  if p['actual_reported_usage_micro'] is not None:
   usage=json.loads((directory/'provider-usage.json').read_text())
   if digest(usage)!=p['provider_usage_hash'] or actual_billing(usage,p['cleanup']['endpoint_id'])!=p['actual_reported_usage_micro']:return False
  return p['commercial_acceptance'] is None and p['billing_final'] is False
 except (OSError,ValueError,TypeError,KeyError):return False

def watch(permit,out,parent):
 client=Management(os.environ['RUNPOD_API_KEY'])
 while time.time()<permit['expires_epoch']:
  if (Path(out)/'cleanup.json').exists() and json.loads((Path(out)/'cleanup.json').read_text()).get('verified_absent'):return
  try:os.kill(parent,0)
  except ProcessLookupError:break
  time.sleep(2)
 cleanup(client,permit,out)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('operation',choices=['prepare','run','cleanup','watch']);parser.add_argument('--permit',default='docs/milestone3/permit-template.json');parser.add_argument('--out',default='artifacts/pilot');parser.add_argument('--parent',type=int);args=parser.parse_args()
 p=json.loads(Path(args.permit).read_text())
 if args.operation=='prepare':print(json.dumps({'authorized':False,'spend_now':0,'required':['explicit $5 approval','scoped Runpod API key in environment','private immutable image reference','dedicated endpoint IDs and deletion consent','current quote <=$0.60/hour'],'permit_template':p},indent=2));return
 if args.operation=='cleanup':print(cleanup(Management(os.environ['RUNPOD_API_KEY']),p,args.out));return
 validate_permit(p)
 if args.operation=='watch':watch(p,args.out,args.parent);return
 validate_endpoint(p,Management(os.environ['RUNPOD_API_KEY']).call('GET',endpoint_path(p['endpoint_id'])))
 Path(args.out).mkdir(parents=True,exist_ok=True)
 with (Path(args.out)/'watchdog.log').open('ab') as log:
  subprocess.Popen([sys.executable,'-m','steppe.pilot','watch','--permit',str(Path(args.permit).resolve()),'--out',str(Path(args.out).resolve()),'--parent',str(os.getpid())],start_new_session=True,stdout=log,stderr=log)
 def interrupted(*_):raise KeyboardInterrupt('Operator signal; cleanup follows')
 signal.signal(signal.SIGTERM,interrupted)
 print(json.dumps(run_method(p,args.out),indent=2))
if __name__=='__main__':main()
