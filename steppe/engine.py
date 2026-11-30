"""Single-machine compute contract engine; no network or paid execution paths."""
import hashlib
import json
import math
import platform
import re
import sqlite3
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def tokens(text):
    return re.findall(r'[a-z]+', text.lower())


def train(rows):
    counts, docs = {}, Counter()
    for row in rows:
        label = row['label']
        docs[label] += 1
        counts.setdefault(label, Counter()).update(tokens(row['text']))
    return {'type': 'multinomial-naive-bayes', 'revision': 1, 'tokenizer': 'ascii-lower-words-v1',
            'alpha': 1, 'counts': {k: dict(v) for k, v in counts.items()}, 'documents': dict(docs)}


def predict(model, text):
    vocab = set().union(*(set(c) for c in model['counts'].values()))
    scores = {}
    for label, counts in model['counts'].items():
        score = math.log(model['documents'][label] / sum(model['documents'].values()))
        for word in tokens(text):
            if word in vocab:
                score += math.log((counts.get(word, 0) + 1) / (sum(counts.values()) + len(vocab)))
        scores[label] = score
    return max(sorted(scores), key=scores.get)


def validate(contract, rows, model):
    required = {'id','version','workload','dataset_hash','model_hash','config','output_format',
                'min_accuracy','completion_fraction','budget_usd','deadline_epoch','providers',
                'jurisdictions','hardware','software','sensitivity','retry_limit','exceptions','pricing'}
    if required - contract.keys():
        raise ValueError('Missing contract fields: ' + ', '.join(sorted(required-contract.keys())))
    if type(contract['version']) is not int or contract['version'] != 1 or not isinstance(contract['id'],str) or not 1<=len(contract['id'])<=128:
        raise ValueError('Unsupported version or invalid contract ID')
    if contract['workload'] != 'text-classification' or contract['output_format'] != 'json-label-v1':
        raise ValueError('Unsupported workload or output format')
    if contract['sensitivity'] != 'public' or contract['exceptions']:
        raise ValueError('Only public data and no exceptions supported')
    if contract['dataset_hash'] != digest(rows) or contract['model_hash'] != digest(model):
        raise ValueError('Dataset/model revision mismatch')
    expected_config = model['config'] if model.get('type') == 'mlx-llm' else {'precision':'python-float64','tokenizer':'ascii-lower-words-v1','decoding':'argmax'}
    if contract['config'] != expected_config:
        raise ValueError('Unsupported model configuration')
    if not rows or len(rows)>10000 or len({r['id'] for r in rows}) != len(rows):
        raise ValueError('Empty, oversized or duplicate dataset IDs')
    for row in rows:
        if set(row) != {'id','text','label'} or not isinstance(row['id'],str) or not isinstance(row['text'],str) or len(row['text'])>10000 or row['label'] not in model['counts']:
            raise ValueError('Invalid dataset row')
    for key in ('budget_usd','deadline_epoch','min_accuracy','completion_fraction'):
        if type(contract[key]) not in (int,float) or not math.isfinite(contract[key]):
            raise ValueError('Invalid numeric contract field: '+key)
    if contract['budget_usd']<0 or not 0<=contract['min_accuracy']<=1 or not 0<contract['completion_fraction']<=1:
        raise ValueError('Invalid budget or acceptance thresholds')
    if type(contract['retry_limit']) is not int or not 0<=contract['retry_limit']<=5:
        raise ValueError('Invalid retry bound')
    if 'grid' in contract:
        grid=contract['grid']
        if not isinstance(grid,dict) or set(grid)!={'peak_windows','resume_seconds'} or not isinstance(grid['peak_windows'],list) or len(grid['peak_windows'])>1000:
            raise ValueError('Grid term needs peak_windows and resume_seconds')
        for w in grid['peak_windows']:
            if not isinstance(w,list) or len(w)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in w) or w[1]<=w[0]:
                raise ValueError('Invalid grid peak window')
        if type(grid['resume_seconds']) not in (int,float) or not math.isfinite(grid['resume_seconds']) or grid['resume_seconds']<0:
            raise ValueError('Invalid grid resume cost')


def peak_windows(contract, origin):
    """Contract peak windows (epoch seconds) as planner blackouts relative to `origin`."""
    grid=contract.get('grid') or {'peak_windows':[],'resume_seconds':0}
    return tuple((a-origin,b-origin) for a,b in grid['peak_windows'] if b>origin), grid['resume_seconds']


