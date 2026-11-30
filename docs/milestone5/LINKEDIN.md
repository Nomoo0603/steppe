# LinkedIn posts (drafts, unsent)

The founder decides whether and when to post. Preparing these drafts publishes nothing.

## Before posting

1. Check the grid figures against the original articles or ministry data: 1,956 MW projected peak, 1,836 MW installed, 863 MW of MoUs. They come from secondary reporting.
2. Upload the MP4 natively, not as a link: `node scripts/record_linkedin_demo.js artifacts/linkedin` produces a 4:5 video and a cover image.
3. Put links and sources in the first comment, not the post body.
4. Decide whether to open sharing on the live page. If you don't, say "DM me for the live demo."
5. Have a Mongolian speaker review the Mongolian version.
6. Reply to every serious comment, especially critical ones, on the first day.

## Post A: main post (English)

> Mongolia just signed MoUs for 863 MW of data centres.
> Its grid can't cover its own winter peak.
>
> This winter's peak is projected at about 1,956 MW. Installed capacity is about 1,836 MW. Imports fill the gap, and Ulaanbaatar already has winter outages. 863 MW of always-on AI load would add another 47%, including at 7 p.m. in January, when the grid is already short.
>
> Mongolia's sharpest shortage is at the winter peak. So I built compute that steps aside:
>
> → Batch AI work pauses at a checkpoint during the evening peak and catches up overnight.
> → In a simulated year, a GPU fleet sold at 70% of capacity switches off every winter evening, 600 hours a year, and still delivers 100% of its 24-hour jobs on time. Reloading from checkpoints costs 0.05% of the work.
> → Buyers abroad can verify the results. The provider commits to every answer before the audit sample is drawn. I ran it on real NVIDIA outputs: our own first GPU run had a silent numerical fault, and the audit rejects it.
>
> Google and Emerald AI have shown that AI data centres can flex for the grid in the US. Mongolia may need it more than anyone.
>
> Next: one GPU at a Mongolian site, and one year of hourly grid data, to say how many megawatts this approach can host. If you work on Mongolia's grid, data centres or AI infrastructure, tell me where this is wrong.
>
> Export intelligence, not electricity.
>
> #Mongolia #AIInfrastructure #DataCenters #EnergyTransition

## First comment

> Sources and limits. Grid figures are from reporting (Montsame, September 2026; Great Fortune; World Energy Council; World Bank 2022) and should be checked against ministry data. The fleet year is a simulation with a synthetic workload and a rule-based peak window (November to February, 17:00 to 22:00). The audit runs on saved real outputs from an NVIDIA RTX 2000 Ada and an Apple M2. Prior work: Google's data-centre demand response, Emerald AI's Phoenix field trial (arXiv 2507.00909), and Duke's "Rethinking Load Growth" (2025). [Live demo link, if shared]

## Post B: shorter version

> Mongolia's winter peak already exceeds its installed power capacity. It just signed MoUs for 863 MW of data centres.
>
> The answer can't be "build always-on data centres". It can be compute that switches off for the evening peak, catches up overnight, and proves its results to buyers abroad.
>
> I built it: a peak-aware scheduler (a simulated year keeps every 24-hour job on time with 600 hours of winter-evening shutdown), and an audit that runs live in the browser on real NVIDIA outputs.
>
> Next: a Mongolian GPU and real grid data. 40-second demo below.

## Post C: Mongolian version (review before posting)

> Монгол Улс 863 МВт-ын дата төвийн санамж бичигт гарын үсэг зурлаа.
> Гэтэл манай эрчим хүчний систем өвлийн оргил ачааллаа ч хангаж чадахгүй байна.
>
> Энэ өвлийн оргил ачаалал 1,956 МВт орчим гэж тооцоологдож байгаа бол суурилагдсан хүчин чадал 1,836 МВт орчим. Дутагдлыг импортоор нөхдөг. Тасралтгүй ажилладаг 863 МВт-ын дата төв ачааллыг дахиад 47%-иар нэмэгдүүлнэ. Үүнд эрчим хүч хамгийн хомс байдаг өвлийн оройн цаг ч орно.
>
> Тиймээс би оргил цагт "зам тавьж өгдөг" тооцооллын систем бүтээлээ:
>
> → Багц AI ажлууд өвлийн оройн оргил цагт хадгалсан цэг (checkpoint) дээрээ түр зогсож, шөнө нөхөн гүйцэтгэнэ.
> → Нэг жилийн симуляцид 70% ачаалалтай GPU парк өвлийн орой бүр унтарч (жилд 600 цаг), 24 цагийн хугацаатай ажлуудын 100%-ийг хугацаанд нь дуусгасан.
> → Гадаадын захиалагч үр дүнг өөрөө шалгаж чадна. Бодит NVIDIA үр дүн дээр туршсан: манай анхны GPU туршилтад гарсан нуугдмал тоон алдааг энэ шалгалт илрүүлж, хүлээн авахаас татгалздаг.
>
> Google, Emerald AI нар дата төвүүд цахилгаан сүлжээнд уян хатан ажиллаж чадахыг АНУ-д харуулсан. Монголд энэ хамгийн их хэрэгтэй байж магадгүй.
>
> Дараагийн алхам: Монгол дахь нэг GPU дээрх туршилт, мөн эрчим хүчний системийн нэг жилийн цагийн өгөгдлөөр хэдэн МВт-ыг ингэж байршуулж болохыг тооцох. Эрчим хүч, дата төв, AI дэд бүтцийн салбарт ажилладаг бол санал, шүүмжээ хуваалцаарай.
>
> Цахилгаан биш, оюун ухаан экспортлоё.

## Later posts, only after each proof exists

- **After the grid data:** "Mongolia's grid can host X MW of AI compute that steps aside for the winter peak, without new firm power." This is the headline post.
- **After Certificate 001:** "An AI batch job run on a Mongolian GPU, verified from abroad: the results, the cost, and what went wrong."
- **After the first paid order:** what the buyer bought and why.
