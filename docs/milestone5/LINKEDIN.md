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

> Last winter, Mongolia's power grid ran at full capacity with no reserve. This winter's peak is projected to pass what the country has installed. Imports fill the gap.
> Now Mongolia has signed plans for 863 MW of data centres. That's almost half the country's power capacity.
>
> So where does the electricity come from?
>
> Not from winter evenings. But a data centre doesn't have to run then.
>
> A lot of AI work isn't urgent. A company abroad wants a million customer messages sorted. An AI lab wants its new model tested on 100,000 questions. They need the results by tomorrow morning, not this second.
>
> So a Mongolian data centre can work like this:
> • 4 p.m. The job starts.
> • 5 p.m. The evening peak begins. The servers save their progress and switch off.
> • 10 p.m. Demand falls. They switch back on and continue where they stopped.
> • 3 a.m. Done, 13 hours before the deadline.
>
> I simulated a full year. A data centre that switches off every winter evening (5–10 p.m., November to February) still delivered every job on time, as long as it was booked no more than about 70% full.
>
> The second problem: why would a company in California trust a server in Mongolia it has never heard of?
>
> It doesn't have to. The data centre locks in all its answers first. Then the buyer re-runs a random sample on its own machine, about 1,000 out of a million. The deal: if they don't match, the buyer doesn't pay.
>
> I've built this as working software. It stops when the grid signals a peak, picks up again without redoing any work, and ends with a certificate the buyer can check. I tested the checking on real results from an NVIDIA GPU. My own first GPU run had a hidden math error that turned all 100 answers into garbage, and the check catches it straight away.
>
> Google already does something similar in the US, shifting AI work away from hours when the grid is strained. Mongolia needs it more than almost anywhere.
>
> What I need next:
> 1. One GPU at a Mongolian data centre for an hour, to run the first real test here.
> 2. One year of hourly electricity demand data, to work out exactly how many megawatts Mongolia can host this way.
>
> If you work in Mongolian energy, data centres or government, or know someone who does, message me.
>
> Export intelligence, not electricity.

## Post A — Mongolian (монгол хэл)

Natural translation, not word-for-word. Have a native speaker review it before posting.

