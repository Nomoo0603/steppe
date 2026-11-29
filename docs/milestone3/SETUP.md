# Superseded next-step setup
Use [REMOTE-SETUP.md](REMOTE-SETUP.md) for the active lightweight Pod approach and single setup request. The image-inclusive Serverless instructions below are historical/deferred; do not build on the Mac or request a larger computer/registry as the next prerequisite.

# Exact access and authorization needed — no paid action performed

## Account, funding and rate
Use your own Runpod account: https://console.runpod.io/ . Billing: https://www.console.runpod.io/user/billing . The official billing guide says a new user can start with$10; verify the actual checkout minimum/tax before paying. Credits are non-refundable. A$10 account deposit is different from the proposed$5 experiment spending authorization; keep auto-pay off. No deposit is made by STEPPE.
Proposed GPU: one NVIDIA RTX A4000-class16GB Serverless worker, provided the live pool quote is <=$0.60/hour. Public pricing retrieved2026-11-29 lists the16GB tier at$0.58/hour. A lower hourly Pod price exists, but Pods require a different control plane; this is the least-priced published Serverless tier compatible with our current integration, not a claim of lowest global compute price.
Expected experiment charge: conservatively$0.50–$2 including up to45 total worker-minutes, startup/idle and small disk costs; actual usage unknown until run. Request$5 total, at most$1.50 reservation per dedicated method endpoint. If taxes, deposit minimum or image storage exceed this envelope, stop before spending and revise. No credit/partnership is assumed.

## Credentials
Create a scoped API key at https://console.runpod.io/user/settings using https://docs.runpod.io/get-started/credentials . Required management scopes documented by API v2: serverless:read, serverless:write and billing:read; include the necessary job run/status/cancel access available in your account's key UI. Scope to the dedicated pilot resources where supported. A dedicated pilot-only account/project/key is preferable to broad organizational admin access.
Set RUNPOD_API_KEY in the local process environment or supported secret manager; never paste it into chat, Git, a report, command arguments or frontend code. No key has been found, requested from other sources, or tested here.
A private container registry image accessible to Runpod is also required. The model is Apache-2.0, but no image/model artifact upload is authorized yet. Supply a registry you control and authorize the private upload, or create it yourself. GitHub remote creation is optional and separately unapproved; no Git remote is needed for local preparation.

## After explicit approval only
1. Confirm the x86 CUDA image build/compatibility evidence and package the sharedFP16 artifact into an immutable private image. NVIDIA kernel validation remains a paid first-job gate.
2. In https://console.runpod.io/serverless create one new dedicated endpoint at a time, named steppe-reference-<method>-<uniqueid>. Use the digest-pinned image; select the quoted16GB pool; copy the actual pool ID from its live configuration (do not guess an enum). Set min0/max1, idle5s, bounded initialization, timeout120s, ephemeral disk20GB, no volumes/ports.
3. Fill an ignored copy of permit-template.json under artifacts/ with explicit approval reference, current quote, exact endpoint identity/image/pool,15-minute expiration and at most$1.50 per method. Explicitly approve deletion of that disposable endpoint. A file alone never replaces conversational authorization.
4. Execute `python3 -m steppe.pilot run --permit artifacts/approved-permit.json --out artifacts/reference-<method>`. It checks settings, arms a separate cleanup watchdog, runs four repetitions, verifies outputs and deletes the dedicated endpoint. Any missing evidence or unknown price fails closed.
5. Run cleanup even after permit expiry if needed: `python3 -m steppe.pilot cleanup --permit artifacts/approved-permit.json --out artifacts/reference-<method>`. Require cleanup.json verified_absent=true. Check the console: no pilot endpoints/workers, no attached volumes, no pilot Pods or stopped disks, and no leftover billable storage. The runner never deletes unrelated resources.
6. Re-read endpoint billing after lag; retain API export and final invoice separately. Destroy temporary registry/model storage if its plan bills retention, revoke the pilot key and verify account charges. Account credentials remain yours.

Budget, account funding, private image publication and actual GPU execution are all still unapproved. Preparation/dry-run: `python3 -m steppe.pilot prepare` makes no network calls and spends$0.

## Build-host requirement discovered during preparation
The x86 CUDA runtime image and read-only-mounted model passed offline compatibility checks. Model-inclusive image packaging did not complete: importing the large base plus copying/exporting model layers exhausted temporary local space despite the original6GB guard. The generated model duplicate was removed and the guard is now25GB free after the artifact exists. Use an owner-controlled build host with that headroom (and adequate Docker VM storage), then run the already prepared package script; do not bypass the guard or delete unrelated files. This is an additional prerequisite before registry upload or GPU submission, not a completed deployment artifact.
