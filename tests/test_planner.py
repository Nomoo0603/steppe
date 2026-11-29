import itertools,math,random,unittest
from dataclasses import replace
from steppe.planner import Contract,Provider,charge,solve,qualify,baselines
from steppe.experiments import simulate
class PlannerTests(unittest.TestCase):
 def setUp(self): self.c=Contract(5,1000000,60,max_workers=2,chunk_sizes=(1,),allow_synthetic=True)
 def test_independent_exhaustive_small_reference(self):
  rng=random.Random(192)
  for _ in range(50):
   providers=[Provider('a',rng.randint(1,5),rng.randint(1,9)*100000,startup=rng.randint(0,3)),Provider('b',rng.randint(1,5),rng.randint(1,9)*100000,startup=rng.randint(0,3))]
   deadline=rng.randint(2,15); c=replace(self.c,deadline_seconds=deadline)
   # Independent brute force of all individual item assignments to two capacity-1 providers.
   costs=[]
   for assignments in itertools.product(range(2),repeat=c.units):
    durations=[0.,0.]; cost=0
    for i in assignments:
     p=providers[i]; duration=p.startup+1/p.rate; durations[i]+=duration
     cost+=math.ceil(math.ceil(duration)*p.hourly_micro/3600)
    if max(durations)<=deadline and cost<=c.budget_micro: costs.append(cost)
   plan=solve(c,providers)
   self.assertEqual(plan['feasible'],bool(costs))
   if costs: self.assertEqual(plan['cost_micro'],min(costs))
 def test_qualification_unknowns_and_constraints(self):
  for p in [Provider('a',0,1),Provider('a',1,None),Provider('a',1,1,authorized=False),Provider('a',1,1,jurisdiction='other'),Provider('a',1,1,software='other'),Provider('a',1,1,quality=.2),Provider('a',float('nan'),1)]: self.assertFalse(solve(self.c,[p])['feasible'])
  self.assertFalse(solve(replace(self.c,allow_synthetic=False),[Provider('a',1,1)])['feasible'])
 def test_billing_granularity_retry_transfer(self):
  self.assertEqual(charge(1.1,3600000,60),60000)
  c=replace(self.c,units=1,retries=1)
  p=Provider('a',1,3600000,transfer_micro_per_item=10,quantum=60)
  self.assertEqual(solve(c,[p])['cost_micro'],120020)
 def test_budget_deadline_and_capacity(self):
  self.assertFalse(solve(replace(self.c,budget_micro=0),[Provider('a',1,1)])['feasible'])
  self.assertFalse(solve(replace(self.c,deadline_seconds=1),[Provider('a',1,1)])['feasible'])
  plan=solve(replace(self.c,units=10,max_workers=2),[Provider('a',1,0,capacity=10)])
  self.assertLessEqual(sum(a['workers'] for a in plan['allocations']),2)
 def test_replanning_accounts_and_limits(self):
  c=replace(self.c,units=20,retries=2,deadline_seconds=120,chunk_sizes=(5,))
  p=[Provider('a',2,100000),Provider('b',8,800000)]
  result=simulate(c,p,solve(c,p),True,{'a':4},interrupt='a')
  self.assertFalse(result['budget_violation']); self.assertLessEqual(result['accepted'],20)
  self.assertTrue(result['success'])
  self.assertLessEqual(result['max_attempts'],3)
  bounded=replace(c,retries=1)
  stopped=simulate(bounded,p,solve(bounded,p),True,{'a':4},interrupt='a')
  self.assertFalse(stopped['success']); self.assertLessEqual(stopped['max_attempts'],2)
 def test_infeasible_is_not_fabricated(self):
  result=baselines(replace(self.c,budget_micro=0),[Provider('a',1,1)])
  self.assertTrue(all(not r['feasible'] for r in result.values()))

 def test_quality_and_valid_output_yield_are_distinct(self):
  c=replace(self.c,units=1,min_quality=.8)
  providers=[Provider('cheaper',1,360000,quality=.8),Provider('higher-quality',1,396000,quality=1)]
  plan=solve(c,providers)
  self.assertEqual(plan['allocations'][0]['provider'],'cheaper')
  self.assertEqual(plan['allocations'][0]['accepted_bound'],1)
  self.assertFalse(solve(c,[replace(providers[0],acceptance_yield=.9)])['feasible'])
