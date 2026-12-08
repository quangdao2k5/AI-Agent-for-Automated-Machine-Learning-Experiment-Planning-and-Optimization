"""Pre-API eligibility screen after Pima has no witnessed improving target.

Only a public witnessed low-A target determines eligibility, never agent costs.
Both candidates were used in older project pilots, so not pristine holdouts.
"""
import argparse
import shutil
from pathlib import Path
from scripts.budget_repair_v4 import final_validation as f,references as refs,final_witness
from scripts.grounded_suite import read,sha,require
from scripts.attainable_target_gate import verify_hashes
from src.storage import write_json_atomic

OUT=f.BASE/'eligibility_screen'
PLAN={1462:{'role':'confirmation','runs':[10592153]},1063:{'role':'confirmation','runs':[10592198]}}
ORIGINAL_SOURCES=f.source.SOURCES


def compile_reference(did,rid,X,seed):
    require(did in PLAN and rid in PLAN[did]['runs'],'Unknown reference')
    prior=f.source.SOURCES
    try:
        f.source.SOURCES=ORIGINAL_SOURCES
        return f.source.compile_reference(rid,did,list(X.columns),seed)
    finally:f.source.SOURCES=prior


def configure():
    refs.BASE=OUT;refs.SOURCES=ORIGINAL_SOURCES;refs.PLAN=PLAN;refs.compile_reference=compile_reference


def prepare():
    configure();refs.prepare();p=OUT/'additional_reference_contract.json';c=read(p)
    c['files'][str(Path(__file__).relative_to(f.ROOT))]=sha(Path(__file__))
    c['selection']='Banknote first, KC2 second; select first with at least one improving public witness classified low-A, before API. Keep all failed witnesses. Do not inspect agent costs.'
    c['reason']='Original RF and additional NB on Pima never beat LR; replace Pima in nine-session matrix only to meet target eligibility, retain Heart and Climate.'
    write_json_atomic(p,c)


def freeze():
    rc=read(OUT/'additional_reference_contract.json');verify_hashes(f.ROOT,rc['files'])
    partition=read(f.ROOT/'configs/grounded_partition_v1.json');eligible=[];screen=[]
    from scripts.grounded_groups import data_profile
    for did in PLAN:
        e=read(OUT/f'reference_evidence_{did}.json');verify_hashes(f.ROOT,e['files']);low=[]
        for seed in refs.SEEDS:
            # Data must be copied byte-for-byte for the common runtime loader.
            for suffix in ('json','arff'):
                src=ORIGINAL_SOURCES/f'data_{did}.{suffix}';dest=f.SOURCES/src.name
                if dest.exists():require(sha(src)==sha(dest),'Changed dataset')
                else:shutil.copyfile(src,dest)
            b=f.bundle(did,seed);profile=data_profile(b['partition_metadata'])
            rows=[r for r in e['rows'] if r['seed']==seed];base=next(r for r in rows if r['config']['experiment_id']=='baseline')['score']
            for r in rows:
                if r['status']=='success' and r['score']>base:
                    p=(r['score']-base)/(1-base)
                    if profile=='numeric' and p<=partition['boundaries'][profile]:low.append({'seed':seed,'p':p,'target':r['score']})
        screen.append({'data_id':did,'low_A_targets':low})
        if low:eligible.append(did)
    require(eligible,'No eligible new low-A target; do not call API')
    selected=eligible[0]
    require(not list((f.BASE/'sessions').glob('*/ledger.jsonl')),'No dataset changes after API')
    # Reuse the final study builder; its original Pima branch is not entered.
    f.PLAN={selected:{'role':'confirmation','runs':PLAN[selected]['runs']},53:{'role':'confirmation','runs':[]},1467:{'role':'confirmation','runs':[]}}
    dest=f.BASE/f'reference_evidence_{selected}.json';src=OUT/dest.name
    if dest.exists():require(sha(dest)==sha(src),'Evidence changed')
    else:shutil.copyfile(src,dest)
    final_witness.prepare_study()
    path=f.BASE/'contract.json';c=read(path)
    c['files'].update(rc['files']);c['files'][str((OUT/'additional_reference_contract.json').relative_to(f.ROOT))]=sha(OUT/'additional_reference_contract.json')
    c['selection_amendment']={'reason':rc['reason'],'rule':rc['selection'],'screen':screen,'selected':selected,
        'independence':'Selected dataset absent from v4 15-dataset study, but used in historical project pilots. No project-wide untouched-data claim.',
        'caps_unchanged':True,'api_calls_before_amendment':0}
    for p in (f.SOURCES/f'data_{selected}.json',f.SOURCES/f'data_{selected}.arff'):c['files'][str(p.relative_to(f.ROOT))]=sha(p)
    write_json_atomic(path,c);print(c['selection_amendment'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['prepare','measure','freeze']);p.add_argument('--dataset',type=int);a=p.parse_args()
    if a.stage=='measure':configure();refs.measure(a.dataset)
    else:globals()[a.stage]()
