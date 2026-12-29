"""The probe that steppe accept runs on the machine: device facts, the pinned model and its answers.

Needs torch and transformers (the versions in the pilot image). Planted faults (--plant) exist only to
test accept and are labelled as synthetic in the receipt.
"""
import hashlib
import json
import platform
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'data/shared-model-lock.json'
REQUESTS = ROOT / 'data/banking77-evaluation.json'
BATCH = 8  # the frozen batch size of worker/handler.py


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def parse_label(raw, labels):
    """The same rule as worker/handler.py: exactly one of the digits 1 to 4, else invalid."""
    return labels[int(raw) - 1] if raw in ('1', '2', '3', '4') else None


def smi(fields):
    """nvidia-smi values for the first GPU; never asks for serial numbers, UUIDs or bus IDs."""
    if not shutil.which('nvidia-smi'):
        return {}
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=' + ','.join(fields), '--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=20).stdout.splitlines()[0]
    except (subprocess.SubprocessError, OSError, IndexError):
        return {}
    values = [v.strip() for v in out.split(',')]
    return dict(zip(fields, values)) if len(values) == len(fields) else {}


def cpu_name():
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.startswith('model name'):
                return 'CPU ' + line.split(':', 1)[1].strip()
    except OSError:
        pass
    return 'CPU ' + (platform.processor() or platform.machine())


