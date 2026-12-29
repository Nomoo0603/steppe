# A public record of rented-GPU checks: design only

**Status: design only. Nothing collects data, nothing is hosted and nothing goes live.** Building any of it, and naming any provider, needs the owner's yes.

## The idea

Every `steppe accept` run produces a receipt with no private data in it. If buyers could choose to upload their receipts, the record would show, per GPU model and marketplace, how often rented machines were kept or returned, and why. No public record like this was found. One GPU platform publishes anonymized error rates for the clouds it rents from. Marketplaces keep host reliability scores of their own.

## What a submission is

- **The receipt**, unchanged and sealed: the verdict, each check's result, GPU model, memory, SM count, driver and CUDA versions, the answers to the public workload and their Merkle root. It has no hostnames, addresses, device UUIDs, paths, keys or buyer prompts. `accept-verify` re-checks it.
- **A small envelope** the submitter fills in:
  - the marketplace, chosen from a fixed list;
  - the listing as advertised;
  - optionally the hourly price and the continent;
  - the run's date to the day.
- **No account.** The submitter's address is not stored, and request logging is off.

## What it would show

- Counts first, then rates. Every rate comes with its sample size, the number of independent submitters and a 95% interval (Clopper–Pearson). With no failures it shows the upper bound: about 3 in *n*.
- **Software settings are kept apart from machine faults.** A run where a setting was wrong but the safe runtime was right counts as "setting", not against the machine.
- **CAN'T TELL is shown**, never dropped.
- **No provider is named** below 30 receipts from at least 5 independent submitters, and never before the owner's yes and a legal review. Until then, the record shows GPU models and marketplace types only.

## Fake receipts

A seal proves a receipt was not changed, not that it came from the machine it describes. Anyone can run the public model on a healthy CPU and produce a perfect receipt, or edit the answers and seal them again. The design limits what a fake can do rather than claiming to stop it:

- **A nonce before each run.** The record issues a random nonce. `accept` includes it in the receipt and uses it to pick extra requests from the 3,080-request Banking77 test set, so an old receipt cannot be replayed or precomputed.
- **Answers are re-checked.** Every submitted answer is recomputed against the reference. A RETURN for wrong answers must show the answers, and the record checks that they really differ.
- **Corroboration over volume.** A claim about a marketplace and GPU model counts only once independent submitters report it. One submitter cannot move a rate on their own, however many receipts they send.
- **Rate limits and outlier flags** per submitter key, an anonymous random key kept on the buyer's machine.
- **Later:** where a GPU supports confidential-computing attestation, a signed attestation report can bind a receipt to a physical GPU. That is the only route found to show a receipt came from real hardware.

## Cherry-picking

People mostly report bad machines. The record therefore keeps two kinds of data apart:

- **The census**, pre-registered: every machine is recorded, including the ones that never started. It can support a rate.
- **Opt-in receipts**, labelled "reported". They support counts and examples, not a failure rate for a provider.

A submitter can turn on "submit every run" for all their accept runs, including the KEEPs. Their receipts are then numbered in order, so gaps show.

## Not decided

- Hosting, moderation and retention.
- Who reviews a provider dispute.
- The legal review before any provider is named.

Output agreement is not model identity, hardware authenticity or correctness.
