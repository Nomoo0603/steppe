"""Small supervised Pod cleanup guard. No creation, SSH, uploads, or scheduling.

Uses the existing management client. Client power/network loss can defeat cleanup.
"""
import argparse
import json
import os
import re
import signal
import time
from decimal import Decimal
from pathlib import Path
from .engine import now
from .pilot import Management, APIError, atomic_json

IMAGE = 'runpod/pytorch@sha256:4d1721e62b56d345c83b4fd6090664be6daf9312caab5b2e76f23d8231941851'


def path_for(permit):
    if not (permit.get('approved') is True and permit.get('approval_reference') and
            permit.get('delete_dedicated_pod') is True and permit.get('billing_overrun_ack') is True):
        raise PermissionError('Explicit execution, owned Pod deletion and billing limitation approval required')
    pod = permit.get('pod_id', '')
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}', pod) or not permit.get('expected_name', '').startswith('steppe-reference-'):
        raise ValueError('Dedicated Pod identity required')
    return '/pods/' + pod


def validate_watch(permit, clock=time.time):
    path_for(permit)
    if type(permit.get('budget_micro')) is not int or not 1_000_000 <= permit['budget_micro'] <= 5_000_000:
        raise ValueError('Authorized experiment budget must cover $1 reserve and remain <=$5')
    if not 0 < permit.get('quoted_hourly_micro', 0) <= 600_000 or permit.get('expected_image') != IMAGE:
        raise ValueError('Immutable approved image and <=$0.60/h actual quote required')
    if not 0 < permit.get('expires_epoch', 0) - clock() <= 2700:
        raise ValueError('At most45 minutes from this supervision start; do not extend a running permit')
    if not 0 <= clock() - permit.get('quote_epoch', 0) <= 300:
        raise ValueError('Fresh live quote required')


def validate_pod(permit, pod):
    if (pod.get('id') != permit['pod_id'] or pod.get('name') != permit['expected_name'] or
            pod.get('image') != permit['expected_image']):
        raise ValueError('Pod identity/image differs; refuse deletion of an unrecognized resource')
    if (pod.get('gpu', {}).get('id') != permit.get('gpu_id') or pod.get('gpu', {}).get('count') != 1 or
            pod.get('mounts') or pod.get('disk') != 50 or pod.get('locked') is not False or
            pod.get('globalNetworking', {}).get('enabled') or set(pod.get('ports', [])) - {'22/tcp'}):
        raise ValueError('Unexpected GPU, storage or network settings')
    rate = Decimal(str(pod.get('cost')))
    if not rate.is_finite() or rate <= 0 or rate * 1_000_000 > permit['quoted_hourly_micro']:
        raise ValueError('Actual Pod quote exceeds permit')


def cleanup(client, permit, out, sleep=time.sleep):
    path = path_for(permit)  # Cleanup remains allowed after deadline/quote expiry.
    evidence = {'pod_id': permit['pod_id'], 'started': now(), 'verified_absent': False, 'errors': []}
    try:
        pod = client.call('GET', path)
        # Only identity is required to remove the explicitly owned disposable Pod.
        # Unexpected price/settings should not prevent removing our own resource.
        if pod.get('id') != permit['pod_id'] or pod.get('name') != permit['expected_name'] or pod.get('image') != permit['expected_image']:
            raise ValueError('Owned Pod identity mismatch')
        client.call('DELETE', path)
    except APIError as error:
        if error.status != 404:
            evidence['errors'].append(str(error))
    except Exception as error:
        evidence['errors'].append(type(error).__name__)
    for _ in range(6):
        try:
            client.call('GET', path)
        except APIError as error:
            if error.status == 404:
                evidence['verified_absent'] = True
                break
            evidence['errors'].append(str(error))
        except Exception as error:
            evidence['errors'].append(type(error).__name__)
        sleep(2)
    evidence['finished'] = now()
    evidence['billing_final'] = False
    atomic_json(Path(out) / 'pod-cleanup.json', evidence)
    return evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['watch', 'cleanup'])
    parser.add_argument('--permit', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    permit = json.loads(Path(args.permit).read_text())
    path_for(permit)  # Before reading a key or making any request.
    if args.action == 'watch':
        validate_watch(permit)
    client = Management(os.environ['RUNPOD_API_KEY'])
    if args.action == 'watch':
        def interrupted(signum, frame):
            raise KeyboardInterrupt('Cleanup guard interrupted')
        signal.signal(signal.SIGTERM, interrupted)
        signal.signal(signal.SIGHUP, interrupted)
        try:
            while time.time() < permit['expires_epoch']:
                pod = client.call('GET', '/pods/' + permit['pod_id'])
                validate_pod(permit, pod)
                # No secrets from the description persisted.
                atomic_json(Path(args.out) / 'pod-watch.json', {'pod_id': permit['pod_id'], 'checked': now(), 'status': pod['status'], 'hourly_usd': pod['cost']})
                time.sleep(15)
        finally:
            result = cleanup(client, permit, args.out)
    else:
        result = cleanup(client, permit, args.out)
    print(json.dumps(result))
    if not result['verified_absent']:
        raise SystemExit('Cleanup unverified: inspect this dedicated Pod in the provider console immediately')


if __name__ == '__main__':
    main()
