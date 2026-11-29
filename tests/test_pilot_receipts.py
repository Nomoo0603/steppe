"""Synthetic receipt fixtures; never presented as external measurements."""
import json,tempfile,unittest
from pathlib import Path
from steppe.engine import canonical,digest
from steppe.pilot import verify_method_bundle
from steppe.llm import ROOT
class ReceiptTests(unittest.TestCase):
 def test_output_quality_and_billing_are_independently_reconciled(self):
  rows=json.loads((ROOT/'data/banking77-evaluation.json').read_text());contract={'dataset_hash':digest(rows),'artifact_hash':'synthetic-artifact'}
  payload={'contract':contract,'contract_hash':digest(contract),'observations':[{'outputs':[{'id':r['id'],'label':r['label']} for r in rows],'accuracy':1,'jobs':[{'runtime':{'device':'cuda','artifact_hash':'synthetic-artifact'}}]}],'actual_reported_usage_micro':None,'commercial_acceptance':None,'billing_final':False}
  with tempfile.TemporaryDirectory() as tmp:
   target=Path(tmp)/'receipt.json'
   def write():target.write_text(canonical({'payload':payload,'sha256':digest(payload)}))
   write();self.assertTrue(verify_method_bundle(tmp))
   payload['observations'][0]['accuracy']=.5;write();self.assertFalse(verify_method_bundle(tmp))
   payload['observations'][0]['accuracy']=1;payload['actual_reported_usage_micro']=1000;payload['cleanup']={'endpoint_id':'e'}
   usage={'records':[{'serverlessId':'e','totalAmount':.001}]};(Path(tmp)/'provider-usage.json').write_text(canonical(usage));payload['provider_usage_hash']=digest(usage);write();self.assertTrue(verify_method_bundle(tmp))
   usage['records'][0]['totalAmount']=100;(Path(tmp)/'provider-usage.json').write_text(canonical(usage));self.assertFalse(verify_method_bundle(tmp))
