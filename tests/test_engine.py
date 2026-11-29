import copy
import tempfile
import time
import unittest
from pathlib import Path
from steppe.__main__ import fixture
from steppe.engine import Engine, digest, plan, qualify, validate, verify_receipt, canonical, verify_bundle
class DeliveryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'db'; self.e=Engine(self.path); self.c,self.rows,self.model,self.p,self.cal=fixture()
 def tearDown(self): self.e.db.close(); self.tmp.cleanup()
 def submit(self): return self.e.submit(self.c,self.rows,self.model,self.p,self.cal)
 def running(self):
  r=self.submit(); self.e.approve(r)
  with self.e.db: self.e.transition(r,'running')
  return r
 def test_real_inference_receipt_tamper(self):
  r=self.submit(); self.e.approve(r); self.e.execute(r); receipt=self.e.receipt(r)
  self.assertTrue(verify_receipt(receipt)); self.assertEqual(receipt['payload']['accuracy'],1)
  receipt['payload']['outputs'][0]['label']='changed'; self.assertFalse(verify_receipt(receipt))
 def test_approval(self):
  with self.assertRaises(ValueError): self.e.execute(self.submit())
 def test_resume(self):
  r=self.submit(); self.e.approve(r)
  with self.assertRaises(InterruptedError): self.e.execute(r,crash_after=2)
  self.e.db.close(); self.e=Engine(self.path); self.e.execute(r)
  self.assertEqual(self.e.receipt(r)['payload']['attempts'],6)
 def test_expiry_stale_duplicate(self):
  r=self.running(); a,old=self.e.lease(r,-1); b,new=self.e.lease(r); out={'id':a['id'],'label':'billing'}
  self.assertFalse(self.e.ingest(r,a['id'],old,out,.01)); self.assertTrue(self.e.ingest(r,b['id'],new,out,.01)); self.assertFalse(self.e.ingest(r,b['id'],new,out,.01))
  self.e.execute(r); self.assertEqual(self.e.receipt(r)['payload']['attempts'],7)
 def test_retries_bounded(self):
  r=self.running()
  for _ in range(3): self.assertIsNotNone(self.e.lease(r,-1))
  self.e.execute(r); self.assertEqual(self.e.get(r)['state'],'failed')
 def test_cancel(self):
  r=self.running(); row,token=self.e.lease(r); self.e.cancel(r); self.assertIsNone(self.e.lease(r)); self.assertFalse(self.e.ingest(r,row['id'],token,{'id':row['id'],'label':'billing'},0))
 def test_duplicate_submit(self):
  r=self.submit(); self.assertEqual(self.submit(),r); self.c['budget_usd']=1
  with self.assertRaises(ValueError): self.submit()
 def test_provider_constraints(self):
  for field,value in [('price_usd_hour',None),('price_usd_hour',1),('authorized',False),('verified',False),('jurisdiction','MN')]: self.assertTrue(qualify(self.c,{**self.p,field:value}))
 def test_plan_infeasible(self):
  for cal in [{**self.cal,'items_per_second':0},{**self.cal,'accuracy':0}]:
   with self.assertRaises(ValueError): plan(self.c,self.rows,self.p,cal)
  self.c['deadline_epoch']=time.time()-1
  with self.assertRaises(ValueError): plan(self.c,self.rows,self.p,self.cal)
 def test_invalid_output_concurrency(self):
  r=self.running(); row,token=self.e.lease(r); self.assertIsNone(self.e.lease(r)); self.assertFalse(self.e.ingest(r,row['id'],token,{'id':row['id'],'label':'bad'},.01)); self.e.execute(r); self.assertEqual(self.e.get(r)['state'],'completed')
 def test_validation(self):
  for field,value in [('model_hash','bad'),('budget_usd',-1),('min_accuracy',float('nan'))]:
   with self.assertRaises(ValueError): validate({**self.c,field:value},self.rows,self.model)
  rows=self.rows+[self.rows[0]]
  with self.assertRaises(ValueError): validate({**self.c,'dataset_hash':digest(rows)},rows,self.model)
 def test_quality_failure(self):
  rows=copy.deepcopy(self.rows); rows[0]['label']='technical'; c={**self.c,'dataset_hash':digest(rows)}
  r=self.e.submit(c,rows,self.model,self.p,self.cal); self.e.approve(r); self.e.execute(r); self.assertEqual(self.e.get(r)['state'],'failed')
 def test_bundle_reproduction_and_model_tamper(self):
  r=self.submit(); self.e.approve(r); self.e.execute(r)
  directory=Path(self.tmp.name)
  for name,value in [('receipt',self.e.receipt(r)),('contract',self.c),('dataset',self.rows),('model',self.model)]:
   (directory/(name+'.json')).write_text(canonical(value))
  self.assertTrue(verify_bundle(directory))
  model=copy.deepcopy(self.model); model['counts']['billing']['invoice']=1000
  (directory/'model.json').write_text(canonical(model)); self.assertFalse(verify_bundle(directory))
 def test_arbitrary_input_order_preserves_dataset_hash(self):
  self.rows[0]['id']='z'; self.rows[1]['id']='a'; self.c['dataset_hash']=digest(self.rows)
  r=self.submit(); self.e.approve(r); self.e.execute(r)
  self.assertTrue(verify_receipt(self.e.receipt(r)))
if __name__=='__main__': unittest.main()
