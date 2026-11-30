import json,subprocess,time,sys,os,hashlib,tarfile,platform
from pathlib import Path
ROOT=Path('/opt/steppe');RESULT=Path('/opt/steppe-results');RESULT.mkdir(exist_ok=True)
LOG=Path('/opt/steppe-operation.log');stage='preflight'
def status(state,**values):
 temp=RESULT/'status.tmp';temp.write_text(json.dumps({'state':state,'stage':stage,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**values})+'\n');temp.replace(RESULT/'status.json')
def run(label,args,seconds,env=None):
 global stage
 stage=label;status('running');begin=time.monotonic()
 with LOG.open('a') as log:
  log.write('\nSTAGE '+label+'\n');log.flush()
  subprocess.run(args,cwd=ROOT,env={**os.environ,**(env or {})},stdout=log,stderr=subprocess.STDOUT,timeout=seconds,check=True)
 with (RESULT/'stage-timings.jsonl').open('a') as f:f.write(json.dumps({'stage':label,'seconds':time.monotonic()-begin})+'\n')
try:
 raw=Path('/opt/steppe-worker.tar').read_bytes()
 assert hashlib.sha256(raw).hexdigest()=='1a3ed51d14c80b6790dc51b71df9a2554a818ad6fec5563d97da8ab767db4de1'
 ROOT.mkdir(exist_ok=True)
 with tarfile.open(fileobj=__import__('io').BytesIO(raw)) as a:
  for m in a.getmembers():
   p=(ROOT/m.name).resolve();assert m.isfile() and ROOT in p.parents and m.size<=2000000
   p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(a.extractfile(m).read())
 bundle=json.loads((ROOT/'bundle-manifest.json').read_text())
 assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in bundle['files'].items())
 (RESULT/'bundle-manifest.json').write_text(json.dumps(bundle,indent=2)+'\n')
 envinfo={'platform':platform.platform(),'python':sys.version,'cuda_smi':subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv'],text=True),'cgroup_memory_max':Path('/sys/fs/cgroup/memory.max').read_text() if Path('/sys/fs/cgroup/memory.max').exists() else None,'cpu_quota':Path('/sys/fs/cgroup/cpu.max').read_text() if Path('/sys/fs/cgroup/cpu.max').exists() else None,'provider_allocated_host_ram_gb':31,'provider_gpu_count':1,'api_key_on_worker':bool(os.environ.get('RUNPOD_API_KEY'))}
 assert not envinfo['api_key_on_worker']
 (RESULT/'environment.json').write_text(json.dumps(envinfo,indent=2)+'\n')
 run('conversion_environment',['python3','-m','venv','.convert'],30)
 run('conversion_dependencies',['.convert/bin/python','-m','pip','install','--no-cache-dir','--only-binary=:all:','--progress-bar','off','--disable-pip-version-check','-r','worker/requirements-convert.txt'],300)
 run('exact_artifact_materialization',['.convert/bin/python','worker/materialize_shared.py','--root','/opt/steppe-assets'],900,{'STEPPE_REMOTE_PREPARE':'1','OMP_NUM_THREADS':'4','OPENBLAS_NUM_THREADS':'4'})
 (RESULT/'artifact-verification.json').write_bytes(Path('/opt/steppe-assets/artifact-verification.json').read_bytes())
 (RESULT/'conversion-packages.txt').write_text(subprocess.check_output([str(ROOT/'.convert/bin/python'),'-m','pip','freeze'],text=True))
 run('runtime_environment',['python3','-m','venv','--system-site-packages','.runtime'],30)
 run('runtime_dependencies',['.runtime/bin/python','-m','pip','install','--no-cache-dir','--only-binary=:all:','--progress-bar','off','--disable-pip-version-check','-r','worker/requirements-pod.txt'],240)
 (RESULT/'runtime-packages.txt').write_text(subprocess.check_output([str(ROOT/'.runtime/bin/python'),'-m','pip','freeze'],text=True))
 run('cuda_runtime_check',['.runtime/bin/python','-c','import torch,json; assert torch.__version__.startswith("2.8.0"); assert torch.version.cuda=="12.8"; assert torch.cuda.is_available(); assert torch.cuda.device_count()==1; assert torch.cuda.get_device_properties(0).total_memory>=15*1024**3; print(json.dumps({"torch":torch.__version__,"cuda_runtime":torch.version.cuda,"device":torch.cuda.get_device_name(0),"vram_bytes":torch.cuda.get_device_properties(0).total_memory}))'],45)
 run('nvidia_reference',['.runtime/bin/python','worker/pod_benchmark.py','--out','/opt/steppe-results/reference'],300,{'STEPPE_REMOTE_EXECUTE':'1','STEPPE_MODEL_DIR':'/opt/steppe-assets/steppe-fp16','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1','TOKENIZERS_PARALLELISM':'false','OMP_NUM_THREADS':'4'})
 status('completed',inference_completed=True)
except BaseException as e:
 status('failed',error_type=type(e).__name__,error=str(e)[:400]);raise
