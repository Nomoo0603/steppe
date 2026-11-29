"""Synthetic adapter tests; these are not language-model benchmark measurements."""
import json,tempfile,time,unittest
from pathlib import Path
from steppe.__main__ import fixture
from steppe.engine import digest,canonical
from steppe.llm import LLMEngine,verify_llm_bundle,LABELS
class PipelineTests(unittest.TestCase):
 def test_real_state_adaptive_checkpoint_path_with_test_adapter(self):
  c,rows,model,p,cal=fixture('pipeline-test'); model={**model,'type':'mlx-llm','config':c['config']}; c['model_hash']=digest(model);cal['model_hash']=digest(model);cal['valid_fraction']=1
  # Match planning environment while preserving a deterministic synthetic test adapter.
  c['hardware']=['apple-metal'];c['software']=['mlx'];p['hardware']='apple-metal';p['software']='mlx'
  class TestAdapter:
   def predict(self,text):
    from steppe.engine import predict
    return {'label':predict({**model,'type':'multinomial-naive-bayes'},text),'raw':'synthetic fixture','seconds':.01,'input_tokens':3,'output_tokens':1}
  with tempfile.TemporaryDirectory() as tmp:
   e=LLMEngine(Path(tmp)/'db',TestAdapter());r=e.submit(c,rows,model,p,cal);e.approve(r)
   with self.assertRaises(InterruptedError):e.execute(r,crash_after=2)
   e.db.close();e=LLMEngine(Path(tmp)/'db',TestAdapter());e.execute(r)
   self.assertEqual(e.get(r)['state'],'completed'); self.assertEqual(e.receipt(r)['payload']['attempts'],6)
   self.assertTrue(e.db.execute("SELECT count(*) FROM events WHERE kind='replan'").fetchone()[0]>=2);e.db.close()
