# What published checks miss when a supplier cheats to save compute: a map

Read on 29 December 2026. Thirteen papers were read from their full text, taken from arXiv's own public dataset mirror; arxiv.org itself was not reachable from this environment. Three were not on the mirror and could not be opened, so only their abstracts and search excerpts were seen: arXiv 2612.38215, arXiv 2612.20458 and preprints.org 202612.2033. What is said about those three is unverified.

## Cheat, check, who tested it

| Cheat that saves compute | Check | Tested by | What they found | Open |
| --- | --- | --- | --- | --- |
| Whole job on a smaller model | Text statistics (MMD, benchmarks), logprobs | Cai et al., arXiv 2504.04715 | Text tests are weak. For small models, "even full substitution ... remains statistically undetectable". Logprobs are sensitive, but "backend nondeterminism destroys this advantage". | Short-answer jobs |
| Whole job on a smaller model | Hidden-state proxy task | SVIP, arXiv 2410.22307 | 3.49% false negatives, under 3% false positives, across 6 smaller models (13B to 70B). Needs the provider to return hidden states. | Partial or adaptive substitution |
| Smaller model on a **random** share of requests | Text MMD | Cai et al. | At p ≤ 0.2 "rejection probability collapses to α". They note that "a sophisticated provider might adapt p", but do not test that. | **Adaptive choice of which requests** |
| Smaller model on a **random** share | Typicality of responses | API-TAIL, arXiv 2610.36801 | Detects 10% substitution with a few hundred requests, text only, on open-ended answers. | Adaptive choice; one-token answers |
| Substitution or FP8 on at least 10% of requests, at random | Logit distance on a verifiably computed sample | IMMACULATE, arXiv 2602.22700 | Per-request detection under a 1e-5 false-positive rate: substitution 42 to 99%, FP8 1.3 to 10%. "A malicious server is assumed to misbehave on at least 10% of queries." | Cheats below 10%, or chosen per request |
| Random cheating rate p against a combined signal | Output sketch, logprob gap, workload | Shang et al., arXiv 2608.09055 | **Closest work.** They measured detection against p on Qwen2.5-1.5B with 0.5B and 4-bit substitutes, and found it concave in p. "Bounding µ′(0) under fully adversarial distribution matching remains an empirical limitation." | **Exactly this study's question** |
| Small model writes the tokens, big model only computes the proof data | TOPLOC activation hashes | TOPLOC, arXiv 2501.16007 | "Our method is not capable of detecting speculative decoding", where "a provider uses a cheaper model for decoding while relying on the larger model only for prefill". | A check that sees it |
| Same, in decentralized RL | Distribution of sampled-token probabilities | INTELLECT-2, arXiv 2505.07291 | When a small model generates and the large model only prefills, "the resulting distribution becomes bimodal". | A cheat that substitutes only where the small model is confident would keep the distribution near-normal; untested |
| FP8 KV cache, 4-bit weights, wrong temperature or seed, 1% sampling bug | Token-DiFR, Activation-DiFR | DiFR, arXiv 2511.20621 | Detects these misconfigurations given enough tokens. "When a misconfigured model produces the identical token sequence, that individual sample is effectively legitimate." | Selective substitution; few-token answers |
| Changes hidden inside the honest-drift tolerance | Full activation comparison | arXiv 2612.38215 (excerpt only) | Reported: an attack passes the full check in BF16 on 209 of 260 prompts and on none in FP32. | Compute-saving cheats in the tolerance |
| Changes inside the tolerance (halting generation) | Activation watchdogs | Hush-Up, arXiv 2611.01097 | An attacker that profiles its own benign error bound can act within it unattributed. Not a compute-saving cheat. | |
| Choosing which honest rollouts to submit | Seeded replay | arXiv 2612.20458 (excerpt only) | Reported: selection steers training while passing replay checks. Saves no compute; it steers. | |
| Cross-vendor RL rollouts | Per-batch logprob check | preprints.org 202612.2033 (excerpt only) | Reported: a large logprob mismatch across vendors. The claim that its check would miss a wrong-distribution sampler could not be verified. | |
| Steganography in sampled tokens | Gumbel / seeded-token check | Rinberg et al., arXiv 2511.02620; Kezins, arXiv 2608.23375 | Over 200x slowdown for a passive attacker. An adaptive prompt attacker cuts it to 60 to 118x. Not compute-saving. | |
| Any cheat, given an audit rate | Deterrence condition | Seal-then-Sample, arXiv 2609.27367; Shang et al. | Deterrence needs (audit rate) × (detection) × (penalty) > (gain). "Cheating gains depend on the attack." | The gain-against-detection curve for real attacks |

## Does the idea survive?

**Yes, with a narrower claim than "nobody has looked".**

Model substitution, quantization and random-share substitution are well studied. Every published test, though, lets the cheater choose only **how much** to substitute, never **which** requests. The closest paper, Shang et al., measures detection against a random cheating rate on the very model pair used here. It names the adversarial case as an open limitation.

The open question this study takes is the adaptive one. A cheater substitutes only where the small model is confident. How much compute does that save, measured on real model outputs? And how often does each published check catch it, when every check audits the same number of requests and honest differences must be tolerated?

This is also the gap the TOPLOC and INTELLECT-2 papers leave. Their checks catch a small model used for everything, but nobody has tested them against a small model used selectively.

What this does not claim: that selective substitution is a new idea. Cascades and speculative decoding are standard, honest optimizations. The new part is measuring them as a cheat against checks.
