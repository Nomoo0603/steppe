"""Controlled, explicitly synthetic provider experiments. No external calls."""
from dataclasses import replace,asdict
from pathlib import Path
import json,math
from .planner import Contract,Provider,solve,baselines,charge,qualify
from .engine import canonical

def simulate(c,providers,initial,adaptive,slowdowns=None,interrupt=None):
    slowdowns=slowdowns or {}; remaining=c.units; elapsed=0.; spent=0; accepted=0
    lost=0; overhead=0.; trace=[]; current=initial; wave=0; failed_once=set(); observations={p.id:p for p in providers}
    pending=[]
    pending_ids=set(range(c.units)); attempts={i:0 for i in pending_ids}; accepted_ids=set()
    if not current.get('feasible'): return {'success':False,'reason':'Initial strategy infeasible','accepted':0,'cost_micro':0,'seconds':0,'deadline_met':False,'quality_met':False,'budget_violation':False,'lost_units':0,'recovery_seconds':0,'trace':[],'cost_per_accepted_micro':None}
    if not adaptive:
        # Static lane queues preserve initial allocation after changed conditions.
        for allocation in current['allocations']:
            for job in allocation['jobs']: pending.append((allocation['provider'],job['lane'],job['units']))
    while remaining and wave<1000:
        if adaptive:
            current=solve(replace(c,units=remaining,budget_micro=c.budget_micro-spent,deadline_seconds=max(c.deadline_seconds-elapsed,1e-9)),list(observations.values()))
            if not current['feasible']: trace.append({'event':'infeasible_replan','remaining':remaining}); break
            jobs=[]
            for allocation in current['allocations']:
                for lane in range(allocation['workers']):
                    job=next(j for j in allocation['jobs'] if j['lane']==lane)
                    jobs.append((allocation['provider'],lane,job['units']))
        else:
            used=set(); jobs=[]; next_pending=[]
            for job in pending:
                lane=job[:2]
                if lane in used: next_pending.append(job)
                else: jobs.append(job); used.add(lane)
            pending=next_pending
            if not jobs: break
        durations=[]; retries=[]
        # Reservations are made before starting the entire wave. Jobs have hard
        # synthetic attempt timeouts; unknown provider overruns are not modeled as free.
        reserved=[]; wave_ids=set()
        for pid,lane,n in jobs:
            p=observations[pid]
            limit=p.startup+p.transfer+n/p.rate*p.slowdown_bound
            bound=charge(limit,p.hourly_micro,p.quantum)+n*p.transfer_micro_per_item
            if spent+sum(x[-1] for x in reserved)+bound>c.budget_micro: continue
            ids=sorted(pending_ids-wave_ids)[:n]
            if len(ids)!=n or any(attempts[i]>=c.retries+1 for i in ids): continue
            wave_ids.update(ids)
            reserved.append((pid,lane,n,limit,ids,bound))
        if not reserved: trace.append({'event':'budget_stop'}); break
        for pid,lane,n,limit,ids,bound in reserved:
            for i in ids: attempts[i]+=1
            original=next(p for p in providers if p.id==pid); p=observations[pid]
            factor=slowdowns.get(pid,1) if wave>=1 else 1
            actual=original.startup+original.transfer+n/original.rate*factor
            interruption=pid==interrupt and pid not in failed_once
            timeout=actual>limit+1e-8
            duration=min(actual,limit)
            cost=charge(duration,p.hourly_micro,p.quantum)+n*p.transfer_micro_per_item
            spent+=cost; durations.append(duration)
            if interruption or timeout:
                lost+=n; overhead+=duration; failed_once.add(pid)
                if c.retries==0: trace.append({'event':'retry_exhausted','provider':pid}); remaining=-1; break
                if not adaptive: retries.append((pid,lane,n))
            else:
                accepted_ids.update(ids); pending_ids.difference_update(ids); accepted=len(accepted_ids); remaining=len(pending_ids)
            if factor!=1:
                observations[pid]=replace(p,rate=original.rate/factor)
            trace.append({'event':'attempt','provider':pid,'units':n,'work_ids':ids,'attempts':[attempts[i] for i in ids],'seconds':duration,'cost_micro':cost,'accepted':not (interruption or timeout),'timeout':timeout,'interruption':interruption,'wave':wave})
        pending+=retries; elapsed+=max(durations or [0]); wave+=1
        if elapsed>c.deadline_seconds: break
    quality=accepted>0 and all(p.quality>=c.min_quality for p in providers if not qualify(c,p))
    success=accepted==c.units and elapsed<=c.deadline_seconds and quality and spent<=c.budget_micro
    return {'success':success,'accepted':accepted,'cost_micro':spent,'seconds':elapsed,'deadline_met':accepted==c.units and elapsed<=c.deadline_seconds,
            'quality_met':quality,'budget_violation':spent>c.budget_micro,'lost_units':lost,'recovery_seconds':overhead,'trace':trace,'max_attempts':max(attempts.values()),
            'cost_per_accepted_micro':spent/accepted if accepted else None}

def run_experiments(out):
    # Fixed factorial sweep rather than choosing only a hand-crafted favorable case.
    reports=[]
    for hourly in (200000,800000):
      for startup in (0,8):
       for deadline in (30,120):
        for factor in (1,4):
         providers=[Provider('economy',2,hourly,startup=startup,capacity=1),Provider('reference',8,1600000,startup=2,capacity=2)]
         c=Contract(40,200000,deadline,min_quality=.9,max_workers=2,retries=1,chunk_sizes=(5,10,20),allow_synthetic=True)
         plans=baselines(c,providers)
         results={name:simulate(c,providers,p,name=='steppe',{'economy':factor}) for name,p in plans.items()}
         reports.append({'name':f'price{hourly}-startup{startup}-deadline{deadline}-slowdown{factor}','contract':asdict(c),'providers':[asdict(p) for p in providers], 'kind':'synthetic','slowdown_after_first_wave':factor,'results':results})
    # Interruptions are a separate, disclosed scenario, not real provider reliability.
    providers=[Provider('economy',4,400000,capacity=1),Provider('reference',8,1600000,capacity=1)]
    c=Contract(40,200000,90,max_workers=2,retries=1,chunk_sizes=(5,10),allow_synthetic=True)
    reports.append({'name':'one-injected-interruption','kind':'synthetic','contract':asdict(c),'providers':[asdict(p) for p in providers], 'results':{name:simulate(c,providers,p,name=='steppe',interrupt='economy') for name,p in baselines(c,providers).items()}})
    summary={name:{'completed':sum(r['results'][name]['success'] for r in reports),'scenarios':len(reports),'budget_violations':sum(r['results'][name]['budget_violation'] for r in reports),'total_cost_micro':sum(r['results'][name]['cost_micro'] for r in reports)} for name in reports[0]['results']}
    output={'kind':'synthetic only; no provider measurements or invoices','methodology':'16 factorial scenarios + one interruption; equal contracts within each scenario; fixed after first-wave slowdown; independent attempt billing and hard attempt timeouts; partial outputs are not successful delivery','summary':summary,'scenarios':reports}
    Path(out).parent.mkdir(parents=True,exist_ok=True); Path(out).write_text(canonical(output)+'\n'); return summary
if __name__=='__main__': print(json.dumps(run_experiments('evidence/milestone2/planning-experiments.json'),indent=2))
