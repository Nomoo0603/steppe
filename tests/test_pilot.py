"""Control-plane fixtures only; no infrastructure/billing measurements."""
import json,tempfile,time,unittest
from pathlib import Path
from steppe.pilot import Management,APIError,cleanup,validate_permit,validate_endpoint,actual_billing,validate_results,run_method
from steppe.llm import ROOT

def permit():return {'approved':True,'approval_reference':'synthetic unit-test permission; not live authorization','delete_dedicated_endpoint':True,'budget_micro':1000000,'expires_epoch':time.time()+600,'endpoint_id':'test-id','endpoint_name':'steppe-test-only','image':'example/worker@sha256:'+'a'*64,'max_hourly_micro':600000,'quoted_hourly_micro':580000,'quote_timestamp':'synthetic','billing_overrun_acknowledged':True,'artifact_hash':json.loads((ROOT/'data/shared-model-lock.json').read_text())['artifact_hash'],'method':'steppe_contract','allowed_gpu_pools':['synthetic-16GB-pool']}
def endpoint(p):return {'id':p['endpoint_id'],'name':p['endpoint_name'],'image':p['image'],'workers':{'min':0,'max':1,'idleTimeout':5},'type':'QUEUE','timeout':120000,'disk':20,'gpu':{'count':1,'pools':p['allowed_gpu_pools']},'networkVolumes':[],'mounts':{},'ports':[]}
class PilotTests(unittest.TestCase):
 def test_zero_authorization_and_rate_guard(self):
  p=permit();validate_permit(p)
  for key,value in [('approved',False),('budget_micro',0),('budget_micro',5000000),('max_hourly_micro',900000),('expires_epoch',0),('delete_dedicated_endpoint',False)]:
   with self.assertRaises((ValueError,PermissionError)):validate_permit({**p,key:value})
 def test_no_persistent_storage_or_extra_workers(self):
  p=permit();e=endpoint(p);self.assertTrue(validate_endpoint(p,e))
  for field,value in [('networkVolumes',['billable-volume']),('mounts',{'global':['volume']}),('workers',{'min':1,'max':2,'idleTimeout':5}),('image','wrong'),('ports',['8888/http'])]:
   with self.assertRaises(ValueError):validate_endpoint(p,{**e,field:value})
 def test_cleanup_verifies_absence_not_just_delete_response(self):
  p=permit();calls=[];deleted=False
  def transport(method,path,body):
   nonlocal deleted
   calls.append((method,path))
   if method=='DELETE':deleted=True;return None
   if deleted:raise APIError(404)
   return endpoint(p)
  with tempfile.TemporaryDirectory() as tmp:
   r=cleanup(Management('fake',transport),p,tmp,sleep=lambda _:None);self.assertTrue(r['verified_absent']);self.assertIn(('GET','/serverless/test-id/workers'),calls)
 def test_cleanup_does_not_claim_success_if_resource_remains(self):
  p=permit()
  with tempfile.TemporaryDirectory() as tmp:
   r=cleanup(Management('fake',lambda *args:endpoint(p)),p,tmp,attempts=2,sleep=lambda _:None);self.assertFalse(r['verified_absent'])
 def test_wrong_resource_never_deleted(self):
  p=permit();calls=[]
  def wrong(method,path,body):calls.append(method);return {**endpoint(p),'name':'unrelated-customer'}
  with tempfile.TemporaryDirectory() as tmp:
   self.assertFalse(cleanup(Management('fake',wrong),p,tmp)['verified_absent']);self.assertNotIn('DELETE',calls)
 def test_unknown_cost_is_not_zero_and_billing_scope_strict(self):
  self.assertIsNone(actual_billing({'records':[]},'e'))
  self.assertEqual(actual_billing({'records':[{'serverlessId':'e','totalAmount':.01},{'serverlessId':'e','totalAmount':.002}]},'e'),12000)
  with self.assertRaises(ValueError):actual_billing({'records':[{'serverlessId':'other','totalAmount':3}]},'e')
 def test_cpu_results_and_duplicate_outputs_rejected(self):
  with self.assertRaises(ValueError):validate_results({'runtime':{'device':'cpu','artifact_hash':'a'}},[{'id':'x'}],'a')
  with self.assertRaises(ValueError):validate_results({'runtime':{'device':'cuda','artifact_hash':'a'},'results':[{'id':'x'},{'id':'x'}]},[{'id':'x'}],'a')
 def test_cleanup_runs_on_submission_failure(self):
  p=permit();deleted=False
  def transport(method,path,body):
   nonlocal deleted
   if method=='DELETE':deleted=True;return None
   if deleted and path.startswith('/serverless/'):raise APIError(404)
   if path.startswith('/billing/'):return {'records':[]}
   return endpoint(p)
  class BrokenAdapter:
   def submit(self,*args,**kwargs):raise TimeoutError('synthetic lost response')
  with tempfile.TemporaryDirectory() as tmp:
   r=run_method(p,tmp,management=Management('fake',transport),adapter=BrokenAdapter(),sleep=lambda _:None)
   self.assertTrue(deleted);self.assertFalse(r['accepted']);self.assertIsNone(r['actual_reported_usage_micro']);self.assertIn('TimeoutError',r['error'])
