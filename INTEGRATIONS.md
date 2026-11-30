# Current integration status
- GitHub: private Nomoo0603/steppe created and pushed using existing authentication; no paid Actions run. No public repository or deployment.
- Runpod: one scoped, user-authorized Pod experiment completed and terminated. The expiring restricted key remains in macOS Keychain (service STEPPE_RUNPOD_API_KEY, account steppe), never Git/worker/frontend. User funded$10; auto-pay disabled. Compute quote$0.24/hour; final attributable billing pending. No new paid resource authorized.
- Hugging Face/public registries: pinned public model/data and remote binary dependencies downloaded; no paid inference API.
- FIBO/Voyager: unverified prospects. No credentials, pilot, agreement or outreach. See docs/milestone3/FIBO-PILOT-ADDENDUM.md for exact access gates.
- Supabase/Vercel/other hosted services: unnecessary for current release; none activated.

The older manifest below records preparation assumptions. Current route and exact commands: docs/milestone3/NVIDIA-RUNBOOK.md. Revoke the dedicated provider key through https://console.runpod.io/user/credentials after final billing collection; never paste it into chat. Billing access only is needed to settle pending usage; another GPU is not needed.

# Integrations — zero spending authorized
Active route: [REMOTE-SETUP.md](docs/milestone3/REMOTE-SETUP.md): one prebuilt disposable Runpod Pod, small code/public-data archive, remote pinned MLX CPU artifact conversion, then CUDA Transformers reference. No custom image build/registry/model upload or paid CI is required. GitHub identity Nomoo0603 reverified; no remote configured. Runpod credentials/access/actual billing remain unverified. The Serverless integration and older cost proposal below are historical/deferred, not prerequisites or authorization for the Pod route. See the active setup for current costs, limits, permissions and account-funding distinction.
| Integration | Verified state | Current cost / purpose |
|---|---|---|
| Python/SQLite | Local durable engine, tests pass | No external charge; local hardware/energy not measured |
| MLX + Qwen | Actual local 1.5B 4-bit inference | Public Apache-2.0 weights downloaded, no paid API |
| Banking77 | Pinned 100 test / 12 train subset | Public CC-BY-4.0 data; attribution in data/ATTRIBUTION.md |
| React/Radix/Lucide/Vite | Built/tested local application | Open-source; licenses in ui/THIRD_PARTY.md; patched Vite6.4.6 audit clean at installation |
| GitHub | Previously verified connector access, no STEPPE remote | Private-remote CI prepared; not created or connected |
| Runpod | Async adapter mocked; no live endpoint/credential | $0 spent. Next experiment requires separate authorized budget |
| Docker/NVIDIA | Linux ARM image built and smoke-tested; no NVIDIA GPU | CUDA path still unverified |
| FIBO/Voyager | Researched prospects, unqualified | No access, agreement, reservation or validated capacity |
| Hosted DB/Auth/hosting | None | Not needed; no trials activated |

## Single international reference choice: Runpod serverless
Setup: https://console.runpod.io/serverless and https://docs.runpod.io/serverless/endpoints/send-requests . Use an owner-created authorized endpoint with a validated STEPPE worker image, zero active workers, maximum one worker, fixed allowed GPU and minimal idle timeout. Keep API token in environment/secret manager; scope it to required endpoint/job operations where supported. No frontend credentials.
Required operations: POST run, GET status, POST cancel. Adapter does not provision resources or retry ambiguous paid POSTs. Endpoint setup and actual invocation are not authorized in this task. Credentials are not needed to run local code/tests.
Economics reference: https://www.runpod.io/pricing and https://docs.runpod.io/serverless/pricing, retrieved 2026-11-29. Public page lists 4090-class serverless pricing; recheck exact selected worker rate at provisioning. For budgeting, an assumed ceiling of $0.001/second for one worker ×600 billable seconds = $0.60 compute, plus startup/idle/storage/transfer and a contingency up to a proposed $2 pilot budget. This is a conservative planning assumption, NOT a binding quote or authorization. If actual rate/minimum deposit makes that infeasible, stop and revise before spend.
Execution timeout, one worker and max-in-flight limit reduce risk but do not create a hard account-level dollar cap. Initialization/idle and failed/canceled jobs may still be billed. Reserve conservatively, retain uncertain charges, reconcile usage/invoices, and manually stop/delete the endpoint after the run. Explicit budget and overrun-risk acknowledgment are required before live use.
Before a fair reference comparison, align the local MLX4-bit and prepared Linux FP16 configurations and revalidate output quality. Do not call a precision-confounded run a controlled economics comparison.

## Milestone 3 status
Runpod key is absent from the current process environment; no account API request was attempted. Proposed total authorization:$5, expected experiment cost$0.50–$2, actual unknown. Public16GB Serverless tier lists$0.58/h; enforce current quote <=$0.60/h. New-user funding may require$10 non-refundable credits, separate from spending authorization. Exact setup/scopes/cleanup in docs/milestone3/SETUP.md.
Trusted shared FP16 artifact and x86 CUDA runtime replace arbitrary upstream revision use for the pilot. Model-inclusive packaging/private registry distribution are separate from GPU execution and remain local/unpublished until authorized. No extra hosted DB, trial service, remote repository or provider account was created.
