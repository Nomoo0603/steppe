import argparse
import json
import time
from pathlib import Path
from .engine import Engine, calibrate, canonical, digest, train, verify_receipt
ROOT=Path(__file__).resolve().parents[1]
def fixture(run_id='local-demo'):
    corpus=json.loads((ROOT/'examples/corpus.json').read_text()); model=train(corpus['train']); rows=corpus['evaluation']
    config={'precision':'python-float64','tokenizer':'ascii-lower-words-v1','decoding':'argmax'}
    c={'id':run_id,'version':1,'workload':'text-classification','dataset_hash':digest(rows),'model_hash':digest(model),'config':config,'output_format':'json-label-v1','min_accuracy':1.0,'completion_fraction':1.0,'budget_usd':0,'deadline_epoch':time.time()+300,'providers':['local'],'jurisdictions':['local-device-unattested'],'hardware':['cpu'],'software':['python-stdlib'],'sensitivity':'public','retry_limit':2,'exceptions':[],'pricing':'zero external charge; local electricity/hardware excluded'}
    p={'id':'local','jurisdiction':'local-device-unattested','hardware':'cpu','software':'python-stdlib','authorized':True,'verified':True,'price_usd_hour':0,'interface':'in-process','evidence':'Direct execution on this machine only; physical jurisdiction not attested'}
    return c,rows,model,p,calibrate(model,rows,config)
def main():
    parser=argparse.ArgumentParser(description='STEPPE local compute delivery'); sub=parser.add_subparsers(dest='command',required=True)
    demo=sub.add_parser('demo'); demo.add_argument('--out',default='artifacts/demo')
    verify=sub.add_parser('verify'); verify.add_argument('receipt')
    deliver=sub.add_parser('deliver',help='verified, grid-interactive delivery end to end'); deliver.add_argument('--out',default='artifacts/delivery'); deliver.add_argument('--nonce'); deliver.add_argument('--shed-after',type=int,default=40); deliver.add_argument('--llm',action='store_true',help='use the pinned local MLX language model')
    accept=sub.add_parser('accept',help='should you keep the GPU you just rented? KEEP, RETURN or CAN\'T TELL')
    from .accept import add_arguments as add_accept_arguments; add_accept_arguments(accept)
    accept_verify=sub.add_parser('accept-verify',help='re-check a steppe accept receipt'); accept_verify.add_argument('receipt')
    check=sub.add_parser('check',help='check a GPU or inference provider against a trusted reference')
    from .check import add_arguments as add_check_arguments; add_check_arguments(check)
    board=sub.add_parser('leaderboard',help='table of saved provider checks'); board.add_argument('reports',nargs='+')
    agreement=sub.add_parser('agreement',help='agreement, accuracy and repeat stability across saved runs')
    from .study import add_arguments as add_study_arguments; add_study_arguments(agreement)
    args=parser.parse_args()
    if args.command=='accept':
        from .accept import main as accept_main
        raise SystemExit(accept_main(args))
    if args.command=='accept-verify':
        from .accept import verify_main
        raise SystemExit(verify_main(args.receipt))
    if args.command=='check':
        from .check import main as check_main
        check_main(args); return
    if args.command=='agreement':
        from .study import main as study_main
        study_main(args); return
    if args.command=='leaderboard':
        from .check import leaderboard
        print(leaderboard(args.reports)); return
    if args.command=='deliver':
        from .delivery import main as deliver_main
        return deliver_main(['--out',args.out,'--shed-after',str(args.shed_after)]+(['--nonce',args.nonce] if args.nonce else [])+(['--llm'] if args.llm else []))
    if args.command=='verify':
        valid=verify_receipt(json.loads(Path(args.receipt).read_text())); print('VALID integrity and reconciliation' if valid else 'INVALID'); raise SystemExit(0 if valid else 1)
    out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    if (out/'engine.sqlite3').exists(): raise SystemExit('Use a new directory; existing evidence preserved.')
    c,rows,model,p,cal=fixture()
    for name,value in [('contract',c),('dataset',rows),('model',model),('calibration',cal)]: (out/(name+'.json')).write_text(canonical(value)+'\n')
    e=Engine(out/'engine.sqlite3'); run=e.submit(c,rows,model,p,cal); e.approve(run)
    try: e.execute(run,crash_after=2)
    except InterruptedError: pass
    e.db.close(); e=Engine(out/'engine.sqlite3'); e.execute(run); receipt=e.receipt(run)
    if not verify_receipt(receipt): raise RuntimeError('Receipt failed verification')
    (out/'receipt.json').write_text(canonical(receipt)+'\n'); (out/'outputs.json').write_text(canonical(receipt['payload']['outputs'])+'\n')
    print(json.dumps({k:receipt['payload'][k] for k in ['state','accepted_count','accuracy','measured_inference_seconds','costs']},indent=2)); e.db.close()
if __name__=='__main__': main()
