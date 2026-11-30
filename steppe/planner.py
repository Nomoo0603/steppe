"""Transparent finite-family optimizer. All currency is integer micro-USD.

Schedules use independently billed chunk attempts, with startup per attempt.
Worst-case retry reserve and throughput/quality bounds are scenario assumptions,
not probability guarantees. Enumeration is exact only within this documented family.
"""
from dataclasses import dataclass, asdict, replace
from decimal import Decimal, ROUND_CEILING
from itertools import product
import math

MICRO=1_000_000

def advance(start, seconds, windows=(), resume_seconds=0.0, segments=None):
    """Finish time of `seconds` of work started at `start`, when no work may run inside
    any (begin, end) window. Work caught by a window pauses at a durable checkpoint and
    pays `resume_seconds` once it resumes; work started inside a window waits for it to
    end. With no windows this is exactly start + seconds. Appends run segments if a list is given."""
    t, remaining = float(start), float(seconds)
    for begin, end in sorted(windows):
        if remaining <= 0 or end <= t:
            continue
        if t >= begin:
            t = float(end)
            continue
        if t + remaining <= begin:
            break
        if segments is not None:
            segments.append((t, float(begin)))
        remaining -= begin - t
        remaining += resume_seconds
        t = float(end)
    if segments is not None and remaining > 0:
        segments.append((t, t + remaining))
    return t + remaining

def charge(seconds, hourly_micro, quantum_seconds):
    if seconds < 0 or hourly_micro is None or hourly_micro < 0 or quantum_seconds <= 0:
        raise ValueError('Unknown/invalid price or billing duration')
    billed=math.ceil(seconds/quantum_seconds)*quantum_seconds
    return int((Decimal(str(billed))*Decimal(hourly_micro)/Decimal(3600)).to_integral_value(rounding=ROUND_CEILING))

@dataclass(frozen=True)
class Provider:
    id: str
    rate: float
    hourly_micro: int | None
    startup: float=0
    transfer: float=0
    transfer_micro_per_item: int=0
    quantum: int=1
    capacity: int=1
    quality: float=1
    slowdown_bound: float=1
    authorized: bool=True
    jurisdiction: str='test'
    hardware: str='cpu'
    software: str='fixture'
    model: str='fixture'
    evidence: str='synthetic'
    acceptance_yield: float=1

@dataclass(frozen=True)
class Contract:
    units: int
    budget_micro: int
    deadline_seconds: float
    min_quality: float=.8
    max_workers: int=4
    retries: int=0
    allowed: tuple=()
    jurisdictions: tuple=('test',)
    hardware: str='cpu'
    software: str='fixture'
    model: str='fixture'
    chunk_sizes: tuple=(1,5,10)
    allow_synthetic: bool=False
    min_completion_fraction: float=.95
    blackouts: tuple=()          # (begin, end) seconds from plan start when no work may run, e.g. grid peak windows
    resume_seconds: float=0      # checkpoint reload cost each time paused work resumes

    def validate(self):
        if type(self.units) is not int or not 1<=self.units<=1000 or type(self.budget_micro) is not int or self.budget_micro<0:
            raise ValueError('Invalid units or budget')
        if not math.isfinite(self.deadline_seconds) or self.deadline_seconds<=0 or not 0<=self.min_quality<=1:
            raise ValueError('Invalid deadline or quality')
        if not 0 < self.min_completion_fraction <= 1: raise ValueError('Invalid completeness requirement')
        if not 1<=self.max_workers<=8 or not 0<=self.retries<=3 or not self.chunk_sizes or any(type(c) is not int or c<=0 for c in self.chunk_sizes):
            raise ValueError('Invalid capacity, retry or partition bounds')
        if any(len(w)!=2 or not all(math.isfinite(x) for x in w) or w[1]<=w[0] for w in self.blackouts) or not math.isfinite(self.resume_seconds) or self.resume_seconds<0:
            raise ValueError('Invalid blackout windows or resume cost')

def qualify(c,p):
    reasons=[]
    if not p.authorized: reasons.append('unauthorized')
    if c.allowed and p.id not in c.allowed: reasons.append('provider restriction')
    if p.jurisdiction not in c.jurisdictions: reasons.append('jurisdiction')
    for key in ('hardware','software','model'):
        if getattr(c,key)!=getattr(p,key): reasons.append(key+' mismatch')
    if p.evidence not in ('measured','synthetic') or (p.evidence=='synthetic' and not c.allow_synthetic): reasons.append('unmeasured evidence')
    values=[p.rate,p.startup,p.transfer,p.quality,p.slowdown_bound,p.acceptance_yield]
    if any(not isinstance(v,(int,float)) or not math.isfinite(v) for v in values): reasons.append('unknown/nonfinite measurement')
    elif p.rate<=0 or p.startup<0 or p.transfer<0 or not 0<=p.quality<=1 or p.quality<c.min_quality or p.slowdown_bound<1: reasons.append('performance/quality bound')
    if not isinstance(p.acceptance_yield,(int,float)) or not math.isfinite(p.acceptance_yield) or not c.min_completion_fraction<=p.acceptance_yield<=1: reasons.append('acceptance yield bound')
    if p.hourly_micro is None or type(p.hourly_micro) is not int or p.hourly_micro<0: reasons.append('unknown/invalid price')
    if type(p.quantum) is not int or p.quantum<1 or type(p.capacity) is not int or p.capacity<1 or p.transfer_micro_per_item<0: reasons.append('billing/capacity')
    return reasons