def qualify(contract, provider):
    reasons=[]
    checks = [('id',contract['providers']),('jurisdiction',contract['jurisdictions']),
              ('hardware',contract['hardware']),('software',contract['software'])]
    for key, allowed in checks:
        if provider.get(key) is None or provider[key] not in allowed:
            reasons.append('Missing or disallowed '+key)
    if provider.get('authorized') is not True: reasons.append('Execution authorization absent')
    if provider.get('verified') is not True: reasons.append('No direct qualification evidence')
    if provider.get('price_usd_hour') != 0: reasons.append('Only zero-charge local execution implemented')
    if provider.get('interface') != 'in-process': reasons.append('Unsupported execution interface')
    return reasons


def plan(contract, rows, provider, calibration):
    reasons=qualify(contract,provider)
    rate=calibration.get('items_per_second',0)
    if not math.isfinite(rate) or rate<=0: reasons.append('Nonpositive throughput')
    if calibration.get('model_hash')!=contract['model_hash'] or calibration.get('config')!=contract['config']:
        reasons.append('Calibration revision/config mismatch')
    if calibration.get('accuracy',0)<contract['min_accuracy']: reasons.append('Calibration quality below contract')
    if reasons: raise ValueError('; '.join(reasons))
    if provider.get('software') == 'mlx':
        from .planner import Contract, Provider, solve
        startup = calibration['startup_seconds']
        origin = time.time()+startup
        blackouts, resume = peak_windows(contract, origin)
        result = solve(Contract(len(rows), 0, contract['deadline_epoch']-origin, min_quality=contract['min_accuracy'], max_workers=1, retries=contract['retry_limit'], jurisdictions=('local-device-unattested',), hardware='apple-metal', software='mlx', model=contract['model_hash'], chunk_sizes=(1,), min_completion_fraction=contract['completion_fraction'], blackouts=blackouts, resume_seconds=resume), [Provider('local', rate, 0, acceptance_yield=(sum(r.get('label') is not None for r in calibration['raw'])/len(calibration['raw'])) if calibration.get('raw') else calibration.get('valid_fraction',0), quality=calibration['accuracy'], slowdown_bound=2, jurisdiction='local-device-unattested', hardware='apple-metal', software='mlx', model=contract['model_hash'], evidence='measured')])
        if not result['feasible']: raise ValueError(result['reason'])
        result['startup_seconds'] = startup
        result['seconds'] += startup
        return result
    # One measured provider: deliberately retain the trivial baseline, no invented optimizer gains.
    seconds=calibration['startup_seconds']+len(rows)/rate*4*(contract['retry_limit']+1)
    origin=time.time(); blackouts,resume=peak_windows(contract,origin)
    if blackouts:
        from .planner import advance
        seconds=advance(0,seconds,blackouts,resume)
    if origin+seconds>contract['deadline_epoch']: raise ValueError('Deadline infeasible under conservative estimate')
    return {'provider':provider['id'],'concurrency':1,'chunk_size':1,'estimated_seconds':seconds,'peak_windows_considered':len(blackouts),
            'estimated_external_usd':0,'uncertainty':'4x observed runtime, heuristic; no probabilistic guarantee',
            'strategy':'single eligible local provider; same as baseline','calibration_hash':digest(calibration)}


def calibrate(model, rows, config):
    start=time.perf_counter()
    loaded=json.loads(canonical(model))
    startup=time.perf_counter()-start
    start=time.perf_counter()
    predictions=[predict(loaded,r['text']) for r in rows]
    elapsed=max(time.perf_counter()-start,1e-9)
    return {'timestamp':now(),'model_hash':digest(model),'dataset_hash':digest(rows),'config':config,
            'sample_count':len(rows),'startup_seconds':startup,'warm_seconds':elapsed,
            'items_per_second':len(rows)/elapsed,'accuracy':sum(p==r['label'] for p,r in zip(predictions,rows))/len(rows),
            'input_word_counts':[len(tokens(r['text'])) for r in rows], 'output_label_counts':[1]*len(rows),
            'transfer_seconds':0,'transfer_scope':'in-process only','external_cost_usd':0,
            'memory_bytes':None,'memory_limitation':'not measured','failures':0}


TRANSITIONS={'draft':{'qualified','failed','canceled'},'qualified':{'planned','failed','canceled'},
             'planned':{'approved','failed','canceled'},'approved':{'running','canceled'},
             'running':{'verifying','failed','canceled'},'verifying':{'completed','failed','canceled'},
             'completed':set(),'failed':set(),'canceled':set()}

