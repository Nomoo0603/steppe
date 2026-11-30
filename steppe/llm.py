"""Pinned local MLX adapter and durable LLM experiment; imported lazily."""
import json,resource,time,sys,platform
from pathlib import Path
from .engine import Engine,canonical,digest,now,verify_receipt,peak_windows
from .planner import Contract,Provider,solve
ROOT=Path(__file__).resolve().parents[1]
PROMPT='Classify the request. Choose exactly one number. 1 = card_arrival: delivery of a new card has not arrived. 2 = cash_withdrawal_charge: a fee charged for withdrawing cash at an ATM. 3 = lost_or_stolen_card: a previously received physical card is lost or stolen. 4 = card_payment_wrong_exchange_rate: incorrect currency conversion exchange rate for a card payment. Reply with ONLY the number 1, 2, 3 or 4. Request: '
LABELS=['card_arrival','cash_withdrawal_charge','lost_or_stolen_card','card_payment_wrong_exchange_rate']

class MLXAdapter:
 def __init__(self, model_path=None):
  import mlx.core as mx
  from mlx_lm import load
  from mlx_lm.sample_utils import make_sampler
  self.mx=mx; self.sampler=make_sampler(temp=0)
  start=time.perf_counter()
  self.model,self.tokenizer=load(str(model_path or ROOT/'data/models/qwen'),tokenizer_config={'trust_remote_code':False})
  # Force weight realization for a meaningful load timing.
  mx.eval(self.model.parameters()); self.cold_seconds=time.perf_counter()-start
 def predict(self,text):
  from mlx_lm import stream_generate
  prompt=self.tokenizer.apply_chat_template([{'role':'user','content':PROMPT+text}],tokenize=False,add_generation_prompt=True)
  started=time.perf_counter(); last=None; raw=''
  for last in stream_generate(self.model,self.tokenizer,prompt=prompt,max_tokens=4,sampler=self.sampler): raw+=last.text
  elapsed=time.perf_counter()-started
  code=raw.strip()
  label=LABELS[int(code)-1] if code in ('1','2','3','4') else None
  return {'label':label,'raw':raw,'seconds':elapsed,'input_tokens':len(self.tokenizer.encode(prompt)),
          'output_tokens':last.generation_tokens if last else 0,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
          'mlx_peak_bytes':self.mx.get_peak_memory()}

def assets():
 lock=json.loads((ROOT/'data/llm-lock.json').read_text())
 rows=json.loads((ROOT/'data/banking77-evaluation.json').read_text())
 calibration=json.loads((ROOT/'data/banking77-calibration.json').read_text())
 if digest(rows)!=lock['evaluation_hash'] or digest(calibration)!=lock['calibration_hash']: raise ValueError('Dataset lock mismatch')
 model={'type':'mlx-llm','id':lock['model'],'revision':lock['revision'],'tokenizer_revision':lock['tokenizer_revision'],
        'config':lock['configuration'],'prompt':PROMPT,'files':json.loads((ROOT/'data/model-files.json').read_text()),
        'counts':{label:{} for label in lock['labels']}}
 return lock,rows,calibration,model

def check_weights(model):
 import hashlib
 for filename,expected in model['files'].items():
  path=ROOT/'data/models/qwen'/filename
  if path.resolve().parent!= (ROOT/'data/models/qwen').resolve(): raise ValueError('Nested model file not permitted')
  if hashlib.sha256(path.read_bytes()).hexdigest()!=expected: raise ValueError('Model file integrity failure')

