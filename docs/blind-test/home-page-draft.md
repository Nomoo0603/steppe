# Home page wording for the new goal: draft

**Status: draft, not published.** This text is not in `scripts/templates/` and is not on the site. Putting it there needs the owner's yes. Labels in brackets are for review and would be shown on the page as they are on the current site.

---

## Run your AI batch job on GPUs you don't trust. Check the answers yourself.

Steppe splits a batch job across rented GPUs. Each machine commits to every answer before it knows which ones will be checked. A secret sealed before the run picks a sample, and Steppe re-runs it on hardware you trust. A machine whose answers differ by more than honest machines do is named, only its share is redone, and you get answers with a receipt you can re-check yourself.

**Check a machine before it joins.** `steppe accept` runs the real model on a GPU you just rented and says KEEP, RETURN or CAN'T TELL, with one sentence why. Exact GPU variant, speed where Steppe has measured it, and the answers against a trusted reference. *[Tested on a CPU; not yet run on a rented GPU.]*

**Why answers, not specs.** In November a healthy NVIDIA GPU returned `!!!!` for all 100 answers because of one software setting. Its specs looked fine. Steppe caught it and named the setting, not the machine. *[Measured.]*

**Sampling instead of re-running everything.** Suppose 0.5% of a million answers are wrong. Re-running 919 of them catches that 99% of the time, but only if the reference is right and honest machines give exactly the same answers. Honest machines can differ. Published measurements on other models put the rate at up to 0.92% of answers. Steppe borrows that rate until it is measured on its own GPUs, and allows 16 of 919 to differ. The same sample then catches a machine with 3.5% wrong answers 99.9% of the time and wrongly rejects an honest one 0.6% of the time. It cannot see a 0.5% error rate. *[Arithmetic; honest rate borrowed.]*

**Next: a public blind test.** Three rented GPUs, ten rounds. An outsider secretly sabotages some rounds with a smaller model, a 4-bit model, a wrong prompt format or made-up answers. Steppe must name the bad machine, redo only its share and deliver correct answers. The rules and the pass mark are fixed before the first round. *[Planned; not yet run.]*

**First site: Mongolia, once a GPU there is running.** *[Planned.]*

Output agreement is not model identity, hardware authenticity or correctness.

---

## Notes for review

- The 919 line keeps the honest-difference assumption in the same paragraph, as required. Its numbers come from [docs/honest-differences.md](../honest-differences.md).
- No line names a GPU or inference provider, a customer, a partner or a result that has not been measured.
- The wording follows the site's existing rules. It has no claim about how the work was made, about review status, or about who has not used it, and `tests/test_proof_page.py` would apply once it is in the templates.
