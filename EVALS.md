# Evaluation and actual evidence
Acceptance defined before engine execution: real learned classification on held-out fixtures; six IDs reconcile exactly; accuracy 1.0 and completeness 1.0 required; zero external charge; approved lifecycle; durable recovery; portable receipt integrity and independent reproduction.

Executed: `python3 -m unittest discover -s tests -v`: 12 tests passed initially. Final test report is evidence/tests.txt.
Final suite: 14 tests passed, including independent bundle reproduction, model tampering and arbitrary input-ID ordering. A fresh local Git clone repeated all 14 tests and completed the real local demo; saved baseline and newly generated bundles verified successfully.
Executed demo: `python3 -m steppe demo --out artifacts/validated`: 6 accepted, 0 rejected, accuracy 1.0, completed, 0 external USD. Measured inference duration is in receipt.json; wall-clock overhead differs. Only one timed run and one calibration: no reliable performance distribution or cross-provider conclusion.
The deliberate interruption occurs after two durable inference results. Reopening SQLite resumes only unfinished work. Separate fault tests expire leases and reject stale/duplicate results, enforce bounded retries and prevent work after cancellation.

Corpus: six authored synthetic training rows, six distinct authored synthetic evaluation rows; strongly overlapping vocabulary makes this easy. Accuracy says little about real support tickets. Calibration uses the example evaluation set for workflow testing; this is not a statistically independent model-selection study. Real inference is distinguished from synthetic data and synthetic faults throughout.

Quality tests include invalid labels, duplicate IDs, revision mismatch, invalid numbers and deliberate wrong reference labels causing failed acceptance. Receipt corruption is detected. Provider eligibility rejects unknown prices, paid prices, missing authorization, unverified evidence and disallowed jurisdiction. Zero throughput and infeasible deadlines are rejected.

Baseline comparison: only one zero-charge local provider; STEPPE selects exactly the same provider as the trivial baseline. Cost improvement 0; no measured competitive advantage. Paid accounting and exhaustive multi-provider mathematical testing have not been performed.

For GPU study: freeze model revision, tokenizer, precision, decoding and dataset; separate cold and warm times, transfers, invoice charges and accepted-item costs; repeat where authorized; publish sample sizes and limitations. No commercial or Mongolia GPU experiment has occurred.
