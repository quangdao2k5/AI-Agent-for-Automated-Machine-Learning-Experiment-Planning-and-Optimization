"""CPU-only, frozen finite action set. Reuse measurements, preserve old experiments."""
import argparse
import fcntl
import importlib.util
import statistics
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.action_changes_v1 import build_actions
from scripts.grounded_suite import read,sha
from scripts.matched_v1.data import bundle
from src.schemas import ExperimentResult
from src.storage import write_json_atomic

BASE=ROOT/'artifacts/action_neighborhood_v1'
PARENT=ROOT/'artifacts/feedback_v8_probe'


def freeze():
    parent=read(PARENT/'contract.json');contexts=[];tasks=[];inputs={}
    for t in parent['tasks']:
        if t['arm']!='v8_feedback':continue
        case=next(c for c in parent['cases'] if c['case_id']==t['case_id']);b=bundle(case['data_id'],case['seed'])
        assert b['data']==case['data'] and b['split']==case['split']
        source=ROOT/t['source'];inputs[t['source']]=sha(source)
        h=[ExperimentResult.from_dict(r) for r in read(source)['results'][:t['prefix']]]
        actionset=build_actions(h,b['metadata'],min(len(tr) for tr,_ in b['folds']))
        context_id=f"{t['case_id']}/prefix_{t['prefix']}"
        contexts.append({'context_id':context_id,'case_id':t['case_id'],'prefix':t['prefix'],**actionset})
        for a in actionset['actions']:
            tasks.append({'id':context_id+'/'+a['action_id'],'case_id':t['case_id'],'context_id':context_id,**a})
    sources={**parent['source_sha256'],**{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/action_changes_v1.py']}}
    contract={'version':'finite-neighborhood-v1','scope':'development attainability diagnostic, not a fair-budget method benchmark or exhaustive optimum',
              'rule':'All untried one-setting categorical alternatives around prefix incumbent, floats x0.5/x2 clipped to registry; other allowed families at registry defaults with each permitted weight, median/standard preprocessing. Respect v7 family constraints. Deduplicate effective configurations.',
              'cases':parent['cases'],'contexts':contexts,'tasks':tasks,'source_sha256':sources,'input_sha256':inputs,
              'parent_contract_sha256':sha(PARENT/'contract.json'),'cv':'same nine search folds as parent; no extra audit/test scores',
              'api_calls':0,'selection_rule':'measure every frozen action, report all outcomes and best observed; no post-result additions',
              'threshold_note':'positive delta > 1e-12 is numerical improvement, not statistical significance'}
    path=BASE/'contract.json'
    if path.exists():
        if read(path)!=contract:raise ValueError('Frozen action study changed')
    else:
        BASE.mkdir(parents=True,exist_ok=True);write_json_atomic(path,contract)
        for name in sources:
            dest=BASE/'source_archive'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/name).read_bytes())
    return contract


def run(c):
    # Reuse an isolated instance of the already-tested CPU worker, with a new output root.
    spec=importlib.util.spec_from_file_location('action_probe_worker',ROOT/'scripts/run_feedback_v8_probe.py')
    worker=importlib.util.module_from_spec(spec);spec.loader.exec_module(worker);worker.BASE=BASE
    bundles={x['case_id']:bundle(x['data_id'],x['seed']) for x in c['cases']}
    for t in c['tasks']:
        path=BASE/'tasks'/t['id']/'decision.json'
        item={'status':'accepted','origin':'frozen CPU diagnostic action; not LLM output','config':t['config']}
        if path.exists():assert read(path)==item
        else:write_json_atomic(path,item)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures=[pool.submit(worker.measure_task,t,c,bundles[t['case_id']]) for t in c['tasks']]
        for f in futures:f.result()


def report(c):
    rows=[];contexts=[];inputs={}
    for ctx in c['contexts']:
        current=[]
        for t in [x for x in c['tasks'] if x['context_id']==ctx['context_id']]:
            path=BASE/'tasks'/t['id']/'result.json';r=read(path);inputs[str(path.relative_to(ROOT))]=sha(path)
            score=r['mean_cv_macro_f1'] if r['status']=='success' else None
            row={'id':t['id'],'context_id':t['context_id'],'kind':t['kind'],'reference_id':t['reference_id'],
                 'changes':t['changes'],'status':r['status'],'cv':score,
                 'delta':score-ctx['incumbent_cv'] if score is not None else None}
            rows.append(row);current.append(row)
        good=[r for r in current if r['cv'] is not None];better=[r for r in good if r['delta']>1e-12]
        winner=max(good,key=lambda r:r['cv']) if good else None
        contexts.append({'context_id':ctx['context_id'],'incumbent_cv':ctx['incumbent_cv'],'candidates':len(current),
                         'successful':len(good),'improving':len(better),
                         'improving_single_setting':sum(r['kind']=='single_setting' for r in better),
                         'improving_family_switch':sum(r['kind']=='switch_family_default' for r in better),
                         'best':winner})
    unique=set();reuse=0;new=0
    for path in (BASE/'measurements').rglob('*.provenance.json'):
        item=read(path);reuse+=int('reused_from' in item);new+=int(item.get('new_cpu_fit',False));unique.add(str(path))
    result={'scope':c['scope'],'contexts':contexts,'actions':rows,'contexts_with_improvement':sum(x['improving']>0 for x in contexts),
            'total_actions':len(rows),'successful_actions':sum(r['status']=='success' for r in rows),
            'unique_three_fold_measurements':len(unique),'reused_three_fold_measurements':reuse,'new_three_fold_measurements':new,
            'contract_sha256':sha(BASE/'contract.json'),'result_files_sha256':inputs,'api_calls':0}
    write_json_atomic(BASE/'results.json',result)
    for ctx in contexts:print(ctx['context_id'],ctx['improving'],'/',ctx['candidates'],'improve; best delta',ctx['best']['delta'] if ctx['best'] else None)
    print('CPU measurements:',new,'new;',reuse,'reused; API: 0',flush=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',action='store_true');p.add_argument('--report',action='store_true');a=p.parse_args();c=freeze()
    with (BASE/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.run:run(c)
        if a.report:report(c)
    print('Frozen',len(c['contexts']),'contexts,',len(c['tasks']),'actions; no API calls')


if __name__=='__main__':main()