> Өнгөрсөн өвөл Монголын эрчим хүчний систем нөөцгүй, бүрэн хүчин чадлаараа ажилласан. Энэ өвлийн оргил ачаалал суурилагдсан хүчин чадлаас давна гэж тооцоолж байна. Дутууг импортоор нөхдөг.
> Одоо Монгол Улс 863 МВт-ын дата төв байгуулах санамж бичигт гарын үсэг зураад байна. Энэ нь улсын эрчим хүчний нийт хүчин чадлын бараг тал нь.
>
> Тэгвэл цахилгааныг хаанаас авах вэ?
>
> Өвлийн оройн цагаас биш. Гэхдээ дата төв заавал тэр цагт ажиллах албагүй.
>
> AI-ын ажлын ихэнх нь яаралтай биш. Гадаадын нэг компани нэг сая харилцагчийн мессежээ ангилуулахыг хүсэж байна. Нэг AI лаборатори шинэ загвараа 100,000 асуултаар шалгуулахыг хүсэж байна. Тэдэнд үр дүн яг одоо биш, маргааш өглөө гэхэд л хэрэгтэй.
>
> Тэгэхээр Монголын дата төв ингэж ажиллаж болно:
> • 16:00. Ажил эхэлнэ.
> • 17:00. Оройн оргил ачаалал эхэлнэ. Серверүүд хийсэн ажлаа хадгалаад унтарна.
> • 22:00. Хэрэглээ буурна. Серверүүд дахин асч, зогссон газраасаа үргэлжлүүлнэ.
> • 03:00. Ажил дууслаа. Хугацаа дуусахаас 13 цагийн өмнө.
>
> Би бүтэн нэг жилийг загварчилж үзлээ. Өвөл бүр (11-р сараас 2-р сар хүртэл) орой 17:00–22:00 цагт унтардаг дата төв ч хүчин чадлынхаа 70 орчим хувиас илүүгүйг захиалгаар дүүргэсэн л бол бүх ажлыг хугацаанд нь хүлээлгэн өгсөн.
>
> Хоёр дахь асуудал: Калифорнийн компани нэрийг нь ч сонсож байгаагүй Монгол дахь серверт яагаад итгэх ёстой гэж?
>
> Итгэх шаардлагагүй. Дата төв эхлээд бүх хариугаа өөрчлөх боломжгүйгээр "түгжинэ". Дараа нь захиалагч санамсаргүй сонгосон хэсгийг, нэг сая тутмаас 1,000 орчмыг, өөрийн компьютер дээр дахин ажиллуулж шалгана. Нөхцөл нь энгийн: таарахгүй бол захиалагч төлбөр төлөхгүй.
>
> Би үүнийг ажилладаг программ болгон бүтээсэн. Цахилгааны сүлжээ оргил ачааллын дохио өгөхөд зогсож, хийсэн ажлаа давтахгүйгээр үргэлжлүүлж, эцэст нь захиалагч өөрөө шалгаж болох гэрчилгээ гаргадаг. Шалгах хэсгийг NVIDIA GPU-ийн бодит үр дүн дээр туршсан. Миний анхны GPU туршилтад нуугдмал тооцооллын алдаа гарч, 100 хариулт бүгд утгагүй болсон байсан. Шалгалт үүнийг шууд илрүүлдэг.
>
> Google АНУ-д үүнтэй төстэй зүйлийг аль хэдийн хийж байна: сүлжээ ачаалалтай цагуудаас AI-ын ажлыг өөр цаг руу шилжүүлдэг. Монголд энэ бараг хаана ч байхаас илүү хэрэгтэй.
>
> Дараагийн алхамд надад хэрэгтэй зүйл:
> 1. Монгол дахь дата төвд нэг цагийн турш нэг GPU, эх орондоо анхны бодит туршилтаа хийхэд.
> 2. Цахилгааны хэрэглээний нэг жилийн цаг тутмын өгөгдөл, ийм аргаар Монгол яг хэдэн мегаватт байршуулж чадахыг тооцоход.
>
> Хэрэв та Монголын эрчим хүч, дата төв эсвэл төрийн салбарт ажилладаг, эсвэл тийм хүн таньдаг бол надад зурвас бичээрэй.
>
> Цахилгаан биш, оюун ухаан экспортлоё.

### For a native speaker to check

- **дата төв** (data centre). Alternative: "өгөгдлийн төв". Which reads more naturally to energy and government readers?
- **санамж бичиг** (MoU, memorandum of understanding). The formal term may be "харилцан ойлголцлын санамж бичиг".
- **нийт хүчин чадал** (total installed power capacity).
- **оройн оргил ачаалал** (evening peak, of grid demand).
- **хийсэн ажлаа хадгалаад** (save their progress, i.e. a checkpoint). Alternatives: "хяналтын цэг", or "checkpoint" left in English.
- **дахин асч** (switch back on). Is "дахин асаж" better?
- **загварчилж үзлээ** (I simulated). Alternative: "симуляци хийлээ".
- **захиалгаар дүүргэсэн** (booked full, as in about 70% of capacity sold).
- **хариугаа ... "түгжинэ"** (locks in all its answers, i.e. commits to them before the sample is drawn). Does the metaphor work, or is "урьдчилан баталгаажуулна" clearer?
- **гэрчилгээ** (certificate, the Verified Compute Certificate). Alternative: "сертификат".
- **нуугдмал тооцооллын алдаа** (hidden math error).
- **утгагүй болсон** (turned into garbage).
- **цаг тутмын өгөгдөл** (hourly data).
- **байршуулж** (host, as in megawatts of compute load).
- **Цахилгаан биш, оюун ухаан экспортлоё** (the slogan "Export intelligence, not electricity"). Is "оюун ухаан" right for "intelligence" here, or does it read as "wisdom"? Alternative: "хиймэл оюун".

### Claim check (for the orchestrator)

Report only. The post above has not been changed to fix any of these.

