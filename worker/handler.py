"""Allowlisted offline runtime shared by direct, native-queue and STEPPE methods.
No paid execution or CUDA validation is implied by importing this module.
"""
import hashlib,json,os,time,threading
from pathlib import Path
MODEL_ID='mlx-community/Qwen2.5-1.5B-Instruct-4bit'
# Exact trusted manifest is baked into the image, independent of mounted weights.
LOCK_PATH=Path(__file__).with_name('shared-model-lock.json')
SOURCE_TOKENIZER_PATH=Path(__file__).with_name('source-tokenizer-config.json')
MODEL=None;TOKENIZER=None;MANIFEST=None;RUNTIME={};LOAD_LOCK=threading.Lock()

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def fingerprint(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def validate(data):
 if not isinstance(data,dict) or set(data)!= {'id','text'} or not isinstance(data['id'],str) or not 1<=len(data['id'])<=128 or not isinstance(data['text'],str) or not 1<=len(data['text'])<=10000:raise ValueError('Only bounded id/text inputs accepted')
 return data

def load_manifest():
 if not LOCK_PATH.exists():raise ValueError('Pinned shared artifact manifest required')
 manifest=json.loads(LOCK_PATH.read_text());unsigned={k:v for k,v in manifest.items() if k!='artifact_hash'}
 if fingerprint(unsigned)!=manifest['artifact_hash']:raise ValueError('Manifest hash mismatch')
 return manifest

def verify_files(directory,manifest):
 root=Path(directory).resolve()
 for name,expected in manifest['files'].items():
  file=(root/name).resolve()
  if file.parent!=root or not file.is_file():raise ValueError('Model/tokenizer artifact integrity failure')
  value=hashlib.sha256()
  with file.open('rb') as stream:
   for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
  if value.hexdigest()!=expected:raise ValueError('Model/tokenizer artifact integrity failure')

def trusted_chat_template(manifest):
 data=SOURCE_TOKENIZER_PATH.read_bytes()
 if len(data)>100000 or hashlib.sha256(data).hexdigest()!=manifest['source_files']['tokenizer_config.json']:raise ValueError('Source tokenizer configuration hash mismatch')
 template=json.loads(data).get('chat_template')
 if not isinstance(template,str) or not template:raise ValueError('Pinned chat template required')
 return template

def initialize():
 global MODEL,TOKENIZER,MANIFEST,RUNTIME
 if MODEL is not None:return
 with LOAD_LOCK:
  if MODEL is not None:return
  begin=time.perf_counter();manifest=load_manifest();directory=os.environ.get('STEPPE_MODEL_DIR','/models/steppe-fp16');verify_files(directory,manifest);template=trusted_chat_template(manifest)
  verified=time.perf_counter()
  import torch
  from transformers import AutoModelForCausalLM,AutoTokenizer
  from transformers.models.qwen2 import modeling_qwen2
  from safe_attention import eager_fp32_scores
  modeling_qwen2.eager_attention_forward=eager_fp32_scores
  imported=time.perf_counter();cuda=torch.cuda.is_available()
  # CPU fallback is for compatibility testing only and preserves declared FP16.
  if not cuda and os.environ.get('STEPPE_ALLOW_CPU')!='1':raise RuntimeError('NVIDIA CUDA unavailable; worker refuses CPU substitution')
  TOKENIZER=AutoTokenizer.from_pretrained(directory,local_files_only=True,trust_remote_code=False,padding_side='left',extra_special_tokens={})
  if TOKENIZER.chat_template is not None and TOKENIZER.chat_template!=template:raise ValueError('Unpinned chat template differs from source')
  TOKENIZER.chat_template=template
  TOKENIZER.pad_token=TOKENIZER.eos_token
  MODEL=AutoModelForCausalLM.from_pretrained(directory,local_files_only=True,trust_remote_code=False,torch_dtype=torch.float16,attn_implementation='eager').to('cuda' if cuda else 'cpu').eval()
  if cuda:torch.cuda.synchronize()
  MANIFEST=manifest;RUNTIME={'initialization_seconds':time.perf_counter()-begin,'integrity_check_seconds':verified-begin,'runtime_import_seconds':imported-verified,'model_load_seconds':time.perf_counter()-imported,'device':'cuda' if cuda else 'cpu','torch':torch.__version__,'cuda_runtime':torch.version.cuda,'gpu':torch.cuda.get_device_name(0) if cuda else None,'precision':str(MODEL.dtype).replace('torch.',''),'artifact_hash':manifest['artifact_hash'],'attention':'eager_fp32_scores_v1','attention_score_dtype':'float32','chat_template_sha256':hashlib.sha256(template.encode()).hexdigest()}

def infer(items,batch_size=8):
 for item in items:validate(item)
 if not 1<=len(items)<=256 or batch_size!=8:raise ValueError('Use 1–256 inputs and frozen batch size8')
 initialize()
 import torch
 results=[];start=time.perf_counter()
 for offset in range(0,len(items),batch_size):
  group=items[offset:offset+batch_size]
  prompts=[TOKENIZER.apply_chat_template([{'role':'user','content':MANIFEST['prompt']+r['text']}],add_generation_prompt=True,tokenize=False) for r in group]
  encoded=TOKENIZER(prompts,return_tensors='pt',padding=True).to(MODEL.device)
  if MODEL.device.type=='cuda':torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
  began=time.perf_counter()
  with torch.inference_mode():output=MODEL.generate(**encoded,max_new_tokens=4,do_sample=False,pad_token_id=TOKENIZER.eos_token_id,use_cache=True)
  if MODEL.device.type=='cuda':torch.cuda.synchronize()
  generated=output[:,encoded['input_ids'].shape[1]:].cpu();elapsed=time.perf_counter()-began
  for index,tokens in enumerate(generated):
   ids=tokens.tolist();stop=next((i+1 for i,t in enumerate(ids) if t==TOKENIZER.eos_token_id),len(ids));ids=ids[:stop]
   raw=TOKENIZER.decode(ids,skip_special_tokens=True).strip();label=MANIFEST['labels'][int(raw)-1] if raw in ('1','2','3','4') else None
   results.append({'id':group[index]['id'],'label':label,'raw':raw,'input_tokens':int(encoded['attention_mask'][index].sum().item()),'output_tokens':len(ids),'batch_seconds':elapsed,'batch_id':offset//batch_size,'peak_cuda_bytes':torch.cuda.max_memory_allocated() if MODEL.device.type=='cuda' else None})
 return {'results':results,'runtime':RUNTIME,'warm_inference_seconds':time.perf_counter()-start,'input_tokens':sum(r['input_tokens'] for r in results),'output_tokens':sum(r['output_tokens'] for r in results)}

def handler(job):
 begin=time.perf_counter();cold=MODEL is None;data=job['input'];manifest=load_manifest()
 if not isinstance(data,dict) or set(data)!= {'items','artifact_hash','batch_size'} or data['artifact_hash']!=manifest['artifact_hash']:raise ValueError('Only the pinned artifact and bounded batch payload are accepted')
 if not isinstance(data['items'],list) or not 1<=len(data['items'])<=256 or len({r['id'] for r in data['items']})!=len(data['items']):raise ValueError('Duplicate/oversized batch')
 for row in data['items']:validate(row)
 result=infer(data['items'],data['batch_size']);result['handler_total_seconds']=time.perf_counter()-begin;result['cold_start_in_handler']=cold;return result
if __name__=='__main__':
 import runpod
 runpod.serverless.start({'handler':handler})