class LLMEngine(Engine):
 def __init__(self,path,adapter=None):
  super().__init__(path); self.adapter=adapter
  self.db.execute('CREATE TABLE IF NOT EXISTS metrics(run TEXT,id TEXT,attempt INTEGER,data TEXT,PRIMARY KEY(run,id,attempt))')
 def execute(self,run,crash_after=None,grid_signal=None):
  if self.adapter is None: raise ValueError('Real adapter required')
  if self.get(run)['state']=='approved':
   with self.db: self.transition(run,'running')
  if self.get(run)['state']!='running': raise ValueError('Approval or running state required')
  c=json.loads(self.get(run)['contract']); count=0
  while True:
   # Replan unfinished work using observed throughput, not a fabricated progress curve.
   remaining=self.db.execute("SELECT count(*) FROM work WHERE run=? AND state IN ('pending','retry')",(run,)).fetchone()[0]
   if remaining:
    observed=[json.loads(r[0])['seconds'] for r in self.db.execute('SELECT data FROM metrics WHERE run=?',(run,))]
    base=json.loads(self.db.execute("SELECT details FROM events WHERE run=? AND kind='submitted' ORDER BY seq LIMIT 1",(run,)).fetchone()[0])['calibration']
    bound=max(observed[-20:] or [1/base['items_per_second']])*2
    blackouts,resume=peak_windows(c,time.time())
    plan=solve(Contract(remaining,0,max(c['deadline_epoch']-time.time(),1e-6),min_quality=0,max_workers=1,retries=c['retry_limit'],jurisdictions=('local-device-unattested',),hardware='apple-metal',software='mlx',model=c['model_hash'],chunk_sizes=(1,),blackouts=blackouts,resume_seconds=resume),[Provider('local',1/bound,0,capacity=1,quality=1,jurisdiction='local-device-unattested',hardware='apple-metal',software='mlx',model=c['model_hash'],evidence='measured')])
    if count%10==0:
     with self.db: self.event(run,'replan',{'remaining':remaining,'plan':plan,'source':'observed max of last 20 x2; quality evaluated at final verification'})
    if not plan['feasible']:
     with self.db: self.event(run,'circuit_breaker',plan); self.transition(run,'failed')
     return
   if not self.grid_gate(run,grid_signal): return
   job=self.lease(run,seconds=120)
   if job is None: break
   row,token=job
   start=time.perf_counter()
   try: data=self.adapter.predict(json.loads(row['input'])['text'])
   except Exception as error: data={'label':None,'raw':'','seconds':time.perf_counter()-start,'error':type(error).__name__,'input_tokens':0,'output_tokens':0}
   with self.db:
    attempt=self.db.execute('SELECT attempts FROM work WHERE run=? AND id=?',(run,row['id'])).fetchone()[0]
    self.db.execute('INSERT OR IGNORE INTO metrics VALUES(?,?,?,?)',(run,row['id'],attempt,canonical(data)))
   self.ingest(run,row['id'],token,{'id':row['id'],'label':data['label']},data['seconds'])
   count+=1
   if count%10==0: print(f'{run}: {count} new actual inferences',flush=True)
   if crash_after==count: raise InterruptedError('Explicit synthetic interruption after actual inference/checkpoint')
  # The base verifier handles terminal quality/completeness and observations without executing more work.
  if self.get(run)['state']=='running': super().execute(run)
 def receipt(self,run):
  r=super().receipt(run); p=r['payload']; metrics=[{'id':row['id'],'attempt':row['attempt'],**json.loads(row['data'])} for row in self.db.execute('SELECT * FROM metrics WHERE run=? ORDER BY rowid',(run,))]
  p['version']=2; p['inference_metrics']=metrics
  p['input_tokens']=sum(r['input_tokens'] for r in metrics); p['output_tokens']=sum(r['output_tokens'] for r in metrics)
  p['invalid_output_rate']=sum(r.get('label') not in json.loads(self.get(run)['model'])['counts'] for r in metrics)/max(len(metrics),1)
  p['end_to_end_seconds']=(__import__('datetime').datetime.fromisoformat(p['finished'])-__import__('datetime').datetime.fromisoformat(p['started'])).total_seconds()
  p['peak_rss_bytes']=max((r.get('peak_rss_bytes',0) for r in metrics),default=0)
  p['model_manifest']=json.loads(self.get(run)['model'])
  p['limitations']=['Local Apple M2 MLX 4-bit language model; not NVIDIA benchmark','100 selected Banking77 test examples across four named intents; no local tuning; possible pretraining contamination','Zero external invoice charges; local electricity/hardware cost unmeasured','Scenario bounds are not statistical guarantees','Unsigned hashes establish recorded integrity, not remote computation authenticity']
  return {'payload':p,'sha256':digest(p)}

