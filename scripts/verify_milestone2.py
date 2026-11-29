"""Independent arithmetic/evidence checks; no model download or network."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.llm import verify_llm_bundle
from steppe.engine import digest
ROOT=Path(__file__).resolve().parents[1]
assert verify_llm_bundle(ROOT/'evidence/milestone2/llm-baseline')
assert verify_llm_bundle(ROOT/'evidence/milestone2/fresh-checkout')
x=json.loads((ROOT/'evidence/milestone2/planning-experiments.json').read_text())
for scenario in x['scenarios']:
 for name,r in scenario['results'].items():
  assert r['cost_micro']==sum(e['cost_micro'] for e in r['trace'] if e['event']=='attempt'),(scenario['name'],name)
  accepted=[i for e in r['trace'] if e['event']=='attempt' and e['accepted'] for i in e['work_ids']]
  assert len(accepted)==len(set(accepted))==r['accepted']
  assert not r['budget_violation']
  if r['trace']: assert r.get('max_attempts',0)<=scenario['contract']['retries']+1
  if r['success']: assert r['accepted']==scenario['contract']['units'] and r['seconds']<=scenario['contract']['deadline_seconds']
for strategy,summary in x['summary'].items():
 assert summary['completed']==sum(s['results'][strategy]['success'] for s in x['scenarios'])
 assert summary['total_cost_micro']==sum(s['results'][strategy]['cost_micro'] for s in x['scenarios'])
print('LLM acceptance, token accounting, scenario costs, unique outputs, retry bounds and summary totals independently reconciled.')
