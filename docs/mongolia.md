# Mongolia: the proposed first deployment

**Why Mongolia.**
- I am Mongolian.
- The country is trying to attract data-centre investment.
- New sites there will need a way to show buyers abroad that their GPUs produce the answers they should.

An operator-run reproducibility evaluation is a small, concrete first step. No Mongolian operator, grid body or customer has taken part yet.

## The grid and the data-centre plans, briefly

- **Recent peak.** Mongolia's central grid peaked at about 1,803 MW on 19 January 2026, with domestic plants at full capacity and little or no reserve.
- **Imports.** About 21% of 2025 electricity consumption was imported.
- **Coming winter.** The Energy Minister cited a projected peak of 1,956 MW for winter 2026–27, against 1,836 MW of installed capacity. That is a projection.
- **Data-centre plans.** In August 2026 the Ministry of Digital Development, Innovation and Communications signed ten memoranda of understanding for a proposed package of roughly 863 MW of data-centre and related infrastructure. That is about 47% of 1,836 MW. The memoranda are not built, financed or contracted capacity, and the package includes energy infrastructure, not only data-centre load.

| Figure | Period | Type | Source |
| --- | --- | --- | --- |
| 1,803 MW peak load | 19 January 2026 | Observed | Energy Minister B. Choijilsuren; Energy Regulatory Commission (1,803.2 MW, +8.9% year on year) |
| 21.4% of consumption imported | 2025 | Observed | Energy Regulatory Commission |
| 1,956 MW peak | Winter 2026–27 | Projected | Experts cited by Energy Minister B. Naidalaa, September 2026 |
| 1,836 MW installed | September 2026 | Reported | Energy Minister B. Naidalaa. Other official totals differ: 1,808 MW at the end of 2025, and 1,936.4 MW on the Regulatory Commission's site. |
| About 863 MW, ten memoranda | 25 August 2026 | Proposed | Ministry of Digital Development, Innovation and Communications ("Sovereign by Design" green AI data-centre initiative) |

**Not claimed here:**
- a cost advantage for Mongolian compute;
- a financing figure;
- a power price;
- that grid curtailment of renewables is current. It was reported in World Bank documents around 2023–24, and a solar-plus-storage auction followed in 2026.

## Why the grid matters to the workload

The shortage is sharpest at winter evening peaks. Delay-tolerant batch work, such as evaluations, classification and data processing, can pause at a checkpoint during peak windows and resume afterwards. Steppe's scheduler does this, but it has only been tested in a simulation with a synthetic workload and rule-based peak windows, not with real dispatch data. See [steppe/gridflex.py](../steppe/gridflex.py) and [evidence/milestone5/grid-flex.json](../evidence/milestone5/grid-flex.json). Real hourly load data from the grid operator would be needed to say how much of this Mongolia's grid could host.

## How these figures were checked

They were checked twice, on 4 and 22 December 2026, against Mongolian and international reporting. The second check could read only search-engine excerpts of the Mongolian pages (ikon.mn, gogo.mn, montsame.mn, erc.gov.mn, mddic.gov.mn), not the pages themselves.

Read the originals before quoting any figure. Per-figure notes are in [data/mongolia-grid-facts.json](../data/mongolia-grid-facts.json); the first check is in [docs/history/mongolia-fact-check-2026-12-04.md](history/mongolia-fact-check-2026-12-04.md).
