import importlib.util,unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location('worker_handler',Path(__file__).resolve().parents[1]/'worker/handler.py');worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker)
class WorkerTests(unittest.TestCase):
 def test_source_template_hash_is_enforced(self):
  import json,tempfile
  from unittest.mock import patch
  root=Path(__file__).resolve().parents[1];manifest=json.loads((root/'data/shared-model-lock.json').read_text())
  self.assertTrue(worker.trusted_chat_template(manifest))
  with tempfile.TemporaryDirectory() as tmp:
   file=Path(tmp)/'tokenizer.json';file.write_text('{"chat_template":"changed"}')
   with patch.object(worker,'SOURCE_TOKENIZER_PATH',file):
    with self.assertRaises(ValueError):worker.trusted_chat_template(manifest)
 def test_only_bounded_inputs(self):
  self.assertEqual(worker.validate({'id':'a','text':'x'})['id'],'a')
  for row in [{'id':'a','text':'x','shell':'bad'},{'id':'a','text':'x'*10001},{'id':'','text':'x'}]:
   with self.assertRaises(ValueError):worker.validate(row)
 def test_missing_trusted_manifest_blocked_before_import(self):
  from unittest.mock import patch
  with patch.object(worker,'LOCK_PATH',Path('/definitely-missing-steppe-manifest')):
   with self.assertRaises(ValueError):worker.handler({'input':{'id':'a','text':'x'}})
 def test_weight_integrity_and_path_traversal(self):
  import tempfile,hashlib
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'model.json').write_text('{}')
   manifest={'files':{'model.json':hashlib.sha256(b'{}').hexdigest()}}
   worker.verify_files(root,manifest)
   (root/'model.json').write_text('changed')
   with self.assertRaises(ValueError):worker.verify_files(root,manifest)
   with self.assertRaises(ValueError):worker.verify_files(root,{'files':{'../outside':'abc'}})
