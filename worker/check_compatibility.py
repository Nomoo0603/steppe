"""Offline state-dict compatibility check on x86 CPU; explicitly NOT GPU validation."""
import json,os,platform
from pathlib import Path
import torch
from transformers import AutoConfig,AutoModelForCausalLM,AutoTokenizer
from safetensors import safe_open
from handler import load_manifest,verify_files,validate
manifest=load_manifest();root=Path(os.environ.get('STEPPE_MODEL_DIR','/models/steppe-fp16'));verify_files(root,manifest)
config=AutoConfig.from_pretrained(root,local_files_only=True,trust_remote_code=False)
with torch.device('meta'):model=AutoModelForCausalLM.from_config(config,attn_implementation='eager',torch_dtype=torch.float16)
expected={k:tuple(v.shape) for k,v in model.state_dict().items()};found={}
for path in root.glob('*.safetensors'):
 with safe_open(path,framework='pt',device='cpu') as tensors:
  for key in tensors.keys():found[key]=tuple(tensors.get_slice(key).get_shape())
missing=set(expected)-set(found)
if config.tie_word_embeddings and 'lm_head.weight' in missing and 'model.embed_tokens.weight' in found:missing.remove('lm_head.weight')
wrong={k:(expected[k],found[k]) for k in found.keys()&expected.keys() if found[k]!=expected[k]}
extra=set(found)-set(expected)
if missing or extra or wrong:raise ValueError({'missing':sorted(missing),'extra':sorted(extra),'shape_mismatch':wrong})
tokenizer=AutoTokenizer.from_pretrained(root,local_files_only=True,trust_remote_code=False,extra_special_tokens={})
rows=json.loads(Path('/dataset.json').read_text());prompt=tokenizer.apply_chat_template([{'role':'user','content':manifest['prompt']+rows[0]['text']}],tokenize=False,add_generation_prompt=True)
print(json.dumps({'kind':'measured_x86_container_compatibility_not_gpu_execution','platform':platform.machine(),'uid':os.getuid(),'torch':torch.__version__,'cuda_runtime_compiled':torch.version.cuda,'cuda_device_available':torch.cuda.is_available(),'artifact_hash':manifest['artifact_hash'],'checked_tensor_count':len(found),'missing_keys':sorted(missing),'unexpected_keys':sorted(extra),'shape_mismatch':wrong,'first_input_tokens':len(tokenizer.encode(prompt)),'no_network':True},indent=2))
assert platform.machine()=='x86_64' and torch.version.cuda is not None and os.getuid()==10001
