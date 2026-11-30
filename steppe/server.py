"""Loopback-only single-operator application. No hosted service or provider keys."""
import argparse,json,os,re,subprocess,threading,time,uuid
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from .engine import canonical,plan,digest,verify_receipt
from .llm import ROOT,assets,LLMEngine
BASE=ROOT/'artifacts/application'; DB=BASE/'engine.sqlite3'; DIST=ROOT/'ui/dist'
LOCK=threading.Lock(); PROCESS=None

def calibration():
 return json.loads((ROOT/'artifacts/llm-baseline/calibration.json').read_text())
def setup_contract(body):
 lock,rows,_,model=assets()
 accuracy=body.get('accuracy',.65); deadline=body.get('deadline_seconds',900); budget=body.get('budget_usd',0)
 if type(accuracy) not in (float,int) or not .5<=accuracy<=1 or type(deadline) not in (int,float) or not 30<=deadline<=3600 or type(budget) not in (int,float) or budget!=0: raise ValueError('Use quality 0.5–1, deadline 30–3600 seconds, and zero cloud budget')
 c={'id':'run-'+uuid.uuid4().hex[:12],'version':1,'workload':'text-classification','dataset_hash':digest(rows),'model_hash':digest(model),'config':model['config'],'output_format':'json-label-v1','min_accuracy':accuracy,'completion_fraction':.95,'budget_usd':0,'deadline_epoch':time.time()+deadline,'providers':['local'],'jurisdictions':['local-device-unattested'],'hardware':['apple-metal'],'software':['mlx'],'sensitivity':'public','retry_limit':0,'exceptions':[],'pricing':'zero external invoice; local electricity/hardware unknown'}
 p={'id':'local','jurisdiction':'local-device-unattested','hardware':'apple-metal','software':'mlx','authorized':True,'verified':True,'price_usd_hour':0,'interface':'in-process','evidence':'direct measured MLX calibration'}
 return c,rows,model,p

def run_view(e,run):
 r=dict(e.get(run)); r['contract']=json.loads(r['contract']); r.pop('model'); r['provider']=json.loads(r['provider'])
 r['counts']={row[0]:row[1] for row in e.db.execute('SELECT state,count(*) FROM work WHERE run=? GROUP BY state',(run,))}
 r['events']=[{**dict(row),'details':json.loads(row['details'])} for row in e.db.execute('SELECT seq,time,kind,details FROM events WHERE run=? ORDER BY seq DESC LIMIT 30',(run,))]
 receipt=BASE/run/'receipt.json'; r['receipt']=json.loads(receipt.read_text()) if receipt.exists() else None
 return r

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def send(self,value,status=200):
  raw=canonical(value).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(raw))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(raw)
 def allowed(self):
  host=self.headers.get('Host',''); origin=self.headers.get('Origin')
  return host in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}') and (origin is None or origin in ('http://'+host,))
 def do_GET(self):
  if not self.allowed(): self.send({'error':'Host or origin denied'},403); return
  try:
   if self.path=='/api/state':
    e=LLMEngine(DB)
    runs=[run_view(e,row[0]) for row in e.db.execute('SELECT id FROM runs ORDER BY rowid DESC')]; e.db.close()
    self.send({'runs':runs,'calibration':calibration(),'lock':assets()[0],'baseline':json.loads((ROOT/'artifacts/llm-baseline/receipt.json').read_text()),'reference_preparation':json.loads((ROOT/'evidence/milestone3/readiness.json').read_text()),'experiments':json.loads((ROOT/'evidence/milestone2/planning-experiments.json').read_text())['summary']}); return
   if self.path in ('/api/nvidia-receipt','/api/nvidia-report'):
    path=ROOT/'evidence/milestone3/nvidia-reference/compute-receipt.json' if self.path=='/api/nvidia-receipt' else ROOT/'reports/STEPPE-NVIDIA-Reference-Results.md'
    raw=path.read_bytes(); self.send_response(200); self.send_header('Content-Type','application/json' if path.suffix=='.json' else 'text/plain; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw); return
   if self.path in ('/api/reference-report','/api/pilot-proposal'):
    name='STEPPE-International-Reference-Baseline.pdf' if self.path=='/api/reference-report' else 'STEPPE-FIBO-One-GPU-Pilot-Proposal.pdf'
    raw=(ROOT/'reports'/name).read_bytes(); self.send_response(200); self.send_header('Content-Type','application/pdf'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw); return
   if self.path.startswith('/api/receipt/'):
    run=self.path.rsplit('/',1)[-1]
    if not re.fullmatch('run-[0-9a-f]{12}',run): raise ValueError('Invalid run ID')
    self.send(json.loads((BASE/run/'receipt.json').read_text())); return
   path=(DIST/(self.path.split('?')[0].lstrip('/') or 'index.html')).resolve()
   if not path.is_relative_to(DIST.resolve()): raise ValueError('Invalid path')
   if not path.exists(): path=DIST/'index.html'
   content=path.read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html' if path.suffix=='.html' else 'text/javascript' if path.suffix=='.js' else 'text/css'); self.send_header('Content-Length',str(len(content))); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(content)
  except (ValueError,FileNotFoundError) as error: self.send({'error':str(error)},400)
 def do_POST(self):
  global PROCESS
  if not self.allowed() or self.headers.get('Content-Type')!='application/json': self.send({'error':'Host, origin or content type denied'},403); return
  try:
   size=int(self.headers.get('Content-Length','0'))
   if not 0<size<4096: raise ValueError('Invalid request size')
   body=json.loads(self.rfile.read(size))
   if not isinstance(body,dict): raise ValueError('Expected a JSON object')
   e=LLMEngine(DB)
   try:
    if self.path in ('/api/preview','/api/contracts'):
     c,rows,model,p=setup_contract(body); delivery=plan(c,rows,p,calibration())
     if self.path=='/api/preview': self.send({'plan':delivery,'contract':c,'qualification':'Only local measured environment eligible; external prospects unverified'}); return
     run=e.submit(c,rows,model,p,calibration()); target=BASE/run; target.mkdir()
     for name,value in [('contract',c),('dataset',rows),('model',model)]: (target/(name+'.json')).write_text(canonical(value)+'\n')
     self.send(run_view(e,run),201); return
    run=body.get('run_id','')
    if not re.fullmatch('run-[0-9a-f]{12}',run): raise ValueError('Invalid run ID')
    if self.path=='/api/approve':
     with LOCK:
      if PROCESS is not None and PROCESS.poll() is None: raise ValueError('Another model run is active; concurrency limited to one')
      if time.time()>=json.loads(e.get(run)['contract'])['deadline_epoch']: raise ValueError('Contract deadline expired; create a new contract')
      e.approve(run)
      env={**os.environ,'HF_HUB_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false'}
      PROCESS=subprocess.Popen([str(ROOT/'.venv/bin/python'),'-m','steppe.appjob',run],cwd=ROOT,env=env)
     self.send(run_view(e,run)); return
    if self.path=='/api/cancel': e.cancel(run); self.send(run_view(e,run)); return
    raise ValueError('Unknown operation')
   finally: e.db.close()
  except (ValueError,KeyError,TypeError) as error: self.send({'error':str(error)},400)

def main():
 parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=8765); args=parser.parse_args()
 BASE.mkdir(parents=True,exist_ok=True); LLMEngine(DB).db.close()
 print(f'STEPPE local application: http://127.0.0.1:{args.port}',flush=True)
 server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
 try: server.serve_forever()
 except KeyboardInterrupt: pass
 finally: server.server_close()
if __name__=='__main__': main()
