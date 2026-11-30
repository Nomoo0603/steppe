# Mongolia comparative delivery protocol v 1

Preparation only. International NVIDIA reference is frozen at cd0eb0e; no Mongolian run or additional GPU spend is authorized. Purpose: discover where full delivered cost, capacity and operating effort win or fail. A negative finding is useful.

## Fixed technical comparison

Use the same original FP16 artifact, dataset 100 unique inputs/four intents, source chat template, numerical runtime v 2, greedy 4-token decode, batch 8, quality evaluation and acceptance thresholds. Source pins/commands: TECHNICAL-APPENDIX.md. Verify artifact, environment and outputs before including timing. Never choose a better held-out prompt for one provider. Preserve rejected/failed runs and startup/setup costs.

The international reference has one process-cold and three process-warm runs for each method; use the same order for the first compatibility comparison. Record that order bias remains. No new statistically significant geographic inference is possible from one historical GPU and one partner slot. Future repeats or randomized/counterbalanced orders require a separate approved window; do not buy a second reference now.

If hardware differs, label results by GPU, runtime, batch, power/clock settings where available, allocated host RAM/CPU and concurrency. Report both raw device throughput and full delivery economics. Do not normalize with marketing FLOPS or assume equal utilization. A B300-versus-RTX 2000 result combines hardware and operations; it cannot isolate geography. A later matched-GPU, matched-runtime experiment would be needed to study location effects. No causal energy-price claim without actual metered power, tariff, cooling and utilization evidence.

## Measurements and denominators

| Measurement | Method and boundary |
| --- | --- |
| Accepted-output throughput | Format-accepted outputs / synchronized warm wrapper seconds; accuracy separate. Show all three samples, median, max and sample count. Eight repeated 100-input runs do not make 800 unique inputs. |
| Quality/consistency | Recompute all IDs, raw-digit mapping, missing/duplicate/invalid outputs, accuracy and disagreement against frozen local and international outputs. Failures remain failures. |
| Initialization | Process launch, package/import, model integrity/load, first inference, allocation/ready and complete preparation separately. Existing reference lacks a complete clean setup breakdown; mark missing fields unknown. |
| Transfer | Sender/receiver UTC and monotonic duration, actual bytes, route and charge. Model download vs evidence export separately; no latency claim from FIBO marketing. |
| Charges | Supplier invoice or signed usage statement with GPU, CPU/RAM, storage, network, minima, taxes/fees and currency/FX date. Free sponsorship is a stated subsidy, not demonstrated market price. Account deposit is not delivery expense. |
| Effort | Operator setup, debugging, review and support minutes. Agreed fully loaded hourly rate is an explicit assumption until measured. |
| Recovery | Required completed-checkpoint replay:100 resumed, zero new calls. Record replay wall time. Optional partial-batch kill/restart only with explicit operator approval; count discarded in-flight work, lost time and charges. No natural/partial failure claim from completed replay. |
| Unit economics | Total attributable cost / format-accepted outputs, subject to quality contract. Also report cost per correctly labeled example, failed-attempt expense and business margin separately. |

## Allocation and safety boundary

Proposed setup+execution slot<=45 minutes. Execution supervisor 30-900 seconds, one process at a time, plus<=10 seconds termination reserve. Operator agrees all-in quote and maximum total charge including setup; no execution if an enforceable provider cap is unavailable without explicit attended overrun acknowledgment. No production data, open inbound service, account key or delegated administrator access. Operator-controlled isolated host. No experiment automation can guarantee host billing termination.

## Commercial decision

Compare to (a) the measured direct runtime on the same hardware, (b) the actual international reference including preparation/failed work and invoice uncertainty, and (c) the prospective customer's quality-qualified incumbent. Public API token prices are screening proxies with different models/tokenizers; they are not equivalent-workload benchmarks.

Use pilot_economics.py: billable hours=(N*seconds_per 100/100*(1+retry fraction)/utilization+setup seconds)/3600. Supplier ceiling=[revenue*(1-target margin-payment fraction)-noncompute attributable costs]/billable hours. Negative numerator means free compute cannot meet the margin. Unknown prices are unknown. Include transfer/storage, paid setup, retries, operations/support and payment fees. Do not exclude the human work that makes the service reliable.

Candidate advantages to test: quality-qualified delivered price; actually available capacity or shorter booked delivery; a checkpoint/evaluation service unavailable through a managed model API; or operator-controlled evidence. Each needs a buyer-specific baseline and a priced agreement. FIBO's advertised$5/hour is neither a quote nor a competitive finding. No advantage established means stop or change the commercial hypothesis before more infrastructure development.