def run_benchmark(out):
 out=Path(out); out.mkdir(parents=True,exist_ok=True)
 lock,rows,calrows,model=assets(); check_weights(model)
 adapter=MLXAdapter(); db=out/'engine.sqlite3'; e=LLMEngine(db,adapter)
 existing=e.db.execute('SELECT id FROM runs').fetchone()
 if existing: run=existing['id']
 else:
  start=time.perf_counter(); results=[adapter.predict(row['text']) for row in calrows]
  cal={'timestamp':now(),'model_hash':digest(model),'dataset_hash':digest(calrows),'config':model['config'],'sample_count':len(results),
       'startup_seconds':adapter.cold_seconds,'warm_seconds':sum(r['seconds'] for r in results),'items_per_second':len(results)/sum(r['seconds'] for r in results),
       'accuracy':sum(r['label']==row['label'] for r,row in zip(results,calrows))/len(results),'raw':results}
  (out/'calibration.json').write_text(canonical(cal)+'\n')
  c={'id':'llm-'+out.name,'version':1,'workload':'text-classification','dataset_hash':digest(rows),'model_hash':digest(model),'config':model['config'],'output_format':'json-label-v1','min_accuracy':lock['acceptance']['accuracy'],'completion_fraction':lock['acceptance']['valid_fraction'],'budget_usd':0,'deadline_epoch':time.time()+1800,'providers':['local'],'jurisdictions':['local-device-unattested'],'hardware':['apple-metal'],'software':['mlx'],'sensitivity':'public','retry_limit':0,'exceptions':[],'pricing':'zero external invoice; electricity/hardware unknown'}
  provider={'id':'local','jurisdiction':'local-device-unattested','hardware':'apple-metal','software':'mlx','authorized':True,'verified':True,'price_usd_hour':0,'interface':'in-process','evidence':'direct calibration on this device'}
  run=e.submit(c,rows,model,provider,cal)
  for name,value in [('contract',c),('dataset',rows),('model',model)]: (out/(name+'.json')).write_text(canonical(value)+'\n')
  e.approve(run)
 start=time.perf_counter()
 try: e.execute(run,crash_after=30)
 except InterruptedError:
  e.db.close(); recovery=time.perf_counter(); e=LLMEngine(db,adapter)
  with e.db: e.event(run,'recovered',{'kind':'synthetic checkpoint interruption','seconds':time.perf_counter()-recovery,'reexecuted_accepted_items':0})
  e.execute(run)
 if e.get(run)['state'] in ('completed','failed','canceled'):
  receipt=e.receipt(run)
  if not verify_receipt(receipt): raise ValueError('Receipt integrity/reconciliation failed')
  (out/'receipt.json').write_text(canonical(receipt)+'\n'); (out/'outputs.json').write_text(canonical(receipt['payload']['outputs'])+'\n')
  print(json.dumps({k:receipt['payload'][k] for k in ['state','accuracy','accepted_count','invalid_output_rate','end_to_end_seconds','input_tokens','output_tokens','peak_rss_bytes']},indent=2))
 e.db.close()
if __name__=='__main__': run_benchmark(sys.argv[1] if len(sys.argv)>1 else ROOT/'artifacts/llm-baseline')


def verify_llm_bundle(directory):
 """Independent reconciliation of a saved LLM bundle; no LLM judge or remote claim."""
 try:
  directory=Path(directory); receipt=json.loads((directory/'receipt.json').read_text()); p=receipt['payload']
  rows=json.loads((directory/'dataset.json').read_text()); model=json.loads((directory/'model.json').read_text())
  if not verify_receipt(receipt) or digest(rows)!=p['dataset_hash'] or digest(model)!=p['model_hash']: return False
  source={r['id']:r for r in rows}; outputs=p['outputs']; metrics=p['inference_metrics']
  if any(set(o)!= {'id','label'} or o['id'] not in source or o['label'] not in model['counts'] for o in outputs): return False
  accuracy=sum(o['label']==source[o['id']]['label'] for o in outputs)/max(len(outputs),1)
  if accuracy!=p['accuracy'] or len(rows)-len(outputs)!=p['rejected_count']: return False
  if sum(m['input_tokens'] for m in metrics)!=p['input_tokens'] or sum(m['output_tokens'] for m in metrics)!=p['output_tokens']: return False
  if len({(m['id'],m['attempt']) for m in metrics})!=len(metrics): return False
  for o in outputs:
   matching=[m for m in metrics if m['id']==o['id'] and m['label']==o['label']]
   if not matching: return False
   m=matching[-1];code=m['raw'].strip()
   if code not in ('1','2','3','4') or LABELS[int(code)-1]!=o['label']: return False
  c=p['contract']; decision=(accuracy>=c['min_accuracy'] and len(outputs)/len(rows)>=c['completion_fraction'] and __import__('datetime').datetime.fromisoformat(p['finished']).timestamp()<=c['deadline_epoch'])
  return p['accepted']==(p['state']=='completed') and (not p['accepted'] or decision)
 except (OSError,ValueError,KeyError,TypeError,ZeroDivisionError): return False
