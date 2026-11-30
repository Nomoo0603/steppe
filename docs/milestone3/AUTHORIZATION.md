# Authorized reference experiment — 2026-11-29

Source: user's explicit approval in the current Codex chat after commit565ac37. This supersedes prior "awaiting authorization" status; it does not imply credentials, account funding or external execution already exist.

- Create and push private GitHub repository Nomoo0603/steppe after checking source/history for secrets, credentials and unnecessary model artifacts.
- Use exactly one disposable Runpod GPU Pod with a prebuilt PyTorch/CUDA environment; transfer necessary worker/public-data bundle and recreate the pinned model remotely. Preserve all authoritative file hashes and quality requirements.
- Maximum total experiment expenditure:$5. Maximum compute rate:$0.60/hour. No automatic top-ups, recurring subscriptions, public exposure, research publication, outreach or unnecessary persistent storage.
- User acknowledges disclosed external billing/cleanup limitations and authorizes termination of the dedicated owned Pod immediately after completion/failure and verification that no experiment-created billable resources remain. Do not delete unrelated user resources/data.
- Keep the previously proposed45-minute supervised window; actual resource/price/driver/quality preflight still applies. Funding is separate and performed by the user.
- Once access is configured, execute the real NVIDIA/comparative experiment. Do not request the same approval again or substitute another preparation milestone. Commercial conclusions remain limited to measured evidence; FIBO materials remain private and unsent.
- The M2/8GB Mac remains a lightweight orchestration client. No heavy local Docker build, model conversion, x86 emulation or duplicate full-model files.

## Credential location

Use the native macOS Keychain generic-password item with service `STEPPE_RUNPOD_API_KEY`, account `steppe`. The user enters it in their own Terminal with:

```sh
security add-generic-password -U -a steppe -s STEPPE_RUNPOD_API_KEY -w
```

The final `-w` prompts without putting the key in shell history or process arguments (confirmed with this Mac's `security help add-generic-password`). The agent must capture `security find-generic-password -a steppe -s STEPPE_RUNPOD_API_KEY -w` output privately in process memory; never run it as a command whose stdout is shown. Do not save the API key into source, artifacts, logs, the archive, a Pod or frontend. Export to the cleanup guard's process environment only when needed. Revoke the dedicated API key after billing reconciliation.

Required provider scopes: `pods:read`, `pods:write`, `billing:read`, and necessary read-only GPU catalog queries. Do not request all-account admin permissions by default. A dedicated SSH key pair is generated only under ignored `artifacts/remote/` with private mode0600. Only its public half is registered/transferred. No repository token is required on the Pod.

Setup links: https://console.runpod.io/user/billing and https://console.runpod.io/user/credentials . User funds if needed, disables auto-pay and stores the key locally. New-user starting funding may be$10 non-refundable under current documentation; that is separate from the$5 experiment spend limit. No payment is made by the agent.

## Comparison scope

First gate: real NVIDIA execution of the exact shared FP16 artifact, frozen100-example workload and cold/three-warm repetitions, compared with the actual existing local FP16 control. Pod allocation/setup/runtime costs and worker output metrics must remain distinguishable. Then use remaining authorized time/budget for the strongest supported same-Pod execution comparison; do not claim a native Serverless queue comparison from a Pod. Do not expand models/tasks before the first genuine GPU result. If the pinned artifact cannot be recreated, preserve failure diagnostics and terminate instead of changing the benchmark.
