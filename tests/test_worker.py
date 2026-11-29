import importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('worker_handler',Path(__file__).resolve().parents[1]/'worker/handler.py');worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
class WorkerTests(unittest.TestCase):
 def test_only_bounded_inputs(self):
  self.assertEqual(worker.validate({'id':'a','text':'x'})['id'],'a')
  for row in [{'id':'a','text':'x','shell':'bad'},{'id':'a','text':'x'*10001},{'id':'','text':'x'}]:
   with self.assertRaises(ValueError):worker.validate(row)
 def test_unpinned_model_blocked_before_import(self):
  from unittest.mock import patch
  with patch.dict('os.environ',{'STEPPE_MODEL_REVISION':''}):
   with self.assertRaises(ValueError):worker.handler({'input':{'id':'a','text':'x'}})
