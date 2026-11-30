# Commercial break-even analysis

30 November 2026. Calculation source: scripts/pilot_economics.py; output: evidence/milestone4/economics.json. No FIBO quote, customer sale or comparative Mongolian execution exists. Prices are screening inputs, not an equivalent-quality benchmark.

## Sources and separation

Measured: durable CLI warm runs 2.244600,2.245529,2.232417 seconds for 100 inputs;91% accuracy and 100% format validity. Use the slowest observed duration for scenario arithmetic. Only three warm samples exist; this is not a validated future throughput bound. No inference on 10,000 or 1million unique inputs was performed.

[Fireworks pricing](https://fireworks.ai/pricing) lists Nemotron 3.5 Lightning 30B A3B Standard at$0.05/million input tokens and$0.20/million output tokens. Apply the REFERENCE144.96input/2output tokens per item solely as a price proxy: $0.07648/10k, $7.648/million items. The model, tokenizer, reasoning lengths, quality and availability differ and were not tested. Do not assume the advertised 50% Batch discount is currently usable: the [current security bulletin](https://fireworks.ai/security-bulletins) says self-serve Batch dataset upload/download was disabled during investigation. No Fireworks account/service was activated.

[FIBO's public B300 advertisement](https://b300.fibo.cloud/) is$5/hour with phased reservations, not a confirmed quote or available compatible slot. For another raw-capacity reference, [Modal pricing](https://modal.com/pricing) lists L4 at$0.000222/second ($0.7992/GPU-hour), plus CPU/memory/network; B300 at$0.001972/second ($7.0992/GPU-hour). Neither device was benchmarked. The previous Runpod RTX 2000 quote was$0.24/hour for that specific session, not a guaranteed future offer.

## Explicit assumptions

Scenario inputs:50% utilization;5% additional work for retries;600 seconds paid setup;2 hours operations and 0.5 hours support at$30/hour; transfer$0.20, storage$0.20 per delivery;3% payment cost;30% target contribution margin. Prices exclude tax until jurisdiction/order treatment is known. Taxes that are a real delivery expense must be added before pricing. Sponsored compute is tracked separately from unsubsidized economics.

Billable hours=(N/100*seconds_per 100*(1+retry fraction)/utilization+setup seconds)/3600.
Total attributable cost=supplier hours*all-in supplier rate+operations+support+transfer+storage+payment fee.
Maximum supplier rate=[revenue*(1-target margin-payment fraction)-noncompute costs]/billable hours. Negative numerator means even free compute fails the margin.

## Decision

The$150/10k managed-validation scenario can support its modeled labor and a short$5/hour GPU slot. That does not establish anyone will buy it. Pricing must reflect a valued verification/checkpoint-access service, because cheap token inference is orders of magnitude cheaper than the fee.

At a 20% discount to the low-cost API proxy, a 1million-item service cannot cover the assumed human operating cost even with free compute. The separate zero-labor lower-bound scenario is deliberately unrealistic: it shows the supplier-price ceiling after removing human work, not an achievable business. Generated JSON retains all input assumptions and exact outputs.

A$5/hour device needs 20.83times the accepted-output rate of a$0.24/hour device merely to match compute-only unit cost. Hardware, utilization and software support differ, so this is a break-even ratio, not a measured B300 outcome. Energy price alone cannot establish that rate or cover operational cost.

Proceed only if a buyer confirms a quality-qualified switching advantage (proposed>=20% full-cost reduction) OR pays for demonstrably unavailable capacity/custom evaluation. Obtain an actual supplier quote/slot and contractual resale/data permissions. Measure operational effort and compare signed incumbent economics. If those gates fail, do not add features to manufacture a market. The preparation is useful as a qualification offer even if the economic answer is no.

| Scenario (all extrapolations) | Revenue | Attributable cost | Contribution | Supplier ceiling at30% margin |
| --- | ---: | ---: | ---: | ---: |
|10k managed validation |$150.00 |$81.39 |$68.61 /45.7% |$84.33/hour for the modeled short slot |
|1M price-only, stated labor |$6.1184 |$141.91 |-$135.79 |None; free compute insufficient |
|1M zero-labor lower bound |$6.1184 |$66.91 |-$60.79 |$0.27887/hour |

These ceilings solve a conditional equation, not a supplier bid. The high10k ceiling exists only because an unvalidated$150 service fee carries most of the revenue. The low-price scenario competes against a different untested managed model. Demand and quality must be validated before either becomes a quote.