- **863 MW:** `data/mongolia-grid-facts.json`, `docs/milestone5/STRATEGY.md` ("Why now"). This is secondary reporting. The source says "roughly 863 MW" from ten MoUs and does not state their legal status, so "signed plans" may overstate them.
- **"almost half" the power capacity:** `evidence/milestone5/grid-flex.json` `announced_share_of_installed` = 0.470 (863 / 1,836 MW installed). STRATEGY.md says 47%. "Almost half" is fair.
- **"Every winter ... demand peaks above what the country can produce":** STRATEGY.md Finding 0 and `data/mongolia-grid-facts.json`. The projected 2026–27 peak is 1,956 MW against 1,836 MW installed. Last winter's peak (1,803 MW) was below installed capacity, though there was a 227 MW deficit after plant accidents. The evidence covers last winter and this one, so "every winter" is stronger than the repo supports.
- **4 p.m. / 5 / 10 / 3 a.m. timeline, "13 hours before the deadline":** `steppe/delivery.py` `production_plan(24)`, with output in `evidence/milestone5/delivery/certificate.json`. The plan is a 1,000,000-request job submitted at 16:00, with a 17:00–22:00 peak and a 24-hour deadline. It finishes 11.27 h after submission (about 03:16), 12.7 h before the deadline. "3 a.m." and "13 hours" are rounded. This is planner output, extrapolated linearly from the measured RTX 2000 Ada rate. It was **not executed**. The same file shows a 10-hour deadline is infeasible.
- **"full year" simulation:** `evidence/milestone5/grid-flex.json` and the STRATEGY.md table. The workload is synthetic: 200 GPUs, 24-hour deadlines.
- **"5–10 p.m., November to February":** `evidence/milestone5/grid-flex.json` (600 shed hours a year) and the STRATEGY.md table "Nov–Feb 17:00–22:00 (600 h/yr)". This is a rule-based window, not real grid data.
- **"about 70% full" and "every job on time":** `evidence/milestone5/grid-flex.json`. At `utilization` 0.7, `on_time` is 1.0. At 0.75 it is 0.9955. Also in the STRATEGY.md table. Synthetic simulation.
- **"about 1,000 out of a million":** `evidence/milestone5/audit-demo.json` `deterrence_example` (1,000,000 items, sample_size 1000). STRATEGY.md says 919 items detect a 0.5% fault rate with 99% probability. STRATEGY.md also warns that with zero mismatch allowance, an honest provider with 0.1% cross-hardware disagreement is falsely rejected 63% of the time. "If they don't match, the buyer doesn't pay" is a contract design, not a measured result.
- **"all 100 answers into garbage":** `reports/STEPPE-NVIDIA-Reference-Results.md` line 35 ("returned 100 invalid outputs and was rejected"). `evidence/milestone5/audit-demo.json` shows the audit rejecting that run (10 of 10 sampled items invalid). Format validation caught the fault first. The audit also rejects it.
- **"I tested the checking on real results from an NVIDIA GPU":** `evidence/milestone5/audit-demo.json`. Measured: the corrected RTX 2000 Ada run is accepted against the Apple M2 reference, and the original run is rejected.
- **"Google already does something similar":** `docs/milestone5/STRATEGY.md` "Prior art" (Google reports about 1 GW of data-centre demand response by shifting machine-learning work, citing a 2026 blog link). No evidence JSON. It is an external source and was not verified here.
- **"stops when the grid signals a peak, picks up again without redoing any work, and ends with a certificate":** `steppe/delivery.py` `deliver()`. An operator signal pauses the run and a new process resumes it. Output is in `evidence/milestone5/delivery/certificate.json`. This ran locally with the regression model, not on a GPU.

## First comment

> Sources and limits. Grid figures are from reporting (Montsame, September 2026; Great Fortune; World Energy Council; World Bank 2022) and should be checked against ministry data. The fleet year is a simulation with a synthetic workload and a rule-based peak window (November to February, 17:00 to 22:00). The audit runs on saved real outputs from an NVIDIA RTX 2000 Ada and an Apple M2. Prior work: Google's data-centre demand response, Emerald AI's Phoenix field trial (arXiv 2507.00909), and Duke's "Rethinking Load Growth" (2025). [Live demo link, if shared]

## Post B: shorter version

> Mongolia's winter peak is projected to exceed its installed power capacity. It just signed MoUs for 863 MW of data centres.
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