class TorchProbe:
    def __init__(self, model_dir, device='auto', limit=None, plant='none', threads=4):
        self.model_dir, self.want, self.limit, self.plant, self.threads = Path(model_dir), device, limit, plant, threads
        self.model = self.tokenizer = None

    # ---- facts ----
    def facts(self):
        facts = {'compute_available': False}
        try:
            import torch
        except ImportError:
            facts['compute_error'] = 'PyTorch is not installed, so the GPU could not be tested.'
            return facts
        facts['torch_version'] = torch.__version__
        if self.plant == 'no-gpu':
            facts['compute_error'] = 'No GPU could be used (planted fault).'
            return facts
        cuda = torch.cuda.is_available()
        if self.want == 'cuda' and not cuda or self.want == 'auto' and not cuda:
            facts['compute_error'] = 'PyTorch sees no usable NVIDIA GPU (CUDA unavailable), so nothing else could be tested.'
            return facts
        self.device = 'cuda' if cuda and self.want != 'cpu' else 'cpu'
        torch.set_num_threads(self.threads)
        facts['device'] = self.device
        if self.device == 'cuda':
            p = torch.cuda.get_device_properties(0)
            facts.update(device_name=p.name, memory_gb=round(p.total_memory / 2 ** 30, 1), sm_count=p.multi_processor_count,
                         compute_capability='%d.%d' % (p.major, p.minor), cuda_version=torch.version.cuda)
            info = smi(['driver_version', 'power.limit', 'power.default_limit'])
            facts['driver_version'] = info.get('driver_version')
            for key, field in (('power_limit_w', 'power.limit'), ('power_default_limit_w', 'power.default_limit')):
                try:
                    facts[key] = float(info[field])
                except (KeyError, ValueError):
                    facts[key] = None
        else:
            facts.update(device_name=cpu_name(), memory_gb=None, sm_count=None, compute_capability=None, cuda_version=None)
        try:
            torch.backends.cuda.matmul.allow_tf32 = False
            gen = torch.Generator().manual_seed(0)
            a, b = torch.randn(512, 512, generator=gen), torch.randn(512, 512, generator=gen)
            expected = a @ b
            got = (a.to(self.device) @ b.to(self.device)).cpu()
            facts['compute_available'] = True
            facts['matmul_finite'] = bool(torch.isfinite(got).all())
            facts['matmul_matches_cpu'] = bool(torch.allclose(got, expected, rtol=1e-3, atol=1e-3))
        except Exception as error:  # a broken GPU fails here in many different ways
            facts['compute_error'] = 'A first computation on the GPU failed (%s).' % type(error).__name__
            return facts
        lock = json.loads(LOCK.read_text())
        bad = [name for name, want in lock['files'].items()
               if not (self.model_dir / name).is_file() or sha256_file(self.model_dir / name) != want]
        facts['model_hashes_ok'] = not bad
        facts['model_files_mismatched'] = bad
        return facts

    # ---- model ----
    def _load(self):
        if self.model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        from transformers.models.qwen2 import modeling_qwen2
        sys.path.insert(0, str(ROOT / 'worker'))
        from safe_attention import eager_fp32_scores
        self._attention = {'fp16-eager': modeling_qwen2.eager_attention_forward, 'safe': eager_fp32_scores}
        self._module = modeling_qwen2
        self.lock = json.loads(LOCK.read_text())
        self.rows = json.loads(REQUESTS.read_text())[:self.limit]
        self.model = AutoModelForCausalLM.from_pretrained(self.model_dir, local_files_only=True, trust_remote_code=False,
                                                          torch_dtype=torch.float16, attn_implementation='eager').to(self.device).eval()
        tok = AutoTokenizer.from_pretrained(self.model_dir, local_files_only=True, trust_remote_code=False,
                                            padding_side='left', extra_special_tokens={})
        template = json.loads((ROOT / 'worker/source-tokenizer-config.json').read_text())['chat_template']
        if tok.chat_template is not None and tok.chat_template != template:
            raise SystemExit('Unpinned chat template differs from the source template')
        tok.chat_template, tok.pad_token = template, tok.eos_token
        self.tokenizer = tok
        self._plant_weights()

    def _plant_weights(self):
        import torch
        if self.plant == 'weight-bitflip':  # one FP16 weight: flip the top exponent bit (synthetic)
            weight = self.model.model.layers[2].mlp.down_proj.weight
            with torch.no_grad():
                bits = weight.data.view(torch.int16)
                old = int(bits[0, 0].item()) & 0xFFFF
                bits[0, 0] = struct.unpack('<h', struct.pack('<H', old ^ (1 << 14)))[0]
        elif self.plant == 'weight-int4':  # every linear weight round-tripped through 4-bit groups of 128 (synthetic)
            with torch.no_grad():
                for layer in self.model.model.layers:
                    for m in (layer.self_attn.q_proj, layer.self_attn.k_proj, layer.self_attn.v_proj, layer.self_attn.o_proj,
                              layer.mlp.gate_proj, layer.mlp.up_proj, layer.mlp.down_proj):
                        w = m.weight.float().reshape(m.weight.shape[0], -1, 128)
                        scale = w.abs().amax(dim=-1, keepdim=True).clamp(min=1e-12) / 7
                        m.weight.copy_(((w / scale).round().clamp(-8, 7) * scale).reshape(m.weight.shape).to(m.weight.dtype))

    def _generate(self, texts, max_new_tokens):
        import torch
        enc = self.tokenizer(texts, return_tensors='pt', padding=True).to(self.device)
        with torch.inference_mode():
            out = self.model.generate(**enc, max_new_tokens=max_new_tokens, do_sample=False,
                                      pad_token_id=self.tokenizer.eos_token_id, use_cache=True)
        eos = self.tokenizer.eos_token_id
        result = []
        for row in range(len(texts)):
            ids = out[row, enc['input_ids'].shape[1]:].tolist()
            ids = ids[:next((k + 1 for k, v in enumerate(ids) if v == eos), len(ids))]
            result.append(self.tokenizer.decode(ids, skip_special_tokens=True).strip())
        return result

    def _chat(self, content):
        return self.tokenizer.apply_chat_template([{'role': 'user', 'content': content}], add_generation_prompt=True, tokenize=False)

    def answers(self, runtime, attempt):
        """All requests in the frozen batches of 8. Returns records and requests per second (after one warm-up batch)."""
        self._load()
        self._module.eager_attention_forward = self._attention[runtime]
        hook = None
        if self.plant == 'intermittent' and attempt == 0:  # corrupt the residual stream on the first run only (synthetic)
            def hook_fn(module, args, output):
                hidden = output[0] if isinstance(output, tuple) else output
                if hidden.shape[1] > 1:
                    hidden[:, -1, :] += 50.0
                return output
            hook = self.model.model.layers[20].register_forward_hook(hook_fn)
        groups = [self.rows[i:i + BATCH] for i in range(0, len(self.rows), BATCH)]
        if attempt == 0:
            self._generate([self._chat(self.lock['prompt'] + r['text']) for r in groups[0]], 4)
        records, began = [], time.perf_counter()
        for group in groups:
            raws = self._generate([self._chat(self.lock['prompt'] + r['text']) for r in group], 4)
            records += [{'id': r['id'], 'raw': raw, 'label': parse_label(raw, self.lock['labels'])} for r, raw in zip(group, raws)]
        elapsed = time.perf_counter() - began
        if self.plant == 'slow':  # emulate a throttled GPU: three times slower (synthetic)
            time.sleep(2 * elapsed)
            elapsed *= 3
        if hook:
            hook.remove()
        return records, len(records) / elapsed

    def buyer_answers(self, prompts):
        self._load()
        self._module.eager_attention_forward = self._attention['safe']
        answers = []
        for i in range(0, len(prompts), BATCH):
            answers += self._generate([self._chat(p) for p in prompts[i:i + BATCH]], 64)
        return answers
