"""Finalize the MLX-produced dense FP16 artifact. Never publish/download model code."""
import hashlib,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from steppe.engine import canonical,digest
from steppe.llm import assets,check_weights,PROMPT,LABELS
root=Path(__file__).resolve().parents[1]; source=root/'data/models/steppe-fp16'
lock,rows,_,model=assets();check_weights(model)
config=json.loads((source/'config.json').read_text());config['torch_dtype']='float16';config['dtype']='float16'
if 'quantization' in config or 'quantization_config' in config:raise ValueError('Artifact still quantized')
(source/'config.json').write_text(json.dumps(config,indent=2)+'\n')
files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.iterdir()) if p.is_file() and p.suffix in ('.json','.safetensors','.txt','.model')}
manifest={'version':1,'source_model':lock['model'],'source_revision':lock['revision'],'source_files':model['files'],'derivation':'mlx-lm==0.32.2 convert --dequantize --dtype float16; config dtype explicitly float16; no training','precision':'float16','tokenizer_revision':lock['tokenizer_revision'],'prompt':PROMPT,'labels':LABELS,'configuration':{'max_new_tokens':4,'do_sample':False,'temperature':0,'batch_size':8,'attention':'eager','use_cache':True},'dataset_hash':digest(rows),'files':files,'license':'Apache-2.0','limitations':['Dequantization preserves information already lost in original4-bit checkpoint; not original upstream full-precision weights','MLX quantized matmul and dense FP16 may produce different predictions; compare quality before external economics']}
manifest['artifact_hash']=digest(manifest)
(root/'data/shared-model-lock.json').write_text(json.dumps(manifest,indent=2)+'\n')
(source/'steppe-manifest.json').write_text(canonical(manifest)+'\n')
print(manifest['artifact_hash'],sum((source/name).stat().st_size for name in files),'bytes')
