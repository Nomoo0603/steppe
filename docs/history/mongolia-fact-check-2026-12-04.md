# Fact check: data/mongolia-grid-facts.json

Checked 2026-12-04 by reading public web pages only. For each fact I opened the listed source. If it could not be read, I searched once for the same article or figure and recorded what I actually read. "Secondary" means a news, blog or summary page, not the ministry, dispatcher or study itself. Quotes are verbatim from the page read (`...` marks an omission).

Verdicts: **confirmed**, **different**, **not verifiable**.

| Fact key | Repo value | Verdict | Exact quote | Source URL read |
|---|---|---|---|---|
| installed_capacity_mw | 1836 | confirmed (secondary; listed source unreadable) | "Installed generation capacity currently stands at 1,836 MW." ... "and 150 MW by battery energy storage systems." | Listed: https://www.montsame.mn/en/read/410280 (HTTP 403). Read: https://www.thestar.com.my/aseanplus/aseanplus-news/2026/09/23/thermal-energy-shortage-expected-in-mongolia-this-winter (The Star, 23 Sep 2026, credited to Go Go Mongolia/ANN) |
| peak_2025_26_mw | 1803 | confirmed (secondary) | "reaching a maximum load of 1,803 MW" ... "operated at maximum installed capacity without reserve equipment under emergency mode" | https://www.great-fortune.org/en/news/20/ (5 Aug 2026; this passage cites no primary source) |
| deficit_2025_26_mw | 227 | confirmed (secondary) | "unexpected accidents during the 2025-2026 winter caused a power deficit of 227 MW" | https://www.great-fortune.org/en/news/20/ (cites energy.gov.mn/post/172208, which failed with a TLS certificate error) |
| projected_peak_2026_27_mw | 1956 | confirmed (secondary; listed source unreadable) | "Experts project that peak electricity demand will reach 1,956 MW next year." | Listed: https://www.montsame.mn/en/read/410280 (HTTP 403). Read: The Star URL above |
| projected_shortfall_2026_27_mw | 150 | confirmed | "posing a realistic risk of a 150 MW capacity deficit in the energy sector" (secondary); original headline: "Б.Найдалаа: Эрчим хүчний салбарт ирэх өвөл 150 МВт-ын чадлын дутагдал үүсэх бодит эрсдэл үүссэн" | https://www.great-fortune.org/en/news/20/ and its cited original https://gogo.mn/r/2m73x3 (10 May 2026) |
| import_share | 0.2 | not verifiable at listed source | none from the listed PDF | Listed: https://www.worldenergy.org/assets/downloads/Asia_Trilemma_MONGOLIA_Profile_Template.pdf (downloaded; text could not be extracted) |
| announced_datacentre_mw | 863 | confirmed (secondary) | "Ten MoUs came out of that event" ... "adding up to a pipeline of roughly 863 MW." | https://capitalmarkets.mn/insights/inside-mongolia-s-green-data-centre-push (1 Sep 2026) |
| tpp5_mw | 300 | confirmed | "Heizkraftwerk Nr. 5 \| 2x 150 \| Neubau \| Phase 1: Mai 2028, Phase 2: Oktober 2029" | https://www.gtai.de/de/trade/mongolei/branchen/energie-2036506 (GTAI, 23 Oct 2026) |
| renewable_curtailment | true | confirmed | "NDC started to curtail VRE plants to maintain grid stability and put on hold all new solar and wind projects until the capacity of the grid will be increased." | https://documents1.worldbank.org/curated/en/099062123053511517/txt/P1781900f268cc010b6590592148fee6a1.txt (text version of the listed PDF) |
| duke_us_headroom_gw_at_half_percent | 98 | confirmed (lead author's summary; listed page unreadable) | "98 GW could be integrated at a 0.5% curtailment rate" ... "The average curtailment event lasts about two hours" | Listed: https://nicholasinstitute.duke.edu/publications/rethinking-load-growth (bot check, blocked). Read: https://democrats-energycommerce.house.gov/sites/evo-subsites/democrats-energycommerce.house.gov/files/evo-media-document/witness-testimony_norris_eng_electricity_03.05.2025.pdf (Tyler Norris, House testimony, 5 Mar 2025) |

## Changed values

None. No source I read gives a different figure for any value. All ten `value` fields and labels are unchanged. The only JSON changes are a `fact_check` object on each fact and an updated top-level `method`.

## Not verifiable

- **import_share (0.2)**: I could not extract text from the listed World Energy Council PDF, so I could not confirm the figure there. The same wording appears in a secondary source: "While electricity imports from Russia and China currently meet over 20 percent of the country's demand, there are still more than 400 megawatts of unmet demand for electricity" (GIS Reports, Zorigt Dashdorj, 22 Aug 2025, https://www.gisreportsonline.com/?p=80020). That article says "currently" as of August 2025, so the figure may be out of date for winter 2026-27.

The label details below were also not confirmed. The values are unaffected, but treat these details with care:

- **duke_us_headroom_gw_at_half_percent**: the label's "about 177 curtailment hours per year" was not found in anything I could read. "about 2 hours" average event length is confirmed.
- **announced_datacentre_mw**: the source does not say the MoUs are "non-binding" and does not state their legal status. It says the event was on 25 August and the ten MoUs "came out of that event". It gives the total as "roughly" 863 MW.
- **projected_peak_2026_27_mw**: the source I could read says "next year" (article dated 23 Sep 2026) and does not name the winter. It does not name China or give an import MW figure. The "up to 80 MW from China" figure was found separately: "Up to 80 MW of electricity can now be imported from China during peak demand." (ARD News, 3 Aug 2026, https://ardnews.beehiiv.com/p/ardnews-5ecc, citing energy.gov.mn; secondary).
- **installed_capacity_mw / projected_peak_2026_27_mw**: the label says "September 2026". This matches the date of the secondary article, not a dated statement in the source. The original Montsame page could not be read (HTTP 403).
- **peak_2025_26_mw / deficit_2025_26_mw**: confirmed only at a secondary aggregator. The Ministry of Energy page it cites could not be fetched.
- **renewable_curtailment**: the label says "2022 report". The document is a World Bank Project Information Document dated 13-Jun-2023, although its page footers read Sep 07, 2022. No current curtailment figures were found.
- **projected_shortfall_2026_27_mw**: the gogo.mn headline names B. Naidalaa. The repo label calls the speaker "Minister of Energy", but I did not confirm that title from a page I read.

Before external use, check the Ministry of Energy (energy.gov.mn) and National Dispatching Center figures directly.
