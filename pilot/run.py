"""Bound existing reference/CLI execution; no provider API or infrastructure deletion.

Operator controls the host, software installation, firewall and authority. This
supervisor bounds its own child processes, not provider billing or host lifetime.
"""
import argparse
import hashlib
import json
import os
import platform
import signal
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def authorization(value):
    seconds = value.get('max_execution_seconds')
    if (value.get('operator_authorized') is not True or value.get('attended_billing_limit_ack') is not True
            or not isinstance(value.get('approval_reference'), str) or not value['approval_reference'].strip()
            or type(seconds) is not int or not 30 <= seconds <= 900):
        raise ValueError('Operator approval, an attended-limit acknowledgment and a 30 to 900 second bound are required')
    try:
        rate = Decimal(str(value.get('all_in_supplier_usd_hour')))
        budget = Decimal(str(value.get('authorized_execution_usd')))
    except InvalidOperation as error:
        raise ValueError('Unknown supplier rate/budget blocks execution') from error
    if not rate.is_finite() or not budget.is_finite() or min(rate, budget) < 0 or rate * (seconds + 10) / 3600 > budget:
        raise ValueError('Known all-in supplier rate and sufficient authorized execution budget required')
    if rate == 0 and value.get('sponsored_slot_confirmed') is not True:
        raise ValueError('Zero price requires confirmed sponsored usage, not an unknown quote')
    return seconds


def bounded(command, destination, env, remaining):
    if remaining <= 0:
        raise TimeoutError('Execution window exhausted; no next phase started')
    with Path(destination).open('xb') as log:
        child = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True)
        try:
            code = child.wait(timeout=remaining)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
            raise TimeoutError('Owned child process group stopped; operator must close billing/allocation separately')
    if code:
        raise RuntimeError('Phase failed; remaining phases not started. See ' + str(destination))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--authorization', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    if platform.system() != 'Linux':
        raise SystemExit('Remote authorized Linux only; no local Mac execution')
    def stop_owned_work(signum, frame):
        raise KeyboardInterrupt('Operator requested termination')
    signal.signal(signal.SIGTERM, stop_owned_work)
    seconds = authorization(json.loads(Path(args.authorization).read_text()))
    model = Path(args.model).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    # Do not pass account keys or the full operator environment to the worker.
    env = {name: os.environ[name] for name in ('PATH', 'LANG', 'LD_LIBRARY_PATH', 'CUDA_VISIBLE_DEVICES') if name in os.environ}
    env.update(STEPPE_REMOTE_EXECUTE='1', STEPPE_MODEL_DIR=str(model), HF_HUB_OFFLINE='1',
               TRANSFORMERS_OFFLINE='1', TOKENIZERS_PARALLELISM='false', PYTHONNOUSERSITE='1')
    started = datetime.now(timezone.utc).isoformat()
    begin = time.monotonic()
    status = {'started': started, 'technical_completed': False, 'max_execution_seconds': seconds,
              'provider_cost_usd': None, 'billing_and_host_cleanup_verified': False}
    try:
        for script, arguments, logfile in [
            ('pilot/preflight.py', ['--model', str(model), '--out', str(out)], 'preflight.json'),
            ('worker/pod_benchmark.py', ['--out', str(out / 'reference')], 'reference.log'),
            ('worker/compare_cli.py', ['--out', str(out / 'durable-cli')], 'durable-cli.log'),
        ]:
            bounded([sys.executable, str(ROOT / script), *arguments], out / logfile, env,
                    seconds - (time.monotonic() - begin))
        replay = out / 'completed-replay'
        replay.mkdir()
        shutil.copyfile(out / 'durable-cli/run-0/checkpoints.sqlite3', replay / 'checkpoints.sqlite3')
        bounded([sys.executable, str(ROOT / 'worker/batch_cli.py'), '--input',
                 str(ROOT / 'data/banking77-evaluation.json'), '--out', str(replay)],
                out / 'replay.log', env, seconds - (time.monotonic() - begin))
        status['technical_completed'] = True
    finally:
        status.update(finished=datetime.now(timezone.utc).isoformat(), elapsed_seconds=time.monotonic() - begin)
        # No approval references, hostnames, usernames, IPs, account identifiers or environment dumps.
        (out / 'session.json').write_text(json.dumps(status, sort_keys=True, indent=2) + '\n')
        files = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in sorted(out.rglob('*')) if p.is_file() and p.suffix in ('.json', '.log')}
        (out / 'export-manifest.json').write_text(json.dumps(files, sort_keys=True, indent=2) + '\n')
    print(json.dumps(status))


if __name__ == '__main__':
    main()
