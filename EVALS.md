# Milestone 2 evaluation
Actual measurements and experimental conclusions: evidence/milestone2/REPORT.md. Saved real evidence, synthetic scenario outputs, screenshots, unit-test report and browser report are separate artifacts in that directory.

Acceptance frozen before test inference: 100 examples, four predefined Banking77 classes, model/config pinned, greedy max four tokens, accuracy >=65%, valid output fraction >=95%, zero authorized external charges, 30-minute benchmark deadline. No fine-tuning or held-out prompt tuning. Calibration: 12 train rows; held-out selection: first 25 official test rows per class. Public test data could have appeared in original model pretraining.

Unit suite includes all original 14 checks, model-path checkpoint recovery, 50 exhaustive-reference planner cases, eligibility, budget/deadline/capacity, quantized billing, transfer/retry costs, bounded synthetic attempts, default-denied Runpod calls, uncertain submission and reservation handling, worker input/pin guards. All dependency-free tests run with stdlib.

Browser suite executes the real local lifecycle, rejects a 100%-quality contract at calibration, requires approval, waits for 100 actual outputs, checks downloaded receipt, switches evidence/experiment views, checks 390px layout overflow and keyboard field navigation, and rejects cross-origin/paid mutations. Screenshots inspected at 1440px desktop and 390px mobile. This is a focused workflow/accessibility check, not a full WCAG audit.

Independent verification script recomputes LLM quality, raw mapping, hashes, tokens, accepted IDs, synthetic per-attempt costs, retry bounds and aggregate summaries. Recorded hashes are unsigned and not external attestation.

Container image built locally on ARM; offline imports, non-root UID and validation guards pass.

Not performed: NVIDIA benchmarks, live Runpod API calls, Mongolian inference, production load/security audit, customer economics or commercial demand validation. One small balanced four-class test subset cannot establish generalized banking intent accuracy or a viable business.