class Engine:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, contract TEXT NOT NULL, model TEXT NOT NULL, provider TEXT NOT NULL, state TEXT NOT NULL, started TEXT NOT NULL, finished TEXT);
        CREATE TABLE IF NOT EXISTS work(run TEXT, id TEXT, input TEXT, state TEXT, attempts INTEGER DEFAULT 0, lease TEXT, expires REAL, output TEXT, seconds REAL DEFAULT 0, PRIMARY KEY(run,id));
        CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, run TEXT, time TEXT, kind TEXT, details TEXT);
        CREATE TABLE IF NOT EXISTS observations(run TEXT PRIMARY KEY, model_hash TEXT, provider TEXT, seconds REAL, accepted INTEGER);
        ''')

    def event(self,run,kind,details):
        self.db.execute('INSERT INTO events(run,time,kind,details) VALUES(?,?,?,?)',(run,now(),kind,canonical(details)))

    def get(self,run):
        row=self.db.execute('SELECT * FROM runs WHERE id=?',(run,)).fetchone()
        if row is None: raise ValueError('Unknown run')
        return row

    def transition(self,run,state):
        old=self.get(run)['state']
        if state not in TRANSITIONS[old]: raise ValueError(f'Illegal transition {old} -> {state}')
        self.db.execute('UPDATE runs SET state=? WHERE id=?',(state,run))
        if state in ('completed','failed','canceled'):
            self.db.execute('UPDATE runs SET finished=? WHERE id=?',(now(),run))
        self.event(run,'transition',{'from':old,'to':state})

    def submit(self,c,rows,model,provider,calibration):
        validate(c,rows,model)
        delivery=plan(c,rows,provider,calibration)
        existing=self.db.execute('SELECT id,contract FROM runs WHERE id=?',(c['id'],)).fetchone()
        if existing:
            if existing['contract']!=canonical(c): raise ValueError('Contract ID reused with different content')
            return c['id']
        with self.db:
            self.db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,NULL)',(c['id'],canonical(c),canonical(model),canonical(provider),'draft',now()))
            self.db.executemany('INSERT INTO work(run,id,input,state) VALUES(?,?,?,?)',[(c['id'],r['id'],canonical(r),'pending') for r in rows])
            self.event(c['id'],'submitted',{'contract_hash':digest(c),'calibration':calibration})
            self.transition(c['id'],'qualified')
            self.transition(c['id'],'planned')
            self.event(c['id'],'plan',delivery)
        return c['id']

    def approve(self,run):
        with self.db: self.transition(run,'approved')

    def cancel(self,run):
        with self.db: self.transition(run,'canceled')

    def lease(self,run,seconds=30):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            rr=self.get(run)
            if rr['state']!='running': return None
            c=json.loads(rr['contract'])
            if time.time()>c['deadline_epoch']:
                self.transition(run,'failed'); return None
            expired=self.db.execute("SELECT id FROM work WHERE run=? AND state='active' AND expires<=?",(run,time.time())).fetchall()
            for r in expired:
                self.db.execute("UPDATE work SET state='retry',lease=NULL WHERE run=? AND id=?",(run,r['id']))
                self.event(run,'lease_expired',{'id':r['id'],'uncertain_external_usd':0})
            self.db.execute("UPDATE work SET state='failed' WHERE run=? AND state IN ('retry','pending') AND attempts>=?",(run,c['retry_limit']+1))
            if self.db.execute("SELECT count(*) FROM work WHERE run=? AND state='active'",(run,)).fetchone()[0]: return None
            r=self.db.execute("SELECT * FROM work WHERE run=? AND state IN ('pending','retry') ORDER BY id LIMIT 1",(run,)).fetchone()
            if r is None: return None
            # All cost components are exactly zero for this adapter; nonzero providers are blocked before planning.
            if c['budget_usd']<0: raise ValueError('Budget circuit breaker')
            token=uuid.uuid4().hex
            self.db.execute("UPDATE work SET state='active',attempts=attempts+1,lease=?,expires=? WHERE run=? AND id=?",(token,time.time()+seconds,run,r['id']))
            self.event(run,'leased',{'id':r['id'],'token':token,'reserved_external_usd':0})
            return dict(r),token

    def grid_gate(self,run,signal=None):
        """True if work may be leased now. Work stops during a contract peak window or while
        the operator signal says the grid needs the power. Each stop and restart is a durable,
        auditable event; already completed work is never repeated."""
        c=json.loads(self.get(run)['contract']); now_s=time.time()
        windows=(c.get('grid') or {}).get('peak_windows',[])
        reason='peak window' if any(a<=now_s<b for a,b in windows) else 'operator signal' if signal is not None and not signal() else None
        last=self.db.execute("SELECT kind FROM events WHERE run=? AND kind IN ('grid_pause','grid_resume') ORDER BY seq DESC LIMIT 1",(run,)).fetchone()
        paused=last is not None and last['kind']=='grid_pause'
        with self.db:
            if reason and not paused:
                done=self.db.execute("SELECT count(*) FROM work WHERE run=? AND state IN ('completed','accepted')",(run,)).fetchone()[0]
                self.event(run,'grid_pause',{'reason':reason,'completed_items':done})
            elif not reason and paused:
                self.event(run,'grid_resume',{'resume_seconds_contracted':(c.get('grid') or {}).get('resume_seconds',0)})
        return reason is None

    def ingest(self,run,item,token,output,elapsed):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            r=self.db.execute('SELECT * FROM work WHERE run=? AND id=?',(run,item)).fetchone()
            if self.get(run)['state']!='running' or r is None or r['state']!='active' or r['lease']!=token or r['expires']<=time.time(): return False
            model=json.loads(self.get(run)['model'])
            valid=isinstance(output,dict) and set(output)=={'id','label'} and output['id']==item and output['label'] in model['counts']
            if not math.isfinite(elapsed) or elapsed<0: raise ValueError('Invalid duration')
            self.db.execute('UPDATE work SET state=?,output=?,seconds=seconds+?,lease=NULL WHERE run=? AND id=?',('completed' if valid else 'retry',canonical(output),elapsed,run,item))
            self.event(run,'result' if valid else 'invalid_output',{'id':item,'seconds':elapsed})
            return valid

    def execute(self,run,crash_after=None,grid_signal=None):
        if self.get(run)['state']=='approved':
            with self.db: self.transition(run,'running')
        if self.get(run)['state']!='running': raise ValueError('Run must be approved or running')
        model=json.loads(self.get(run)['model'])
        count=0
        while self.grid_gate(run,grid_signal) and (job:=self.lease(run)) is not None:
            r,token=job
            start=time.perf_counter()
            output={'id':r['id'],'label':predict(model,json.loads(r['input'])['text'])}
            self.ingest(run,r['id'],token,output,time.perf_counter()-start)
            count+=1
            if crash_after==count: raise InterruptedError('Synthetic interruption after durable checkpoint')
        if self.get(run)['state']!='running': return
        states=[r[0] for r in self.db.execute('SELECT state FROM work WHERE run=?',(run,))]
        if 'active' in states or any(s in ('pending','retry') for s in states): return
        with self.db:
            self.transition(run,'verifying')
            c=json.loads(self.get(run)['contract'])
            rows=self.db.execute('SELECT * FROM work WHERE run=?',(run,)).fetchall()
            completed=[r for r in rows if r['state']=='completed']
            accuracy=sum(json.loads(r['output'])['label']==json.loads(r['input'])['label'] for r in completed)/max(len(completed),1)
            decision=len(completed)/len(rows)>=c['completion_fraction'] and accuracy>=c['min_accuracy'] and time.time()<=c['deadline_epoch']
            for r in completed: self.db.execute("UPDATE work SET state='accepted' WHERE run=? AND id=?",(run,r['id']))
            self.event(run,'verification',{'accuracy':accuracy,'completeness':len(completed)/len(rows),'accepted':decision})
            self.transition(run,'completed' if decision else 'failed')
            self.db.execute('INSERT OR REPLACE INTO observations VALUES(?,?,?,?,?)',(run,c['model_hash'],json.loads(self.get(run)['provider'])['id'],sum(r['seconds'] for r in rows),len(completed)))

    def receipt(self,run):
        rr=self.get(run)
        if rr['state'] not in ('completed','failed','canceled'): raise ValueError('Run not terminal')
        rows=self.db.execute('SELECT * FROM work WHERE run=? ORDER BY rowid',(run,)).fetchall()
        c=json.loads(rr['contract'])
        outputs=[json.loads(r['output']) for r in rows if r['state']=='accepted']
        events=[dict(r) for r in self.db.execute('SELECT time,kind,details FROM events WHERE run=? ORDER BY seq',(run,))]
        accuracy=sum(json.loads(r['output'])['label']==json.loads(r['input'])['label'] for r in rows if r['state']=='accepted')/max(len(outputs),1)
        payload={'version':1,'run_id':run,'contract':c,'contract_hash':digest(c),'model_hash':digest(json.loads(rr['model'])),
                 'dataset_hash':digest([json.loads(r['input']) for r in rows]),
                 'provider':json.loads(rr['provider']),'environment':{'python':platform.python_version(),'platform':platform.platform()},
                 'started':rr['started'],'finished':rr['finished'],'state':rr['state'],'accepted_count':len(outputs),'rejected_count':len(rows)-len(outputs),
                 'accuracy':accuracy,'outputs':outputs,'outputs_hash':digest(outputs),
                 'output_commitment':output_commitment(outputs,{r['id']:json.loads(r['input'])['text'] for r in rows}),
                 'grid':{'pauses':sum(e['kind']=='grid_pause' for e in events),'resumes':sum(e['kind']=='grid_resume' for e in events)},
                 'costs':{'actual_external_usd':0,'estimated_external_usd':0,'reserved_external_usd':0,'uncertain_external_usd':0,'electricity_and_hardware_usd':None},
                 'billed_seconds':0,'measured_inference_seconds':sum(r['seconds'] for r in rows),'attempts':sum(r['attempts'] for r in rows),'events':events,
                 'limitations':['Synthetic authored corpus; not representative customer accuracy','Real local Naive Bayes inference, not GPU or LLM benchmark','No provider invoice; local electricity and hardware unmeasured','Unsigned integrity hashes are not proof of correct computation','Single calibration; no deadline probability guarantee'],
                 'accepted':rr['state']=='completed'}
        return {'payload':payload,'sha256':digest(payload)}


def output_commitment(outputs, texts):
    """Merkle commitment (steppe/audit.py leaf format) over accepted outputs, so a buyer can audit a sample."""
    from .audit import merkle_root
    hashes=[hashlib.sha256(texts[o['id']].encode()).hexdigest() for o in outputs]
    records=[{'id':o['id'],'input_sha256':h,'output':o['label']} for o,h in zip(outputs,hashes)]
    return {'scheme':'steppe-merkle-v1','n':len(records),'root':merkle_root(records) if records else None,'input_sha256':hashes}


def grid_events_consistent(events):
    """No result may be recorded between a grid pause and the next resume."""
    paused=False
    for e in events:
        if e['kind']=='grid_pause': paused=True
        elif e['kind']=='grid_resume': paused=False
        elif e['kind'] in ('result','leased') and paused: return False
    return True


def verify_receipt(receipt):
    try:
        p=receipt['payload']
        if 'output_commitment' in p:
            from .audit import merkle_root
            oc=p['output_commitment']
            records=[{'id':o['id'],'input_sha256':h,'output':o['label']} for o,h in zip(p['outputs'],oc['input_sha256'])]
            if oc['n']!=len(p['outputs']) or len(oc['input_sha256'])!=len(p['outputs']) or oc['root']!=(merkle_root(records) if records else None): return False
        if 'grid' in p and not grid_events_consistent(p['events']): return False
        return (receipt['sha256']==digest(p) and p['contract_hash']==digest(p['contract'])
                and p['model_hash']==p['contract']['model_hash']
                and p['dataset_hash']==p['contract']['dataset_hash']
                and p['outputs_hash']==digest(p['outputs'])
                and p['accepted_count']==len(p['outputs'])
                and len({r['id'] for r in p['outputs']})==len(p['outputs']))
    except (KeyError,TypeError,ValueError): return False


def verify_bundle(directory):
    """Reconcile persisted evidence and independently rerun the pinned local classifier."""
    directory=Path(directory)
    try:
        receipt=json.loads((directory/'receipt.json').read_text())
        model=json.loads((directory/'model.json').read_text())
        rows=json.loads((directory/'dataset.json').read_text())
        contract=json.loads((directory/'contract.json').read_text())
        validate(contract,rows,model)
        p=receipt['payload']
        if not verify_receipt(receipt) or p['contract']!=contract: return False
        expected={r['id']:r for r in rows}
        correct=0
        for out in p['outputs']:
            if out['id'] not in expected or set(out)!={'id','label'}: return False
            row=expected[out['id']]
            if out['label']!=predict(model,row['text']): return False
            correct+=out['label']==row['label']
        accuracy=correct/max(len(p['outputs']),1)
        decision=len(p['outputs'])/len(rows)>=contract['completion_fraction'] and accuracy>=contract['min_accuracy']
        return (p['accuracy']==accuracy and p['rejected_count']==len(rows)-len(p['outputs'])
                and (not p['accepted'] or decision))
    except (OSError,ValueError,KeyError,TypeError): return False
