"""Build private external-review artifacts, with no network, deployment or upload."""
import base64
import hashlib
import html
import json
import re
import shutil
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports'
DOCS = ROOT / 'docs/milestone4'


def pdf(source, target, executive=False):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Preformatted, Table, TableStyle
    styles = getSampleStyleSheet()
    for name in ('Normal', 'BodyText'):
        styles[name].fontName = 'Helvetica'
        styles[name].fontSize = 10 if executive else 9
        styles[name].leading = 14 if executive else 12.6
        styles[name].textColor = colors.HexColor('#24392f')
        styles[name].spaceAfter = 8 if executive else 7
    styles['Title'].fontSize = 24
    styles['Title'].leading = 28
    styles['Title'].textColor = colors.HexColor('#1c4936')
    styles['Title'].alignment = 0
    styles['Title'].spaceAfter = 12
    styles['Heading2'].fontSize = 12
    styles['Heading2'].leading = 16
    styles['Heading2'].textColor = colors.HexColor('#1c4936')
    styles['Heading2'].spaceBefore = 9
    styles['Heading2'].spaceAfter = 7
    mono = ParagraphStyle('mono', fontName='Courier', fontSize=7.2, leading=10, spaceAfter=10)
    story = []
    code = None
    for line in source.read_text().splitlines():
        if line.startswith('```'):
            if code is None:
                code = []
            else:
                wrapped = []
                for value in code:
                    chunks = textwrap.wrap(value, 104, break_long_words=False, break_on_hyphens=False) or ['']
                    wrapped.extend(chunk + (' \\' if index < len(chunks)-1 else '') for index, chunk in enumerate(chunks))
                story.append(Preformatted('\n'.join(wrapped), mono))
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        if not line:
            continue
        heading = line.startswith('#')
        value = line.lstrip('# ').strip() if heading else line
        value = html.escape(value)
        value = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', value)
        value = re.sub(r'`([^`]+)`', r'<font name="Courier" size="8">\1</font>', value)
        value = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<link href="\2" color="#1c4936">\1</link>', value)
        story.append(Paragraph(value, styles['Title'] if line.startswith('# ') else styles['Heading2'] if heading else styles['BodyText']))
        if executive and line.startswith('Private pilot proposal'):
            metrics = Table([[Paragraph('<b>91%</b><br/>Measured accuracy', styles['BodyText']),
                              Paragraph('<b>100%</b><br/>Valid outputs', styles['BodyText']),
                              Paragraph('<b>1.8%</b><br/>Median warm overhead', styles['BodyText'])]], colWidths=[169,169,169])
            metrics.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#edf2e8')),
                                         ('TOPPADDING',(0,0),(-1,-1),10),('BOTTOMPADDING',(0,0),(-1,-1),7),
                                         ('LEFTPADDING',(0,0),(-1,-1),12)]))
            story.extend([metrics, Spacer(1,8)])
    def footer(canvas, doc):
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#627168'))
        canvas.drawString(44, 27, 'STEPPE / FIBO review draft / 30 November 2026 / Not sent')
        canvas.drawRightString(A4[0] - 44, 27, str(doc.page))
    SimpleDocTemplate(str(target), pagesize=A4, topMargin=38, bottomMargin=48, leftMargin=44, rightMargin=44,
                      title=source.stem.replace('-', ' '), author='STEPPE').build(story, onFirstPage=footer, onLaterPages=footer)