def partitions(n,chunk):
    return [min(chunk,n-i) for i in range(0,n,chunk)]

def option(p,n,workers,chunk,retries,blackouts=(),resume=0.0):
    if not n: return {'provider':p.id,'units':0,'workers':0,'chunk_size':chunk,'seconds':0,'cost_micro':0,'accepted_bound':0,'jobs':[]}
    jobs=partitions(n,chunk)
    if workers>len(jobs): return None
    lanes=[0.0]*workers; costs=0; schedule=[]
    for count in jobs:
        seconds=(p.startup+p.transfer+count/p.rate*p.slowdown_bound)*(1+retries)
        cost=(charge(seconds/(1+retries),p.hourly_micro,p.quantum)*(1+retries)+count*p.transfer_micro_per_item*(1+retries))
        lane=min(range(workers),key=lambda i:(lanes[i],i))
        schedule.append({'units':count,'lane':lane,'start':lanes[lane],'seconds':seconds,'cost_micro':cost})
        lanes[lane]=advance(lanes[lane],seconds,blackouts,resume) if blackouts else lanes[lane]+seconds; costs+=cost
    return {'provider':p.id,'units':n,'workers':workers,'chunk_size':chunk,'seconds':max(lanes),'cost_micro':costs,'accepted_bound':n*p.acceptance_yield,'jobs':schedule}

def allocations(total,k):
    if k==1:
        yield (total,); return
    for n in range(total+1):
        for rest in allocations(total-n,k-1): yield (n,)+rest

def solve(c,providers,objective='cost',single=False):
    c.validate()
    if len(providers)>4 or len({p.id for p in providers})!=len(providers): raise ValueError('Use at most four unique providers')
    rejected={p.id:qualify(c,p) for p in providers if qualify(c,p)}
    eligible=sorted([p for p in providers if not qualify(c,p)],key=lambda p:p.id)
    if not eligible: return {'feasible':False,'reason':'No eligible measured environments','rejected':rejected}
    # Bound combinatorial work explicitly rather than hang on unconstrained input.
    if math.comb(c.units+len(eligible)-1,len(eligible)-1)*len(c.chunk_sizes)>200000:
        raise ValueError('Enumeration bound exceeded; reduce provider count/units')
    options={}
    for p in eligible:
        for n in range(c.units+1):
            options[p.id,n]=[o for chunk in sorted(set(c.chunk_sizes)) for w in (range(1,min(p.capacity,c.max_workers,n)+1) if n else [0]) if (o:=option(p,n,w,chunk,c.retries,c.blackouts,c.resume_seconds)) is not None]
    best=None; evaluated=0
    for counts in allocations(c.units,len(eligible)):
        if single and sum(n>0 for n in counts)>1: continue
        for opts in product(*(options[p.id,n] for p,n in zip(eligible,counts))):
            if sum(o['workers'] for o in opts)>c.max_workers: continue
            seconds=max(o['seconds'] for o in opts); cost=sum(o['cost_micro'] for o in opts); accepted=sum(o['accepted_bound'] for o in opts)
            evaluated+=1
            if evaluated > 2000000: raise ValueError('Candidate enumeration limit exceeded; reduce problem size')
            if cost>c.budget_micro or seconds>c.deadline_seconds: continue
            key=(cost/max(accepted,1e-9),cost,seconds,tuple((o['provider'],o['units'],o['workers'],o['chunk_size']) for o in opts)) if objective=='cost' else (seconds,cost)
            if best is None or key<best[0]: best=(key,opts,seconds,cost,accepted)
    if best is None: return {'feasible':False,'reason':'No allocation satisfies conservative cost/deadline/capacity bounds','rejected':rejected,'evaluated':evaluated}
    return {'feasible':True,'cost_micro':best[3],'seconds':best[2],'cost_per_accepted_micro':best[3]/best[4],
            'allocations':[o for o in best[1] if o['units']], 'rejected':rejected,'evaluated':evaluated,
            'bounds':'Scenario bounds, not a probability guarantee; independently billed attempts; startup/transfer per chunk',
            'objective':'minimum cost per format-accepted unit within enumerated schedule family; quality is a separate hard constraint'}

def baselines(c,providers):
    good=[p for p in providers if not qualify(c,p)]
    result={'steppe':solve(c,providers),'fastest_eligible':solve(c,providers,objective='time'),
            'single_provider':solve(c,providers,single=True)}
    for name,key in [('cheapest_advertised',lambda p:(p.hourly_micro,p.id)),('cheapest_estimated_completion',lambda p:((p.startup+p.transfer+c.units/p.rate)*p.hourly_micro,p.id))]:
        result[name]=solve(c,[min(good,key=key)],single=True) if good else {'feasible':False}
    result['non_adaptive']=result['steppe']
    return result
