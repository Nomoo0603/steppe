"""Runpod async job adapter. Disabled unless a separately approved live permit is supplied.
No provisioning, automatic POST retry, credentials in files, or paid calls in tests.
"""
import json,re,sqlite3,urllib.request,urllib.error,ssl
from .engine import canonical,digest
class AmbiguousSubmission(RuntimeError): pass
def trusted_tls_context():
 try:
  import truststore
  return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
 except ImportError:
  return ssl.create_default_context()
class RunpodAdapter:
 def __init__(self,endpoint,token,db,*,budget_micro=0,permit_live=False,overrun_ack=False,transport=None):
  if not re.fullmatch('[A-Za-z0-9_-]{1,100}',endpoint): raise ValueError('Invalid endpoint')
  self.base='https://api.runpod.ai/v2/'+endpoint; self.token=token; self.budget=budget_micro
  self.live=permit_live; self.ack=overrun_ack; self.transport=transport or self._http
  self.db=sqlite3.connect(db)
  self.db.execute('CREATE TABLE IF NOT EXISTS remote_jobs(work_id TEXT PRIMARY KEY,job TEXT,state TEXT,reserved INTEGER,incurred INTEGER DEFAULT 0,uncertain INTEGER DEFAULT 0)');self.db.commit()
  if 'payload_hash' not in [r[1] for r in self.db.execute('PRAGMA table_info(remote_jobs)')]:
   self.db.execute('ALTER TABLE remote_jobs ADD COLUMN payload_hash TEXT'); self.db.commit()
 def _http(self,method,path,body):
  if not self.live or not self.ack or self.budget<=0: raise PermissionError('External spend not authorized; provider cannot guarantee a hard total spending cap')
  request=urllib.request.Request(self.base+path,data=canonical(body).encode() if body is not None else None,method=method,headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'})
  with urllib.request.urlopen(request,timeout=30,context=trusted_tls_context()) as response: return json.load(response)
 def submit(self,work_id,payload,bound_micro,timeout_ms=60000,ttl_ms=None):
  if not self.live or not self.ack or self.budget<=0: raise PermissionError('Explicit nonzero budget and billing-overrun acknowledgment required')
  if type(bound_micro) is not int or bound_micro<=0 or not 5000<=timeout_ms<=600000: raise ValueError('Invalid conservative reservation or timeout')
  ttl_ms = timeout_ms+60000 if ttl_ms is None else ttl_ms
  if type(ttl_ms) is not int or not max(10000,timeout_ms)<=ttl_ms<=900000: raise ValueError('Invalid queue/init lifetime bound')
  if not isinstance(payload,dict) or len(canonical(payload))>100000: raise ValueError('Invalid worker input')
  with self.db:
   self.db.execute('BEGIN IMMEDIATE')
   existing=self.db.execute('SELECT job,state,payload_hash FROM remote_jobs WHERE work_id=?',(work_id,)).fetchone()
   if existing:
    if existing[2]!=digest(payload): raise ValueError('Stable work ID reused with different input')
    if existing[0]: return existing[0]
    raise AmbiguousSubmission('Already submitted or uncertain: reconcile, never blindly retry')
   used=self.db.execute('SELECT coalesce(sum(reserved+incurred+uncertain),0) FROM remote_jobs').fetchone()[0]
   if used+bound_micro>self.budget: raise ValueError('Budget circuit breaker')
   self.db.execute('INSERT INTO remote_jobs(work_id,state,reserved,payload_hash) VALUES(?,?,?,?)',(work_id,'submitting',bound_micro,digest(payload)))
  try:
   result=self.transport('POST','/run',{'input':payload,'policy':{'executionTimeout':timeout_ms,'ttl':ttl_ms}})
   if not isinstance(result.get('id'),str) or not re.fullmatch('[A-Za-z0-9_-]+',result['id']): raise ValueError('Missing/invalid provider job ID')
  except Exception as error:
   with self.db: self.db.execute("UPDATE remote_jobs SET state='uncertain',uncertain=reserved,reserved=0 WHERE work_id=?",(work_id,))
   raise AmbiguousSubmission('Submission outcome unknown; reserved amount moved to uncertain, automatic retry prohibited') from error
  with self.db: self.db.execute("UPDATE remote_jobs SET job=?,state='submitted' WHERE work_id=?",(result['id'],work_id))
  return result['id']
 def status(self,job):
  if not re.fullmatch('[A-Za-z0-9_-]+',job): raise ValueError('Invalid job ID')
  result=self.transport('GET','/status/'+job,None)
  if result.get('status') not in ('IN_QUEUE','IN_PROGRESS','COMPLETED','FAILED','CANCELLED','TIMED_OUT'): raise ValueError('Unknown provider state')
  # Status is not an invoice. Keep reservation/uncertainty until usage reconciliation.
  with self.db: self.db.execute('UPDATE remote_jobs SET state=? WHERE job=?',(result['status'],job))
  return result
 def cancel(self,job):
  if not re.fullmatch('[A-Za-z0-9_-]+',job): raise ValueError('Invalid job ID')
  return self.transport('POST','/cancel/'+job,{})
 def reconcile(self,work_id,actual_micro):
  if type(actual_micro) is not int or actual_micro<0: raise ValueError('Invalid measured invoice amount')
  with self.db: self.db.execute("UPDATE remote_jobs SET reserved=0,uncertain=0,incurred=?,state='reconciled' WHERE work_id=?",(actual_micro,work_id))
