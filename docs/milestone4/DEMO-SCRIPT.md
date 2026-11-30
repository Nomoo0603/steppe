# Five-minute STEPPE demonstration

Recorded-artifact walkthrough, not live inference. Total timed narration:5minutes. Self-contained HTML opens without a server, repository or network. Use arrow keys or Previous/Next; each chapter has speaker notes. Existing application screenshot is a real captured screen, not a mock. Other panels display sanitized actual artifacts.

## 00:00-00:45 - An acceptance contract, before compute

Open with the commercial question: can an available machine deliver an accepted workload at a viable cost? This is the existing STEPPE application, shown from a saved screenshot after the real reference run. No job is running in this demonstration. The contract pins the model bytes, dataset, prompt, output format and quality thresholds. The data is public and contains one hundred unique evaluation inputs in four intents. The threshold is an engineering acceptance floor; it is not a promise for a production customer.

## 00:45-01:40 - Execute the same work through two paths

We moved the exact original artifact to an independent NVIDIA environment without a large image build on the eight-gigabyte laptop. Every original file hash matched. Here are actual process-cold and three warm observations for each method. The direct warm median is about two point two zero six seconds, and the durable wrapper about two point two four five seconds for one hundred inputs. The roughly one point eight percent overhead buys checkpoint persistence and the evidence path; it is not a throughput improvement. These small repeated runs do not establish a production SLA, and they do not test a native managed queue or a new optimizer.

## 01:40-02:45 - Reject bad output, preserve the failure

The first GPU attempt did not pass. Native FP16 eager attention overflowed and returned invalid outputs. STEPPE retained that failed artifact and stopped later repetitions. Synthetic diagnostic input isolated the numerical overflow. The corrected runtime computes attention scores in FP32 while preserving FP16 model weights and the frozen task. The new runtime version is explicit in the contract. Every corrected run produced one hundred valid IDs and labels, with ninety-one percent accuracy and zero prediction disagreements from the saved local reference. Nine wrong classifications remain visible in every repetition. Valid output does not mean a correct answer, and a hash does not prove that an entire remote computation was correct.

## 02:45-03:30 - Completed work survives replay

The existing worker persists returned results under stable IDs. We replayed a completed checkpoint and recovered all one hundred outputs without another model call. The empty batch-measurements list is the direct evidence that no new inference batch was scheduled. The original result IDs reconcile. This test does not simulate a mid-batch provider crash. A controlled interruption on partner hardware would need the operator to approve the disruption and measure discarded work, restart time and cost. We keep those different recovery claims separate.

## 03:30-04:30 - Inspect delivery evidence and its limits

This portable extract carries the public model and dataset hashes, actual observations, acceptance and replay results. It is derived from the preserved complete receipt and deliberately excludes account and infrastructure identifiers. It can be inspected without repository access or credentials. Final itemized billing is not yet reconciled, so we do not claim settled commercial acceptance. The dedicated reference resource was removed and no new work is scheduled. For a real supplier comparison, the invoice must include initialization, transfer, failed work and idle allocation. Human setup and support effort also belong in the economics. This experiment has not shown that Mongolian compute or STEPPE is cheaper.

## 04:30-05:00 - One operator-controlled FIBO test

The request to FIBO is deliberately small: identify an engineer and one compatible slot, agree costs and permissions, and let that engineer run the reviewed kit. The output is a workload qualification result, including an unfavorable result if that is what we measure. A paid service still needs an actual buyer who values the delivery evidence or capacity advantage. No deployment, expenditure, outreach or publication is authorized by this demonstration.
