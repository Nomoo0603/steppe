# Integrations — zero spending authorized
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
