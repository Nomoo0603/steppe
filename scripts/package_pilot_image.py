"""Local-only packaging; does not push an image or provision resources."""
import hashlib,json,shutil,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];model=root/'data/models/steppe-fp16'
lock=json.loads((root/'data/shared-model-lock.json').read_text())
if shutil.disk_usage(root).free<25_000_000_000:raise SystemExit('Need at least25GB free for base-image import, model context, snapshot and export; use an adequately sized owner-controlled build host. No files/resources changed')
for name,h in lock['files'].items():
 if hashlib.sha256((model/name).read_bytes()).hexdigest()!=h:raise ValueError('Shared artifact mismatch')
subprocess.run(['docker','build','--platform','linux/amd64','--build-context','weights='+str(model),'-f','worker/Dockerfile.pilot','-t','steppe-pilot:milestone3','.'],cwd=root,check=True)
print('Local self-contained pilot image built; no registry upload or GPU execution authorized/performed')
