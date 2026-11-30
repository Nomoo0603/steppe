import json,hashlib,struct,os,time
from pathlib import Path
import mlx.core as mx
mx.set_default_device(mx.gpu);mx.eval(mx.ones((1,),dtype=mx.float16))
from mlx_lm.convert import convert
root=Path('/opt/steppe-assets/cuda-export');lock=json.loads(Path('/opt/steppe/data/shared-model-lock.json').read_text());order=json.loads(Path('/opt/steppe-results/mac-export-order.json').read_text())
print(json.dumps({'conversion_device':str(mx.default_device()),'started_epoch':time.time()}),flush=True)
convert('/opt/steppe-assets/source-4bit',mlx_path=str(root),dequantize=True,dtype='float16',trust_remote_code=False)
source=root/'model.safetensors';target=root/'canonical.safetensors'
with source.open('rb') as inp:
 length=struct.unpack('<Q',inp.read(8))[0];old=json.loads(inp.read(length));assert set(order)==set(old)-{'__metadata__'};new={'__metadata__':old['__metadata__']};offset=0
 for name in order:
  descriptor=old[name];size=descriptor['data_offsets'][1]-descriptor['data_offsets'][0];new[name]={**descriptor,'data_offsets':[offset,offset+size]};offset+=size
 header=json.dumps(new,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
 with target.open('wb') as out:
  out.write(struct.pack('<Q',len(header)));out.write(header)
  for name in order:
   start,end=old[name]['data_offsets'];inp.seek(8+length+start);remaining=end-start
   while remaining:
    block=inp.read(min(1048576,remaining));assert block;out.write(block);remaining-=len(block)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
actual=sha(target);matched=actual==lock['files']['model.safetensors']
proof={'conversion_device':str(mx.default_device()),'canonical_sha256':actual,'expected_sha256':lock['files']['model.safetensors'],'matched':matched,'finished_epoch':time.time(),'header_bytes':len(header)}
Path('/opt/steppe-results/cuda-export-verification.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof),flush=True)
assert matched,'CUDA export still differs; no inference authorized on mismatched weights'
destination=Path('/opt/steppe-assets/steppe-fp16');os.replace(target,destination/'model.safetensors')
config=Path('/opt/steppe-results/canonical-tokenizer-config.json').read_bytes();assert hashlib.sha256(config).hexdigest()==lock['files']['tokenizer_config.json'];(destination/'tokenizer_config.json').write_bytes(config)
assert all(sha(destination/name)==expected for name,expected in lock['files'].items())
(destination/'steppe-manifest.json').write_text(json.dumps(lock,sort_keys=True,separators=(',',':'))+'\n')
Path('/opt/steppe-assets/artifact-verification.json').write_text(json.dumps({'artifact_hash':lock['artifact_hash'],'files_verified':lock['files'],'conversion_device':'Linux MLX CUDA','canonical_serialization':True,'original_file_hashes_all_matched':True,'inference_performed':False,'cuda_export_verification':proof},indent=2)+'\n')
print('ALL ORIGINAL FILE HASHES MATCH',flush=True)
