# How STEPPE makes money (draft)

> Preparation only. This document authorizes no outreach, invoicing or spending.

Every price below is **a guess to test**. None has been quoted to anyone or paid by anyone.

## The rule: don't compete on AI price

Cheap AI services charge about $0.08 for 10,000 classifications. That figure is a price proxy from `docs/milestone4/COMMERCIAL-REVIEW.md`: Fireworks list prices applied to the reference token counts give $0.07648 per 10,000 items. It uses a different, untested model, so it is a rough comparison only.

Nobody wins a price war at $0.08. So STEPPE sells two things cheap services don't:
- **Grid fit:** how much compute a site can connect if it steps aside at the peak.
- **Proof:** evidence that the work was done correctly.

## 1. Grid-fit studies (first money, months 2–4)

**Buyers:** the companies behind the 863 MW of data-centre MoUs, their investors, and the ministry. NOVVA Group and Blaize Holdings were named in reporting as MoU parties.

**Product:** a study that answers four questions for one project:
- How many MW can connect if the site switches off at the peak?
- Which hours does it have to switch off?
- What does that cost?
- What contract terms make it work?

**Price:** a fixed fee in the low thousands of dollars, with 50% upfront. *A guess to test.*

This is the first product because it needs no GPUs and no buyers abroad. It needs grid data and the existing scheduler.

## 2. Verified Compute Certificates (months 3–9)

**Buyers:** FIBO, the National Data Center, and the new MoU data centres.

**Product:** a certificate for one site, showing that its results matched a trusted reference.

**Price:**
- The first certificate is free, in exchange for permission to publish it.
- After that, a fee per site. *A guess to test.*
- Then re-certification at each expansion, or yearly. *A guess to test.*

## 3. Selling verified AI work abroad (year 2 and later)

STEPPE sells batch AI work to buyers abroad and buys the compute from Mongolian operators. It keeps the margin between the buyer's price and the operator's price. *Both prices are guesses to test.*

This is the hardest part. It needs three things at once: supply, buyers and trust. Steps 1 and 2 build the trust first.

## Later: software licence

License the scheduling and audit software to operators, charged per GPU per month. *A guess to test.*

## Don't

- Don't buy GPUs.
- Don't build a data centre.
- Don't start a GPU marketplace.
- Don't compete on price.

## Signal

After Certificate 001, check one number: **does at least 1 of 5 developers pay within about 3 months?**

- Yes: keep going.
- No: ask them what they would pay for, and change the offer.

## Practical

- Check student-visa rules before sending any invoice.
- Look for grants: Mongolian innovation funds, development-bank technical assistance, and competitions.
- Look for partners such as Emerald AI.