def demo():
    full = json.loads((ROOT / 'evidence/milestone3/nvidia-reference/compute-receipt.json').read_text())
    p = full['payload']
    extract = {'kind': 'disclosure_safe_reference_extract', 'version': 1, 'parent_receipt_sha256': full['sha256'],
               'artifact_hash': p['artifact_hash'], 'dataset_hash': p['dataset_hash'],
               'gpu': p['gpu'], 'measurements': p['measurements'],
               'technical_accepted': True, 'final_itemized_billing_reconciled': False,
               'limitations': ['Extract excludes account, Pod, network, credential and billing-control identifiers',
                              'Derived view, not the original complete receipt; hashes are not remote attestation',
                              '100 unique public inputs, eight repeated invocations; no Mongolian result or production SLA']}
    unsigned = json.dumps(extract, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    safe = {'payload': extract, 'sha256': hashlib.sha256(unsigned.encode()).hexdigest()}
    (OUT / 'STEPPE-Reference-Evidence-Extract.json').write_text(json.dumps(safe, indent=2) + '\n')
    methods = p['measurements']['methods']
    contract = json.loads((ROOT / 'evidence/milestone3/nvidia-reference/contract.json').read_text())['payload']
    contract_safe = {k: contract[k] for k in ('artifact_hash', 'dataset_hash', 'configuration', 'runtime', 'acceptance')}
    replay = json.loads((ROOT / 'evidence/milestone3/nvidia-reference/raw/completed-replay/receipt.json').read_text())['payload']
    replay_safe = {k: replay[k] for k in ('result_count', 'resumed_completed_items', 'new_work_seconds', 'batch_measurements')}
    photo = base64.b64encode((ROOT / 'evidence/milestone3/desktop-nvidia-results.png').read_bytes()).decode()
    def pre(value):
        return '<pre>' + html.escape(json.dumps(value, indent=2)) + '</pre>'
    chapters = [
        ('00:00-00:45', 'An acceptance contract, before compute',
         'The existing operations workspace and the real frozen NVIDIA contract. Public data; one fixed model; explicit quality gates.',
         '<div class="split"><div><img alt="Existing STEPPE operations application with archived NVIDIA results" src="data:image/png;base64,' + photo + '"><p class="caption">Actual application screenshot. <a href="data:image/png;base64,' + photo + '" target="_blank">Open full-size capture</a></p></div><div><h2>Frozen NVIDIA compute contract</h2><ul><li>100 public inputs / four intent classes</li><li>One exact FP16 artifact / batch 8</li><li>Accuracy floor 65% / valid outputs 95%</li><li>100% ID completeness; duplicates rejected</li><li>Explicit FP32 attention-score correction</li></ul><details><summary>Inspect exact pins and acceptance rules</summary>' + pre(contract_safe) + '</details></div></div>',
         'Open with the commercial question: can an available machine deliver an accepted workload at a viable cost? This is the existing STEPPE application, shown from a saved screenshot after the real reference run. No job is running in this demonstration. The contract pins the model bytes, dataset, prompt, output format and quality thresholds. The data is public and contains one hundred unique evaluation inputs in four intents. The threshold is an engineering acceptance floor; it is not a promise for a production customer.'),
        ('00:45-01:40', 'Execute the same work through two paths',
         'Actual recorded timings. Direct inference and the existing checkpointed CLI share the frozen model, GPU and batch8 runtime.',
         '<table><tr><th>Path</th><th>Cold wrapper</th><th>Warm median, n=3</th></tr>' + ''.join('<tr><td>' + html.escape(name) + '</td><td>' + format(v['cold_wrapper_seconds'], '.3f') + 's</td><td>' + format(v['warm_wrapper_median_seconds'], '.3f') + 's</td></tr>' for name, v in methods.items()) + '</table>' + pre({k:v['warm_wrapper_seconds'] for k,v in methods.items()}),
         'We moved the exact original artifact to an independent NVIDIA environment without a large image build on the eight-gigabyte laptop. Every original file hash matched. Here are actual process-cold and three warm observations for each method. The direct warm median is about two point two zero six seconds, and the durable wrapper about two point two four five seconds for one hundred inputs. The roughly one point eight percent overhead buys checkpoint persistence and the evidence path; it is not a throughput improvement. These small repeated runs do not establish a production SLA, and they do not test a native managed queue or a new optimizer.'),
        ('01:40-02:45', 'Reject bad output, preserve the failure',
         '100 invalid outputs were rejected before the corrected runs. FP32 attention scores fixed diagnosed FP16 overflow; original model bytes stayed fixed.',
         pre({'historical_rejected_outputs':100,'correction':'eager_fp32_scores_v1','model_weights':'unchanged FP16','accepted_runs':8,'accuracy_each_run':.91,'valid_fraction_each_run':1,'prediction_disagreement_from_local':0}),
         'The first GPU attempt did not pass. Native FP16 eager attention overflowed and returned invalid outputs. STEPPE retained that failed artifact and stopped later repetitions. Synthetic diagnostic input isolated the numerical overflow. The corrected runtime computes attention scores in FP32 while preserving FP16 model weights and the frozen task. The new runtime version is explicit in the contract. Every corrected run produced one hundred valid IDs and labels, with ninety-one percent accuracy and zero prediction disagreements from the saved local reference. Nine wrong classifications remain visible in every repetition. Valid output does not mean a correct answer, and a hash does not prove that an entire remote computation was correct.'),
        ('02:45-03:30', 'Completed work survives replay',
         'Recorded checkpoint replay:100 durable IDs, zero new model calls. This was completed-work replay, not a remote partial-crash test.',
         pre(replay_safe),
         'The existing worker persists returned results under stable IDs. We replayed a completed checkpoint and recovered all one hundred outputs without another model call. The empty batch-measurements list is the direct evidence that no new inference batch was scheduled. The original result IDs reconcile. This test does not simulate a mid-batch provider crash. A controlled interruption on partner hardware would need the operator to approve the disruption and measure discarded work, restart time and cost. We keep those different recovery claims separate.'),
        ('03:30-04:30', 'Inspect delivery evidence and its limits',
         'A downloadable evidence extract exposes measured results and public pins. Account and infrastructure identifiers are excluded.',
         '<a download="STEPPE-Reference-Evidence-Extract.json" href="data:application/json;base64,' + base64.b64encode(json.dumps(safe, indent=2).encode()).decode() + '">Download evidence extract</a>' + pre(safe),
         'This portable extract carries the public model and dataset hashes, actual observations, acceptance and replay results. It is derived from the preserved complete receipt and deliberately excludes account and infrastructure identifiers. It can be inspected without repository access or credentials. Final itemized billing is not yet reconciled, so we do not claim settled commercial acceptance. The dedicated reference resource was removed and no new work is scheduled. For a real supplier comparison, the invoice must include initialization, transfer, failed work and idle allocation. Human setup and support effort also belong in the economics. This experiment has not shown that Mongolian compute or STEPPE is cheaper.'),
        ('04:30-05:00', 'One operator-controlled FIBO test',
         'Next decision: a compatible authorized slot, agreed cost and a genuine buyer problem. No FIBO execution or outreach has occurred.',
         '<ul><li>One isolated non-root job; no inbound service or STEPPE key</li><li>Same workload, measurable quality, reviewed evidence export</li><li>Compare full delivered cost and operator effort</li><li>Stop if compatibility, permission or economics fail</li></ul>',
         'The request to FIBO is deliberately small: identify an engineer and one compatible slot, agree costs and permissions, and let that engineer run the reviewed kit. The output is a workload qualification result, including an unfavorable result if that is what we measure. A paid service still needs an actual buyer who values the delivery evidence or capacity advantage. No deployment, expenditure, outreach or publication is authorized by this demonstration.'),
    ]
    slides = []
    script = ['# Five-minute STEPPE demonstration\n\nRecorded-artifact walkthrough, not live inference. Total timed narration:5minutes. Self-contained HTML opens without a server, repository or network. Use arrow keys or Previous/Next; each chapter has speaker notes. Existing application screenshot is a real captured screen, not a mock. Other panels display sanitized actual artifacts.\n']
    for i, (duration, title, subtitle, content, notes) in enumerate(chapters):
        slides.append(f'<section data-chapter="{i}" {"hidden" if i else ""}><p class="time">{duration} / CHAPTER {i+1:02}</p><h1>{html.escape(title)}</h1><p class="deck">{html.escape(subtitle)}</p><div class="evidence">{content}</div><details><summary>Speaker notes</summary><p>{html.escape(notes)}</p></details></section>')
        script.append(f'## {duration} - {title}\n\n{notes}\n')
    document = '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>STEPPE / FIBO five-minute evidence demonstration</title><style>body{margin:0;background:#f4f5ef;color:#1d3027;font:16px/1.6 system-ui,sans-serif}header{background:#192d24;color:#f5f5ed;padding:18px 5vw;display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}header b{font-size:24px;letter-spacing:-1px}header span{font-size:12px;letter-spacing:1px;align-self:center}main{max-width:1100px;margin:auto;padding:30px 5vw 120px}h1{font-size:clamp(28px,4vw,48px);line-height:1.15;margin:14px 0}.deck{max-width:850px;color:#536357;font-size:19px}.time{font-size:12px;color:#536357;letter-spacing:1.5px}.evidence{background:white;border:1px solid #cbd5c8;padding:22px;margin:26px 0}img{width:100%;height:auto}.split{display:grid;grid-template-columns:1fr 1fr;gap:24px}.caption{font-size:12px;color:#536357}h2{font-size:20px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.7 ui-monospace,monospace;background:#edf1e9;padding:18px;max-height:430px;overflow:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #d4dccf;padding:15px 8px;font-variant-numeric:tabular-nums}nav{position:sticky;top:0;z-index:2;background:#e9eee3;border-top:1px solid #bccbb6;display:flex;align-items:center;justify-content:center;gap:20px;padding:14px}button,a{color:#1c4936}button{background:white;border:1px solid #9aae99;padding:11px 18px;font:inherit;cursor:pointer}button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid #1c6b48;outline-offset:3px}button:disabled{opacity:.4}details{border-top:1px solid #cbd5c8;padding-top:12px}summary{cursor:pointer}#position{font-variant-numeric:tabular-nums}footer{font-size:12px;color:#596b5c}@media(max-width:600px){.split{grid-template-columns:1fr}.evidence{padding:10px}td,th{padding:9px 4px;font-size:12px}nav{gap:12px}button{padding:10px}header span{font-size:10px}}</style><header><b>steppe.</b><span>RECORDED EVIDENCE / NO LIVE EXECUTION / PRIVATE REVIEW DRAFT</span></header><main>' + ''.join(slides) + '<footer>100 unique public inputs / eight repeated invocations / no Mongolian result, commercial superiority or production SLA claimed.</footer></main><nav aria-label="Demonstration chapters"><button id="previous">Previous</button><span id="position" role="status"></span><button id="next">Next</button></nav><script>let index=0;const slides=[...document.querySelectorAll("section")];function show(n){index=Math.max(0,Math.min(slides.length-1,n));slides.forEach((e,i)=>e.hidden=i!==index);document.getElementById("position").textContent=`${index+1} / ${slides.length}`;document.getElementById("previous").disabled=index===0;document.getElementById("next").disabled=index===slides.length-1;window.scrollTo(0,0)}document.getElementById("previous").onclick=()=>show(index-1);document.getElementById("next").onclick=()=>show(index+1);document.addEventListener("keydown",e=>{if(e.key==="ArrowRight"){e.preventDefault();show(index+1)}if(e.key==="ArrowLeft"){e.preventDefault();show(index-1)}});show(0)</script></html>'
    nav_start=document.index('<nav '); nav_end=document.index('</nav>',nav_start)+len('</nav>')
    navigation=document[nav_start:nav_end]
    document=document[:nav_start]+document[nav_end:]
    document=document.replace('</header><main>','</header>'+navigation+'<main>')
    (OUT / 'STEPPE-FIBO-Five-Minute-Demo.html').write_text(document)
    (DOCS / 'DEMO-SCRIPT.md').write_text('\n'.join(script))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    old = OUT / 'STEPPE-FIBO-One-GPU-Pilot-Proposal.pdf'
    archive = OUT / 'archive/STEPPE-FIBO-One-GPU-Pilot-Proposal-pre-NVIDIA.pdf'
    if not archive.exists():
        archive.parent.mkdir(exist_ok=True)
        shutil.copyfile(old, archive)
    pdf(DOCS / 'FIBO-EXECUTIVE-BRIEF.md', old, executive=True)
    pdf(DOCS / 'TECHNICAL-APPENDIX.md', OUT / 'STEPPE-FIBO-Technical-Appendix.pdf')
    demo()
    print('Built executive brief, technical appendix, six-chapter five-minute demo and disclosure-safe evidence extract; nothing sent or published.')
