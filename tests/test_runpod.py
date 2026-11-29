import tempfile,unittest
from pathlib import Path
from steppe.runpod import RunpodAdapter,AmbiguousSubmission
class RunpodTests(unittest.TestCase):
 def setUp(self): self.tmp=tempfile.TemporaryDirectory();self.calls=[]
 def tearDown(self): self.tmp.cleanup()
 def adapter(self,transport=None,**kwargs):
  def call(method,path,body):
   self.calls.append((method,path,body));return {'id':'job-1','status':'COMPLETED','output':{'label':'card_arrival'}}
  self.a=RunpodAdapter('endpoint','fake-test-token',Path(self.tmp.name)/'db',budget_micro=1000,permit_live=True,overrun_ack=True,transport=transport or call,**kwargs);self.addCleanup(self.a.db.close);return self.a
 def test_submit_idempotence_status_cancel_reconcile(self):
  a=self.adapter(); self.assertEqual(a.submit('work1',{'text':'x'},600),'job-1'); self.assertEqual(a.submit('work1',{'text':'x'},600),'job-1'); self.assertEqual(len(self.calls),1)
  self.assertEqual(self.calls[0][2]['policy']['executionTimeout'],60000)
  with self.assertRaises(ValueError): a.submit('work1',{'text':'changed'},600)
  self.assertEqual(a.status('job-1')['status'],'COMPLETED');a.cancel('job-1')
  with self.assertRaises(ValueError): a.submit('work2',{},600)
  a.reconcile('work1',100);a.submit('work2',{},600)
 def test_ambiguous_post_not_retried(self):
  def timeout(*args): self.calls.append(args);raise TimeoutError()
  a=self.adapter(timeout)
  with self.assertRaises(AmbiguousSubmission):a.submit('work1',{},600)
  with self.assertRaises(AmbiguousSubmission):a.submit('work1',{},600)
  self.assertEqual(len(self.calls),1)
  self.assertEqual(a.db.execute('SELECT reserved,uncertain FROM remote_jobs').fetchone(),(0,600))
 def test_zero_default_blocks_even_mock_submission(self):
  a=RunpodAdapter('e','none',Path(self.tmp.name)/'db');self.addCleanup(a.db.close)
  with self.assertRaises(PermissionError):a.submit('x',{},100)
 def test_endpoint_path_injection(self):
  with self.assertRaises(ValueError):RunpodAdapter('../bad','',':memory:')

 def test_tls_requires_certificate_and_hostname_validation(self):
  import ssl
  from steppe.runpod import trusted_tls_context
  context=trusted_tls_context()
  self.assertTrue(context.check_hostname);self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
