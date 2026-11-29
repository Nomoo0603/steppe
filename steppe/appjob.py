import sys
from .engine import canonical
from .llm import MLXAdapter,LLMEngine,check_weights,assets
from .server import DB,BASE
run=sys.argv[1]; e=LLMEngine(DB)
try:
 if e.get(run)['state']!='canceled':
  check_weights(assets()[3]); e.adapter=MLXAdapter(); e.execute(run)
except Exception as error:
 with e.db:
  e.event(run,'worker_error',{'type':type(error).__name__,'message':str(error)[:500]})
  if e.get(run)['state']=='approved': e.transition(run,'running')
  if e.get(run)['state']=='running': e.transition(run,'failed')
finally:
 if e.get(run)['state'] in ('completed','failed','canceled'):
  r=e.receipt(run); (BASE/run/'receipt.json').write_text(canonical(r)+'\n'); (BASE/run/'outputs.json').write_text(canonical(r['payload']['outputs'])+'\n')
 e.db.close()
